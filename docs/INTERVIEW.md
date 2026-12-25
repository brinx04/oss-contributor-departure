# Interview notes

## The project in 30 seconds
I built a burnout detector, then found its labels were a formula on the model's own inputs, so its
scores meant nothing. I withdrew them and asked a question public data can answer: will an active
open-source contributor stop committing in the next 90 days? I tested on 16 projects the model had
never seen, in a later period. It clearly beat "days since last commit" but not clearly a simple
rule on active weeks, and I report that.

## Design
- `history.py` turns git history into (person number, landing day) events.
- `snapshots.py` builds one row per active person every 28 days, from earlier commits only.
- `evaluation.py` holds the time splits, alert metrics, bootstrap and leak guard.
- `models.py` holds two rules, logistic regression and boosted trees.
- `reporting.py` holds group-level results. `cli.py` runs it all.

## Hardest problems
1. **Dates that leak.** A commit on a branch keeps its old date when merged. In flask, 21% of
   commits landed more than 7 days after their commit date. Using that date would show a snapshot
   work that was not in the project yet. `landing_times` walks the first-parent chain and gives
   each commit the date of the merge that brought it in.
2. **Proving there is no leak.** One test deletes and invents future commits and checks that no
   input moves. Another gives the same past two different futures and gets identical inputs with
   opposite labels, so the label cannot be a function of the inputs. A guard also rejects the v1
   labels. I broke the builder on purpose to check that the tests fail.
3. **A fair opponent.** Recency is weak here because everyone scored was active in the last 28
   days. I added fewest active weeks, with a sensible tie-break, before opening the holdout. It
   removed most of the model's apparent advantage.
4. **Data source.** GH Archive was the plan, but its hourly files shrank from 134.8 MB to 4.5 MB
   between March 2024 and December 2026. Missing events would have looked like departures.

## Trade-offs
- **Logistic regression over boosted trees:** the rule, written first, was to keep the simpler
  model unless trees were clearly better on validation. They were not.
- **Git over the GitHub API:** complete and repeatable, but blind to reviews and issues.
- **Resampling projects, not people:** people in a project share its fate, so projects are the
  independent units. With 16 the intervals are wide, and that is the honest width.
- **Binary search over loops:** 22.709 s to 0.928 s (medians) for 372,335 commits. The loop version
  stays as the reference the fast one is tested against.

## Known limits
- One final test on 16 popular projects, whose popularity was judged today.
- "Departed" means 90 silent days in one project, so breaks and job changes count.
- Joining people by full name can merge two people, and a new name and email splits one.
- AI-written commits under a person's name are not detected.
- Rows from the same person are related, which is why intervals resample groups and not rows.

## Likely questions
**Why did v1 score so well?** The label was "at least 2 of 5 thresholds crossed", and the model was
given all five columns. The rules alone reproduce every label. `scripts/audit_v1.py` shows it.

**Does your model work?** It ranks well above chance: average precision 0.379 where 10.5% departed.
It is not shown to beat the active-weeks rule on unseen projects (gain interval -0.008 to 0.065).
For a real tool I would ship the rule.

**Why average precision and not accuracy?** Predicting "nobody leaves" would be right 89.5% of the
time and find no one.

**What does an alert mean in practice?** Flagging the top 10% finds 42.7% of departures, and 45.0%
of alerts are right. That is 5.5 false alarms per 100 active people per 28 days.

**How early is it?** The median correct alert is 75 days before 90 silent days would confirm it,
but 62 to 90 is built into the design. The stricter test is an alert a snapshot earlier, before the
last commit: that happened for only 19.6% of departures, against 3.0% when people stayed.

**Can you explain one prediction?** Yes, exactly: `contributions` gives each input's share of the
log-odds, and a test checks they add up to the model's output. I only publish group averages. The
four commit counts overlap and one has the opposite sign, so I add them into one family.

**How do you know you did not tune on the test set?** The rules, metrics and report code were
merged before the holdout was scored, `final` refuses to run twice, and the git history shows the
order. It is still a promise, not a proof: nothing stops someone deleting the file.

**What would you do next?** Test on more, smaller projects, and add review activity, since
reviewers who stop writing code are counted as gone.

**Is this ethical?** Used on employees, no. More than half the alerts are wrong and the target is not
wellbeing. That is why no command scores a named person.
