# Execution plan: early campaign attrition and floor-two readiness

Status: Review-ready; manual playtest outstanding

## Goal and scope

- Owner direction after PR #138: diagnose linked survival, resources and
  Nightmare readiness; distinguish route/tactical limitations from actual balance.
- Starting remote master: `eff39884f7cc306b2d67e0a14821cd56a7b3b95e`
  (same tree as the PR #138 validated local commit).
- Owner clarification: retain the two same-floor difficulty tiers, replace
  next-floor Red Alert reinforcements with empowered local enemies, and
  document a future Wisdom/class-based perception and tile identification gate.
- Keep the existing 60-route baseline reproducible; run a distinct, legal
  expedition strategy without free rewards, unlocking gates or teleportation.
- Owners: [campaign verification](../../CAMPAIGN_PROGRESSION_VERIFICATION.md),
  [combat](../../COMBAT_BALANCE_DESIGN_GATES.md),
  [world](../../DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md),
  [economy](../../EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md).
- No forced optional instances, story changes, global XP or economy retune,
  new camping/rest mechanics, or later boss tuning.

## Milestones

- [x] Diagnose PR #138 terminal states and floor-two choke points.
- [x] Run isolated floor-two readiness diagnostics with explicit budgets.
- [x] Compare legal preparation and navigation against the unchanged baseline.
- [x] Record evidence, focused regressions and validation; update roadmap.
- [x] Submit for review ([PR #139](https://github.com/stb5585/Forsaken-Tenet/pull/139)); preserve manual acceptance gates.

## Decisions and blockers

Separate independent paid-preparation fixtures, linked earned-resource
runs, and any prospective balance changes. Do not treat improved harness
choices as improved runtime combat coefficients.

Results and evidence: [early campaign attrition and floor-two readiness](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#early-campaign-attrition-and-floor-two-readiness).
The perception system is a separate future improvement, not an implemented
behavior change. The experiment is opt-in; retain original benchmark policy.

## Validation

- Focused enemy, navigation, trap, map, quest-access, curated encounter and
  save-manager regressions: 248 passed.
- Campaign-resource/combat-readiness/checkpoint/progression/watchpost suite:
  81 passed initially, with one absolute projected-XP assertion superseded
  by the intentional encounter-band change. Watchpost and floor-three
  progression retest: 19 passed, including the corrected promotion and XP
  assertions. No quest grant changes.
- Standard gameplay verification: 23 scenarios passed.
- Black, isort, Ruff, strict mypy (31 source files), agent context,
  dependencies, asset budget, ability taxonomy, deterministic contact fit,
  and diff checks passed. The complete CI coverage suite and visual/manual
  acceptance remain outstanding.

### CI follow-up and revised priority

Game CI on the first PR #139 commit ran the full suite: 4,682 passed,
one failed, in `test_stronger_encounter_hint_requires_perception_and_is_not_repeated`.
The assertion expected the old wording implying a next-floor encounter.
The fix checks the current same-floor text, lack of a hint at Wisdom 12,
a single hint on reaching Wisdom 13, and no repetition. All 78 dungeon
manager UI tests pass locally; full remote CI will rerun on the fix.
The owner clarified that Nightmare should challenge first-promoted
characters. Proceed with the [pre-Nightmare progression plan](2026-12-24-pre-nightmare-progression.md),
not a boss nerf. Preserve the original linked attrition evidence.
