import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from contributor_departure.evaluation import (
    bootstrap,
    flag_top,
    point_metrics,
    refuse_recoverable_label,
    split_by_time,
)
from contributor_departure.history import Events
from contributor_departure.models import LOGISTIC, RECENCY, TREES, score
from contributor_departure.snapshots import FEATURES, build_snapshots

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
import audit_v1

sys.path.insert(0, str(Path(__file__).parent))
from test_snapshots import random_events


@pytest.fixture(scope="module")
def table():
    tables = [
        build_snapshots(random_events(s, people=60), np.arange(100.0, 1400.0, 28)).assign(project=s)
        for s in range(4)
    ]
    return pd.concat(tables, ignore_index=True)


def test_the_label_is_not_a_function_of_the_inputs():
    """Same past, different futures: identical inputs must be able to carry both labels."""
    past = random_events(3, people=40).before(800)
    everyone = np.unique(past.person)
    returns = Events(np.append(past.person, everyone), np.append(past.day, 800.0 + everyone * 0.1))
    left, stayed = (build_snapshots(e, np.array([800.0])) for e in (past, returns))
    pd.testing.assert_frame_equal(left[FEATURES], stayed[FEATURES])
    assert left["departed"].all() and not stayed["departed"].any()


def test_the_leak_guard_rejects_the_v1_labels():
    v1 = audit_v1.read_v1("data/processed/labeled_features.csv")
    inputs = v1.drop(columns=["dev_id", "week", "burnout_score", "burnout_risk"])
    with pytest.raises(ValueError, match="can be computed from the inputs"):
        refuse_recoverable_label(inputs, v1["burnout_risk"])


def test_the_leak_guard_rejects_an_input_that_knows_the_future(table):
    leaky = table[FEATURES].assign(next_commit=table["departed"] * 90.0)
    with pytest.raises(ValueError, match="can be computed from the inputs"):
        refuse_recoverable_label(leaky, table["departed"])


def test_the_leak_guard_accepts_the_real_inputs(table):
    refuse_recoverable_label(table[FEATURES], table["departed"])


def test_no_outcome_crosses_a_split_boundary():
    rows = pd.DataFrame({"day": [909.0, 910.0, 911.0, 1000.0, 1409.0, 1411.0, 1500.0]})
    expected = ["train", "train", "none", "validation", "validation", "none", "test"]
    assert split_by_time(rows, 1000, 1500).tolist() == expected


def test_alerts_use_the_same_share_of_people_on_every_day():
    rows = pd.DataFrame({"day": [1.0] * 20 + [2.0] * 10})
    flagged = flag_top(rows, np.arange(30.0))
    assert np.flatnonzero(flagged).tolist() == [18, 19, 29]


def test_metrics_on_a_worked_example():
    rows = pd.DataFrame({"day": [1.0] * 10, "departed": [True, True] + [False] * 8})
    result = point_metrics(rows, np.array([9, 1, 8, 7, 6, 5, 4, 3, 2, 0], float))
    assert (result["precision"], result["recall"]) == (1.0, 0.5)
    assert result["false_alarms_per_100_people_per_snapshot"] == 0


def test_bootstrap_is_repeatable_and_paired(table):
    scores = {"a": table["days_since_last"].to_numpy(), "b": table["days_since_last"].to_numpy()}
    first, second = (bootstrap(table, scores, table["project"], samples=20) for _ in range(2))
    pd.testing.assert_frame_equal(first, second)
    assert (first["a"] == first["b"]).all(axis=None)


@pytest.mark.parametrize("name", [RECENCY, LOGISTIC, TREES])
def test_scores_are_repeatable(table, name):
    half = len(table) // 2
    train, later = table.iloc[:half], table.iloc[half:]
    assert np.array_equal(score(name, train, later), score(name, train, later))
