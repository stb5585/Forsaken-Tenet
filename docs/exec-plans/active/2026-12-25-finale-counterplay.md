# Execution plan: Infinitas, Reflection and ordinary finale counterplay

Status: Review-ready; full CI and manual acceptance pending.

## Goal and scope

Starting revision: PR 153 merge `500a2a542f9d19001efe18980bc17e3ae215e3d9`.
Branch: `balance/finale-counterplay`. Continue earned combat verification
through Infinitas, Reflection, ordinary Vesperion and the epilogue.

Preserve earlier encounter identities, level/promotion curve, optional
routes, Golem key recovery, four-token Funhouse, Guardian settlement,
no-reward trial semantics, false final threshold and six counters.
No empowered finale or new quest rewards.

## Milestones

- [x] Establish matched stage-80 independent rested baseline.
- [x] Implement Infinitas endurance loop and mirrored Reflection response.
- [x] Establish true-final pressure issue; implement phase-local bounded Fate
  and recovery windows, re-enable standard defensive/class actions.
- [x] Exercise active-turn scheduling, retry, save/load and epilogue recovery.
- [x] Complete matched earned-resource route comparison and report.
- [x] Record local validation, CI limitation and manual evidence requirements.

## Decisions

See [combat gates](../../COMBAT_BALANCE_DESIGN_GATES.md) and
[story gates](../../STORY_AND_ENDGAME_DESIGN.md). The mirrored profile and
three health bands remain distinct; no global coefficient changes.
The epilogue is presentation after earned victory, not another fight.
A missing choice in a confirmed victory save can resume via the final chamber.

## Verification

Use `tools.campaign_endgame_benchmarks --finale` on the same baseline and
candidate staged builds, and `tools.late_boss_readiness --mode linked`
for the 22-route prefix controls. The narrower
`--finale-subset` reruns the eight prior Liminal arrivals with full original
progression and original receipt IDs. Record matched entry snapshots and
settlement, not only kill counts.

Results: 60 matched rested pairs; Infinitas 20/20 vs 1/20, Reflection
20/20 vs 0/20, ordinary Vesperion 16/20 vs 0/20 (four Sorcerer timeouts).
The full intermediate 22-route comparison preserves 14 upstream failures
and all eight Liminal arrivals, now eight endings. The final candidate's
eight targeted linked routes all complete the epilogue and serializer
round-trip, levels 80–81, zero invalid intents. See
[matched evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#infinitas-reflection-and-ordinary-finale-counterplay-post-pr-153).

Validation: 344 focused tests on the final combat/story/UI candidate,
including eight dual-renderer phase-label cases and three epilogue
recovery/save choices. All 23 existing runtime smoke scenarios passed.
Black, isort, Ruff, dependency inventory, agent context, asset budget,
taxonomy, deterministic contact fit, strict mypy, compileall and catalog
export passed; only the expected Reflection/Vesperion catalog rows
changed. No new art or shared ability definition.

The full local CI coverage run collected 4,864 tests but exited 139
(segmentation fault, after a faulthandler timeout in the existing
enemy-catalog pressure test) at 36% while multiple full-route simulations
were running. The isolated enemy-catalog test group then passed all 37
tests; the isolated coverage invocation does not satisfy the repository-wide
80% coverage gate. Do not claim a full coverage pass; GitHub CI must run
on the final candidate. No coverage threshold or test timeout was relaxed.

## Handoff

Keep the Sorcerer/Wizard readiness gap, full 88-route coverage,
optional Cambion/Chalice design and Behemoth runtime parity separate.
See [manual queue](../../playtest/CURRENT.md).
