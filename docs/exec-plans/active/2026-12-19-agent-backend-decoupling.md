# Execution plan: Phase 11 backend decoupling

Status: Merged (PR #109); live isolation acceptance remains a Phase 12 gate.

## Goal and scope

Starting revision: `b699fe31766010192b1aad7b000be41ef1533bc0` (PR #108).
The owner approved Phase 11 to decouple model invocation from deterministic
execution isolation while retaining Codex as the only supported live pairing.
The manifest schema, supervisor limits, independent fixed gates, review
digest/response contract, and human approval/publication/correction/merge
boundaries must remain unchanged.

See [execution contract](../../AUTONOMOUS_TASK_EXECUTION.md#backend-boundaries-phase-11),
[roadmap](../../DEVELOPMENT_ROADMAP.md#agentic-development-continuation),
[backend interfaces](../../../tools/agent_task_backends.py),
[Codex adapters](../../../tools/agent_task_codex.py) and
[substitution fixtures](../../../tests/tools/test_agent_task_backends.py).

## Milestones

- [x] Inspect merged implementation and review contracts.
- [x] Separate the trusted model and isolation interfaces; retain CLI defaults.
- [x] Bind backend identity in session, report cohort and independent-review
  evidence while preserving v1 historical records.
- [x] Exercise substitution, retry, scope guard, preflight denial, evidence
  classification, exact commit review and infrastructure path protections.
- [x] Human reviewed and merged PR #109 before moving to Phase 12.

## Decisions and blockers

- This is a seam for later provider/isolation implementations, not an alternate
  execution environment. The trusted programmatic fixture injection path is
  not available to task manifests, CLI users or models; fixture evidence cannot
  satisfy the live-review guard. No paid model or new credentials.
- The Codex model itself still needs its CLI sandbox. The paired non-model
  adapter uses the existing sandbox settings for probes and verification.
  No unrestricted execution or fallback. The prior NETLINK_ROUTE and asyncio
  probe failures remain unresolved. No live model invocation is attempted.
- Backend identities are additive records, not cryptographic attestations or
  proof of isolation. Existing packets without implementation provenance
  retain their exact legacy digest; reports do not pool unknown and explicit
  backend identities.

## Verification

Python 3.12.16, repository virtual environment with CI constraints installed
(system site packages visible). Executed locally on the feature worktree:

- `./.venv/bin/python -m pytest -q tests/tools/test_agent_task_backends.py tests/tools/test_agent_task.py tests/tools/test_agent_review.py tests/tools/test_agent_context.py tests/tools/test_doc_drift.py`:
  **116 passed** on final implementation, including 11 new backend cases.
- `./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term-missing:skip-covered --cov-fail-under=80 -o faulthandler_timeout=45`:
  **4,292 passed** in 303.08 seconds, **84.80%** source coverage. Collection
  preceded the final non-mixing guard and two additional focused tests; the
  final focused run covers them. Hosted CI must rerun the final full revision.
- `./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir /tmp/tenet-phase11-gates/gameplay-extended`:
  **25 passed**, including keyed-door and paired combat. Standalone verification
  did not invoke any model or Codex sandbox.
- Repository-wide Black/isort, source Ruff, focused adapter Ruff, strict mypy
  baseline (25 files), agent context, dependencies, all semantic drift
  claims, asset budget, ability taxonomy, deterministic contact fit, compileall
  and diff whitespace checks passed. Repository health: 0 errors, 3 advisories
  (existing atlas optional-path and two unrelated source TODO observations).

Fixture results are not live evidence. No live agent invocation or replacement
isolation validation was attempted.

## Handoff

After Phase 11 CI and human acceptance, implement Phase 12 independent isolation.
Evaluate rootless containers or disposable VMs, pinned reproducibility,
isolated repository/Git metadata, filesystem/network/process/resource controls,
credential separation and independent preflight probes including asyncio.
Do not enable a new live model backend before isolation validation. Then
follow phases 13–15 in the roadmap (paid live model calls need explicit approval).
