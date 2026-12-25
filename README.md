# Contributor departure (formerly Silent Burnout Detector)

**The original results are withdrawn.** The first version simulated developers, labelled them
"at risk" with five threshold rules, then trained models on the same columns the rules used. The
models only relearned the rules, so their scores said nothing about burnout or about real people.

You can check this yourself with [uv](https://docs.astral.sh/uv/) installed:

```
uv sync
uv run python scripts/audit_v1.py
```

The original code is kept at the
[`v1-rule-labels`](https://github.com/brinx04/silent-burnout-detector/tree/v1-rule-labels) tag.

## What replaces it

A rebuild is in progress. It asks a question that public data can answer: will a currently active
open-source contributor make no commits to a project in the next 90 days? There are no results yet.
[docs/PLAN.md](docs/PLAN.md) has the evidence, the plan and the current status.

## Ethics

- **Do not use this to judge, rank or monitor employees or volunteers.**
- Stopping commits is not burnout. People change jobs, email addresses, projects and priorities.
- Raw histories contain names and email addresses. They stay on your machine and out of this
  repository. Published results are for groups only, and no command scores a named person.

## Licence

MIT, see [LICENSE](LICENSE).
