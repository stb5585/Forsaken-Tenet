# Execution plan: Earned-resource continuity, Wizard progression and Cambion

Status: Implementation and full campaign verification complete; human review and hosted CI pending. Base: PR 156 merge `409bab86966ae33eb4aa95ebdd4098a227a5f113`.

## Goal and scope

- Reproduce resource starvation on the mandatory Nightmare return, floor-three
  War Turtle, and late Behemoth/Basilisk segments. Distinguish a tactical or
  itinerary failure from a runtime balance defect.
- Improve bounded legal recovery, shop use, and pre-step key budgeting without
  granting resources or changing the existing level/promotion benchmarks.
- Exercise real Sorcerer affinity growth, existing ability-tree prerequisites,
  and earned second promotion; no direct affinity credit in linked runs.
- Retain all original comparison cohorts, PR 156 Nightmare policy, and optional
  content identities. Run the new full 88-ending cohort and independent
  optional Cambion access through the real quest, terminal and Merzhin.
- Compare Merzhin at level 60 in a separately labelled staged benchmark, not
  as earned-route evidence.

## Milestones

- [x] Trace relevant actual failures and legal recovery/progression pathways.
- [x] Reject the broad initial early-potion stock experiment after Nightmare
  regressions; implement a bounded explicit return reserve.
- [x] Complete and document full linked and optional results; identify any
  remaining balance/design decisions and validate affected gates.
- [x] Review the implementation and prepare for human review.

## Results

- Ordinary matched 88: 33 endings (20 baseline), 63 real second promotions
  (43 baseline), 88 Nightmare victories and zero invalid intents. Two prior
  endings regress under the new opt-in policy; all 33 Liminal arrivals finish.
- Optional 13: 5 persisted settlements (4 initial controls); all seven
  affected rechecks match the pre-intervention snapshot and solve the terminal.
- Staged level-60 Merzhin: 10/20 candidate victories versus 2/20 controls;
  no Wizard or Beast Master wins at the intended level.
- Remaining: class/gear readiness, earned attrition, optional key access,
  post-terminal Cambion survival, and human playtest acceptance.

Owner documents: [campaign verification](../../CAMPAIGN_PROGRESSION_VERIFICATION.md),
[balance tooling](../../BALANCE_TOOLING.md), [combat design gates](../../COMBAT_BALANCE_DESIGN_GATES.md).

## Validation

- Focused campaign/endgame/readiness/resources: 78 tests passed; later
  scoped Cambion/resupply/control/report regressions also passed.
- Focused Merzhin and existing disintegration counterplay: 19 passed.
- All 23 CI real-runtime scenarios passed with dummy SDL and disposable data.
- Agent context, dependency boundaries, Black, isort, source Ruff, asset
  budget, typed ability taxonomy, deterministic contact fit, strict mypy
  baseline (31 files), compileall and git whitespace checks passed.
- The full source-coverage suite was launched with the CI 80% gate and
  diagnostic timeout while the long route matrices were running. Hosted
  CI and human review remain required.
