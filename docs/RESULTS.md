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

## Building features: loops against binary search

Measured 25 Dec 2026 on the commit that adds this section. All 16 development projects: 372,335
commits, 29,751 snapshots. Both builders give identical tables on every row.
Reproduce with `uv run python scripts/bench_snapshots.py <builder> --runs <n>`.

| Builder | Runs | Median (s) | Range (s) |
|---|---|---|---|
| `build_snapshots_loop` | 3 | 22.709 | 22.684 to 23.638 |
| `build_snapshots` | 10 | 0.928 | 0.843 to 1.048 |

This compares two versions of the new step. It is not a speed-up over the original project, which
built different features from different data.

## Predicting departures

Final evaluation run once on 25 Dec 2026 at `4e1b5a7`, seeds fixed, 1,000 bootstrap samples of
whole projects. Fitted on 22,733 development snapshots whose outcomes were known by 1 Jul 2024.
Precision, recall and false alarms are at a 10% alert rate. False alarms are per 100 active people
per 28-day snapshot. AP is average precision.

**What it shows**
- Both trained models beat days since last commit on unseen projects.
- Neither clearly beats fewest active weeks there: the interval for the gain includes zero. On the
  development projects in the same later period the gain is small and excludes zero.
- Boosted trees added nothing over logistic regression.
- On unseen projects the gain over the simple rule is smallest for people with over 3 years in a project and in
  projects with over 60 active people.
- The four commit-count inputs overlap, and one has the opposite sign to the others. Only their
  sum is meaningful, so explanations are given for families of inputs.

<!-- results:start -->
### Unseen projects, July 2024 to December 2026 (main result)

4,621 snapshots of 558 people in 16 projects. 10.5% of snapshots were followed by a departure.

| Method | Average precision (95% interval) | Precision | Recall | False alarms |
|---|---|---|---|---|
| Days since last commit | 0.197 (0.184 to 0.231) | 23.2% | 22.0% | 7.7 |
| Fewest active weeks | 0.356 (0.323 to 0.409) | 40.9% | 38.8% | 5.9 |
| Logistic regression | 0.379 (0.334 to 0.455) | 45.0% | 42.7% | 5.5 |
| Boosted trees | 0.378 (0.331 to 0.454) | 43.3% | 41.1% | 5.7 |

Logistic regression minus each rule, 95% interval by project: 0.139 to 0.239 against days since last commit, and -0.008 to 0.065 against fewest active weeks.

**Warning time (logistic regression).** The median correct alert came 75 days before 90 silent days would have confirmed the departure. This is 62 to 90 by design, because only people active in the last 28 days are scored. The harder test is an alert one snapshot earlier, before the last commit: 19.6% of the 184 departures that had an earlier snapshot, against 3.0% of snapshots where the person stayed. Fewest active weeks: 18.5% and 3.8%.

| Predicted risk, five equal groups | Observed |
|---|---|
| 0.4% | 0.4% |
| 1.8% | 1.8% |
| 5.4% | 5.2% |
| 14.0% | 11.0% |
| 38.9% | 34.2% |

| Group | People | Departure rate | Logistic regression AP | Fewest active weeks AP |
|---|---|---|---|---|
| Tenure under 1 year | 296 | 23.2% | 0.432 | 0.423 |
| Tenure 1 to 3 years | 144 | 10.2% | 0.404 | 0.349 |
| Tenure over 3 years | 224 | 6.6% | 0.301 | 0.300 |
| Project up to 20 people | 69 | 8.3% | 0.457 | 0.364 |
| Project 21 to 60 people | 223 | 10.3% | 0.411 | 0.376 |
| Project over 60 people | 399 | 11.2% | 0.356 | 0.354 |

| Why flagged people score higher | Difference in log-odds |
|---|---|
| Fewer active weeks | +1.56 |
| Fewer commits | +0.94 |
| Longer pauses | +0.42 |
| Shorter time in the project | +0.35 |
| Everything else | +0.04 |

### Development projects, same later period

5,600 snapshots of 802 people in 16 projects. 14.2% of snapshots were followed by a departure.

| Method | Average precision (95% interval) | Precision | Recall | False alarms |
|---|---|---|---|---|
| Days since last commit | 0.269 (0.240 to 0.303) | 32.1% | 22.6% | 6.8 |
| Fewest active weeks | 0.393 (0.368 to 0.436) | 45.0% | 31.7% | 5.5 |
| Logistic regression | 0.440 (0.406 to 0.487) | 48.6% | 34.2% | 5.1 |
| Boosted trees | 0.439 (0.410 to 0.485) | 48.2% | 34.0% | 5.2 |

Logistic regression minus each rule, 95% interval by project: 0.136 to 0.218 against days since last commit, and 0.026 to 0.072 against fewest active weeks.

**Warning time (logistic regression).** The median correct alert came 73 days before 90 silent days would have confirmed the departure. This is 62 to 90 by design, because only people active in the last 28 days are scored. The harder test is an alert one snapshot earlier, before the last commit: 17.7% of the 294 departures that had an earlier snapshot, against 3.2% of snapshots where the person stayed. Fewest active weeks: 18.7% and 3.3%.

| Predicted risk, five equal groups | Observed |
|---|---|
| 0.4% | 0.5% |
| 1.9% | 2.6% |
| 6.5% | 7.0% |
| 18.5% | 20.2% |
| 41.6% | 40.7% |

| Group | People | Departure rate | Logistic regression AP | Fewest active weeks AP |
|---|---|---|---|---|
| Tenure under 1 year | 384 | 24.4% | 0.504 | 0.468 |
| Tenure 1 to 3 years | 213 | 14.1% | 0.455 | 0.415 |
| Tenure over 3 years | 335 | 10.3% | 0.375 | 0.331 |
| Project up to 20 people | 80 | 15.4% | 0.499 | 0.419 |
| Project 21 to 60 people | 170 | 10.4% | 0.405 | 0.397 |
| Project over 60 people | 628 | 15.1% | 0.446 | 0.392 |

| Why flagged people score higher | Difference in log-odds |
|---|---|
| Fewer active weeks | +1.54 |
| Fewer commits | +0.84 |
| Longer pauses | +0.46 |
| Shorter time in the project | +0.28 |
| Everything else | +0.03 |

### Validation, January 2023 to July 2024, used to choose the model

3,115 snapshots of 569 people in 16 projects. 14.7% of snapshots were followed by a departure.

| Method | Average precision (95% interval) | Precision | Recall | False alarms |
|---|---|---|---|---|
| Days since last commit | 0.258 (0.214 to 0.316) | 32.6% | 22.3% | 6.8 |
| Fewest active weeks | 0.384 (0.343 to 0.442) | 42.2% | 28.9% | 5.8 |
| Logistic regression | 0.438 (0.398 to 0.484) | 45.7% | 31.3% | 5.5 |
| Boosted trees | 0.427 (0.384 to 0.489) | 46.0% | 31.5% | 5.4 |

Boosted trees minus logistic regression: -0.023 to 0.011.
<!-- results:end -->

**Repeatability.** A fresh clone following only the README, on the same machine and day, downloaded
the histories again and produced identical `validation.json` and `final.json` files.
