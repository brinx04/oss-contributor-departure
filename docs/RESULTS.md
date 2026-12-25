# Results

Machine: Intel Core i7-13650HX, 16 GB RAM, Windows 11, Python 3.14.10. Seeds are fixed. Intervals
are 95%, from 1,000 resamples of whole projects unless stated. At each 28-day snapshot the top 10%
of people are flagged. Lift is precision divided by the base rate.

A departure means no commits to the project for 365 days. The definition and every choice rule are
in [005](decisions/005-a-lasting-departure.md) and
[006](decisions/006-development-and-final-test.md), written before scoring.

## Predicting departures

The final test was scored once on 25 Dec 2026 with the code at `f85e175`. The report code was
committed before the test projects were downloaded, and merged before they were scored.

**What it shows**
- Just over half of 90-day departures were breaks.
- On new projects, logistic regression beat the best simple rule on ROC AUC and average precision,
  at all three label lengths. The gain is modest: 27.1% of its alerts were lasting departures,
  against 23.1% for the rule.
- Development results were mixed. The model beat that rule on average precision in the first period
  and lost to it in the second, so one good final test is evidence and not proof.
- An earlier check had suggested a larger, steadier gain. It compared against weaker rules.
- It is no better than the rule for people with over 3 years in a project, and close to it in
  projects with over 60 active people.
- The model does not warn earlier. One snapshot before the end, it had flagged about as many future
  departures as the rule.
- Among regular contributors the model gains more, but from only 68 departures.
- Boosted trees, seven other ideas, and review and comment activity did not help.

**Repeatability.** On 25 Dec 2026 a fresh clone at `04acd5a`, on the same machine, followed only the
README, downloaded all 64 histories again, and produced identical `development.json` and
`final.json` files. An earlier attempt stopped on a dropped connection, which is now retried.

<!-- results:start -->
### New test projects, 2024-07-15 to 2025-12-01

Fitted on 21,658 development snapshots.

**52% of 90-day departures were breaks.** After 11.1% of snapshots the person was silent for at least 90 days. 5.8% came back before day 365, and 5.3% did not.

7,781 snapshots of 1,107 people in 47 projects, with 409 departures. Base rate: 5.3%.

| Method | ROC AUC (95%) | Lift (95%) | Precision | Recall | Average precision |
| --- | --- | --- | --- | --- | --- |
| Days since last commit | 0.697 (0.672 to 0.722) | 2.4x (2.1 to 2.8) | 12.8% | 24.4% | 0.110 |
| Fewest active weeks | 0.829 (0.808 to 0.849) | 4.3x (3.3 to 5.3) | 22.6% | 43.0% | 0.211 |
| Fewest commits in a year | 0.827 (0.801 to 0.854) | 4.4x (3.6 to 5.2) | 23.1% | 44.0% | 0.254 |
| Logistic regression | 0.863 (0.842 to 0.884) | 5.1x (4.2 to 6.1) | 27.1% | 51.6% | 0.299 |
| Boosted trees | 0.857 (0.837 to 0.879) | 4.9x (4.0 to 5.8) | 25.5% | 48.7% | 0.271 |

Logistic regression minus fewest commits in a year: average precision +0.045 (+0.010 to +0.082), ROC AUC +0.036 (+0.023 to +0.048).

Of the 780 alerts from logistic regression, 27% were lasting departures, 15% were breaks and 58% stayed.

**The three label lengths, on the same snapshots.** Compare within a row only, because average precision falls when departures are rarer.

| No commits for | Base rate | logistic regression AP | fewest commits in a year AP | Gain (95%) | ROC AUC |
| --- | --- | --- | --- | --- | --- |
| 90 days | 11.1% | 0.404 | 0.352 | +0.032 to +0.073 | 0.842 |
| 180 days | 7.3% | 0.329 | 0.293 | +0.010 to +0.064 | 0.857 |
| 365 days | 5.3% | 0.299 | 0.254 | +0.010 to +0.082 | 0.863 |

**What happened after each alert, by share of people flagged**

| Method | Flagged | Alerts | Lasting departure | Break | Stayed | Recall |
| --- | --- | --- | --- | --- | --- | --- |
| Logistic regression | 5% | 388 | 34.3% | 14.9% | 50.8% | 32.5% |
| Logistic regression | 10% | 780 | 27.1% | 15.0% | 57.9% | 51.6% |
| Logistic regression | 20% | 1556 | 18.7% | 14.6% | 66.7% | 71.1% |
| Fewest commits in a year | 5% | 388 | 31.7% | 14.9% | 53.4% | 30.1% |
| Fewest commits in a year | 10% | 780 | 23.1% | 15.5% | 61.4% | 44.0% |
| Fewest commits in a year | 20% | 1556 | 17.2% | 14.5% | 68.3% | 65.5% |

**Regular contributors only** (active in at least 8 of the last 26 weeks)

5,136 snapshots of 537 people in 46 projects, with 68 departures. Base rate: 1.3%.

| Method | ROC AUC (95%) | Lift (95%) | Precision | Recall | Average precision |
| --- | --- | --- | --- | --- | --- |
| Days since last commit | 0.741 (0.685 to 0.789) | 3.2x (2.3 to 4.0) | 4.3% | 32.4% | 0.036 |
| Fewest active weeks | 0.693 (0.647 to 0.758) | 2.9x (2.0 to 4.1) | 3.9% | 29.4% | 0.030 |
| Fewest commits in a year | 0.704 (0.639 to 0.798) | 3.2x (2.1 to 5.8) | 4.3% | 32.4% | 0.038 |
| Logistic regression | 0.797 (0.755 to 0.859) | 4.4x (3.2 to 6.8) | 5.8% | 44.1% | 0.068 |
| Boosted trees | 0.807 (0.777 to 0.853) | 4.3x (3.3 to 6.4) | 5.7% | 42.6% | 0.053 |

Logistic regression minus fewest commits in a year: average precision +0.030 (+0.011 to +0.063), ROC AUC +0.093 (+0.021 to +0.148).

**Flagged one snapshot earlier**, before the last commit

| Method | Before a lasting departure | Otherwise |
| --- | --- | --- |
| Logistic regression | 24.7% | 4.5% |
| Fewest commits in a year | 26.0% | 4.8% |

**Calibration of logistic regression**, in five equal groups

| Predicted risk | Observed |
| --- | --- |
| 0.2% | 0.1% |
| 0.6% | 0.6% |
| 1.8% | 2.0% |
| 5.2% | 5.0% |
| 19.1% | 18.6% |

**What followed, by weeks active in the last 26**

| Active weeks | People | Lasting departure | Break |
| --- | --- | --- | --- |
| 3 to 4 | 757 | 19.2% | 14.4% |
| 5 to 7 | 541 | 7.1% | 11.2% |
| 8 to 11 | 420 | 2.4% | 5.3% |
| 12 to 16 | 331 | 1.4% | 1.9% |
| 17 to 21 | 231 | 0.9% | 0.8% |
| 22 to 26 | 105 | 0.2% | 0.2% |

**Where it works**

| Group | People | Departures | Base rate | ROC AUC | AP | Rule AP |
| --- | --- | --- | --- | --- | --- | --- |
| Under 1 year in the project | 483 | 228 | 15.1% | 0.793 | 0.399 | 0.350 |
| 1 to 3 years in the project | 352 | 89 | 4.5% | 0.803 | 0.164 | 0.149 |
| Over 3 years in the project | 473 | 92 | 2.1% | 0.835 | 0.123 | 0.132 |
| Up to 20 active people | 208 | 52 | 4.5% | 0.880 | 0.354 | 0.248 |
| 21 to 60 active people | 626 | 226 | 6.9% | 0.875 | 0.388 | 0.321 |
| Over 60 active people | 515 | 131 | 3.9% | 0.830 | 0.187 | 0.180 |

**Why logistic regression flags people**, as a difference in log-odds from the rest

| Reason | Difference |
| --- | --- |
| Fewer active weeks | +1.53 |
| Fewer commits | +0.74 |
| Longer pauses | +0.31 |
| Shorter time in the project | +0.68 |
| Everything else | +0.06 |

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

**Reviews and comments**, on 4 projects, with intervals by person because there are so few projects

| Period | Departures | AP before | AP after | Gain (95%) | Still discussing |
| --- | --- | --- | --- | --- | --- |
| 2021-07 to 2022-12 | 41 | 0.316 | 0.303 | -0.076 to +0.053 | 29% |
| 2023-01 to 2024-06 | 48 | 0.354 | 0.365 | -0.033 to +0.051 | 25% |

Kept: no. "Still discussing" is the share of lasting departures where the person reviewed or commented in the project during the following year.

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
