# Execution plan: semantic documentation drift protection

Status: Completed in PR #105. Semantic documentation gate delivered.

## Goal and scope

Owner approved the next phase after PR #104. Extend the existing
[maintenance audit](../../REPOSITORY_MAINTENANCE.md) from local links and
release metadata to consequential current source-backed facts. Begin at
PR #104 merge revision `8d3622bf8de24a62aec73943809b9a1af4c2691d`.

- Verify runtime and campaign scenario inventories, replay limits, approved
  asset packaging and budget bounds, dialogue count/cap, qualified ordinary
  encounters, coverage floor and strict typing inventory.
- Reuse the per-PR/scheduled audit and autonomous verification path. No
  separate workflow, game initialization, generated rewrite, behavior
  change, approval expansion, budget change or inferred historical claims.
- Implementation: [focused check](../../../tools/check_doc_drift.py),
  [audit integration](../../../tools/repo_health.py),
  [regressions](../../../tests/tools/test_doc_drift.py).

## Milestones

- [x] Establish baseline: 0 errors, 3 existing advisories.
- [x] Implement the authority checks and document scope and extension.
- [x] Verify focused negative cases, existing audit and runtime tests.
- [x] Review diff and record verification; prepare PR for owner review.

## Decisions and blockers

Use explicit literal assignments and current owner declarations, rather than
natural-language inference, generated duplicates or whole-document hashes.
Expose replay and Vesperion limits through literal constants without changing
their values. A pre-semantic audit report has a different check inventory
and is deliberately not used to claim resolutions. Historical playtest
outcomes and design prose are not asserted by the static check.

## Verification

Environment: Python 3.12.16 in a fresh repository venv with pinned constraints.

- `python -m tools.check_doc_drift`: 30/30 registered claims pass.
- Focused suite (semantic check, health audit, runtime session, runtime art,
  context and task runner): 109 passed before final matcher hardening.
  Final focused semantic and audit rerun: 50 passed, including four additional
  negative cases for extra table rows and non-exact coverage arguments.
- Repository health audit before and after: 0 errors, 3 unchanged advisories
  (historical/optional tile source path and two existing source TODOs).
  Repeating an audit with a compatible prior report gives zero new/resolved
  findings and zero metric deltas. The old check inventory is incompatible,
  as intended.
- Black and isort checks, source Ruff, strict mypy baseline, agent context,
  architecture/dependency checks and diff whitespace check: pass.
- Full coverage-enabled suite: **4,169 passed, 84.80% source coverage**,
  with SDL dummy video/audio and the 80% floor. The full run was started
  before the final matcher hardening; the final 50-test focused rerun above
  covers those changes and four additional mutations.

## Handoff

Review the checked scope and CI before merging; additional claim families
should be justified by repeatable regressions, not broad prose matching.
