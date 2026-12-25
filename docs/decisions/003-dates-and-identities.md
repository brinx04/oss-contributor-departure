# 003: Date commits by when they landed, and number people

**Dates.** Git stores when a commit was written and when it was last rewritten, but not when it
reached the main branch. Using either date lets a snapshot see branch work that had not been merged
yet. We walk the first-parent chain and give each commit the date of the merge that brought it in.
Trade-off: work waiting in an open pull request is invisible until it is merged.

**Identities.** One person often commits from several emails, and a new email looks like a
departure. We apply the project's `.mailmap`, then join identities sharing an email or a full name.
Trade-off: two people with the same full name in one project are merged.

**Privacy.** People are numbered per project by first appearance, and names and emails are never
written to the event files. A number can still be traced by someone with the public history, so
event files stay in the untracked `cache/` folder and are not published.

**Automation.** Accounts whose name or email matches known bot and AI agent patterns are dropped.
AI-written commits under a person's own name cannot be detected and remain.
How common this is: [adoption of coding agents on GitHub](https://arxiv.org/html/2601.18341v1).
