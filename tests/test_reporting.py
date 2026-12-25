import numpy as np
import pandas as pd
import pytest
from test_evaluation import table  # noqa: F401  (shared fixture)

from contributor_departure.models import LOGISTIC, make_model
from contributor_departure.reporting import (
    alert_outcomes,
    contributions,
    flagged_before_leaving,
    group_explanations,
    group_scores,
    outcomes,
    returned_share,
    risk_by_activity,
)
from contributor_departure.snapshots import FEATURES, departed


@pytest.fixture
def model(table):  # noqa: F811
    return make_model(LOGISTIC).fit(table[FEATURES], departed(table))


def test_contributions_add_up_to_the_model_output(model, table):  # noqa: F811
    total = contributions(model, table).sum(axis=1) + model[-1].intercept_[0]
    np.testing.assert_allclose(total, model.decision_function(table[FEATURES]))


def test_changing_an_input_unit_does_not_change_the_explanation(table):  # noqa: F811
    """The original simulation failed this: its top factor depended on each input's unit."""
    raw = make_model(LOGISTIC)
    raw.steps.pop(0)  # without the log step a change of unit is exactly a rescaling
    hours = table.assign(tenure_days=table["tenure_days"] * 24)
    in_days = contributions(raw.fit(table[FEATURES], departed(table)), table)
    in_hours = contributions(raw.fit(hours[FEATURES], departed(hours)), hours)
    np.testing.assert_allclose(in_days, in_hours, atol=1e-3)


def test_every_snapshot_is_a_departure_a_break_or_a_stay():
    rows = pd.DataFrame({"silent_days_after": [0, 89.9, 90, 364.9, 365, np.inf, 5, 400]})
    assert outcomes(rows) == {"lasting": 3 / 8, "break": 2 / 8, "stayed": 3 / 8}
    assert returned_share(rows) == pytest.approx(2 / 5)


def test_alert_outcomes_count_only_the_alerts():
    rows = pd.DataFrame({"day": 1.0, "silent_days_after": [400.0, 100.0, 5.0, 400.0] + [1.0] * 6})
    result = alert_outcomes(rows, np.arange(10, 0, -1.0), rate=0.3)
    assert result["alerts"] == 3
    assert result["lasting"] == result["break"] == result["stayed"] == pytest.approx(1 / 3)
    assert result["recall"] == 0.5


def test_small_groups_are_never_reported(model, table):  # noqa: F811
    few = table[table["person"] < 4].reset_index(drop=True)  # 4 people in each of 4 projects
    score = few["days_since_last"].to_numpy()
    assert group_scores(few, score, score) == []
    assert risk_by_activity(few) == []
    assert group_explanations(model, few, score) == {}


def test_earlier_alerts_on_a_worked_example():
    """Ten people over two snapshots. Person 0 is flagged both times and leaves after the second."""
    rows = pd.DataFrame(
        {
            "project": "p",
            "person": list(range(10)) * 2,
            "day": [100.0] * 10 + [128.0] * 10,
            "silent_days_after": [23.0] + [1.0] * 9 + [np.inf] + [1.0] * 9,
        }
    )
    result = flagged_before_leaving(rows, np.array([9.0, *[0.0] * 9] * 2))
    expected = {"departures_with_an_earlier_snapshot": 1, "if_departed": 1, "if_not": 0}
    assert result == expected
