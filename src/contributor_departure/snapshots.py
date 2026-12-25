"""Monthly snapshots: what was known about each active person, and whether they then stopped.

Every feature uses only commits that landed strictly before the snapshot day.
"""

import numpy as np
import pandas as pd

from .history import Events

STEP = 28  # days between snapshots
HORIZON = 90  # days without a commit that count as a departure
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
    """Every 28 days, counted back from the last day whose 90-day outcome is fully observed."""
    last = observation_end - HORIZON
    return last - STEP * np.arange(int((last - first) // STEP), -1, -1)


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
        for person, own in history.items():
            past = [d for d in own if d < t]
            if not past or t - past[-1] > ACTIVE_WITHIN:
                continue
            weeks_182 = len({int((t - d) // 7) for d in past if d >= t - 182})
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
                    "active_weeks_91": len({int((t - d) // 7) for d in past if d >= t - 91}),
                    "active_weeks_182": weeks_182,
                    "longest_gap_364": gap,
                    "gap_ratio": (t - past[-1]) / (gap + 1),
                    "recent_share": commits_91 / commits_182,
                    "project_share_91": commits_91 / project_91,
                    "project_people_91": people_91,
                    "project_trend": project_91 / project_182,
                    "departed": not any(t <= d < t + HORIZON for d in own),
                }
            )
    return pd.DataFrame(rows, columns=["person", "day", *FEATURES, "departed"])
