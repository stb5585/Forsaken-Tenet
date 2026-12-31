# Execution plan: Floor-two patrol watchpost

Status: Review-ready (manual acceptance outstanding)

## Goal and scope

- Add an optional, discrete watchpost reached near the northern floor-two arrival before Nightmare and Pseudodragon. Close the measured early floor-three exploration-route XP gap with authored content, not repeated random encounters or a new mandatory level gate.
- Preserve the relic sequence, Joffrey's later death, Liora's confrontation and recovery, existing rewards and save schema. No new art or audio; use the existing tiles, environments and enemies.
- Owners: [quest integration](../../QUEST_STORY_INTEGRATION_DESIGN.md), [world gates](../../DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md), [progression evidence](../../CAMPAIGN_PROGRESSION_VERIFICATION.md).
- Starting revision: PR #132 merged master `19c5699314b3c9196f7b8f06183c79058442f392` (verified tree `eea5f86954b7e6f17cef86e12f63fb8d9fe0b762`).

## Decisions and acceptance criteria

December 23, 2026: owner approved optional abandoned patrol watchpost, Sergeant Caedmon's investigation of blind obedience, approximately 11,200 XP and publication for review. Implementation choices: dedicated Tiled map at world location 10; walk-in alcove (0, 3, 2) with explicit two-way interaction; three connected chambers, original records, two fixed early-band encounters (Zombie and Twisted Dwarf), 11,200 one-time quest XP and 2,500 gold for flexible preparation. The watchpost does not imply a tenth dungeon floor. No special save fallback or new state key: location, visited/read and defeated flags and accepted quest stages use current persistence.

- [x] Offer the optional side quest on floor-two route access; allow independent discovery and later credit from actual visited record tiles.
- [x] Enter, explore, leave and re-enter through the real dungeon runtime; no forced detour, lockout, random encounter sweep or skipped campaign milestone.
- [x] Verify fixed encounter victory/recovery, stage transitions, quest turn-in exactly once, current save/reload and map topology.
- [x] Extend the progression report with an explicit watchpost route while retaining the original controls. Measure across all class paths and two seeds; no direct level grants.
- [x] Run CI formatting and applicable regression checks; record headless evidence separately from manual gameplay/visual acceptance.

## Verification

- All 4,581 collected tests passed in a five-partition rerun of the final candidate, with combined source coverage of 85.28% (80% gate). The partition-level coverage gates are intentionally assessed over the merged coverage data, not individual test groups.
- All 12 CI runtime smoke scenarios and all 30 extended gameplay verification cases passed, including the new watchpost entry/record/exit replay.
- Black, isort, Ruff, strict typing baseline, context/dependency boundaries, semantic documentation checks, asset budget, ability taxonomy, deterministic contact fit and compilation passed.
- Original 96 progression control rows reproduce PR #132's floor-arrival XP/levels exactly. All 48 expansion rows and 20 paired Stalker probes are recorded in the [progression evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#floor-two-watchpost-expansion). The fixed-room probes won 84/96 encounters; the representative Stalker probes improved from 3/10 to 6/10.
- Reviewers should still walk the actual area, assess presentation with reused art, and try a continuous fresh-character route. The independent combat probes and reward projection are not a proof that every class can clear the watchpost or finish the whole campaign. Packaged application and remote CI acceptance remain separate.

## Handoff

Review before merge; the next expansion targets a separate pacing gap. No existing reward rebalance or assumption that the watchpost guarantees combat readiness.
