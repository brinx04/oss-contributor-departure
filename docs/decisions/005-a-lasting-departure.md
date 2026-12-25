# 005: A departure is 365 days without a commit

Written before any model was scored on this definition.

**Problem.** Most 90-day "departures" are breaks. On development projects, 1,033 snapshots from
July 2021 with outcomes known by July 2024 were labelled as departed after 90 silent days. For 58%
of them the person was back within the following year.

**Options**
1. Keep 90 days. Early to confirm, but mostly breaks.
2. 365 days. Rarer and slower to confirm, but much closer to leaving.
3. A personal threshold from each person's usual rhythm. Harder to explain and to check.

**Decision:** option 2 is the main outcome, with 90 and 180 days reported beside it on the same
rows. A study of 538 core developers tried 3 and 6 months and settled on 12 months for "gone":
[Calefato et al., 2021](https://arxiv.org/pdf/2103.04656).

**Every alert has one of three outcomes**
- **Lasting departure:** no commits for at least 365 days.
- **Break:** at least 90 silent days, then a commit before day 365.
- **Stayed:** a commit within 90 days.

**Trade-off:** the last usable snapshot is 1 Dec 2025, a year before observation ends. Some people
return even after a year, so "lasting" is not "permanent". Average precision falls when a label is
rarer, so scores are compared within a label and never across labels.
