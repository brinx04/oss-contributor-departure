import audit_v1
import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score
from test_snapshots import events, random_events

from contributor_departure import models
from contributor_departure.evaluation import (
    bootstrap,
    compare,
    flag_top,
    in_period,
    known_by,
    metrics,
    refuse_recoverable_label,
    weighted_metrics,
)
from contributor_departure.models import LOGISTIC, TREES, held_out_scores, rule_scores
from contributor_departure.snapshots import FEATURES, LASTING, build_snapshots, departed


@pytest.fixture(scope="module")
def table():
    days = np.arange(100.0, 3300.0, 28)
    tables = [
        build_snapshots(random_events(s, people=30, days=3600), days).assign(project=f"p{s}")
        for s in range(4)
    ]
    return pd.concat(tables, ignore_index=True)


def test_the_label_is_not_a_function_of_the_inputs():
    """Same past, different futures: identical inputs must be able to carry both labels."""
    past = random_events(3, people=40).before(800)
    everyone = np.unique(past.person)
    pairs = list(zip(past.person, past.day, strict=True)) + [(p, 1100.0) for p in everyone]
    gone, back = (build_snapshots(e, np.array([800.0])) for e in (past, events(*pairs)))
    pd.testing.assert_frame_equal(gone[FEATURES], back[FEATURES])
    assert departed(gone).all() and not departed(back).any()


def test_the_leak_guard_rejects_the_original_simulated_labels():
    v1 = audit_v1.read_v1("data/processed/labeled_features.csv")
    inputs = v1.drop(columns=["dev_id", "week", "burnout_score", "burnout_risk"])
    with pytest.raises(ValueError, match="can be computed from the inputs"):
        refuse_recoverable_label(inputs, v1["burnout_risk"])


def test_the_leak_guard_rejects_an_input_that_knows_the_future(table):
    leaky = table[FEATURES].assign(later=table["silent_days_after"].clip(upper=999))
    with pytest.raises(ValueError, match="can be computed from the inputs"):
        refuse_recoverable_label(leaky, departed(table))


def test_the_leak_guard_accepts_the_real_inputs(table):
    refuse_recoverable_label(table[FEATURES], departed(table))


def test_training_outcomes_end_before_the_test_period_starts():
    rows = pd.DataFrame({"day": [634.0, 635.0, 636.0, 999.0, 1000.0, 1499.0, 1500.0]})
    assert known_by(rows, 1000).tolist() == [True, True] + [False] * 5
    assert in_period(rows, 1000, 1500).tolist() == [False] * 4 + [True, True, False]
    assert rows["day"][known_by(rows, 1000)].max() + LASTING <= 1000


def test_no_project_is_scored_by_a_model_that_saw_it(table, monkeypatch):
    """Record what each model is fitted on, and check it against what it then scores."""
    fitted_on = []

    class Spy:
        def fit(self, inputs, left):
            fitted_on.append(set(table.loc[inputs.index, "project"]))
            assert (table.loc[inputs.index, "day"] + LASTING <= 2000).all()
            return self

        def predict_proba(self, inputs):
            assert not fitted_on[-1] & set(table.loc[inputs.index, "project"])
            assert table.loc[inputs.index, "day"].between(2000, 2500, inclusive="left").all()
            return np.zeros((len(inputs), 2))

    monkeypatch.setattr(models, "make_model", lambda name: Spy())
    scores = held_out_scores(LOGISTIC, table, departed(table), 2000, 2500)
    assert len(fitted_on) == 4
    assert len(scores) == in_period(table, 2000, 2500).sum() and not np.isnan(scores).any()


def test_alerts_use_the_same_share_of_people_on_every_day():
    rows = pd.DataFrame({"day": [1.0] * 20 + [2.0] * 10})
    assert np.flatnonzero(flag_top(rows, np.arange(30.0))).tolist() == [18, 19, 29]


def test_metrics_on_a_worked_example():
    left = np.array([True, True] + [False] * 8)
    score = np.array([9, 1, 8, 7, 6, 5, 4, 3, 2, 0], float)
    result = metrics(left, score, flag_top(pd.DataFrame({"day": [1.0] * 10}), score))
    assert (result["precision"], result["recall"], result["lift"]) == (1.0, 0.5, 5.0)


@pytest.mark.parametrize("seed", range(5))
def test_fast_bootstrap_metrics_match_resampled_rows(seed):
    """The weighted shortcut must equal scikit-learn on the repeated rows, ties included."""
    rng = np.random.default_rng(seed)
    left, score = rng.random(80) < 0.3, rng.integers(0, 12, 80).astype(float)
    flagged = rng.random(80) < 0.2
    weights = rng.integers(0, 4, (1, 80)).astype(float)
    repeated = np.repeat(np.arange(80), weights[0].astype(int))
    expected = metrics(left[repeated], score[repeated], flagged[repeated])
    for name, value in weighted_metrics(left, score, flagged, weights).items():
        assert value[0] == pytest.approx(expected[name]), name


def test_bootstrap_is_repeatable_and_paired(table):
    left, score = departed(table).to_numpy(), table["days_since_last"].to_numpy()
    scores = {"a": score, "b": score}
    flags = {k: flag_top(table, v) for k, v in scores.items()}
    first, second = (bootstrap(left, scores, flags, table["project"], 20) for _ in range(2))
    pd.testing.assert_frame_equal(first, second)
    pd.testing.assert_frame_equal(first["a"], first["b"])


def test_a_method_gains_nothing_over_itself(table):
    scores = rule_scores(table)
    name = next(iter(scores))
    entry = compare(table, departed(table), scores, name)["methods"][name]
    assert entry["average_precision_gain"] == 0
    assert entry["average_precision_gain_95"] == [0, 0]
    assert entry["average_precision"] == average_precision_score(departed(table), scores[name])


@pytest.mark.parametrize("name", [LOGISTIC, TREES])
def test_scores_are_repeatable(table, name):
    first, second = (held_out_scores(name, table, departed(table), 2000, 2300) for _ in range(2))
    assert np.array_equal(first, second)
