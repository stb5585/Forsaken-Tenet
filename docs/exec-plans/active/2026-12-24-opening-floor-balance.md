# Execution plan: opening-floor progression and combat balance

Status: Merged in PR #138. Hands-on opening-floor acceptance remains in the playtest queue.

## Scope

- Owner direction after PR #137: improve actual opening-floor progression and
  combat balance before returning to the later campaign resource screen.
- Starting master: `efa82c2f4b30f165342efdf6631a2808ab7a0fac` (same tree as
  the verified PR #137 head).
- Owners: [combat](../../COMBAT_BALANCE_DESIGN_GATES.md),
  [economy](../../EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md),
  [world](../../DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md),
  [quest access](../../QUEST_STORY_INTEGRATION_DESIGN.md), and
  [campaign verification](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#opening-floor-progression-and-combat-balance).
- No new mandatory side content, save migration, narrative changes, reward
  injection, shared weapon/skill coefficient changes, or later boss tuning.
  The opening floor's danger bands and their material-source access are
  intentionally reconciled; basic potion prices and availability are
  intentionally changed.

## Milestones

- [x] Reproduce the two opening boss barriers and regular encounter pressure
  with independent rested and continuous evidence.
- [x] Apply targeted entry XP, starter supplies/stock, early combat and first
  boss adjustments; preserve Barghest's endurance and transformations.
- [x] Correct the found simulator cancellation/encounter identity and existing
  milestone locker omissions without changing game turn rules.
- [x] Regenerate affected game catalog and ability artwork snapshots.
- [x] Record final linked outcomes and validation.
- [x] Prepare the branch for review; manual playtest remains outstanding.

## Evidence and handoff

Use the owner document and committed paired reports. Do not infer full
campaign viability from isolated victories, a resupplied fixture or the
small two-seed sample. The separate manual playtest queue retains the
character creation, opening shopping, guard, trap, transformed guardian,
and campaign checks.

The full test tree was exercised in five partitions (4,660 collected tests;
85% combined source coverage). Five initially failing inventory-contract
assertions were reconciled with the new typed skill and passed their focused
replays. Additional locker and runtime-combat regressions were run separately.
Black, isort, Ruff, strict typing, dependency and agent-context checks, asset
budget, contact fit and the complete 203-ability taxonomy passed. The
single-rat runtime replay initially exposed a seed-sensitive dependence on
enemy construction draws; its combat RNG is isolated after setup and the
real one-action victory regression passes. Manual play and remote CI remain
separate acceptance gates.
