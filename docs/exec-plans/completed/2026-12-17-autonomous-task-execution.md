# Execution plan: bounded autonomous task execution

Status: Completed in [PR #99](https://github.com/stb5585/Forsaken-Tenet/pull/99), merged with passing Game CI and Repository Maintenance. Live operational acceptance is tracked in the [pilot contract](../../AGENT_OPERATIONAL_VALIDATION.md).

## Goal and scope

Following merged [PR #98](https://github.com/stb5585/Forsaken-Tenet/pull/98),
connect the repository context, architecture, runtime and maintenance harnesses
to a human-approved task execution loop. Preserve gameplay, data, existing
quality gates, roadmap ownership and human merge authority.

## Milestones

- [x] Define versioned task manifest, exact file scope, intake and approval bounds.
- [x] Implement isolated worktree, finite attempts, persistent state and feedback.
- [x] Verify the exact change in a separate checkout; retain evidence and commit only on success.
- [x] Add optional explicit draft PR handoff without force push or merge.
- [x] Add isolated Git orchestration regression tests and context navigation.
- [x] Confirm remote CI and human review; archive the implementation plan.
- [ ] Actual Codex execution and publication on a supported local host (carried forward to the operational pilot).

## Decisions and evidence

See the [execution contract](../../AUTONOMOUS_TASK_EXECUTION.md),
[runner](../../../tools/agent_task.py), [schema](../../../tools/agent_task_contract.py),
[process adapter](../../../tools/agent_task_process.py) and
[regression suite](../../../tests/tools/test_agent_task.py).

The initial tier runs a single explicitly approved task, not an automatic
backlog or scheduler. Governance files and test infrastructure are protected;
candidate task selection and product decisions remain with the owner.
The runner does not modify Game CI or runtime gameplay. A local verified commit
is the default; draft PR publication is explicit. The surrounding sandbox
must work before any model call. An integration test using a simulated agent
and verification process is not evidence of model performance.

## Verification

- Full headless regression run (before the final navigation and sandbox CLI
  argument adjustment): 4,115 tests passed, 84.80% source coverage (80% floor),
  in 208.71 seconds.
- Final focused run: task and agent context suites, 28 passed.
- Black, isort, source and new-tool Ruff, dependency/context gates, and repository
  audit passed; health reported 0 errors and 6 existing advisories.
- Focused regression coverage exercises actual Git worktrees and commits with
  simulated model/gate responses, bounded retries, rejection of scope violations,
  manifest integrity, interruption/resume, timeout, and publication handoff.
- Actual Codex Linux sandbox preflight is blocked by the development container's
  namespace networking restriction. No model calls executed; test actual
  sandbox, model and optional authenticated PR handoff on a supported host.
- No runtime or player-facing behavior changed. No game playtest is required
  for this PR; a real, owner-approved small task is the outstanding harness
  acceptance test.
