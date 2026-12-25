# Contributor departure

Will an active open-source contributor stop committing to a project for a year? This
project tests how well public git history can answer that, and whether a model beats a simple rule.

**A second version is being tested.** Most 90-day "departures" turned out to be breaks, so the
outcome is changing to 365 days without a commit. The table below is version 1, with the 90-day
outcome. See [decision 005](docs/decisions/005-a-lasting-departure.md).

## Version 1 results

<!-- results:start -->
4,621 snapshots of 558 people in 16 projects that were unseen at the time, July 2024 to September 2026. Base rate: 10.5%. The code is at the `90-day-version` tag.

| Method | ROC AUC | Average precision (95%) | Precision | Recall |
| --- | --- | --- | --- | --- |
| Days since last commit | 0.699 | 0.197 (0.184 to 0.231) | 23.2% | 22.0% |
| Fewest active weeks | 0.829 | 0.356 (0.323 to 0.409) | 40.9% | 38.8% |
| Logistic regression | 0.847 | 0.379 (0.334 to 0.455) | 45.0% | 42.7% |
| Boosted trees | 0.847 | 0.378 (0.331 to 0.454) | 43.3% | 41.1% |
<!-- results:end -->

[docs/RESULTS.md](docs/RESULTS.md) has the development results for the new outcome.

## Run it

You need [uv](https://docs.astral.sh/uv/) and git. The full run downloads commit history, without
file contents, for 64 public repositories.

```
uv sync
uv run pytest
uv run departure collect
uv run departure collect --role test
uv run departure --results check develop
uv run departure --results check final
```

The files in `check` should match those in `results`.

## How it works

1. **Projects** are chosen by a [written rule](docs/decisions/002-project-selection.md) and fixed
   by commit hash in `projects.json`: 16 to develop on and 48 to test on.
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
