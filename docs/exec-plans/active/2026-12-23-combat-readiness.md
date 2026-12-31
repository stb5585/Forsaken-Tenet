# Execution plan: Floor-three/four combat readiness

Status: Review-ready; balance decision and continuous route verification pending

## Goal and scope

- Starting revision: PR #134 merged master `c87bf4341368b075e2b2365bad3bfca0db879b81`; local candidate tree `cadfaf1900fd63df5e3fae9243eb6bba921850cb` verified against the merged patch.
- Distinguish the earlier default-policy losses from actual encounter balance with legal preparation, authored quest rewards, class-appropriate actions, actual room semantics, and matched seeds. Preserve the six-profile reward projection and existing diagnostic policy.
- Correct demonstrated gameplay blockers, but keep encounter HP, damage, XP, gear prices, class rules, promotion gates, and story unchanged; numeric tuning requires reviewed evidence.
- Owners: [combat gates](../../COMBAT_BALANCE_DESIGN_GATES.md), [progression evidence](../../CAMPAIGN_PROGRESSION_VERIFICATION.md), [balance tooling](../../BALANCE_TOOLING.md).

## Milestones

- [x] Recheck previous evidence, authored encounters, and actual action availability.
- [x] Add narrowly scoped combat readiness comparisons, with reproducible seeds, actual quest rewards, gear choices, and successful or failed outcomes.
- [x] Verify combat blockers and regression tests; record results and residual risks.
- [ ] Submit the validated branch for review.

## Decisions and blockers

- Liora's scripted confrontation used a regular cave tile without setting combat state, which normally exposes no actions. Restore combat-state entry and share the existing surrender threshold with the opt-in authored probe; preserve Widow's Wail, quest and settlement.
- The assumed-success campaign projection is not a player inventory or continuous playthrough. Independent preparations use the same gross earned budget and one-time earned quest reward options at each checkpoint, not invented grants. Clearly distinguish those from any linked run.

## Verification

- 120 matched actual-room probes, with zero invalid intents and one cap;
  detailed results, purchase replay, and next design questions are in the
  [campaign readiness evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#authored-combat-readiness).
- Full partitioned test suite: 4,608 passing, 85.29% combined source
  coverage. Subsequent tactical guard and purchase-replay regressions
  were validated in the focused suite.
- All 14 workflow runtime scenarios and 32 extended gameplay cases passed.
- Black, isort, Ruff, context, dependency, documentation drift, asset
  budget, taxonomy, deterministic contact fit, strict mypy baseline,
  compileall and diff checks passed.
- Manual Liora interaction, equipment-protection and linked-route acceptance
  remain in [the playtest queue](../../playtest/CURRENT.md).

## Handoff

Compare results and diagnose remaining mandatory-encounter failures before numeric balance or additional world expansion.
