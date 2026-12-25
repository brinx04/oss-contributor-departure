"""Time the snapshot builders on the same events. Run on an otherwise idle machine.

The default is all development projects.
"""

import argparse
import platform
import statistics
import time
from pathlib import Path

from contributor_departure import snapshots
from contributor_departure.cli import day_number
from contributor_departure.history import load_events, load_projects


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("builder", help="function name in snapshots.py")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--projects", type=int, default=16, help="how many, smallest first")
    args = parser.parse_args()
    projects, end = load_projects(Path("projects.json"), "development")
    loaded = {p["name"]: load_events(Path("cache"), p["name"]) for p in projects}
    chosen = sorted(loaded, key=lambda name: len(loaded[name].day))[: args.projects]
    build = getattr(snapshots, args.builder)
    print(f"{args.builder}, Python {platform.python_version()}, {args.runs} runs")
    seconds = []
    for _ in range(args.runs):
        start, rows = time.perf_counter(), 0
        for name in chosen:
            events = loaded[name]
            rows += len(build(events, snapshots.snapshot_days(events.day[0], day_number(end))))
        seconds.append(time.perf_counter() - start)
    commits = sum(len(loaded[name].day) for name in chosen)
    print(f"{len(chosen)} projects: {commits} commits, {rows} snapshots")
    print(f"median {statistics.median(seconds):.3f} s, all {[round(s, 3) for s in seconds]}")


if __name__ == "__main__":
    main()
