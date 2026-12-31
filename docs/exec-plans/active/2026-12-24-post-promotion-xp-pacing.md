# Post-promotion XP curve and reward pacing

Status: Review-ready

## Goal and scope

PR 143 merged at `7ca52a5`. The owner approved the next phase of XP curve
revision and reward redistribution, with optional content gaining importance
at depth. Preserve levels 1–30 exactly, promotion gates at 30/60, the level
100 cap, stat and point growth, quest identities, rewards other than XP,
combat mechanics, and the complete mandatory narrative. No new content,
save migration, mandatory optional encounters or empowered finale in this slice.

## Implementation decisions

- Apply the staged marginal curve compared in PR 143: 35% for advances from
  levels 30–59, 75% from 60–79 and 100% thereafter. Round each increment
  after rounding the original requirement, preserving the original opening.
- Rebalance existing one-time quest settlements against the new curve.
  Reduce the six-relic settlement and outsized late rewards; allow
  exploration and optional settlements to provide a meaningful advantage.
- Compare explicitly assumed-success ordinary and optional routes (including
  optional Cambion/Merzhin ordering sensitivity), and rerun real linked
  routes without XP grants. Do not represent projected wins as combat evidence.

## Milestones

- [x] Review merged baseline, progression service, quest data and route tools.
- [x] Implement curve and one-time quest XP adjustments, with regressions.
- [x] Compare budgets, real linked runs and promotion gates.
- [x] Run local CI checks and update design/evidence; submit for human review.

## Verification and handoff

See [progression evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#post-promotion-xp-curve-and-reward-pacing).
The budget-only tool produced 384 early-boundary and 2,016 pacing rows
(all 24 Human routes × seeds 42 and 1337). Linked routes: 31, with 17
Iron Golem attempts, zero wins and no invalid intents.

- `python -m pytest tests/ -q --cov=src --cov-report=term-missing:skip-covered --cov-report=xml --cov-fail-under=80 -o faulthandler_timeout=45`
  in the pinned Python 3.12 virtualenv: 4,719 passed, two failed, 85.46%
  coverage. Resolved the generated quest CSV drift using
  `python tools/export_game_spreadsheets.py` and replaced the incomplete
  key-reward fixture with a real player and exact XP/inventory assertions.
  `python -m pytest tests/core/test_spreadsheet_exports.py tests/ui_pygame/test_quest_manager.py -q`:
  43 passed. No production code changed after the full suite; a complete
  post-fix run is left to GitHub CI.
- `python -m tools.gameplay_verification --profile extended --output-dir tmp/xp-pacing/extended`:
  34/34 passed, including real runtime and campaign checkpoints.
- Whole-source Black, isort, Ruff, strict mypy (31 files), context,
  dependencies, asset budget, taxonomy, deterministic contact, compileall
  passed. Repository health: 12/12 tests, zero audit errors, four existing
  advisories.
- `python tools/build_distribution.py --clean`: passed; frozen application
  startup smoke test outside checkout with dummy SDL passed.

New games recommended; no conversion path. Existing saves may contain XP
and quest definitions earned under the original scale. Later authored
expansion, Jester/Iron Golem combat counterplay, late route travel and
manual acceptance remain separate. See [playtest queue](../../playtest/CURRENT.md).
