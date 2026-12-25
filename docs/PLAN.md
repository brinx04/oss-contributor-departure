# Audit and plan

**Status:** every step in the order of work is done. What is left is under "Waiting on the owner".

**Outcome:** on unseen projects, logistic regression clearly beat days since last commit but did not clearly beat fewest active weeks. See [RESULTS.md](RESULTS.md).

**Recommendation: direction A, but using git history instead of GH Archive.** Predict whether an active open-source contributor will make no commits to a project in the next 90 days.

Audit run on 25 Dec 2026 against commit `2db7aaa`. A pattern search of all non-CSV history found no secrets. Run `uv run python scripts/audit_v1.py` to reproduce findings 1, 2 and 4.

## Findings from the first review: all 8 confirmed
1. **Circular label.** The five rules alone match the label for 100% of developers. The original scores reproduce exactly and mean nothing.
2. **Contradictory simulation.** I recovered the hidden "prone" state from the raw files. The three files are uncorrelated (all below 0.02), and 94% of developers who are prone in any file are not prone in all three.
3. **Not repeatable.** Two runs in a row gave different data in all three files.
4. **Late night.** Only 20% of simulated commits from 21:00 to 23:59 are counted.
5. **Wrong explanations.** The top factor changes for 40% of developers once the scaling is fixed. It also trains on all the data.
6. **"Each prediction".** Random Forest importance describes the whole model.
7. **"Weekly".** Each developer has one row averaged over 90 days, so nothing is detected early.
8. **Repo contents.** About 23 MB of generated CSVs and no tests.

## What the review missed
- **The weekday you run it changes the labels.** Part-weeks at each end count as full weeks. Shifting only the start weekday changes the label for 9% of developers.
- **The label sees the test set.** The "irregular" cutoff is a percentile over all developers, so it always flags 25% of them.
- **Explanations list non-reasons.** For 64% of low-risk developers, a listed "contributing factor" adds no risk.
- **Mislabelled or meaningless fields.** `issues_reopen_rate` is an average count, not a rate. Days with no commits still have a commit hour, and days with no messages still have a response time.
- **Repo hygiene.** The README stops at an empty "Project Structure" heading with no run steps. There is no licence or CI, and versions are unpinned.

## Why this direction
- **GH Archive is no longer safe for recent data.** The same weekday hour was 134.8 MB in Mar 2024, 38.1 MB in Oct 2025 and 4.5 MB in Dec 2026. Its maintainers say completeness has "declined sharply". Missing events would look like people leaving.
- **Git history is complete, free and small.** Four projects cloned without file contents took 12 to 88 MB each, in under 80 seconds.
- **There is signal beyond the simple baseline.** In a quick test on people active in the last 28 days, area under the precision-recall curve was 0.387, against 0.261 for "days since last commit" (15% actually stopped). The 95% interval for the gap was 0.075 to 0.172.
- **That test is not a reportable result.** It used four hand-picked projects (django, scikit-learn, home-assistant, cargo) whose results have now been seen, so all four are excluded from here on. Final scores must come from projects chosen by a written rule and not opened until the end.
- **No real burnout dataset fits.** The three open (CC BY 4.0) developer well-being and turnover sets I found are survey studies. I found none that links burnout answers to activity logs.

## Limits to accept up front
- "No commits to this project" is not burnout, or even leaving open source. People change email, move projects or only review.
- Commits can be written long before they are merged (about 10% by over 7 days in three of the four projects). Features must use the merge-side date, or they leak the future.
- Bots and AI agents distort activity. I will filter known bots and state what remains.
- Commit emails are personal data, and GitHub limits how it may be used. Raw histories stay out of the repo, people become per-project numbers, and only group results are published. No command will score a named person.

## Order of work (one branch and PR each)
1. [x] **Start:** tag `v1-rule-labels`, add `docs/PLAN.md` with this evidence, and replace the README's claims with a plain statement of the flaw.
2. [x] **Baseline:** commit the timing script and `docs/RESULTS.md`. Medians of 3 runs so far: generate 18.0 s, features 10.8 s, label 1.6 s, train 6.4 s (i7-13650HX, 16 GB).
3. [x] **Foundation:** pinned environment, licence, CI, and the project-selection rule in `docs/decisions/`.
4. [x] **Pipeline:** clone at fixed commits, then build past-only features at regular cutoff dates. Test each v1 bug that still applies with a test that fails first.
5. [x] **Leakage tests:** fail if changing future commits changes any feature, or if a simple rule on the inputs reproduces the label.
6. [x] **Baselines, then models:** recency, then logistic regression, then boosted trees. Keep the simplest one that wins.
7. [x] **Final evaluation, once:** a later time period and unseen projects. Report precision and recall at a fixed alert rate, warning time, false alarms per 100 people per month, and confidence intervals by person.
8. [x] **Explanations:** correct per-prediction maths, shown only for groups.
9. [x] **Speed:** profile, replace loops, and re-measure. The new pipeline does different work from v1, so I will time a slow and a fast version of the same step rather than claim a speed-up over v1.
10. [x] **Finish:** README, `docs/INTERVIEW.md`, fresh-clone test.

## Improvements, ranked by value against effort (1 and 4 done, 2 done at a 10% alert rate, 3 partly done)
1. **Unseen-project test:** the strongest answer to "does it generalise?"
2. **Alert budget view:** what a maintainer gets from reviewing the top 5% of alerts, against recency alone. Measured at the top 10%.
3. **Error analysis:** where it fails, such as seasonal contributors, email changes and small projects. Done for time in project and project size only.
4. **Calibration check:** does a 30% risk mean 30%?
5. **One-page results report** built by CI from saved group-level results. Not built: the tables are generated by `scripts/report.py`, and CI checks they match the saved results.

**Remove:** the simulator, `labeling.py`, the notebook, seaborn and Jupyter, and the word "burnout" from the name and claims. Keep and strengthen the ethics section: not for judging employees.

## Sources
- GH Archive: [Google Open Source blog](https://opensource.googleblog.com/2026/12/celebrating-15-years-of-gh-archive.html), [issue 326](https://github.com/igrigorik/gharchive.org/issues/326), [GitHub payload change](https://github.blog/changelog/2025-08-08-upcoming-changes-to-github-events-api-payloads/)
- Data use: [GitHub Acceptable Use Policies](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies)
- Prior work: [Why Do People Give Up FLOSSing?](https://courtney-e-miller.github.io/papers/WhyDoPeopleGiveUpFLOSSing.pdf), [core developer inactivity](https://arxiv.org/pdf/2103.04656.pdf)
- AI agents in commits: [adoption study](https://arxiv.org/html/2601.18341v1)
- Survey data: [well-being, 2 years](https://zenodo.org/records/10778925), [turnover intentions](https://zenodo.org/records/17756918), [well-being factors](https://zenodo.org/records/17055685)

## Waiting on the owner
- Remove the 23 MB of generated v1 CSVs from `main`? They would stay in history and at the tag.
- Rename the GitHub repository?
