# Execution plan: Phase 10 independent agent review

Status: Review-ready

## Goal and scope

- Establish independent semantic review of mechanically verified autonomous
  tasks, after PR #107 (base `a4f0aa727c263fd561b2c9fcf8a7e41950cb9485`).
- Bind review to exact candidate commit, approved scope and verification
  evidence; require explicit criterion assessment and actionable findings.
- Preserve human task approval, correction, publication and merge authority;
  do not change gameplay, verification gates, or sandbox protections.
- See the [review contract](../../INDEPENDENT_AGENT_REVIEW.md),
  [autonomous task execution](../../AUTONOMOUS_TASK_EXECUTION.md),
  [implementation](../../../tools/agent_review.py), and
  [regression tests](../../../tests/tools/test_agent_review.py).

## Milestones

- [x] Inspect implementation and mechanical verification boundaries.
- [x] Prepare a digest-bound evidence packet and strict reviewer response contract.
- [x] Add separately bounded read-only Codex invocation and external import.
- [x] Record verdict, correction handoff, and optional live-review publication guard.
- [x] Protect reviewer infrastructure from autonomous edits.
- [ ] Complete live pilot and human comparison after sandbox recovery.

## Decisions and blockers

- The runner is local and opt-in. No scheduled model calls, new hosted
  credentials, automatic task revisions, automatic publication, or merge.
- Reviewer retries address failed/malformed responses, not code corrections:
  corrections require a new human-approved implementation task with new
  verification. Imported external or simulated outcomes cannot satisfy the
  live-review publication guard.
- Context and reports are bounded; no claim of complete semantic, visual,
  hardware or AI-independence attestation. Packet/review state is trusted
  local evidence, not cryptographically signed.
- The Codex sandbox remains an operational blocker; no safety bypass.

## Verification

Verification is recorded below on the feature worktree with pinned Python
3.12.16. Tests simulate model invocations, not live reviewer effectiveness.

- `./.venv/bin/python -m pytest -q tests/tools/test_agent_review.py tests/tools/test_agent_task.py tests/tools/test_agent_context.py tests/tools/test_doc_drift.py`:
  **105 passed** (24.82 seconds), including 26 new review cases.
- Full source-coverage regression command from Game CI: **4,274 passed**
  in 323.26 seconds, 84.79% source coverage (80% threshold met). Collection
  preceded the final eight review cases and the final supervisor changes;
  the final focused run above covers those additions. Hosted CI will run
  the complete final revision.
- Repository-wide Black and isort, Ruff source and focused review checks,
  agent context navigation, dependency enforcement, all 30 semantic drift
  claims, asset budget, ability taxonomy, contact fit, strict mypy (25 files)
  and diff whitespace checks passed.
- Local CLI probe (`codex sandbox --permission-profile :read-only`,
  CLI 0.172.0-alpha.2): bubblewrap rejected creation of the loopback
  NETLINK_ROUTE socket. No live reviewer was started. This is a separate
  environment observation, not evidence that the user's CLI failure has
  been diagnosed or fixed.

## Handoff

Review and merge the infrastructure PR, then exercise live review on the
operational pilot cases after a supported pairing passes preflight. The
[Phase 11 continuation plan](2026-12-19-agent-backend-decoupling.md) defines
separate adapter interfaces and the next isolation work. Compare reviewer findings
with human evaluation before broadening autonomy or requiring the review.
