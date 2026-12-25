# 001: Predict departure from a project, using git history

**Options**
1. Real contributors from GH Archive. Its hourly files shrank from 134.8 MB (Mar 2024) to 4.5 MB
   (Dec 2026) and its maintainers confirm the decline. Missing events would look like departures.
2. Real contributors from git history, cloned without file contents.
3. A simulation with one hidden state. Honest if labelled, but it only shows we can detect what we wrote.

**Decision:** option 2. The target is "no commits land in this project in the next 90 days".

**Trade-off:** git shows only commits. Someone who moves to reviews, issues or another project
counts as departed. In return the data is complete, free, and fixed by a commit hash.

**Before committing to it,** a quick test on django, scikit-learn, home-assistant and cargo showed
signal beyond days since last commit. Their results had then been seen, so all four are excluded.

**Privacy:** GitHub's policies limit how personal information may be used. Raw histories are never
published, and results are for groups only.

**Sources**
- GH Archive's decline:
  [Google Open Source blog](https://opensource.googleblog.com/2026/12/celebrating-15-years-of-gh-archive.html),
  [issue 326](https://github.com/igrigorik/gharchive.org/issues/326),
  [GitHub payload change](https://github.blog/changelog/2025-08-08-upcoming-changes-to-github-events-api-payloads/)
- [GitHub Acceptable Use Policies](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies)
