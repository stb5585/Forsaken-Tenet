# Execution plan: agent operational validation and performance measurement

Status: Instrumentation and pilot preparation complete; [Phase 15 study](2026-12-19-agent-pilot-comparison.md) ready for owner-run trials. Live model evidence remains pending.

## Goal and scope

After merged [PR #99](https://github.com/stb5585/Forsaken-Tenet/pull/99),
measure the bounded execution loop end-to-end where supported. Provide
repeatable cases, distinct environment/fixture/model evidence, explicit
denominators, token and timing observations, and commit-bound human review.
No gameplay approval, unattended scheduling, new dependencies or expanded
agent authority.

## Milestones

- [x] Inspect current master and baseline repository-health report.
- [x] Add supervisor session/attempt observations and classified outcomes.
- [x] Add explicit read-only run performance report and review record contract.
- [x] Define three actual small pilot task manifests with existing verification.
- [x] Validate and prepare all three tasks against current master; attempt the
  first real sandbox preflight and retain its observed result.
- [x] Exercise report denominators, retries, scope block, missing usage,
  evidence grouping, legacy/mixed runs and exact-commit review with tests.
- [ ] Complete real pilot cases on a sandbox-capable host and record model,
  timing, quality, recovery and review evidence.
- [ ] Confirm real authenticated optional draft PR handoff and remote CI.
- [ ] Review evidence and decide whether further autonomy is warranted.

## Decisions and evidence

See the [pilot protocol](../../AGENT_OPERATIONAL_VALIDATION.md),
[reporter](../../../tools/agent_task_report.py),
[metrics adapter](../../../tools/agent_task_metrics.py) and
[preflight report](../../history/AGENT_PILOT_PREFLIGHT_2026_12_18.json).

Clean master ba86c7c704447fa0258a36e328106f49acfaafc1: health 0 errors and
6 advisories. All three manifests validated and were prepared in real Git
worktrees at that exact base. No pilot commit or remote branch was created.
The atlas maintenance task had an actual runner preflight attempt: CLI
0.172.0-alpha.2, Linux x86_64, Python 3.12.16; preflight failed in 0.1s
with bwrap NETLINK_ROUTE permission failure (0.635s supervisor session).
The measurement runner was dirty/in development, so the observation is
exploratory. No model invocation or independent task verification began.
The two other prepared cases were deliberately not executed after that
environmental block. Model success, resource usage, retry recovery and human
review effort cannot yet be measured. Preserve the report's zero denominators
and unknown values rather than assigning zero-percent performance.

The tool is intended for cooperative reviewed development. It reports
CLI tokens, not billing or compute utilization; human review remains
separately recorded. Dirty/unknown-model live runs are isolated; fixture
results and mixed resume identities do not enter live performance rates.

The continuation program now separates model execution from isolation; see
[Phase 11](2026-12-19-agent-backend-decoupling.md) and the roadmap phases 12–15.
The Ubuntu restricted asyncio probe also failed (see operational contract).
Pilot acceptance is deferred until a supported pairing passes its probes.

## Verification

- Original runner suite plus reporting tests covering real Git fixtures and
  simulated execution outcomes: 31 passed (11 added tests).
- Final focused runner, context and maintenance suites: 51 passed.
- Initial full headless suite: 4,124 passed, one failure, 84.79% source
  coverage (80% required). The real audit-comparison test observed plan
  documentation being edited between its two scans; after stabilizing
  documentation it passed in the final focused run. A clean full rerun on the
  PR revision remains for Game CI.
- Black, isort, source/new-tool Ruff, strict mypy (25 files), context,
  dependency enforcement, asset budget, ability taxonomy, contact fit and
  diff checks passed. Final health comparison at the current date: 0
  errors, 6 persistent advisories, no new or resolved findings.
- Live pilot's preparation and fail-closed preflight were measured as above.
- No player-facing changes in this PR; manual acceptance is a real pilot run,
  not a gameplay playtest.

## December 24 pilot candidate reconciliation

The owner requested a review and integration of the changes retained in pilot
branches. The command-serialization candidate `1b40039d` already reached master
through PR #118. The atlas candidates `b53541b2`, `ada71f82`, and `da41ac7a`
were overlapping documentation variants. Their useful source-input and migration
clarifications were reconciled against the current builder and its non-runtime
`unused_assets` paths. The input candidate `c4bf21de` now rejects malformed
non-integer keydown payloads and retains the normal key bindings and debug gate.
The earlier pilot review abstention and its replay-traceability limitation remain
part of the original evidence; this reconciliation does not change that verdict.
The original worktrees were absent but their Git commits were available.

- `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy FORSAKEN_TENET_DATA_DIR=/tmp/forsaken-pilot-reconcile-20261224 ./.venv/bin/python -m pytest tests/ui_pygame/test_input_adapter.py tests/ui_common/test_input.py tests/tools/test_dungeon_asset_sources.py -q --no-cov`: 10 passed.
- `./.venv/bin/python -m tools.runtime_session --scenario dungeon --seed 42 --output-dir /tmp/forsaken-pilot-dungeon-20261224`: passed on dirty `91d31af4`; inspected `turned.png` and the report records the turn to south and map opening. This headless replay does not replace hardware playtesting.
- `./.venv/bin/python -m ruff check src`, `./.venv/bin/python -m isort --check-only src tests tools game_pygame.py`, `./.venv/bin/python tools/check_dependencies.py`, and `./.venv/bin/python tools/check_agent_context.py` passed.
