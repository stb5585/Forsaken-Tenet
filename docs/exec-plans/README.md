# Execution plans

Use a checked-in execution plan for multi-PR or multi-stage work, cross-domain
changes, contract or persistence changes, and tasks likely to resume in another
agent session. Small focused fixes do not require a new file.

- [Template](TEMPLATE.md) describes the minimum context and evidence to retain.
- [Active plans](active/README.md) lists in-progress, blocked or review-ready work.
- [Completed plans](completed/README.md) retains final decisions and evidence.

A plan records delivery of an approved slice; it does not replace an owner
document or grant approval to change the game. Use the
[roadmap](../DEVELOPMENT_ROADMAP.md) for priority/deferred work and the
[playtest queue](../playtest/CURRENT.md) for outstanding manual acceptance.

Keep each plan current as work progresses. When a plan is complete, record
remaining limitations and links to its PR/evidence, then move it to completed
and update both indexes. If it is abandoned or superseded, record that decision
rather than leaving an apparently active task.
