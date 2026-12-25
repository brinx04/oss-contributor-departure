# Contributor departure

**When an active open-source contributor goes quiet for 90 days, it is a break slightly more often
than a goodbye.** Just over half were committing again before a full year had passed.

So this project predicts lasting departures: no commits to the project for 365 days. On new
projects the model had never seen, it ranked people clearly better than the best simple rule,
"fewest commits in the last year", but the gain is modest. In one of two earlier development
periods the rule did better on average precision.

**[Explore the results on the live page](https://oss-contributor-departure-site.vercel.app)**, with a slider for how many people to flag.

## Results on new projects

<!-- results:start -->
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
<!-- results:end -->

- **How to read it.** The top 10% of people are flagged at each monthly (28-day) snapshot. Lift is
  precision divided by the base rate, so 1.0x is guessing. Intervals resample whole projects.
- **Why not accuracy?** Predicting that nobody leaves would be right about 95% of the time and find
  no one.
- **Fair test.** 48 projects were picked by a written rule and fixed by commit hash. The method was
  chosen on other projects, the report code was written first, and the test was scored once. One
  of the 48 had nobody active enough to score.

[docs/RESULTS.md](docs/RESULTS.md) has 90 and 180 days, regular contributors, calibration, weak
spots, and the ideas that did not help. The live page's code is in `site/`.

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

`check/development.json` and `check/final.json` should match the files in `results/`. To open the
page, run `uv run python -m http.server -d site` and go to http://localhost:8000.

## How it works

1. **Projects** follow a [written rule](docs/decisions/002-project-selection.md): 16 to develop on
   and 48 to test on.
2. **History** becomes (person number, day) events. Each commit is dated by when it
   [reached the main branch](docs/decisions/003-dates-and-identities.md), so a snapshot never sees
   work that had not been merged.
3. **Snapshots** every 28 days cover people active in the last 28 days and in at least 3 of the
   last 26 weeks. All 14 inputs use only earlier commits.
4. **Outcomes** are a [lasting departure, a break, or neither](docs/decisions/005-a-lasting-departure.md).
   Every snapshot has a full year of outcome.
5. **Methods** are three rules, logistic regression and boosted trees. Development projects are
   scored by models that never saw them. The
   [choice rules](docs/decisions/006-development-and-final-test.md) were written before scoring.
6. **Leakage tests** change the future and check that no input moves, and reject any label that can
   be computed from the inputs.

## Limits

- A departure means no commits landing in one project for a year. In a trial on four projects, 25%
  to 29% of these people still reviewed or commented there during that year.
- Some people return after more than a year, so "lasting" is not "permanent".
- A new email address under a different name, or a move to another project, looks like leaving.
- Regular contributors rarely leave, so results for them rest on few departures.
- It is not a measure of burnout, wellbeing or performance.
- Popular projects that are still well known today are over-represented.
- AI-written commits under a person's own name cannot be told apart from their own work.

## Ethics

- **Do not use this to judge, rank or monitor employees or volunteers.** Most alerts are wrong, and
  stopping is not a failure.
- Raw histories contain names and email addresses. They stay in the untracked `cache/` folder.
- Only group results are published, never for groups under 20 people, and no command scores a named
  person.

## Where this came from

Version 1 used 90 silent days as a departure. It is at the
[`90-day-version`](https://github.com/brinx04/oss-contributor-departure/tree/90-day-version) tag.

Before that, the repository was called Silent Burnout Detector. That version simulated developers and
labelled them with rules on the same columns its models used, so its scores were meaningless and
are withdrawn. `uv run python scripts/audit_v1.py` proves it from the
[`v1-rule-labels`](https://github.com/brinx04/oss-contributor-departure/tree/v1-rule-labels) tag.
The faults and the reasons for the change are in
[docs/decisions/000-why-v1-was-replaced.md](docs/decisions/000-why-v1-was-replaced.md).

## Licence

MIT, see [LICENSE](LICENSE).
