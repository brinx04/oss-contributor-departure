"""Command line: `uv run departure <command>`."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluation import (
    bootstrap,
    interval,
    point_metrics,
    refuse_recoverable_label,
    split_by_time,
)
from .history import collect, load_events, load_projects
from .models import LOGISTIC, RECENCY, TREES, score
from .snapshots import FEATURES, build_snapshots, snapshot_days

TRAIN_END, VALIDATION_END = "2023-01-01", "2024-07-01"


def day_number(date: str) -> float:
    return pd.Timestamp(date).timestamp() / 86_400


def load_table(projects_file: Path, role: str, cache: Path) -> pd.DataFrame:
    """Snapshots for every project with this role, with the period each row belongs to."""
    projects, end = load_projects(projects_file, role)
    tables = []
    for project in projects:
        events = load_events(cache, project["name"])
        days = snapshot_days(events.day[0], day_number(end))
        tables.append(build_snapshots(events, days).assign(project=project["name"]))
    table = pd.concat(tables, ignore_index=True)
    table["period"] = split_by_time(table, day_number(TRAIN_END), day_number(VALIDATION_END))
    return table


def compare(table: pd.DataFrame, scores: dict[str, np.ndarray]) -> dict:
    """Point estimates and intervals for each method, and its gain over the recency rule."""
    person = table["project"] + "#" + table["person"].astype(str)
    samples = {
        "projects": bootstrap(table, scores, table["project"]),
        "people": bootstrap(table, scores, person),
    }
    report = {
        "snapshots": len(table),
        "people": int(person.nunique()),
        "projects": int(table["project"].nunique()),
        "departure_rate": float(table["departed"].mean()),
        "methods": {},
    }
    for name, values in scores.items():
        entry = {k: float(v) for k, v in point_metrics(table, values).items()}
        for unit, drawn in samples.items():
            for metric in ("average_precision", "precision", "recall"):
                entry[f"{metric}_95_by_{unit}"] = interval(drawn[name][metric])
            gain = drawn[name]["average_precision"] - drawn[RECENCY]["average_precision"]
            entry[f"gain_over_recency_95_by_{unit}"] = interval(gain)
        report["methods"][name] = entry
    if {LOGISTIC, TREES} <= scores.keys():
        drawn = samples["projects"]
        gain = drawn[TREES]["average_precision"] - drawn[LOGISTIC]["average_precision"]
        report["trees_minus_logistic_95_by_projects"] = interval(gain)
    return report


def save(report: dict, path: Path) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


def validate(args: argparse.Namespace) -> None:
    table = load_table(args.projects, "development", args.cache)
    train = table[table["period"] == "train"]
    held = table[table["period"] == "validation"].reset_index(drop=True)
    guard = refuse_recoverable_label(train[FEATURES], train["departed"])
    scores = {name: score(name, train, held) for name in (RECENCY, LOGISTIC, TREES)}
    report = {"training_snapshots": len(train), "leak_guard_roc_auc": float(guard)}
    save(report | compare(held, scores), args.results / "validation.json")


def main() -> None:
    parser = argparse.ArgumentParser(prog="departure", description=__doc__)
    parser.add_argument("--projects", type=Path, default=Path("projects.json"))
    parser.add_argument("--cache", type=Path, default=Path("cache"))
    parser.add_argument("--results", type=Path, default=Path("results"))
    commands = parser.add_subparsers(dest="command", required=True)
    download = commands.add_parser("collect", help="download histories and save anonymous events")
    download.add_argument("--role", choices=["development", "holdout"], default="development")
    commands.add_parser("validate", help="compare methods on development projects, 2023 to 2024")
    args = parser.parse_args()

    if args.command == "collect":
        projects, end = load_projects(args.projects, args.role)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for line in pool.map(lambda p: collect(p, day_number(end), args.cache), projects):
                print(line, flush=True)
    elif args.command == "validate":
        validate(args)


if __name__ == "__main__":
    main()
