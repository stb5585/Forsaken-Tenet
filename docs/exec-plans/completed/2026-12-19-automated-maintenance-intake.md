# Execution plan: automated maintenance intake and triage

Status: Completed in PR #106. Maintenance intake workflow delivered.

## Goal and scope

Owner requested the next phase after PR #105 (merge
`00309a29bc4b2958216ee61ac19c2898ccc0ded3`). Intake should consume
repository-health evidence, classify and rank stable findings, expose current
and prior observations in human-readable and machine-readable review artifacts,
and integrate with recurring maintenance CI even when the audit fails.

- Preserve read-only per-run audit and workflow privileges; no issue creation,
  persistent task backlog, autonomous task selection/approval/execution,
  gameplay change, asset or budget change, or merge.
- Keep incomplete, dirty and incompatible evidence separate from comparable
  observations; never infer novelty or resolution from unusable evidence.
- Allow a human-confirmed, exact, unprotected documentation reference finding
  to produce an unapproved draft under the existing runner's task schema and
  limits; recheck a clean current master audit and reject other blockers.
- See [maintenance owner contract](../../REPOSITORY_MAINTENANCE.md),
  [task runner owner contract](../../AUTONOMOUS_TASK_EXECUTION.md),
  [intake tool](../../../tools/maintenance_intake.py),
  [workflow](../../../.github/workflows/repository-maintenance.yml),
  [regression tests](../../../tests/tools/test_maintenance_intake.py).

## Milestones

- [x] Establish merged baseline (0 errors, 3 existing advisories).
- [x] Implement triage, evidence validation, review routing and draft guardrails.
- [x] Verify real audit artifacts, workflow step, negative cases and static gates.
- [x] Review diff, record verification and prepare PR for human review.

## Decisions and blockers

Use current/previous snapshot evidence and stable finding identities rather than
automatically mutating GitHub issues or generating a second backlog. Persistent
advisories remain visible as watch items. Error triage never suppresses an
existing gate. A draft is available only after the human confirms a
documentation defect and the tool rechecks current clean local master; runner
preparation retains current-remote-master validation and explicit approval.

## Verification

Environment: Python 3.12.16, repository pinned venv; comparison base was
the merged PR #105 checkout.

- Focused suites:
  `./.venv/bin/python -m pytest tests/tools/test_maintenance_intake.py tests/tools/test_repo_health.py tests/tools/test_doc_drift.py tests/tools/test_agent_task.py -q`:
  **139 passed**, including 56 intake cases. The workflow tests execute the
  actual configured Bash step for master, PR and non-master dispatch
  contexts, plus a missing audit report. They do not invoke GitHub or write issues.
- Standalone intake with Python site packages disabled: pass.
- Clean baseline and candidate repository audits: 0 errors, 3 unchanged
  advisories. No previous evidence: 0 blocking, 3 review, 0 watch. Comparable
  clean candidate: 0 blocking, 0 review, 3 persistent watch items.
- End-to-end isolated local Git clone and bare-origin fixture of the candidate:
  insert one synthetic broken Markdown link on fixture master, audit exit 1,
  intake records 1 new blocker and 3 watch items; explicitly select that
  finding, draft and run `tools.agent_task validate` and `prepare`.
  Prepared state, correct finding/base, zero agent attempts, no publication.
  The initial unignored symlink fixture was correctly rejected as dirty.
  Fix the link in fixture master and rerun: 0 errors, 3 watch items, the
  prior ID absent. Attempting to draft from the old report fails after fixture
  master advances. No real project branch, remote or gameplay changed in
  this fixture.
- Black, isort, Ruff, strict mypy baseline, context/dependency, semantic
  claims (30/30), asset budget and diff whitespace: pass.
- Full coverage-enabled suite:
  `./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term-missing:skip-covered --cov-report=xml --cov-fail-under=80 -o faulthandler_timeout=45`
  with dummy SDL video/audio: **4,229 passed, 84.81% source coverage**.
  All final implementation changes were included in this run.

## Handoff

Inspect the review artifact from master and verify the local draft/prepare
handoff on a confirmed eligible finding. Review PR and remote CI before
merging. No actual agent attempts or publication of a drafted maintenance
task are part of this phase.
