# 000: Why the first version was replaced

The first version, "Silent Burnout Detector", is kept at the `v1-rule-labels` tag. It simulated
5,000 developers, labelled them with rules and trained two models. An audit on 25 Dec 2026 found
that its scores meant nothing. `uv run python scripts/audit_v1.py` reproduces the first three faults.

**Faults**
1. **Circular label.** "At risk" meant crossing 2 of 5 thresholds, and the models were given all
   five columns. The rules alone reproduce every label.
2. **Contradictory simulation.** Whether someone was "burnout prone" was drawn separately for
   commits, issues and messages. Of developers prone in any file, 94% were not prone in all three.
3. **Late-night filter.** Only 20% of simulated commits from 21:00 to 23:59 counted as late.
4. **Not repeatable.** Two runs in a row gave different data, because one of two random generators
   was not seeded and dates started from today.
5. **Calendar effects.** Part-weeks counted as whole weeks. Moving only the start weekday changed
   the label for 9% of developers.
6. **Test data in the label.** One threshold was a percentile over all developers, test set included.
7. **Wrong explanations.** Coefficients learned on scaled inputs were multiplied by unscaled
   differences. Fixing that changed the top factor for 40% of developers.
8. **Nothing was early or weekly.** Each developer had one row averaged over 90 days.

**Options**
1. Real contributors and an outcome that public data records.
2. A better simulation with one hidden state. Honest if labelled as simulated, but it only shows
   that we can detect what we wrote.
3. Drop the project.

**Decision:** option 1. Burnout cannot be seen in commit logs, but stopping can. Option 2 was the
fallback. We also looked for real burnout answers linked to activity logs and found none. The open
developer wellbeing and turnover datasets we found are survey studies.

**Trade-off:** the project no longer says anything about burnout, and its name changed to match.

**Sources**
- Survey data, all CC BY 4.0: [wellbeing over 2 years](https://zenodo.org/records/10778925),
  [turnover intentions](https://zenodo.org/records/17756918),
  [wellbeing factors](https://zenodo.org/records/17055685)
- Why contributors leave:
  [Why Do People Give Up FLOSSing?](https://courtney-e-miller.github.io/papers/WhyDoPeopleGiveUpFLOSSing.pdf),
  [core developer inactivity](https://arxiv.org/pdf/2103.04656.pdf)
