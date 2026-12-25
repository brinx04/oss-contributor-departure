"""Group-level reporting. Nothing here returns a result for a single person."""

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import Pipeline

from .evaluation import flag_top
from .snapshots import BREAK, FEATURES, LASTING, STEP, departed

MIN_PEOPLE = 20  # smaller groups are not reported
REGULAR_WEEKS = 8


def people(table: pd.DataFrame) -> int:
    return len(table[["project", "person"]].drop_duplicates())


def outcomes(table: pd.DataFrame) -> dict[str, float]:
    """Share of snapshots followed by a lasting departure, a break, or neither."""
    silence = table["silent_days_after"]
    return {
        "lasting": float((silence >= LASTING).mean()),
        "break": float(((silence >= BREAK) & (silence < LASTING)).mean()),
        "stayed": float((silence < BREAK).mean()),
    }


def returned_share(table: pd.DataFrame) -> float:
    """Of snapshots followed by 90 silent days, the share where the person was back by day 365."""
    share = outcomes(table)
    return share["break"] / (share["break"] + share["lasting"])


def alert_outcomes(table: pd.DataFrame, score: np.ndarray, rate: float = 0.10) -> dict:
    """What happened after the alerts raised when the top share is flagged at each snapshot."""
    flagged = flag_top(table, score, rate)
    lasting = departed(table).to_numpy()
    return outcomes(table[flagged]) | {
        "alerts": int(flagged.sum()),
        "recall": float(flagged[lasting].mean()),
    }


def flagged_before_leaving(table: pd.DataFrame, score: np.ndarray) -> dict[str, float]:
    """How often people were already flagged one snapshot earlier, before their last commit."""
    rows = table[["project", "person", "day"]].assign(
        flagged=flag_top(table, score), left=departed(table)
    )
    earlier = rows[["project", "person", "day", "flagged"]].assign(day=rows["day"] + STEP)
    both = rows.merge(earlier, on=["project", "person", "day"], suffixes=("", "_before"))
    return {
        "departures_with_an_earlier_snapshot": int(both["left"].sum()),
        "if_departed": float(both.loc[both["left"], "flagged_before"].mean()),
        "if_not": float(both.loc[~both["left"], "flagged_before"].mean()),
    }


def calibration(left: pd.Series, probability: np.ndarray, bins: int = 5) -> list[dict]:
    """Predicted against observed departure rate, in equal-sized bins of predicted risk."""
    bin_number = pd.qcut(pd.Series(probability), bins, labels=False, duplicates="drop")
    frame = pd.DataFrame({"predicted": probability, "observed": left.to_numpy()})
    means = frame.groupby(bin_number).mean()
    return [{k: float(v) for k, v in row.items()} for row in means.to_dict("records")]


def risk_by_activity(table: pd.DataFrame) -> list[dict]:
    """What followed, by how many of the last 26 weeks people were active in."""
    edges = [3, 5, 8, 12, 17, 22, 27]
    report = []
    for low, high in zip(edges, edges[1:], strict=False):
        part = table[table["active_weeks_182"].between(low, high - 1)]
        if people(part) >= MIN_PEOPLE:
            name = f"{low} to {high - 1}"
            report.append({"weeks": name, "people": people(part)} | outcomes(part))
    return report


def group_scores(table: pd.DataFrame, score: np.ndarray, rule: np.ndarray) -> list[dict]:
    """Where the model works and where it does not."""
    left = departed(table)
    years = table["tenure_days"] / 365.25
    size = table["project_people_91"]
    groups = {
        "Under 1 year in the project": years < 1,
        "1 to 3 years in the project": (years >= 1) & (years < 3),
        "Over 3 years in the project": years >= 3,
        "Up to 20 active people": size <= 20,
        "21 to 60 active people": (size > 20) & (size <= 60),
        "Over 60 active people": size > 60,
    }
    report = []
    for name, chosen in groups.items():
        part, truth = table[chosen], left[chosen]
        if people(part) < MIN_PEOPLE or truth.nunique() < 2:
            continue
        report.append(
            {
                "group": name,
                "people": people(part),
                "departures": int(truth.sum()),
                "base_rate": float(truth.mean()),
                "roc_auc": float(roc_auc_score(truth, score[chosen])),
                "average_precision": float(average_precision_score(truth, score[chosen])),
                "average_precision_rule": float(average_precision_score(truth, rule[chosen])),
            }
        )
    return report


def contributions(model: Pipeline, table: pd.DataFrame) -> pd.DataFrame:
    """Each input's exact share of a logistic regression's log-odds, against the training average.

    A row plus the intercept adds up to the model's own output, because both the coefficients and
    the inputs are on the scaled units the model was fitted in.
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
