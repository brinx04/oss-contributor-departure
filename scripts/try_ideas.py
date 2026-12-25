"""Try a fixed list of changes to logistic regression, on development projects only.

A change is kept only if it raises average precision in both periods, with both 95% intervals for
the gain above zero (docs/decisions/006). Every idea is recorded in results/ideas.json.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from contributor_departure.cli import PERIODS, day_number, load_table
from contributor_departure.evaluation import compare, in_period
from contributor_departure.history import load_events
from contributor_departure.models import FEW_COMMITS, LOGISTIC, held_out_scores, rule_scores
from contributor_departure.snapshots import BREAK, FEATURES, departed

WEEKS = [f"commits_week_{w}" for w in range(1, 27)]
BREAKS = ["past_breaks", "longest_break_ever"]
SEASON = ["season_sin", "season_cos"]


def add_inputs(table: pd.DataFrame) -> pd.DataFrame:
    """Weekly commit counts, earlier breaks and time of year. All from before the snapshot."""
    extra = np.zeros((len(table), len(WEEKS + BREAKS)))
    for project, rows in table.groupby("project"):
        events = load_events(Path("cache"), project)
        days = {p: events.day[events.person == p] for p in rows["person"].unique()}
        for i, person, t in zip(rows.index, rows["person"], rows["day"], strict=True):
            past = days[person][days[person] < t]
            week = ((t - past[past >= t - 182]) // 7).astype(int)
            extra[i, :26] = np.bincount(np.minimum(week, 25), minlength=26)
            gaps = np.diff(past)
            extra[i, 26:] = (gaps >= BREAK).sum(), gaps.max(initial=0)
    angle = 2 * np.pi * (table["day"] % 365.25) / 365.25
    added = pd.DataFrame(extra, columns=WEEKS + BREAKS, index=table.index)
    # The model takes log(1 + x), so the season is shifted to stay positive.
    return table.join(added.assign(season_sin=np.sin(angle) + 1, season_cos=np.cos(angle) + 1))


def main() -> None:
    table = add_inputs(load_table(Path("projects.json"), "development", Path("cache")))
    ideas = {
        "only commits in a year and days since last": (["commits_364", "days_since_last"], None),
        "without the overlapping commit counts": (
            [f for f in FEATURES if f not in ("commits_91", "commits_182")],
            None,
        ),
        "train on the last 3 years only": (FEATURES, 3),
        "add earlier breaks": (FEATURES + BREAKS, None),
        "add 26 weekly commit counts": (FEATURES + WEEKS, None),
        "add time of year": (FEATURES + SEASON, None),
        "add all of these inputs": (FEATURES + BREAKS + WEEKS + SEASON, None),
    }
    report = {idea: {} for idea in ideas}
    for title, dates in PERIODS.items():
        start, stop = map(day_number, dates)
        part = table[in_period(table, start, stop)].reset_index(drop=True)
        scores = {LOGISTIC: held_out_scores(LOGISTIC, table, departed(table), start, stop)}
        for idea, (features, years) in ideas.items():
            used = table if years is None else table[table["day"] >= start - 365 * (years + 1)]
            scores[idea] = held_out_scores(LOGISTIC, used, departed(used), start, stop, features)
        result = compare(part, departed(part), scores, LOGISTIC)["methods"]
        rule = rule_scores(part)[FEW_COMMITS]
        against_rule = compare(part, departed(part), scores | {FEW_COMMITS: rule}, FEW_COMMITS)
        for idea in ideas:
            report[idea][title] = {
                "average_precision": result[idea]["average_precision"],
                "gain": result[idea]["average_precision_gain"],
                "gain_95": result[idea]["average_precision_gain_95"],
                "gain_over_rule_95": against_rule["methods"][idea]["average_precision_gain_95"],
            }
    for periods in report.values():
        periods["kept"] = all(p["gain_95"][0] > 0 for p in list(periods.values()))
    Path("results/ideas.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for idea, periods in report.items():
        print(f"{idea}: kept={periods.pop('kept')}")
        for title, p in periods.items():
            low, high = p["gain_95"]
            print(f"  {title}: AP {p['average_precision']:.3f}, gain {low:+.3f} to {high:+.3f}")


if __name__ == "__main__":
    main()
