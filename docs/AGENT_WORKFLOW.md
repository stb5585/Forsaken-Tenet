# Agent workflow

This document defines how a task moves from intent to evidence. The
[engineering rules](ENGINEERING_RULES.md) remain binding; the
[documentation index](README.md) identifies domain ownership.

## Sources of truth

| Question | Authority |
| --- | --- |
| What should be worked on? | [Roadmap](DEVELOPMENT_ROADMAP.md) and the current human request |
| What is the intended behavior? | Approved domain owner documents and explicitly accepted decisions |
| What is implemented? | Runtime code, data, tests and repeatable evidence on the inspected revision |
| What shipped? | [Changelog](../CHANGELOG.md) |
| What remains to be accepted in-game? | [Current playtest queue](playtest/CURRENT.md) |
| What is being implemented in this task? | Its execution plan, if needed |

When code and the accepted contract disagree, identify the mismatch; don't silently
pick a new behavior. A historical report may establish a baseline, not authorize
expansion. Convert durable decisions made in chat or review into the relevant
owner document, rather than assuming a later agent will have the conversation.

## Task loop

1. **Orient.** Inspect the current branch, worktree, roadmap and execution-plan
   index. Read the relevant owner docs and tests; trace the actual call path.
2. **Bound.** State the goal, non-goals, acceptance criteria, affected contracts
   and expected verification. For substantial work, create a versioned plan
   using the [template](exec-plans/TEMPLATE.md).
3. **Implement.** Use the smallest coherent slice, preserve public APIs and
   data/serialization boundaries, add regression coverage. Prefer existing
   services, utilities and typed contracts over parallel implementations.
4. **Verify.** Reproduce the bug where practical, run tests for the changed
   layer and boundary, then the relevant broader gates. Record the command,
   status, and limitations; do not claim a check was run if it wasn't.
5. **Review and hand off.** Inspect the diff against scope, document decisions,
   update the plan and current manual evidence queue if applicable, and submit
   a focused PR. Retain human merge authority unless explicitly delegated.

For repeatable, explicitly approved small tasks, use the [autonomous task runner](AUTONOMOUS_TASK_EXECUTION.md).
The manifest does not supersede these rules: a roadmap item or maintenance
finding is evidence for human intake, not approval. The
[automated intake snapshot](REPOSITORY_MAINTENANCE.md#automated-maintenance-intake-and-triage)
ranks observations for review, but does not select tasks. Review the resulting patch,
acceptance evidence and manual checks before merging. Use the [operational pilot](AGENT_OPERATIONAL_VALIDATION.md)
to compare execution outcomes, recovery and human review effort. Use the
[independent agent review](INDEPENDENT_AGENT_REVIEW.md) to assess the exact
verified candidate in a separate session, record corrections and optionally
require a live review before draft publication; do not treat
fixture or environment-blocked observations as live model success or failure.

## Development and feedback

- Setup and launch: [project README](../README.md); use the pinned CI
  dependency install from [Game CI](../.github/workflows/main.yml).
- Tests and quality commands: [test guide](../tests/README.md).
- Gameplay evidence: run the [standalone gameplay verification matrix](GAMEPLAY_VERIFICATION.md)
  directly in the pinned Python environment even when the Codex sandbox is blocked.
  Use the [campaign checkpoint harness](CAMPAIGN_CHECKPOINT_HARNESS.md)
  for quest/promotion/boss recovery, [balance tooling](BALANCE_TOOLING.md) for
  reproducible combat studies, and [development tools](../tools/README.md)
  for headless diagnostics and rendering profiles.
- Isolate writable game state per run with `FORSAKEN_TENET_DATA_DIR` pointing
  to a disposable directory. Use dummy SDL video/audio for relevant headless
  checks. Never run destructive experiments against a player's real saves.
- For interactive presentation, describe the scene, input sequence, expected
  behavior and observed behavior. Preserve screenshots/logs where available;
  label automated smoke evidence separately from hands-on playtesting.
  Collect balance and pacing evidence against the ruleset expected to remain
  in use for the playtest.
- Store durable findings in the owner document, test, or planned evidence
  location. Do not commit incidental logs, saves, or oversized artifacts.

## Escalation boundaries

Agents can choose implementation details inside approved contracts. Request a
decision for new gameplay/design scope, balance changes, save schema or migration
policy, breaking APIs, new architectural dependencies, asset replacement or
licensing questions, and conflict between accepted requirements. If an
environment prevents meaningful validation, preserve the work and state the
missing evidence instead of loosening checks.

For UI changes, use the [runtime inspection harness](RUNTIME_INSPECTION_HARNESS.md)
to capture a bounded replay, PNGs and matching state. Inspect the actual artifacts
and record the exact script/seed; keep manual acceptance distinct.

For recurring failures, first ask whether the missing constraint belongs in a
source contract, targeted test, tool or CI rule. Promote repeatable requirements
to mechanical checks only after observing the current baseline and writing
actionable remediation. Periodically audit the [quality evidence](QUALITY_SCORE.md)
and existing roadmap/deferred gates using the [repository maintenance audit](REPOSITORY_MAINTENANCE.md).
Reconcile changed source-backed claims with their current owner documents in
the same PR; do not rewrite historical evidence or relax a gate to achieve a pass.
Investigate new or changed findings, remove proven stale guidance, and submit
small fix-up PRs; advisory candidates are not authorization for cleanup. Do not
add a second priority backlog or indiscriminate cleanup.
