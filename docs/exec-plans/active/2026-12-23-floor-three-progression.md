# Execution plan: Floor-three and first-promotion pacing

Status: Review-ready — Spring and approved Rootbound Grotto implemented and validated locally

## Goal and scope

- Starting revision: PR #133 merged master `a929e99419619c306eed55340f644d9ab1a97eab`; local watchpost candidate tree `5702afeb558ee824a449055a19372b4103f8a88d` checked against the merged patch.
- Recheck early floor-three encounters across all 24 advancement routes, compare existing exploration and watchpost routes, and account for previously omitted optional Spring and draft quests before the third-to-fourth-floor transition.
- Protect existing floor order, quest rewards, Joffrey's discovery, Liora's wail and recovery, Tavin's deception and save schema. Do not make first promotion a dungeon gate or assume a threshold establishes combat readiness.
- Owners: [progression evidence](../../CAMPAIGN_PROGRESSION_VERIFICATION.md), [quest integration](../../QUEST_STORY_INTEGRATION_DESIGN.md#world-expansion-at-leveling-choke-points--planned-content), [world gates](../../DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md).

## Milestones

- [x] Establish the floor-three/four baseline and quantify the original optional quest income, including service and key access.
- [x] Add a separate Spring reward projection and transition combat scope; preserve the existing controls. Enable opt-in credit from prior actual visits for the two existing location quests. Add runtime replay of the ordinary Spring door and water collection.
- [x] Implement the owner-approved optional Rootbound Grotto with a bounded nature investigation and one-time settlement.
- [x] Validate the final scope, update all owner documents, and prepare for human review (owner authorized pushing and opening the PR).

## Decisions and blockers

December 23, 2026: owner approved the optional Rootbound Grotto and granted ongoing permission to push branches/open PRs in this thread. The implemented nature/agency investigation uses the root-framed opening at (2,8,3), a dry basin and explicit persisted channel restoration, with 2,500 XP and two Great Health Potions. It is optional, has no additional combat or key requirement, reuses existing visual assets, and preserves the Spring lock and story critical path. The three existing quests already supply 9,450 XP and 3,500 gold plus two Great Mana Potions and three Elixirs, and produce first promotion in 46/48 watchpost+Spring projections before floor four. This shifts the main concern to combat readiness rather than large additional XP grants.

## Verification

- 96 complete Stalker probes, original floor arrival XP/levels unchanged versus PR #133 controls; 27/48 wins without watchpost, 31/48 with watchpost; one rejected Leg Sweep intent in the latter (missing target ID, not reproducible on a subsequent attempt).
- 48 Spring projections, 80 representative boss transition probes. See linked CSVs and reproduction commands in the progression evidence.
- Spring replay uses real dungeon navigation, the original locked door at (3,7,3), one Old Key, vial awarded by the actual quest acceptance, and repeat-safe filling at the Spring. It starts beside the locked door with prepared quest and key, not at character creation. Current save and turn-in regressions cover the existing quest behavior independently.
- Final existing-quest candidate: 4,588 tests passed in five partitions (root 885, core 1,965, integration 183, tools 386, UI 1,169); combined coverage 85.29% at the repository's 80% gate. 75 focused regressions passed. The first focused run caught a random Alert trap on the Spring replay route; the isolated fixture now clears trap placement on its five scripted tiles, preserving production trap behavior.
- All 13 standalone Game CI runtime replay scenarios and 31/31 extended gameplay verification cases passed. The Spring collection screenshot was inspected.
- Full-tree Black/isort, Ruff, strict mypy baseline, context/dependencies, semantic doc drift, asset budget, typed ability taxonomy, deterministic contact fit and compileall all passed. Remote CI and frozen distribution checks are not yet run for this local candidate.
- Final grotto candidate: 4,599 tests passed in five partitions (root 886, core 1,966, integration 190, tools 388, UI 1,169); combined coverage 85.27%. The first full run exposed a pre-existing negative-duration Sleep wakeup crash in Exploit Weakness; a narrow fix treats indefinite Sleep as waking on damage, with a deterministic regression. The initial doc-drift suite ran before updated scenario documentation was complete; the final committed rerun passed.
- All 14 standalone Game CI scenarios and 32/32 extended verification cases passed on the grotto candidate. The initial grotto replay return script incorrectly treated Down as backwards movement; corrected for the actual turn-around control. Dry/restored screenshots were inspected. All formatting and static gates passed, with formatting, architecture and docs checked again after the crash fix.
- 288 reward projections, including 192 prior control rows with identical floor-arrival XP/levels. 48/48 first promotions on the combined route; 46/48 Spring alone and 0/48 grotto alone or neither. 160 comparative transition probes (see evidence); no invalid intents/timeouts, but Cockatrice, Wendigo and Domingo remain unresolved under the default policy.
- Manual playthrough and class-aware tactics, earned equipment/consumables, full route, and final encounter evidence remain outstanding. Remote CI and packaged distribution smoke checks remain pending.

## Handoff

Reevaluate Cockatrice, Wendigo and Domingo with an appropriate tactical policy and actual resource/gear progression; do not infer impossibility from the independent default-policy trials. Measure subsequent campaign pacing and optional geography as separate design slices. The grotto/skip/existing quests/both comparison preserves all 192 previous control arrival level and XP pairs.
