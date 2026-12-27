# Execution plan: Persistent curse and class encounter counterplay

Status: Implementation, matched verification and review.

## Scope

Start from merged PR #162 master `995f53819a870b708f40cd3274ab24f519114941`.
Keep the XP curve, promotion gates, elemental weapon split, named boss
patterns, key recovery, optional encounters and Funhouse tokens intact.
Evaluate existing curse counterplay and two ordinary encounters separately
from broad class or resource changes.

- [x] Reproduce the five earlier stops on the merged control.
- [x] Persist the exploration fraction of Polydipsia's clock, expose existing
  counterplay, and exercise the same Church service in game and verification.
- [x] Compare encounter-specific offensive openings against prior policy;
  constrain Antlion's repeat Double Strike after the policy-only comparison.
- [x] Verify save/load, actual town cure, AI reset and class-scoped readiness.
- [x] Complete the matched 32-case cohort, report changes and remaining stops.
- [x] Complete runtime/extended verification, static CI gates and exports.
- [ ] Record full source-coverage and hosted CI completion.

No new currency, items, XP, or supplies are granted. Retreats follow actual
travel, can exhaust the existing retreat cap or result in defeat, and only
perform an explicit Church cure when a living visitor reaches town.
The tactical policy is a diagnostic for these two ordinary encounters, not
an automation feature in the production game or a universal class build.

See [campaign evidence](../../CAMPAIGN_PROGRESSION_VERIFICATION.md) and the
[manual queue](../../playtest/CURRENT.md) for acceptance checkpoints.

The final matched cohort improved from five to eight endings. All four former
Antlion and all three former Shadow Serpent stops cleared, as did the two
reproduced persistent-curse stops. Four routes newly completed, while case 11
lost its previous ending (isolated to the Antlion runtime change's downstream
trajectory); case 18 deteriorated with the policy-only intervention as well.
Retain those regressions and the new Basilisk, Beholder and Iron Golem
clusters for the next phase. All 32 linked and 498 copied receipts have zero
invalid intents. The 23 runtime, 41 extended, 194 focused and three catalog
checks passed, and regeneration produced no tracked catalog/asset changes.
The full coverage suite is running; no hosted result is assumed.
