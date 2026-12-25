# 004: Models, splits and metrics

Written before any validation score was computed.

**Splits by time.** An outcome needs 90 days, so a split is decided by when the outcome is known.
Training outcomes end by 1 Jan 2023. Validation starts there and its outcomes end by 1 Jul 2024.
The test period starts there and ends on 1 Dec 2026. The final model is refitted on training plus
validation.

**Final test.** The main result is the 16 holdout projects in the test period: unseen projects and
later dates together. Development projects in the test period are reported beside it. Both are
scored once, after the model is chosen.

**Models.** (1) Days since last commit, no training. (2) Logistic regression on log features.
(3) Gradient boosted trees with default settings apart from a lower learning rate.

**Choice rule.** Use logistic regression unless boosted trees beat it on validation with a 95%
interval for the difference that excludes zero. Simpler models are easier to explain exactly.

**Metrics.** Main: area under the precision-recall curve (average precision), because departures
are the minority. Also precision and recall when the top 10% of people are flagged at each
snapshot, which gives every method the same number of alerts.

**Intervals.** 1,000 bootstrap samples of whole projects, because people in a project share its
fate. Resampling people is reported too, and is expected to look more certain than it should.

**Outcome on validation, 25 Dec 2026.** Boosted trees minus logistic regression: 95% interval
-0.023 to 0.011. Logistic regression is used.

**Added before the holdout was opened.** "Fewest active weeks in the last 26" joins as a second
rule without training, because recency alone is a weak opponent when everyone was active in the
last 28 days. All final report calculations were also written and committed before that point.
