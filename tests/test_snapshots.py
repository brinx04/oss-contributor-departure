import numpy as np
import pandas as pd
import pytest

from contributor_departure.history import Events
from contributor_departure.snapshots import (
    FEATURES,
    LASTING,
    build_snapshots,
    build_snapshots_loop,
    departed,
    snapshot_days,
)

BUILDERS = [build_snapshots_loop, build_snapshots]


def events(*pairs) -> Events:
    pairs = sorted(pairs, key=lambda p: p[1])
    return Events(
        np.array([p for p, _ in pairs], dtype=np.int32), np.array([d for _, d in pairs], float)
    )


def random_events(seed: int, people: int = 25, days: int = 1500) -> Events:
    """People who join, work at their own rate, and leave at random times."""
    rng = np.random.default_rng(seed)
    pairs = []
    for person in range(people):
        start, stop = np.sort(rng.uniform(0, days, 2))
        count = rng.poisson((stop - start) * rng.uniform(0.02, 0.5))
        pairs += [(person, day) for day in rng.uniform(start, stop, count)]
    return events(*pairs)


@pytest.fixture(params=BUILDERS, ids=lambda f: f.__name__)
def build(request):
    return request.param


def test_hand_checked_snapshot(build):
    """Person 0 commits on days 300, 370, 380, 390. Person 1 commits on day 395 only."""
    table = build(events((0, 300), (0, 370), (0, 380), (0, 390), (1, 395)), np.array([400.0]))
    assert table["person"].tolist() == [0]
    row = table.iloc[0]
    assert row["days_since_last"] == 10
    assert row["tenure_days"] == 100
    assert row[["commits_28", "commits_91", "commits_182", "commits_364"]].tolist() == [2, 3, 4, 4]
    assert row[["active_weeks_91", "active_weeks_182"]].tolist() == [3, 4]
    assert row["longest_gap_364"] == 70
    assert row["project_share_91"] == pytest.approx(3 / 4)
    assert row["project_people_91"] == 2
    assert row["silent_days_after"] == np.inf


def test_silence_is_measured_to_the_next_commit(build):
    active, t = [(0, 380), (0, 387), (0, 394)], np.array([400.0])

    def silence(*later):
        return build(events(*active, *later), t)["silent_days_after"].item()

    assert silence((0, 400)) == 0
    assert silence((0, 410), (0, 900)) == 10
    assert silence((1, 410)) == np.inf


def test_a_departure_starts_exactly_at_its_horizon():
    table = pd.DataFrame({"silent_days_after": [89.9, 90.0, 364.9, 365.0, np.inf]})
    assert departed(table, 90).tolist() == [False, True, True, True, True]
    assert departed(table).tolist() == [False, False, False, True, True]


def test_shifting_the_calendar_changes_nothing(build):
    """v1 counted part-weeks as whole weeks, so the weekday it ran on changed 9% of labels."""
    original, days = random_events(1), np.arange(400.0, 1300.0, 28)
    expected = build(original, days).drop(columns="day")
    for shift in (1, 2, 3):
        moved = build(Events(original.person, original.day + shift), days + shift)
        pd.testing.assert_frame_equal(moved.drop(columns="day"), expected)


def test_future_commits_never_change_a_feature(build):
    """The leakage test: delete or invent the future and every feature must stay the same."""
    full, t = random_events(2), 800.0
    past = full.before(t)
    invented = Events(
        np.append(past.person, np.arange(25, dtype=np.int32)), np.append(past.day, np.full(25, t))
    )
    tables = [build(e, np.array([t]))[["person", *FEATURES]] for e in (full, past, invented)]
    assert len(tables[0]) > 3
    pd.testing.assert_frame_equal(tables[0], tables[1])
    pd.testing.assert_frame_equal(tables[0], tables[2])


def test_every_snapshot_has_a_fully_observed_outcome():
    days = snapshot_days(first=100, observation_end=1000)
    assert days[-1] + LASTING == 1000
    assert days[0] >= 100
    assert set(np.diff(days)) == {28}


def test_a_window_of_26_weeks_never_holds_27(build):
    """Commits exactly on each week boundary, including the first instant of the window."""
    t = 400.0
    weekly = [(0, t - 7 * week) for week in range(1, 27)] + [(0, t - 0.5)]
    assert build(events(*weekly), np.array([t]))["active_weeks_182"].item() == 26


@pytest.mark.parametrize("seed", range(5))
def test_fast_builder_matches_the_loop(seed):
    data = random_events(seed, people=40)
    days = np.arange(100.0, 1400.0, 28)
    pd.testing.assert_frame_equal(
        build_snapshots(data, days), build_snapshots_loop(data, days), check_dtype=False
    )
