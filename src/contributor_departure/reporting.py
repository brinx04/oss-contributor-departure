"""Group-level reporting. Nothing here returns a result for a single person."""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from sklearn.pipeline import Pipeline

from .evaluation import flag_top
from .snapshots import FEATURES, HORIZON, STEP

MIN_PEOPLE = 20  # smaller groups are not reported


def people(table: pd.DataFrame) -> int:
    return len(table[["project", "person"]].drop_duplicates())


def warning_times(table: pd.DataFrame, score: np.ndarray) -> dict[str, float]:
    """How early departures are flagged.

    Waiting for 90 silent days confirms a departure 90 days after the last commit. An alert at the
    last snapshot beats that by 90 minus the days already silent, which is always 62 to 90 because
    snapshots only cover people active in the last 28 days. The harder question is whether the
    person was also flagged a snapshot earlier, before their last commit.
    """
    rows = table[["project", "person", "day", "departed", "days_since_last"]].copy()
    rows["flagged"] = flag_top(table, score)
    caught = rows[rows["flagged"] & rows["departed"]]
    earlier = rows[["project", "person", "day", "flagged"]].assign(day=rows["day"] + STEP)
    both = rows.merge(earlier, on=["project", "person", "day"], suffixes=("", "_before"))
    return {
        "median_days_before_90_day_rule": float((HORIZON - caught["days_since_last"]).median()),
        "departures_with_an_earlier_snapshot": int(both["departed"].sum()),
        "flagged_a_snapshot_earlier_if_departed": float(
            both.loc[both["departed"], "flagged_before"].mean()
        ),
        "flagged_a_snapshot_earlier_if_stayed": float(
            both.loc[~both["departed"], "flagged_before"].mean()
        ),
    }


def calibration(table: pd.DataFrame, probability: np.ndarray, bins: int = 5) -> list[dict]:
    """Predicted against observed departure rate, in equal-sized bins of predicted risk."""
    bin_number = pd.qcut(pd.Series(probability), bins, labels=False, duplicates="drop")
    frame = pd.DataFrame({"predicted": probability, "observed": table["departed"].to_numpy()})
    means = frame.groupby(bin_number).mean()
    return [{k: float(v) for k, v in row.items()} for row in means.to_dict("records")]


def group_scores(table: pd.DataFrame, score: np.ndarray, baseline: np.ndarray) -> list[dict]:
    """Where the model works and where it does not."""
    tenure = pd.cut(
        table["tenure_days"] / 365.25,
        [0, 1, 3, np.inf],
        labels=["tenure under 1 year", "tenure 1 to 3 years", "tenure over 3 years"],
    )
    size = pd.cut(
        table["project_people_91"],
        [0, 20, 60, np.inf],
        labels=["project up to 20 people", "project 21 to 60 people", "project over 60 people"],
    )
    report = []
    for grouping in (tenure, size):
        for name in grouping.cat.categories:
            chosen = (grouping == name).to_numpy()
            part = table[chosen]
            if people(part) < MIN_PEOPLE or part["departed"].nunique() < 2:
                continue
            report.append(
                {
                    "group": name,
                    "people": people(part),
                    "snapshots": len(part),
                    "departure_rate": float(part["departed"].mean()),
                    "average_precision": float(
                        average_precision_score(part["departed"], score[chosen])
                    ),
                    "average_precision_few_weeks": float(
                        average_precision_score(part["departed"], baseline[chosen])
                    ),
                }
            )
    return report


def contributions(model: Pipeline, table: pd.DataFrame) -> pd.DataFrame:
    """Each input's exact share of a logistic regression's log-odds, against the training average.

    v1 multiplied coefficients learned on scaled inputs by unscaled differences, so inputs with
    large units dominated. Here both sides are scaled, and a row plus the intercept adds up to the
    model's own output.
    """
    scaled = model[:-1].transform(table[FEATURES])
    return pd.DataFrame(np.asarray(scaled) * model[-1].coef_[0], columns=FEATURES)


def group_explanations(model: Pipeline, table: pd.DataFrame, score: np.ndarray) -> dict:
    """Average contribution among flagged people minus the average among everyone else."""
    flagged = flag_top(table, score)
    if people(table[flagged]) < MIN_PEOPLE:
        return {}
    parts = contributions(model, table)
    difference = parts[flagged].mean() - parts[~flagged].mean()
    return {k: float(v) for k, v in difference.sort_values(ascending=False).items()}
