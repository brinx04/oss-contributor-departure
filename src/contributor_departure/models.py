"""The three methods compared: a recency rule, logistic regression and boosted trees."""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler

from .snapshots import FEATURES

RECENCY, LOGISTIC, TREES = "days since last commit", "logistic regression", "boosted trees"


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
    model = make_model(name).fit(train[FEATURES], train["departed"])
    return model.predict_proba(table[FEATURES])[:, 1]
