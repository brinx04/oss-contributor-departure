"""The methods compared: three rules without training, logistic regression and boosted trees."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from .evaluation import in_period, known_by
from .snapshots import FEATURES

RECENCY, FEW_WEEKS = "days since last commit", "fewest active weeks"
FEW_COMMITS = "fewest commits in a year"
LOGISTIC, TREES = "logistic regression", "boosted trees"
RULES, MODELS = (RECENCY, FEW_WEEKS, FEW_COMMITS), (LOGISTIC, TREES)


def make_model(name: str) -> Pipeline:
    if name == LOGISTIC:
        log = FunctionTransformer(np.log1p, feature_names_out="one-to-one")
        return make_pipeline(log, StandardScaler(), LogisticRegression(max_iter=1000))
    if name == TREES:
        return make_pipeline(
            HistGradientBoostingClassifier(learning_rate=0.05, max_iter=200, random_state=0)
        )
    raise ValueError(f"unknown model: {name}")


def rule_scores(table: pd.DataFrame) -> dict[str, np.ndarray]:
    """Many people tie on weeks or commits, so ties go to the longest silence (under 100 days)."""
    silence = table["days_since_last"] / 100
    return {
        RECENCY: table["days_since_last"].to_numpy(),
        FEW_WEEKS: (silence - table["active_weeks_182"]).to_numpy(),
        FEW_COMMITS: (silence - table["commits_364"]).to_numpy(),
    }


def held_out_scores(
    name: str,
    table: pd.DataFrame,
    left: pd.Series,
    start: float,
    stop: float,
    features: list[str] = FEATURES,
) -> np.ndarray:
    """Score each project's snapshots in a period with a model that never saw that project.

    The model is fitted on the other projects, on outcomes that were over before the period starts.
    Returns one score per row of the period, in table order.
    """
    test, train = in_period(table, start, stop), known_by(table, start)
    scores = pd.Series(np.nan, index=table.index)
    for project in table.loc[test, "project"].unique():
        own = table["project"] == project
        model = make_model(name).fit(table.loc[train & ~own, features], left[train & ~own])
        scores[test & own] = model.predict_proba(table.loc[test & own, features])[:, 1]
    return scores[test].to_numpy()
