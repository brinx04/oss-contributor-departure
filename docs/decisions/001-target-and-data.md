# 001: Predict departure from a project, using git history

**Options**
1. Real contributors from GH Archive. Its hourly files shrank from 134.8 MB (Mar 2024) to 4.5 MB
   (Dec 2026) and its maintainers confirm the decline. Missing events would look like departures.
2. Real contributors from git history, cloned without file contents.
3. A simulation with one hidden state. Honest if labelled, but it only shows we can detect what we wrote.

**Decision:** option 2. The target is "no commits land in this project in the next 90 days".

**Trade-off:** git shows only commits. Someone who moves to reviews, issues or another project
counts as departed. In return the data is complete, free, and fixed by a commit hash.
