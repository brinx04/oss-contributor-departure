"""Monthly snapshots: what was known about each active person, and how long they were then silent.

Every feature uses only commits that landed strictly before the snapshot day.
"""

import numpy as np
import pandas as pd

from .history import Events

STEP = 28  # days between snapshots
BREAK = 90  # silent days that count as at least a break
LASTING = 365  # silent days that count as a lasting departure
HORIZONS = (90, 180, LASTING)
YEAR = 364  # 52 whole weeks, so windows never contain part-weeks
ACTIVE_WITHIN = 28
MIN_ACTIVE_WEEKS = 3

FEATURES = [
    "days_since_last",
    "tenure_days",
    "commits_28",
    "commits_91",
    "commits_182",
    "commits_364",
    "active_weeks_91",
    "active_weeks_182",
    "longest_gap_364",
    "gap_ratio",
    "recent_share",
    "project_share_91",
    "project_people_91",
    "project_trend",
]


def snapshot_days(first: float, observation_end: float) -> np.ndarray:
    """Every 28 days, counted back from the last day whose 365-day outcome is fully observed."""
    last = observation_end - LASTING
    return last - STEP * np.arange(int((last - first) // STEP), -1, -1)


def departed(table: pd.DataFrame, horizon: int = LASTING) -> pd.Series:
    """Whether each snapshot was followed by at least `horizon` days without a commit."""
    return table["silent_days_after"] >= horizon


def build_snapshots_loop(events: Events, days: np.ndarray) -> pd.DataFrame:
    """One person and one snapshot at a time. Slow, but easy to check by reading."""
    history: dict[int, list[float]] = {}
    for person, day in zip(events.person.tolist(), events.day.tolist(), strict=True):
        history.setdefault(person, []).append(day)
    rows = []
    for t in days.tolist():
        project_91 = sum(1 for d in events.day.tolist() if t - 91 <= d < t)
        project_182 = sum(1 for d in events.day.tolist() if t - 182 <= d < t)
        people_91 = sum(1 for own in history.values() if any(t - 91 <= d < t for d in own))
        for person, own in sorted(history.items()):
            past = [d for d in own if d < t]
            if not past or t - past[-1] > ACTIVE_WITHIN:
                continue
            weeks_182 = len({int((d - t) // 7) for d in past if d >= t - 182})
            if weeks_182 < MIN_ACTIVE_WEEKS:
                continue
            year = [d for d in past if d >= t - YEAR]
            gap = max((b - a for a, b in zip(year, year[1:], strict=False)), default=0.0)
            commits_91 = sum(1 for d in past if d >= t - 91)
            commits_182 = sum(1 for d in past if d >= t - 182)
            rows.append(
                {
                    "person": person,
                    "day": t,
                    "days_since_last": t - past[-1],
                    "tenure_days": t - past[0],
                    "commits_28": sum(1 for d in past if d >= t - 28),
                    "commits_91": commits_91,
                    "commits_182": commits_182,
                    "commits_364": len(year),
                    "active_weeks_91": len({int((d - t) // 7) for d in past if d >= t - 91}),
                    "active_weeks_182": weeks_182,
                    "longest_gap_364": gap,
                    "gap_ratio": (t - past[-1]) / (gap + 1),
                    "recent_share": commits_91 / commits_182,
                    "project_share_91": commits_91 / project_91,
                    "project_people_91": people_91,
                    "project_trend": project_91 / project_182,
                    "silent_days_after": min((d - t for d in own if d >= t), default=np.inf),
                }
            )
    return pd.DataFrame(rows, columns=["person", "day", *FEATURES, "silent_days_after"])


def build_snapshots(events: Events, days: np.ndarray) -> pd.DataFrame:
    """The same table as build_snapshots_loop, using binary search instead of Python loops.

    Commits are sorted by person then day and given one increasing key, so "how many commits had
    this person made by day t" is a single lookup, and any window is the difference of two.
    Days in `days` must be whole weeks apart.
    """
    span = 10.0**6  # larger than any day number, so people never overlap
    order = np.lexsort((events.day, events.person))
    person, day = events.person[order], events.day[order]
    key = person * span + day
    people = np.unique(person)

    def commits_before(who: np.ndarray, when: np.ndarray) -> np.ndarray:
        return np.searchsorted(key, who * span + when)

    grid_t, grid_who = (a.ravel() for a in np.meshgrid(days, people, indexing="ij"))
    end = commits_before(grid_who, grid_t)
    in_91 = end - commits_before(grid_who, grid_t - 91)
    people_91 = (in_91 > 0).reshape(len(days), len(people)).sum(axis=1)

    has_past = end > commits_before(grid_who, np.zeros_like(grid_t))
    recent = has_past & (grid_t - day[end - 1] <= ACTIVE_WITHIN)
    week = np.floor((day - days[0]) / 7)
    week_key = np.unique(person * span + week)

    def weeks_active(who: np.ndarray, when: np.ndarray, weeks: int) -> np.ndarray:
        now = np.round((when - days[0]) / 7)
        upper = np.searchsorted(week_key, who * span + now)
        return upper - np.searchsorted(week_key, who * span + now - weeks)

    recent[recent] = weeks_active(grid_who[recent], grid_t[recent], 26) >= MIN_ACTIVE_WEEKS
    who, t, end, commits_91 = grid_who[recent], grid_t[recent], end[recent], in_91[recent]
    snapshot = np.repeat(np.arange(len(days)), len(people))[recent]
    since_last = t - day[end - 1]
    commits_182 = end - commits_before(who, t - 182)
    year_start = commits_before(who, t - YEAR)

    # Longest gap between neighbouring commits inside the year. The extra zero makes `end` a valid
    # index, and every second result covers the unwanted stretch between two rows.
    gaps = np.append(np.diff(day, prepend=0.0), 0.0)
    if len(who):
        bounds = np.column_stack((np.minimum(year_start + 1, end), end)).ravel()
        longest = np.where(year_start + 1 < end, np.maximum.reduceat(gaps, bounds)[::2], 0.0)
    else:
        longest = np.zeros(0)

    after = np.minimum(end, len(day) - 1)
    returns = (end < len(day)) & (person[after] == who)

    by_day = np.sort(events.day)
    so_far = np.searchsorted(by_day, days)
    project_91 = so_far - np.searchsorted(by_day, days - 91)
    project_182 = so_far - np.searchsorted(by_day, days - 182)
    return pd.DataFrame(
        {
            "person": who,
            "day": t,
            "days_since_last": since_last,
            "tenure_days": t - day[np.searchsorted(person, who)],
            "commits_28": end - commits_before(who, t - 28),
            "commits_91": commits_91,
            "commits_182": commits_182,
            "commits_364": end - year_start,
            "active_weeks_91": weeks_active(who, t, 13),
            "active_weeks_182": weeks_active(who, t, 26),
            "longest_gap_364": longest,
            "gap_ratio": since_last / (longest + 1),
            "recent_share": commits_91 / commits_182,
            "project_share_91": commits_91 / project_91[snapshot],
            "project_people_91": people_91[snapshot],
            "project_trend": project_91[snapshot] / project_182[snapshot],
            "silent_days_after": np.where(returns, day[after] - t, np.inf),
        }
    )
