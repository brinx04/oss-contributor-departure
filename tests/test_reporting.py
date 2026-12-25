import numpy as np
import pandas as pd
import pytest
from test_evaluation import table  # noqa: F401  (shared fixture)

from contributor_departure.models import LOGISTIC, make_model
from contributor_departure.reporting import (
    contributions,
    group_explanations,
    group_scores,
    warning_times,
)
from contributor_departure.snapshots import FEATURES


@pytest.fixture
def model(table):  # noqa: F811
    return make_model(LOGISTIC).fit(table[FEATURES], table["departed"])


def test_contributions_add_up_to_the_model_output(model, table):  # noqa: F811
    total = contributions(model, table).sum(axis=1) + model[-1].intercept_[0]
    np.testing.assert_allclose(total, model.decision_function(table[FEATURES]))


def test_changing_an_input_unit_does_not_change_the_explanation(table):  # noqa: F811
    """v1 failed this: its top factor depended on whether time was in days or hours."""
    raw = make_model(LOGISTIC)
    raw.steps.pop(0)  # without the log step a change of unit is exactly a rescaling
    hours = table.assign(tenure_days=table["tenure_days"] * 24)
    in_days = contributions(raw.fit(table[FEATURES], table["departed"]), table)
    in_hours = contributions(raw.fit(hours[FEATURES], hours["departed"]), hours)
    np.testing.assert_allclose(in_days, in_hours, atol=1e-3)


def test_small_groups_are_never_reported(model, table):  # noqa: F811
    few = table[table["person"] < 4].reset_index(drop=True)  # 4 people in each of 4 projects
    score = few["days_since_last"].to_numpy()
    assert group_scores(few, score, score) == []
    assert group_explanations(model, few, score) == {}


def test_warning_times_on_a_worked_example():
    """Ten people over two snapshots. Person 0 is flagged both times and leaves after the second."""
    rows = pd.DataFrame(
        {
            "project": "p",
            "person": list(range(10)) * 2,
            "day": [100.0] * 10 + [128.0] * 10,
            "departed": [False] * 10 + [True] + [False] * 9,
            "days_since_last": [5.0] * 20,
        }
    )
    result = warning_times(rows, np.array([9.0, *[0.0] * 9] * 2))
    assert result["median_days_before_90_day_rule"] == 85
    assert result["departures_with_an_earlier_snapshot"] == 1
    assert result["flagged_a_snapshot_earlier_if_departed"] == 1
    assert result["flagged_a_snapshot_earlier_if_stayed"] == 0
