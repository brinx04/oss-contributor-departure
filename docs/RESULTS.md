# Results

Machine: Intel Core i7-13650HX, 16 GB RAM, Windows 11, Python 3.14.10. Seeds are fixed. Intervals
are 95%, from 1,000 resamples of whole projects unless stated. At each 28-day snapshot the top 10%
of people are flagged. Lift is precision divided by the base rate.

A departure means no commits to the project for 365 days. The definition and every choice rule are
in [005](decisions/005-a-lasting-departure.md) and
[006](decisions/006-development-and-final-test.md), written before scoring.

## Predicting departures

<!-- results:start -->
### Development projects, used to choose the method

**2021-07 to 2022-12**

**53% of 90-day departures were breaks.** After 14.3% of snapshots the person was silent for at least 90 days. 7.6% came back before day 365, and 6.7% did not.

3,651 snapshots of 628 people in 16 projects, with 245 departures. Base rate: 6.7%.

| Method | ROC AUC (95%) | Lift (95%) | Precision | Recall | Average precision |
| --- | --- | --- | --- | --- | --- |
| Days since last commit | 0.672 (0.646 to 0.707) | 2.0x (1.6 to 2.6) | 13.7% | 20.4% | 0.113 |
| Fewest active weeks | 0.817 (0.777 to 0.858) | 3.5x (2.8 to 4.5) | 23.5% | 35.1% | 0.213 |
| Fewest commits in a year | 0.827 (0.794 to 0.858) | 4.1x (3.4 to 5.2) | 27.3% | 40.8% | 0.257 |
| Logistic regression | 0.852 (0.816 to 0.885) | 4.4x (3.6 to 5.5) | 29.2% | 43.7% | 0.303 |
| Boosted trees | 0.852 (0.812 to 0.886) | 4.4x (3.5 to 5.8) | 29.8% | 44.5% | 0.288 |

Logistic regression minus fewest commits in a year: average precision +0.046 (+0.011 to +0.078), ROC AUC +0.025 (+0.008 to +0.043).

Boosted trees minus logistic regression, average precision: -0.037 to +0.009.

Regular contributors: 2,105 snapshots of 246 people in 15 projects, with 29 departures. Base rate: 1.4%. Logistic regression minus fewest commits in a year: average precision +0.033 (+0.007 to +0.086), ROC AUC +0.078 (+0.043 to +0.111).

**2023-01 to 2024-06**

**55% of 90-day departures were breaks.** After 14.8% of snapshots the person was silent for at least 90 days. 8.1% came back before day 365, and 6.7% did not.

3,887 snapshots of 641 people in 16 projects, with 260 departures. Base rate: 6.7%.

| Method | ROC AUC (95%) | Lift (95%) | Precision | Recall | Average precision |
| --- | --- | --- | --- | --- | --- |
| Days since last commit | 0.692 (0.667 to 0.720) | 2.3x (2.0 to 2.7) | 15.5% | 23.1% | 0.136 |
| Fewest active weeks | 0.829 (0.806 to 0.853) | 3.5x (2.9 to 4.4) | 23.7% | 35.4% | 0.239 |
| Fewest commits in a year | 0.848 (0.828 to 0.871) | 4.9x (4.0 to 6.0) | 32.5% | 48.5% | 0.340 |
| Logistic regression | 0.861 (0.838 to 0.885) | 4.5x (3.7 to 5.6) | 29.9% | 44.6% | 0.288 |
| Boosted trees | 0.856 (0.833 to 0.884) | 4.5x (3.9 to 5.5) | 29.9% | 44.6% | 0.299 |

Logistic regression minus fewest commits in a year: average precision -0.052 (-0.090 to -0.013), ROC AUC +0.013 (+0.000 to +0.024).

Boosted trees minus logistic regression, average precision: -0.018 to +0.055.

Regular contributors: 2,292 snapshots of 234 people in 16 projects, with 28 departures. Base rate: 1.2%. Logistic regression minus fewest commits in a year: average precision -0.016 (-0.075 to +0.039), ROC AUC +0.119 (+0.035 to +0.236).

### Ideas that did not help

Gain in average precision over the 14-input logistic regression, 95% interval by project. An idea is kept only if both intervals are above zero.

| Idea | 2021-07 to 2022-12 | 2023-01 to 2024-06 | Kept |
| --- | --- | --- | --- |
| Only commits in a year and days since last | -0.093 to -0.019 | -0.001 to +0.059 | no |
| Without the overlapping commit counts | -0.010 to +0.005 | -0.006 to +0.010 | no |
| Train on the last 3 years only | -0.006 to +0.010 | -0.004 to +0.017 | no |
| Add earlier breaks | -0.008 to +0.013 | -0.003 to +0.018 | no |
| Add 26 weekly commit counts | -0.020 to +0.007 | +0.001 to +0.016 | no |
| Add time of year | -0.005 to +0.004 | -0.002 to +0.006 | no |
| Add all of these inputs | -0.023 to +0.017 | +0.005 to +0.025 | no |

### Version 1: 90-day departures

4,621 snapshots of 558 people in 16 projects that were unseen at the time, July 2024 to September 2026. Base rate: 10.5%. The code is at the `90-day-version` tag.

| Method | ROC AUC | Average precision (95%) | Precision | Recall |
| --- | --- | --- | --- | --- |
| Days since last commit | 0.699 | 0.197 (0.184 to 0.231) | 23.2% | 22.0% |
| Fewest active weeks | 0.829 | 0.356 (0.323 to 0.409) | 40.9% | 38.8% |
| Logistic regression | 0.847 | 0.379 (0.334 to 0.455) | 45.0% | 42.7% |
| Boosted trees | 0.847 | 0.378 (0.331 to 0.454) | 43.3% | 41.1% |
<!-- results:end -->

## Timings: the original simulation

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

## Timings: building features, loops against binary search

Measured 25 Dec 2026 on the first real-data version, `90-day-version`. All 16 development projects: 372,335
commits, 29,751 snapshots. Both builders give identical tables on every row.
Reproduce with `uv run python scripts/bench_snapshots.py <builder> --runs <n>`.

| Builder | Runs | Median (s) | Range (s) |
|---|---|---|---|
| `build_snapshots_loop` | 3 | 22.709 | 22.684 to 23.638 |
| `build_snapshots` | 10 | 0.928 | 0.843 to 1.048 |

This compares two versions of the new step. It is not a speed-up over the original project, which
built different features from different data.

The bootstrap was also rewritten to sort once and reuse the order. Its results match the slow
version to 15 decimal places and are tested against scikit-learn. No timing is claimed, because the
machine was shared with other work and on battery during part of that day.
