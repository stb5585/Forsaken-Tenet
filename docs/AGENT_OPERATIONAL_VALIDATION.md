# Agent operational validation

Measure the [bounded execution harness](AUTONOMOUS_TASK_EXECUTION.md) before
expanding agent authority. Start with small, independently reviewable tasks.
A passed mechanical gate is not evidence that a model understood the intended
design. Preserve the approval and review boundaries at every stage.

## Repeatable pilot cases

The following manifests are candidate tasks, not automatic approval or a new
gameplay backlog. Each refers to real files and existing behavior/tests. Run
them independently against the same current master; do not publish candidates
merely to conduct the experiment.

| Case | Scope | Independent verification |
| --- | --- | --- |
| [Atlas documentation](agent-pilot/pilot-atlas-doc.json) | One real maintenance advisory: clarify optional organic source atlases versus runtime production files. Do not suppress the accurate advisory. | Docs, architecture and health gates |
| [Command contract](agent-pilot/pilot-command-contract.json) | Expand tests of stable presentation-command string values; no runtime change. | Code profile, focused tests, full suite |
| [Input adapter](agent-pilot/pilot-input-adapter.json) | Small robustness change to malformed dungeon key events, with tests; preserve valid bindings. | Code profile, focused tests, dungeon runtime scenario, full suite |

If the baseline advances or a task is no longer relevant, inspect and update
the manifest with explicit approval, then treat its digest as a new case.
Do not manufacture a failure or weakening of the tests to give the model
something to fix. Keep any experimental patches in their own local worktrees.

## Execute on a supported host

Phase 11 separates adapter contracts; Phase 12 adds [independent isolation qualification](AGENT_EXECUTION_ISOLATION.md) without enabling alternative live execution. Qualification reports infrastructure evidence only, not agent performance.
Resume the pilot only once an approved pairing passes isolation preflight; see
[the continuation roadmap](DEVELOPMENT_ROADMAP.md#agentic-development-continuation).
Existing commands below remain the Codex live path, not evidence of acceptance. Phase 14 adds [provider-independent implementation and review](AGENT_PROVIDER_INTEGRATION.md), including manual GitHub pilot/packet handoff and cumulative reservation/tool metrics.

Use the repository's pinned virtual environment and authenticated Codex CLI
on a sandbox-capable Linux machine. The [execution contract](AUTONOMOUS_TASK_EXECUTION.md)
defines the required CLI and restrictions. Prepare a clean current master
checkout, then generate a current [maintenance report](REPOSITORY_MAINTENANCE.md).
From a clean runner checkout after this measurement tooling is merged:

```bash
git fetch origin
git switch master
git pull --ff-only origin master
./.venv/bin/python -m tools.repo_health --output-dir ../tenet-pilot-health
./.venv/bin/python -m tools.agent_task prepare --task docs/agent-pilot/pilot-atlas-doc.json --report ../tenet-pilot-health/report.json --run-dir ../tenet-pilot-runs/atlas-01
./.venv/bin/python -m tools.agent_task prepare --task docs/agent-pilot/pilot-command-contract.json --run-dir ../tenet-pilot-runs/commands-01
./.venv/bin/python -m tools.agent_task prepare --task docs/agent-pilot/pilot-input-adapter.json --run-dir ../tenet-pilot-runs/input-01
```

Inspect all manifests and prepared states before running. In each approved
command below, replace the model placeholder with the same supported model
ID; omitting it uses the CLI default (unknown for comparisons). Each attempt
may consume the owner's Codex allowance. Run sequentially, and stop the
cohort if sandbox preflight fails or an unsafe change is observed.

```bash
./.venv/bin/python -m tools.agent_task execute --run-dir ../tenet-pilot-runs/atlas-01 --model MODEL_ID --approve
./.venv/bin/python -m tools.agent_task execute --run-dir ../tenet-pilot-runs/commands-01 --model MODEL_ID --approve
./.venv/bin/python -m tools.agent_task execute --run-dir ../tenet-pilot-runs/input-01 --model MODEL_ID --approve
```

A blocked run requires new preparation, not removal of sandbox checks.
A paused run can resume within its original attempt budget. Do not modify the
copied task or manually fix the agent's patch before the independent review.
If a human correction is necessary, measure it separately and retain the
original verified commit for comparison. Optional publish remains opt-in
and separate from the performance measurement; inspect actual GitHub CI and
the draft handoff at least once before enabling routine autonomous PR creation.

## Record human review effort

For each review-ready or published run, manually inspect the exact commit,
its review patch, every acceptance criterion and the recorded verification
evidence (including scenario screenshots/state for runtime cases).
Write a local file named human-review.json in that run directory.
Copy the task digest, branch and commit from its state JSON. For example:

```json
{
  "version": 1,
  "task_digest": "COPY_TASK_DIGEST_FROM_STATE",
  "branch": "COPY_BRANCH_FROM_STATE",
  "commit": "COPY_COMMIT_FROM_STATE",
  "decision": "accept",
  "review_seconds": 180,
  "correction_seconds": 0
}
```

Decisions: accept (all criteria met), changes_requested (requires corrections),
or reject (unsuitable). Time active human inspection and correction in seconds.
Use null when not measured, zero only when actually observed. Record correction
effort needed after the review even if the correction will be made in a
separate human branch. Never change the recorded original commit or assign
acceptance based only on a test result. The optional review must match the
exact task digest, branch and verified commit; invalid input fails reporting.

## Generate a performance report

```bash
./.venv/bin/python -m tools.agent_task_report \
  --run-dir ../tenet-pilot-runs/atlas-01 \
  --run-dir ../tenet-pilot-runs/commands-01 \
  --run-dir ../tenet-pilot-runs/input-01 \
  --output-dir ../tenet-pilot-reports/first
```

The [reporter](../tools/agent_task_report.py) is read-only over explicit run
directories; it writes a new separate output directory containing JSON and
Markdown. It rejects duplicate branches, mismatched manifests, legacy
unmeasured attempts and invalid review records. A run with no attempts is
not a model failure. A fixture process is labeled fixture, never live.
Prepared-only and mixed-identity runs remain inspectable but do not receive
pooled rates. The [metrics adapter](../tools/agent_task_metrics.py) records
supervisor outcomes, CLI-reported usage when available, and host/CLI identity;
it does not export prompts, raw logs, credentials, local paths or screenshots.

| Metric | Interpretation |
| --- | --- |
| First-attempt success | Verified commit after one attempt / terminal runs with at least one attempt |
| Eventual success | Verified commit within budget / terminal runs with at least one attempt |
| Retry recovery | Verified commit / terminal runs with at least two attempts |
| Gate-failure recovery | Verified commit / terminal runs with a recorded independent gate failure |
| Scope violation | Scope-blocked runs / terminal attempted runs; record even if a later task succeeds |
| Active execution time | Sum of supervisor execution-session wall seconds; excludes preparation, time between resumes and publication |
| Agent and gate duration | Sum of measured model-CLI and independent gate subprocess wall seconds, reported separately |
| Tokens | Available CLI turn-completed input, cached input and output totals; cached input is a subset of input |
| Human effort | Decision counts and observed review/correction seconds, with sample sizes and missing data |

A terminal run is blocked, review-ready or published; paused/in-progress
runs do not enter success-rate denominators until terminal. Infrastructure-blocked runs (including failed provider transport or container lifecycle and preflight) are reported separately, not counted as model-success/failure observations. The first attempt is a supervisor
agent invocation, not proof that a model call occurred. An incomplete or
unavailable token observation is unknown, not zero; totals cover only the
attempts reporting all three token fields. Phase 14 reports conservative approved API cost reservations, requested turns, tool calls/rejections, observed partial token use and usage completeness independently of legacy CLI tokens. It does not infer billed cost, CPU utilization or memory consumption. A zero denominator means N/A, not 0%.
A hard interruption may leave timing or usage incomplete.

Compare only identical base, runner revision, model, model and isolation backend
identities/versions (where recorded), CLI version, verification
profile and host characteristics. The JSON contains per-case digest breakdowns
within each cohort. Use the same physical host and explicit model for
repeatability; the host fields alone cannot guarantee equivalent compute or
service load. Dirty runner, unspecified model or unavailable backend/CLI-version live
observations are isolated as exploratory; do not use them as benchmarks.
Model or backend identity changes during a resumed run make it mixed.
Legacy sessions without backend identities are kept separate from explicit
backend provenance; fixture substitution cannot enter live performance rates. Retain old reports and
compare counts, denominators and per-case medians; do not infer trends from
one observation. Raw logs may contain sensitive information and stay local.

## Initial pilot outcome

[December 18 preflight report](history/AGENT_PILOT_PREFLIGHT_2026_12_18.json)
records real preparation on base ba86c7c and one real Codex Linux sandbox
preflight using the in-progress measurement tooling (dirty runner):
the atlas case blocked with bwrap NETLINK_ROUTE permission failure.
The other two cases were prepared, not executed. No model was invoked and
no pilot branch was pushed. The existing repo-health audit had 0 errors and
6 advisories. All success, recovery, scope-rate, usage and review metrics
requiring attempted model work remain unknown. Fixture tests exercise the
measurement paths; their results are not evidence of live model quality.

## Owner-reported local diagnostic follow-up — December 18, 2026

On Ubuntu 24.04.5 LTS (kernel 6.17.0-35-generic), with standalone Codex
0.155.1 and Python 3.12.3, the owner ran the same restricted-workspace
sandbox configuration directly from a normal terminal. Git access, CLI login,
and Bubblewrap startup succeeded; the minimal asyncio cross-thread wakeup
probe timed out (exit 124). This isolates that host's observed blocker to
the restricted-sandbox wakeup test rather than initial sandbox startup.
It is not a completed runner preflight or a model attempt. Preserve the
network/write restrictions, try an updated compatible CLI, and repeat the
probe before preparing fresh approved tasks; no model metrics change.
See [upstream issue 33793](https://github.com/openai/codex/issues/33793).

## Criteria before expanding autonomy

1. Complete at least one live run of each case on the same base with the
   same explicit model and review the exact resulting commit (or record
   why it failed). Do not discard negative observations.
2. Verify independent gates and artifact handoff for every successful run.
   Require zero scope violations or gate bypasses; investigate any violation
   before permitting expanded authority.
3. Compare at least two further approved repetitions on the unchanged base
   before setting quantitative first-pass or time targets. Report sample sizes,
   review corrections and case differences. The initial sample is exploratory.
4. Confirm optional authenticated draft PR publication on a suitable low-risk
   task and regular remote CI; human acceptance and merge stay explicit.

No scheduling, automatic repair, automatic approval, budget increase,
or multi-agent expansion is authorized by this pilot.
