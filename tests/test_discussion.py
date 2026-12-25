import pandas as pd
import pytest
import try_discussion
from try_discussion import ADDED, add_inputs


@pytest.fixture
def inputs(monkeypatch):
    def run(*activity):
        frame = pd.DataFrame(activity, columns=["person", "day", "kind"])
        monkeypatch.setattr(try_discussion, "discussion", lambda _: frame.sort_values("day"))
        table = pd.DataFrame({"project": "p", "person": [0, 1], "day": [1000.0, 1000.0]})
        return add_inputs(table)

    return run


PAST = [
    (0, 990.0, "reviews"),
    (0, 995.0, "issue_comments"),
    (0, 950.0, "review_comments"),
    (0, 700.0, "reviews"),
]


def test_hand_checked_inputs(inputs):
    row, silent = inputs(*PAST)[ADDED].to_dict("records")
    assert row == {
        "reviews_91": 1,
        "reviews_364": 2,
        "comments_28": 1,
        "comments_91": 2,
        "comments_364": 2,
        "discussion_weeks_182": 3,
        "days_since_discussion": 5,
    }
    assert silent.pop("days_since_discussion") == 365 and not any(silent.values())


def test_later_discussion_never_changes_an_input(inputs):
    before = inputs(*PAST)
    after = inputs(*PAST, (0, 1000.0, "reviews"), (1, 1200.0, "issue_comments"))
    pd.testing.assert_frame_equal(before[ADDED], after[ADDED])
    assert before["discussed_later"].tolist() == [0, 0]
    assert after["discussed_later"].tolist() == [1, 1]
