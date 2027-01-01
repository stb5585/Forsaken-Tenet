# Execution plan: Gameplay expansion

Status: Active

Start from `8179675a` on `feat/gameplay-expansion`. Deliver a supporting
quest copy pass, an optional Polaris navigation quest, and a passive Red
Alert cue in separate commits. Preserve the current save schema and campaign
route. Hands-on acceptance is deferred at the owner's direction.

- [Quest and progression contract](../../QUEST_STORY_INTEGRATION_DESIGN.md)
- [Dungeon world and perception contract](../../DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md)
- [Manual queue](../../playtest/CURRENT.md)

## Verification

Run focused quest, save, and headless Pygame regressions followed by the
source checks and full coverage suite. Record results with the final slice.
