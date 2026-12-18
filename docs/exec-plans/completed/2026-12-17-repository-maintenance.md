# Execution plan: continuous repository maintenance

Status: Completed; [PR #98](https://github.com/stb5585/Forsaken-Tenet/pull/98) merged.

## Goal and scope

Based on master `77d0455` following merged [PR #97](https://github.com/stb5585/Forsaken-Tenet/pull/97).
Automate recurring repository health observations and structured evidence
comparison so agents can prioritize real maintenance regressions instead of
indiscriminate cleanup. Preserve gameplay, save compatibility, releases,
assets, dependency policy, and human review authority.

## Milestones

- [x] Measure current repository checks, documentation references and review candidates.
- [x] Implement read-only static audit with explicit error/advisory policy, stable
  identities, artifacts, and prior report comparison.
- [x] Add scheduled, per-change, and manually dispatched GitHub workflow;
  preserve the existing Game CI checks.
- [x] Update context routing, quality evidence, lifecycle indexes and owner documentation.
- [x] Add focused regression tests.
- [x] Remote Game CI and Repository Maintenance passed; human acceptance confirmed by merge; archive plan.

## Decisions and evidence

See [maintenance contract](../../REPOSITORY_MAINTENANCE.md),
[implementation](../../../tools/repo_health.py), [check collectors](../../../tools/repo_health_checks.py),
and [workflow](../../../.github/workflows/repository-maintenance.yml).

Initial audit of the PR #97 baseline with audit code in the worktree:
0 mechanical errors, 6 advisory findings. All 116 Markdown documents and 625
simple local links were inspected; no missing links. Package 2.2.6 and save
schema 2 match the owner declarations. Dependency evidence remains 406 modules,
2,071 internal edges, 1,561 eager edges, zero eager cyclic edges and 2
all-scope components (189 and 2 modules).

The six advisory findings are:

- 3 literal paths absent from the tracked/nonignored inventory: optional
  dungeon source atlas directory, historical NPC-art archive directory, and
  intentionally ignored local documentation archive. Review these in context;
  absence is not proof of a defect.
- 2 explicit TODO markers in offhands and weapons. Inspect gameplay ownership
  and tests before any change.
- 3,098 bytes remaining in the existing asset budget; plan future assets with
  this measured headroom rather than expanding the gate automatically.

The two runtime modules with no incoming explicit runtime imports have verified
development tool/test consumers (ability-tree diagram and spreadsheet exports).
No module was labeled safe to delete. Existing cycle debt and ranked module
hotspots are metrics, not newly approved refactors.

The weekly GitHub workflow is read-only and also runs on PRs, master pushes,
and manual dispatch. It retains 30-day artifacts and attempts to compare
against the prior completed master report. Existing Game CI remains authoritative
for runtime tests and packaging. The initial run does not have a historical
master artifact. No automation creates repair PRs or issues; findings are
reviewed under the existing task and approval boundaries.

## Verification

- First measured audit: `./.venv/bin/python -m tools.repo_health --as-of 2026-12-17 --output-dir /tmp/tenet-repo-health-initial`
  reported 0 errors and 6 advisories.
- Final comparison: 118 Markdown documents, 644 local links; 0 mechanical
  errors, 0 new findings, 0 resolved findings and 6 persistent advisories.
- Full suite: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term:skip-covered --cov-fail-under=80 -o faulthandler_timeout=45`:
  4,092 passed with 84.82% source coverage (collected before adding the last
  three targeted maintenance tests).
- Final focused run: `./.venv/bin/python -m pytest tests/tools/test_repo_health.py tests/tools/test_agent_context.py tests/tools/test_dependencies.py tests/tools/test_asset_budget.py -q`:
  33 passed, including all 12 new maintenance tests (including the last three).
- Repository-wide Black, isort, Ruff, strict mypy baseline (25 source files),
  context/dependency gates, asset budget, ability taxonomy, deterministic contact
  fit, syntax compilation, YAML/shell syntax, and diff whitespace checks passed.
  The PR subsequently passed Game CI and Repository Maintenance on GitHub.

Manual scope: no gameplay or UI changes; no new game-play acceptance required.
Per-PR remote execution passed. Weekly scheduled execution remains to be observed under the maintenance contract.
