"""Does review and comment activity help? A trial on four development projects.

The rule was written first (docs/decisions/006): keep it only if average precision rises in both
periods with both 95% intervals above zero. With four projects, intervals resample people.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from collect_discussion import TRIAL

from contributor_departure.cli import PERIODS, day_number, load_table, save
from contributor_departure.evaluation import compare, in_period
from contributor_departure.models import LOGISTIC, held_out_scores
from contributor_departure.reporting import REGULAR_WEEKS
from contributor_departure.snapshots import FEATURES, LASTING, departed

ADDED = [
    "reviews_91",
    "reviews_364",
    "comments_28",
    "comments_91",
    "comments_364",
    "discussion_weeks_182",
    "days_since_discussion",
]


def load(project: str, kind: str) -> pd.DataFrame:
    path = Path("cache/discussion") / f"{project.replace('/', '__')}.{kind}.npz"
    with np.load(path) as data:
        return pd.DataFrame({"person": data["person"], "day": data["day"], "kind": kind})


def discussion(project: str) -> pd.DataFrame:
    kinds = ("reviews", "review_comments", "issue_comments")
    return pd.concat([load(project, k) for k in kinds]).sort_values("day", ignore_index=True)


def add_inputs(table: pd.DataFrame) -> pd.DataFrame:
    """Reviews and comments before each snapshot, and whether any came in the year after it."""
    rows = np.zeros((len(table), len(ADDED) + 1))
    rows[:, -2] = LASTING  # a year, for people with no earlier discussion
    for project, part in table.groupby("project"):
        by_person = {
            person: (own["day"].to_numpy(), (own["kind"] == "reviews").to_numpy())
            for person, own in discussion(project).groupby("person")
        }
        for i, person, t in zip(part.index, part["person"], part["day"], strict=True):
            if person not in by_person:
                continue
            days, is_review = by_person[person]
            past = days < t
            ago, review = t - days[past], is_review[past]
            counts = [(ago[review] <= w).sum() for w in (91, 364)]
            counts += [(ago[~review] <= w).sum() for w in (28, 91, 364)]
            weeks = len(np.unique((ago[ago <= 182] // 7).astype(int)))
            last = min(ago.min(initial=LASTING), LASTING)
            after = ((days >= t) & (days < t + LASTING)).any()
            rows[i] = [*counts, weeks, last, after]
    names = [*ADDED, "discussed_later"]
    return table.join(pd.DataFrame(rows, columns=names, index=table.index))


def main() -> None:
    table = load_table(Path("projects.json"), "development", Path("cache"))
    table = add_inputs(table[table["project"].isin(TRIAL)].reset_index(drop=True))
    report = {"projects": len(TRIAL), "periods": {}}
    for title, dates in PERIODS.items():
        start, stop = map(day_number, dates)
        part = table[in_period(table, start, stop)].reset_index(drop=True)
        left = departed(part)
        with_added = "with reviews and comments"
        scores = {
            LOGISTIC: held_out_scores(LOGISTIC, table, departed(table), start, stop),
            with_added: held_out_scores(
                LOGISTIC, table, departed(table), start, stop, FEATURES + ADDED
            ),
        }
        person = part["project"] + "#" + part["person"].astype(str)
        result = compare(part, left, scores, LOGISTIC, person)
        gain = result["methods"][with_added]
        regular = left & (part["active_weeks_182"] >= REGULAR_WEEKS)
        report["periods"][title] = {
            "snapshots": result["snapshots"],
            "departures": result["departures"],
            "average_precision_before": result["methods"][LOGISTIC]["average_precision"],
            "average_precision_after": gain["average_precision"],
            "average_precision_gain_95": gain["average_precision_gain_95"],
            "roc_auc_gain_95": gain["roc_auc_gain_95"],
            "departures_still_discussing": float(part.loc[left, "discussed_later"].mean()),
            "regular_departures": int(regular.sum()),
        }
    report["kept"] = all(p["average_precision_gain_95"][0] > 0 for p in report["periods"].values())
    save(report, Path("results/discussion.json"))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
