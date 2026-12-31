# Middle-floor optional expansion

Status: Review-ready

## Scope

PR 144 established the post-promotion curve and reward scale. The owner
approved the Hollow Conservatory on floor three and Silent Foundry on
floor four. Add authored, skippable detours with distinct history and
local encounters. Provide an alternative to Jester XP without changing
the existing campaign gates, bosses, promotion requirements or XP curve.

## Milestones

- [x] Establish entrances, paired return, new Tiled maps and parent depth.
- [x] Implement ordered persistent evidence, local guard rooms and explicit
  release, town offers and one-time settlement; reuse existing art.
- [x] Extend linked resource policies and assumed-success budget; compare
  30 routes and 576 budget rows against the preceding pacing baseline.
- [x] Add topology, persistence, reward, interaction and runtime regressions.
- [ ] Human acceptance and subsequent encounter-specific tuning.

See [progression results](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#middle-floor-optional-expansion),
[world design](../../DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md#hollow-conservatory)
and [manual checks](../../playtest/CURRENT.md#middle-floor-optional-expansion-acceptance).

## Local evidence

- 30 linked runs, 41,371 matched consecutive ledger snapshots, zero invalid
  intents, nine Iron Golem victories and three Domingo itinerary completions.
- 12/12 new middle-instance regressions and 36/36 extended gameplay
  replays passed. Runtime scripts use literal operations for the semantic
  audit's static reader.
- Whole-source Black, isort, Ruff, strict mypy (31 files), agent context,
  dependencies, asset budget, ability taxonomy, deterministic contact and
  compileall passed. Semantic documentation: 30/30, repository health:
  zero errors with the four pre-existing advisories.
- Frozen distribution build and startup smoke test outside the checkout
  passed. The packaged maps reuse existing artwork; no new asset payload.
