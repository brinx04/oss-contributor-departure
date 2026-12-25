"""Splits, metrics and uncertainty."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import cross_val_predict

from .snapshots import HORIZON

ALERT_RATE = 0.10
TOO_GOOD = 0.97
SAMPLES = 1000


def split_by_time(table: pd.DataFrame, train_end: float, validation_end: float) -> pd.Series:
    """Name the period of each row. Rows whose outcome crosses a boundary belong to none."""
    known = table["day"] + HORIZON
    period = pd.Series("none", index=table.index)
    period[known <= train_end] = "train"
    period[(table["day"] >= train_end) & (known <= validation_end)] = "validation"
    period[table["day"] >= validation_end] = "test"
    return period


def flag_top(table: pd.DataFrame, score: np.ndarray, rate: float = ALERT_RATE) -> np.ndarray:
    """Flag the highest-scoring share of people at each snapshot day."""
    rank = (
        pd.Series(score, index=table.index)
        .groupby(table["day"])
        .rank(method="first", ascending=False)
    )
    size = table.groupby("day")["day"].transform("size")
    return (rank <= np.round(size * rate)).to_numpy()


def point_metrics(table: pd.DataFrame, score: np.ndarray) -> dict[str, float]:
    departed = table["departed"].to_numpy()
    flagged = flag_top(table, score)
    return {
        "average_precision": average_precision_score(departed, score),
        "roc_auc": roc_auc_score(departed, score),
        "alert_rate": flagged.mean(),
        "precision": departed[flagged].mean(),
        "recall": flagged[departed].mean(),
        "false_alarms_per_100_people_per_snapshot": 100 * (flagged & ~departed).mean(),
    }


def bootstrap(
    table: pd.DataFrame,
    scores: dict[str, np.ndarray],
    cluster: pd.Series,
    samples: int | None = None,
) -> pd.DataFrame:
    """Average precision and alert precision/recall for each method, resampling whole clusters.

    Every method sees the same samples, so differences between columns are paired.
    """
    rng = np.random.default_rng(0)
    rows = list(pd.Series(np.arange(len(table))).groupby(cluster.to_numpy()).indices.values())
    departed = table["departed"].to_numpy()
    flags = {name: flag_top(table, score) for name, score in scores.items()}
    results = []
    for _ in range(samples or SAMPLES):
        pick = np.concatenate([rows[i] for i in rng.integers(0, len(rows), len(rows))])
        truth, row = departed[pick], {}
        for name, score in scores.items():
            hits = (flags[name][pick] & truth).sum()
            row[name, "average_precision"] = average_precision_score(truth, score[pick])
            row[name, "precision"] = hits / max(flags[name][pick].sum(), 1)
            row[name, "recall"] = hits / max(truth.sum(), 1)
        results.append(row)
    table_of_samples = pd.DataFrame(results)
    table_of_samples.columns = pd.MultiIndex.from_tuples(table_of_samples.columns)
    return table_of_samples


def interval(values: pd.Series) -> list[float]:
    return [float(v) for v in np.percentile(values, [2.5, 97.5])]


def refuse_recoverable_label(features: pd.DataFrame, label: pd.Series) -> float:
    """Raise if a flexible model can all but reconstruct the label from the inputs.

    That is what happened in v1, where the label was a formula on the inputs. Real departures
    are uncertain, so a near-perfect score means a leak and not a good model.
    """
    model = HistGradientBoostingClassifier(random_state=0)
    guess = cross_val_predict(model, features, label, cv=5, method="predict_proba")[:, 1]
    score = roc_auc_score(label, guess)
    if score > TOO_GOOD:
        raise ValueError(f"The label can be computed from the inputs (ROC AUC {score:.3f})")
    return score
