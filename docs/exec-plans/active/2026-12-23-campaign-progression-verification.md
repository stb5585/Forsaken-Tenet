# Execution plan: Campaign progression verification

Status: Review-ready

## Goal and scope

- Owner instruction: after PR #131, measure the feasibility of progressing a
  fresh character along the canonical start-to-finish campaign, including
  leveling, promotions, rewards, and combat readiness.
- Starting master: `342456d6ef6e633472e05c5a35e92a0ade709e61`;
  tree `27102ebba10f53b0ce41144139c16e17bd792b7d`. The local worktree
  reproduces the merged tree exactly (the GitHub merge patch applied to the
  preceding verified base produces the same tree).
- Owners: [campaign progression verification](../../CAMPAIGN_PROGRESSION_VERIFICATION.md),
  [checkpoint harness](../../CAMPAIGN_CHECKPOINT_HARNESS.md),
  [roadmap](../../DEVELOPMENT_ROADMAP.md), [quest/story integration](../../QUEST_STORY_INTEGRATION_DESIGN.md),
  [manual playtest queue](../../playtest/CURRENT.md).
- Protect the canonical fourth-floor Liora rescue, her damaging wail and
  Tavin's deceptive request; the story, maps, reward values, class abilities,
  combat coefficients and save format remain authored as before. Repair a
  proven crash if necessary to complete verification, without tuning mechanics.

## Milestones

- [x] Inspect the post-continuity campaign, floor encounter bands, experience
  curve, authored quest rewards and current promotion graph.
- [x] Establish two deterministic no-bounty projections using normal character
  creation and progression APIs, including protected narrative ordering and
  actual locker reward.
- [x] Cover every terminal class path at both unlock thresholds; isolate the
  genuine Sorcerer affinity requirement without granting it in the baseline.
- [x] Measure public shop availability and projected funds; exercise actual
  combat with independent budget-constrained probes, including Liminal echoes
  and the true-final encounter fixture.
- [x] Document measured arrival-level and XP gaps, the late second-promotion
  problem, and the boundary between automated evidence and a real playthrough.
- [x] Complete validation and prepare the authorized PR.

## Decisions and blockers

- Human is the common race control; no claim of all race/class combinations.
- Assumed-success budgets are not a traversed campaign. Combat outcomes remain
  independent, and losses do not become evidence that a real player won.
- The named route conservatively includes all four Golems as Polaris custodians;
  the fourth-floor Iron Golem is modeled after Domingo at the descent.
- Keep persistent kit progress, acquisition/consumption of quest reward choices,
  cumulative economic state, class-specific builds and actual linked survival
  as explicit outstanding playthrough evidence.
- The Thaumaturgist combat probe exposed a classless combatant crash in the data
  driven missile family. Guard the Wizard/Crusader class-condition checks
  without affecting their mechanics; cover both classless caster and target.
- No new maps or balance changes are part of this verification phase; a
  content/reward pacing proposal needs owner review first.

## Verification

See the [initial results and reproducible commands](../../CAMPAIGN_PROGRESSION_VERIFICATION.md).
The 96 reward projections and 48 threshold probes completed across both seeds.
All 30 focused progression regressions and the real Magic Missile family
regressions passed, using Python 3.12.16 and the pinned project environment.
The 24-path combat matrix completed all 456 probes with 69 wins, 62 turn
limits and zero rejected intents after the local duplicate-helper policy
correction. Full suite on the initial candidate: 4,568 passed (85.27%
coverage). Final affected suite: 891 passed; existing extended verification
29/29. No numeric balance rules changed. Black, isort, Ruff, strict typing,
context, dependency and semantic-doc checks passed. Full exact-candidate
suite remains the PR CI gate.

## Handoff

Run the fresh-game manual route with the measured progression data in view.
Prioritize early floor 3 and late floor 6 readiness and propose coherent
worldbuilding/quest expansion or redistributed rewards, rather than tuning
before the gaps have been reproduced in actual linked combat. Retain the
entire Joffrey/Liora/Tavin sequence. Do not call the campaign complete based on
these projections alone.
