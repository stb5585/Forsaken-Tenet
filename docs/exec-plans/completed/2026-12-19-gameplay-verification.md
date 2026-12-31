# Execution plan: expand independent gameplay verification

Status: Completed in PR #107. Standalone verification matrix delivered.

## Goal and scope

- Expand existing automated gameplay coverage following merged PR #106 (base `5d50fb5`).
- Run repeatable, model-free gameplay verification from a pinned Python
  checkout and recurring read-only GitHub Actions, independently of the
  currently blocked Codex sandbox.
- Own coverage in [campaign checkpoints](../../CAMPAIGN_CHECKPOINT_HARNESS.md),
  [runtime inspection](../../RUNTIME_INSPECTION_HARNESS.md), and
  [standalone verification](../../GAMEPLAY_VERIFICATION.md).
- Preserve gameplay rules, save schema, authored content, existing CI gates,
  sandbox restrictions, and manual playtest acceptance.

## Milestones

- [x] Inspect existing tools and identify uncovered representative scenarios.
- [x] Exercise all five base class lineages, last-key interaction and paired target selection.
- [x] Add isolated fixed-profile suite, incremental evidence, timeouts and recurring CI.
- [x] Validate code, documentation and full regression suite.
- [x] Review the diff and prepare PR for owner acceptance.

## Decisions and blockers

- Existing default fixtures used Warrior-specific starting attributes; new
  promotion routes use authored race and class starting attributes. The
  Mage route is Spellblade → Knight Enchanter: Wizard paths have affinity
  prerequisites and Warlock requires familiar choice. Do not manufacture
  those prerequisites or bypass progression checks for this slice.
- The runtime pair has one HP per target to isolate routing from balance.
  Last-key cancellation and confirmation use the actual authored door.
- The extended matrix repeats campaign cases at two fixed seeds and uses the
  verified runtime seed. No Codex pilot is launched and no sandbox changes.
- Ordinary PR CI retains existing runtime and campaign tests; a separate
  weekly/manual extended workflow generates isolated aggregate evidence.

## Verification

Measured December 19, 2026, on the feature worktree based on PR #106 merge
`5d50fb58ce471ede90d97f1c107118126a3181e1` (Linux, Python 3.12.16, pinned
project environment; modified worktree, not a claim about clean master):

- `./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir /tmp/tenet-verification-final-1797687155`:
  **25/25 cases passed**, 50 campaign disk checkpoints and 82 completed SDL
  steps in 36.067 seconds. The temporary report and case evidence were
  retained during the development run, not committed.
- `./.venv/bin/python -m pytest tests/tools/test_gameplay_verification.py tests/tools/test_runtime_session.py tests/integration/test_campaign_checkpoints.py -q`:
  **59 passed** in 20.12 seconds on the final implementation.
- `./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term-missing:skip-covered --cov-report=xml --cov-fail-under=80 -o faulthandler_timeout=45`:
  **4,249 passed**, 84.79% source coverage (301.21 seconds). The full run
  collected before seven final evidence-validation tests were added; the
  final focused run above includes those seven and the tightened supervisor.
- Black, isort, Ruff, context check, dependency gate, 30/30 semantic claims,
  asset budget, typed ability taxonomy, deterministic contact fit, strict
  mypy (25 files), syntax compilation and diff whitespace checks passed.
- The new Actions workflow was checked by regression tests and the exact
  extended command ran locally. The hosted schedule/artifact execution has
  not yet run; verify it after merge via manual dispatch.

## Handoff

Review the PR and run extended Actions after merge. Manual gameplay and visual
acceptance remain open; a CI pass does not satisfy those acceptance criteria.
