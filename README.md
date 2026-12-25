# Contributor departure

Will an active open-source contributor stop committing to a project in the next 90 days? This
project tests how well public git history can answer that, and whether a model beats a simple rule.

**Short answer:** it can be predicted better than chance and much better than "days since last
commit". But on projects it had never seen, the model was not clearly better than a one-line rule:
rank people by how few of the last 26 weeks they were active in.

## Results on 16 unseen projects, July 2024 to December 2026

<!-- results:start -->
4,621 snapshots of 558 people in 16 projects. 10.5% of snapshots were followed by a departure.

| Method | Average precision (95% interval) | Precision | Recall | False alarms |
|---|---|---|---|---|
| Days since last commit | 0.197 (0.184 to 0.231) | 23.2% | 22.0% | 7.7 |
| Fewest active weeks | 0.356 (0.323 to 0.409) | 40.9% | 38.8% | 5.9 |
| Logistic regression | 0.379 (0.334 to 0.455) | 45.0% | 42.7% | 5.5 |
| Boosted trees | 0.378 (0.331 to 0.454) | 43.3% | 41.1% | 5.7 |

Logistic regression minus each rule, 95% interval by project: 0.139 to 0.239 against days since last commit, and -0.008 to 0.065 against fewest active weeks.
<!-- results:end -->

- Every method flags the top 10% of people at each monthly (28-day) snapshot, so precision and
  recall compare the same number of alerts. False alarms are per 100 active people per snapshot.
- Average precision is the area under the precision-recall curve. Random guessing scores the
  departure rate.
- Intervals resample whole projects. The model was chosen on other projects and earlier dates, and
  this test was run once.

[docs/RESULTS.md](docs/RESULTS.md) has calibration, warning time, weak spots and timings.

## Run it

You need [uv](https://docs.astral.sh/uv/) and git. The full run downloads commit history, without
file contents, for 32 public repositories.

```
uv sync
uv run pytest
uv run departure collect
uv run departure collect --role holdout
uv run departure --results check validate
uv run departure --results check final
```

`check/final.json` should match `results/final.json`.

## How it works

1. **Projects** are chosen by a [written rule](docs/decisions/002-project-selection.md) and fixed
   by commit hash in `projects.json`: 16 to develop on, 16 held out.
2. **History** becomes (person number, day) events. Each commit is dated by when it
   [reached the main branch](docs/decisions/003-dates-and-identities.md), so a snapshot never sees
   work that had not been merged.
3. **Snapshots** every 28 days cover people active in the last 28 days and in at least 3 of the
   last 26 weeks. All 14 inputs use only earlier commits.
4. **Methods** are two rules, logistic regression and boosted trees. The
   [choice rule](docs/decisions/004-models-and-evaluation.md) was written before any score was seen.
5. **Leakage tests** change the future and check that no input moves, and reject any label that can
   be computed from the inputs.

## Limits

- A departure means no commits landing in one project for 90 days. Reviewing, triage, a new email
  address under a different name, or moving to another project all look the same.
- It is not a measure of burnout, wellbeing or performance.
- Popular projects that are still well known today are over-represented.
- AI-written commits under a person's own name cannot be told apart from their own work.

## Ethics

- **Do not use this to judge, rank or monitor employees or volunteers.** More than half of all
  alerts are wrong, and stopping is not a failure.
- Raw histories contain names and email addresses. They stay in the untracked `cache/` folder.
- Only group results are published, never for groups under 20 people, and no command scores a named
  person.

## Where this came from

This repository was called Silent Burnout Detector. The first version simulated developers and
labelled them with rules on the same columns its models used, so its scores were meaningless and
are withdrawn. `uv run python scripts/audit_v1.py` proves it from the
[`v1-rule-labels`](https://github.com/brinx04/oss-contributor-departure/tree/v1-rule-labels) tag.
The faults and the reasons for the change are in
[docs/decisions/000-why-v1-was-replaced.md](docs/decisions/000-why-v1-was-replaced.md).

## Licence

MIT, see [LICENSE](LICENSE).
