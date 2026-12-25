# 006: How the new version is chosen and tested

Written before any score on the new label.

**Development.** Only the 16 development projects are used. Each project is scored by a model fitted
on the other 15, using outcomes fully known before the period starts. There are two periods:
snapshots from Jul 2021 to Dec 2022, and from Jan 2023 to Jun 2024.

**Simple rules.** Three rules without training: days since last commit, fewest active weeks in the
last 26 (ties to the longest silence), and fewest commits in the last year (same tie-break). The one
with the best mean average precision over the two periods is "the best simple rule" from then on.

**Model choice.** Logistic regression, unless boosted trees have higher average precision in both
periods with a 95% interval for the gain above zero in both. New inputs must pass the same test
against the 14 existing ones.

**Trial of review and comment activity.** Four development projects first: the four with the most
snapshots whose newest issue number is under 60,000, a limit set by API cost. They are electron,
tensorflow/models, fish-shell and guava. With four projects, intervals resample people. If the gain
does not pass the test above, collection stops there.

**Regular contributors.** People active in at least 8 of the last 26 weeks are also scored alone.

**Final test.** At least 40 new projects chosen by [the selection rule](002-project-selection.md).
The model is fitted on development outcomes known by 1 Jul 2024 and scored once on snapshots from
that day to 1 Dec 2025. The report code is merged before those projects are opened. The first
version's 16 holdout projects have been seen, so they are not used for fitting, choosing or testing.

**Metrics.** ROC AUC, precision and lift over the base rate when the top 10% are flagged at each
snapshot, and the gain in average precision over the best simple rule. Intervals are 95%, from 1,000
resamples of whole projects.

**Outcome on development projects, 25 Dec 2026.** Fewest commits in a year is the best simple rule.
Boosted trees did not beat logistic regression, so logistic regression is used. None of the seven
ideas in `scripts/try_ideas.py` passed. The model ranks people slightly better overall than the
rule, but at the top of the list the rule was better in the second period. The final test therefore
starts with no expectation that the model wins.

**Outcome of the review and comment trial.** The interval for the gain included zero in both
periods, so collection stopped at four projects and these inputs are not used.

**Order of events for the final test.** The report code was committed and pushed, then the 48
projects were downloaded, then the code was merged, then they were scored once.
