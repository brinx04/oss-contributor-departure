"""The methods compared: two rules without training, logistic regression and boosted trees."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from .snapshots import FEATURES

RECENCY, FEW_WEEKS = "days since last commit", "fewest active weeks"
LOGISTIC, TREES = "logistic regression", "boosted trees"
METHODS = (RECENCY, FEW_WEEKS, LOGISTIC, TREES)
CHOSEN = LOGISTIC  # by the rule in docs/decisions/004-models-and-evaluation.md


def make_model(name: str) -> Pipeline:
    if name == LOGISTIC:
        log = FunctionTransformer(np.log1p, feature_names_out="one-to-one")
        return make_pipeline(log, StandardScaler(), LogisticRegression(max_iter=1000))
    if name == TREES:
        return make_pipeline(
            HistGradientBoostingClassifier(learning_rate=0.05, max_iter=200, random_state=0)
        )
    raise ValueError(f"unknown model: {name}")


def score(name: str, train: pd.DataFrame, table: pd.DataFrame) -> np.ndarray:
    """Departure scores for `table` from a method fitted on `train`."""
    if name == RECENCY:
        return table["days_since_last"].to_numpy()
    if name == FEW_WEEKS:
        # Many people tie on weeks, so ties go to the longest silence (always under 100 days).
        return (table["days_since_last"] / 100 - table["active_weeks_182"]).to_numpy()
    model = make_model(name).fit(train[FEATURES], train["departed"])
    return model.predict_proba(table[FEATURES])[:, 1]
