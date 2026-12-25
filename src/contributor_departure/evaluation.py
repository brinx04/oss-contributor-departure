"""Splits, metrics and uncertainty."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import cross_val_predict

from .snapshots import LASTING

ALERT_RATE = 0.10
TOO_GOOD = 0.97
SAMPLES = 1000
METRICS = ("roc_auc", "average_precision", "precision", "recall", "lift")


def known_by(table: pd.DataFrame, day: float) -> pd.Series:
    """Rows whose full 365-day outcome was already over by `day`, for every label length."""
    return table["day"] + LASTING <= day


def in_period(table: pd.DataFrame, start: float, stop: float) -> pd.Series:
    return (table["day"] >= start) & (table["day"] < stop)


def flag_top(table: pd.DataFrame, score: np.ndarray, rate: float = ALERT_RATE) -> np.ndarray:
    """Flag the highest-scoring share of people at each snapshot day."""
    by_day = pd.Series(score, index=table.index).groupby(table["day"])
    rank = by_day.rank(method="first", ascending=False)
    return (rank <= np.round(by_day.transform("size") * rate)).to_numpy()


def metrics(left: np.ndarray, score: np.ndarray, flagged: np.ndarray) -> dict[str, float]:
    if left.all() or not left.any() or not flagged.any():
        return dict.fromkeys(METRICS, np.nan)  # a resample can miss every departure
    precision = left[flagged].mean()
    return {
        "roc_auc": roc_auc_score(left, score),
        "average_precision": average_precision_score(left, score),
        "precision": precision,
        "recall": flagged[left].mean(),
        "lift": precision / left.mean(),
    }


def weighted_metrics(
    left: np.ndarray, score: np.ndarray, flagged: np.ndarray, weights: np.ndarray
) -> dict[str, np.ndarray]:
    """`metrics` for many resamples at once, where weights[s, i] is how often s contains row i.

    Sorting once and reusing the order makes this far faster than rebuilding every resample.
    """
    order = np.argsort(-score, kind="stable")
    last_of_tie = np.append(np.flatnonzero(np.diff(score[order])), len(score) - 1)
    hits = np.cumsum(weights[:, order] * left[order], axis=1)[:, last_of_tie]
    alarms = np.cumsum(weights[:, order] * ~left[order], axis=1)[:, last_of_tie]
    new_hits, new_alarms = np.diff(hits, prepend=0), np.diff(alarms, prepend=0)
    departures, others = hits[:, -1], alarms[:, -1]
    alerts, caught = weights @ flagged, weights @ (flagged & left)
    with np.errstate(divide="ignore", invalid="ignore"):
        shown = np.nan_to_num(hits / (hits + alarms))
        precision = caught / alerts
        return {
            "roc_auc": (new_alarms * (hits - new_hits / 2)).sum(axis=1) / (departures * others),
            "average_precision": (new_hits * shown).sum(axis=1) / departures,
            "precision": precision,
            "recall": caught / departures,
            "lift": precision / (departures / (departures + others)),
        }


def bootstrap(
    left: np.ndarray,
    scores: dict[str, np.ndarray],
    flags: dict[str, np.ndarray],
    cluster: pd.Series,
    samples: int | None = None,
) -> pd.DataFrame:
    """Metrics for each method on resampled clusters. Methods share samples, so gains are paired."""
    rng = np.random.default_rng(0)
    member, names = pd.factorize(cluster, sort=True)
    drawn = rng.integers(0, len(names), (samples or SAMPLES, len(names)))
    times_drawn = np.stack([np.bincount(row, minlength=len(names)) for row in drawn])
    weights = times_drawn[:, member].astype(float)
    columns = {}
    for name, score in scores.items():
        for metric, values in weighted_metrics(left, score, flags[name], weights).items():
            columns[name, metric] = values
    return pd.DataFrame(columns)


def interval(values: pd.Series) -> list[float]:
    return [float(v) for v in np.nanpercentile(values, [2.5, 97.5])]


def compare(
    table: pd.DataFrame,
    left: pd.Series,
    scores: dict[str, np.ndarray],
    against: str,
    cluster: pd.Series | None = None,
) -> dict:
    """Every method on the same rows, with 95% intervals and the gain over the method `against`."""
    truth = left.to_numpy()
    flags = {name: flag_top(table, score) for name, score in scores.items()}
    drawn = bootstrap(truth, scores, flags, table["project"] if cluster is None else cluster)
    report = {
        "snapshots": len(table),
        "people": len(table[["project", "person"]].drop_duplicates()),
        "projects": int(table["project"].nunique()),
        "departures": int(truth.sum()),
        "base_rate": float(truth.mean()),
        "compared_with": against,
        "methods": {},
    }
    for name, score in scores.items():
        entry = {}
        for metric, value in metrics(truth, score, flags[name]).items():
            entry[metric] = float(value)
            entry[f"{metric}_95"] = interval(drawn[name][metric])
        for metric in ("roc_auc", "average_precision"):
            base = metrics(truth, scores[against], flags[against])[metric]
            entry[f"{metric}_gain"] = entry[metric] - float(base)
            entry[f"{metric}_gain_95"] = interval(drawn[name][metric] - drawn[against][metric])
        report["methods"][name] = entry
    return report


def refuse_recoverable_label(features: pd.DataFrame, label: pd.Series) -> float:
    """Raise if a flexible model can all but reconstruct the label from the inputs.

    That is what happened in the original simulation, where the label was a formula on the inputs.
    Real departures are uncertain, so a near-perfect score means a leak and not a good model.
    """
    model = HistGradientBoostingClassifier(random_state=0)
    guess = cross_val_predict(model, features, label, cv=5, method="predict_proba")[:, 1]
    score = roc_auc_score(label, guess)
    if score > TOO_GOOD:
        raise ValueError(f"The label can be computed from the inputs (ROC AUC {score:.3f})")
    return score
