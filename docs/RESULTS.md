# Results

Machine for all timings: Intel Core i7-13650HX, 16 GB RAM, Windows 11, Python 3.14.10.

## Baseline: original version

Measured 25 Dec 2026 at `v1-rule-labels` (`2db7aaa`), 3 runs per session, each step in a new process.
Reproduce with `uv run python scripts/bench_v1.py`.

| Step | Session 1 median (s) | Session 2 median (s) |
|---|---|---|
| Generate data | 18.04 | 16.43 |
| Build features | 10.80 | 6.32 |
| Label | 1.59 | 0.82 |
| Train and score | 6.35 | 3.45 |

The sessions differ by up to 2x, so small speed differences on this machine are not evidence.
Session 1 ran before `bench_v1.py` was committed and with separately installed packages.

The original accuracy and ranking scores are left out on purpose: the label was a formula on the
model's inputs, so they are not a baseline for anything.
