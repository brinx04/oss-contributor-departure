# 002: Choose projects by a written rule

This rule was written before any selected project's history was opened. `scripts/select_projects.py`
applies it, and its output is committed as `projects.json`.

**Rule**
1. For each of Python, JavaScript, TypeScript, Java, Go, Rust, C++ and PHP, list GitHub repositories
   created before 2018 with more than 5,000 stars, most stars first. Archived ones are allowed.
2. Skip forks, and skip django, scikit-learn, home-assistant and cargo, whose results were seen
   during the feasibility test.
3. Keep the first four per language with 5,000 to 80,000 commits on the default branch
   and at least 30 tags.
4. Order those four by the SHA-256 of their name. The first two are for development, the last two
   are the holdout, which is not scored until the final evaluation.

**Fixed dates:** observation ends 1 Dec 2026. Training labels end by 1 Jan 2023, and validation
labels end by 1 Jul 2024. Everything later is the test period.

**Trade-off:** today's stars favour projects that survived, so results do not describe small or
failing projects. The commit limits keep downloads small.

**Amendment, 25 Dec 2026:** the first version of rule 3 had no tag requirement and selected link
lists such as `awesome-go`. Tags mark software releases, so 30 were required and the rule re-run.
This used repository metadata only, before any selected history was downloaded. The first selection
is in the commit before this one. `SecLists` still passes; it was kept rather than tuning the rule by hand.

## Second selection, for the 365-day version

The first 16 holdout projects have been scored, so they carry the role `first_test` and are not
used again. New test projects follow the same rule with three changes, written before running it:
up to six projects per language instead of four, every project already in `projects.json` is
skipped, and all of them get the role `test`. Search results are read past the first 100, because
the best-known projects are taken.

If a language has fewer than six, the others are not topped up. At least 40 in total are required.
