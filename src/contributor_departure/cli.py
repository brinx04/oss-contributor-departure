"""Command line: `uv run departure <command>`."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from sklearn.metrics import average_precision_score

from .evaluation import compare, in_period, known_by, refuse_recoverable_label
from .history import collect, load_events, load_projects
from .models import LOGISTIC, MODELS, RULES, TREES, held_out_scores, make_model, rule_scores
from .reporting import (
    REGULAR_WEEKS,
    alert_outcomes,
    calibration,
    flagged_before_leaving,
    group_explanations,
    group_scores,
    outcomes,
    returned_share,
    risk_by_activity,
)
from .snapshots import FEATURES, HORIZONS, LASTING, build_snapshots, departed, snapshot_days

TEST_START = "2024-07-01"
PERIODS = {
    "2021-07 to 2022-12": ("2021-07-01", "2023-01-01"),
    "2023-01 to 2024-06": ("2023-01-01", "2024-07-01"),
}


def day_number(date: str) -> float:
    return pd.Timestamp(date).timestamp() / 86_400


def load_table(projects_file: Path, role: str, cache: Path) -> pd.DataFrame:
    """Snapshots for every project with this role."""
    projects, end = load_projects(projects_file, role)
    tables = []
    for project in projects:
        events = load_events(cache, project["name"])
        days = snapshot_days(events.day[0], day_number(end))
        tables.append(build_snapshots(events, days).assign(project=project["name"]))
    return pd.concat(tables, ignore_index=True)


def save(report: dict, path: Path) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")


def choose(periods: dict) -> dict[str, str]:
    """Apply the written choice rules in docs/decisions/006 to the 365-day development scores."""
    scored = [period[str(LASTING)]["methods"] for period in periods.values()]
    rule = max(RULES, key=lambda r: sum(methods[r]["average_precision"] for methods in scored))
    trees_win = all(p["trees_minus_logistic"][str(LASTING)][0] > 0 for p in periods.values())
    return {"rule": rule, "model": TREES if trees_win else LOGISTIC}


def develop(args: argparse.Namespace) -> None:
    """Compare methods on development projects, each scored by a model that never saw it."""
    table = load_table(args.projects, "development", args.cache)
    guard = refuse_recoverable_label(table[FEATURES], departed(table))
    report = {"leak_guard_roc_auc": float(guard), "periods": {}}
    for title, dates in PERIODS.items():
        start, stop = map(day_number, dates)
        chosen = in_period(table, start, stop)
        part = table[chosen].reset_index(drop=True)
        entry = {
            "outcomes": outcomes(part),
            "departed_after_90_days_but_returned_within_365": returned_share(part),
            "trees_minus_logistic": {},
        }
        for horizon in HORIZONS:
            left = departed(table, horizon)
            scores = rule_scores(part) | {
                name: held_out_scores(name, table, left, start, stop) for name in MODELS
            }
            truth = departed(part, horizon)
            ranked = {average_precision_score(truth, scores[rule]): rule for rule in RULES}
            best = ranked[max(ranked)]
            entry[str(horizon)] = compare(part, truth, scores, best)
            against = compare(part, truth, {k: scores[k] for k in MODELS}, LOGISTIC)
            entry["trees_minus_logistic"][str(horizon)] = against["methods"][TREES][
                "average_precision_gain_95"
            ]
            if horizon == LASTING:
                regular = (part["active_weeks_182"] >= REGULAR_WEEKS).to_numpy()
                entry["regular"] = compare(
                    part[regular].reset_index(drop=True),
                    truth[regular],
                    {k: v[regular] for k, v in scores.items()},
                    best,
                )
        report["periods"][title] = entry
    report["chosen"] = choose(report["periods"])
    save(report, args.results / "development.json")


def final(args: argparse.Namespace) -> None:
    """Score the test projects once. They stop being a fair test if this is used to tune."""
    target = args.results / "final.json"
    if target.exists():
        raise SystemExit(
            f"{target} exists. The final evaluation is meant to run once. "
            "To reproduce it, pass a new folder: departure --results check final"
        )
    chosen = json.loads((args.results / "development.json").read_text(encoding="utf-8"))["chosen"]
    development = load_table(args.projects, "development", args.cache)
    test = load_table(args.projects, "test", args.cache)
    start = day_number(TEST_START)
    fit_on = development[known_by(development, start)]
    test = test[test["day"] >= start].reset_index(drop=True)
    rules = rule_scores(test)
    rule, name = chosen["rule"], chosen["model"]
    report = {
        "chosen": chosen,
        "training_snapshots": len(fit_on),
        "first_snapshot": str(pd.Timestamp(test["day"].min(), unit="D").date()),
        "last_snapshot": str(pd.Timestamp(test["day"].max(), unit="D").date()),
        "outcomes": outcomes(test),
        "departed_after_90_days_but_returned_within_365": returned_share(test),
    }
    for horizon in HORIZONS:
        fitted = {m: make_model(m).fit(fit_on[FEATURES], departed(fit_on, horizon)) for m in MODELS}
        scores = rules | {m: f.predict_proba(test[FEATURES])[:, 1] for m, f in fitted.items()}
        report[str(horizon)] = compare(test, departed(test, horizon), scores, rule)
    # The loop ends on the main 365-day label, so these scores and models are the main ones.
    left, main_score = departed(test), scores[name]
    regular = (test["active_weeks_182"] >= REGULAR_WEEKS).to_numpy()
    report["regular"] = compare(
        test[regular].reset_index(drop=True),
        left[regular],
        {k: v[regular] for k, v in scores.items()},
        rule,
    )
    report["alerts"] = {
        method: {str(r): alert_outcomes(test, scores[method], r / 100) for r in range(1, 31)}
        for method in (name, rule)
    }
    report["flagged_before_leaving"] = {
        method: flagged_before_leaving(test, scores[method]) for method in (name, rule)
    }
    report["calibration"] = calibration(left, main_score)
    report["risk_by_activity"] = risk_by_activity(test)
    report["groups"] = group_scores(test, main_score, scores[rule])
    report["explanations"] = group_explanations(fitted[LOGISTIC], test, scores[LOGISTIC])
    save(report, target)


def main() -> None:
    parser = argparse.ArgumentParser(prog="departure", description=__doc__)
    parser.add_argument("--projects", type=Path, default=Path("projects.json"))
    parser.add_argument("--cache", type=Path, default=Path("cache"))
    parser.add_argument("--results", type=Path, default=Path("results"))
    commands = parser.add_subparsers(dest="command", required=True)
    download = commands.add_parser("collect", help="download histories and save anonymous events")
    download.add_argument("--role", choices=["development", "test"], default="development")
    commands.add_parser("develop", help="compare methods on the development projects")
    commands.add_parser("final", help="score the test projects, once")
    args = parser.parse_args()

    if args.command == "collect":
        projects, end = load_projects(args.projects, args.role)
        with ThreadPoolExecutor(max_workers=4) as pool:
            for line in pool.map(lambda p: collect(p, day_number(end), args.cache), projects):
                print(line, flush=True)
    elif args.command == "develop":
        develop(args)
    elif args.command == "final":
        final(args)


if __name__ == "__main__":
    main()
