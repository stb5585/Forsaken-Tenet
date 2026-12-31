# Mid-campaign encounter counterplay

Status: Implemented; review and manual acceptance pending

## Goal and scope

Continue from merged PR 149 (master `5d146a6`). Separate shared combat
correctness from authored ordinary floor-five enemy changes. Improve Brain
Gorger, Beholder and Lich counterplay rather than broadly nerfing enemy
statistics or changing progression. Keep the original review and prepared
policies, all four Funhouse tokens, optional challenge identity and
established progression benchmarks. Retain normal earned resources in
continuous comparisons; do not present rested, fixed-budget probes as
route survival.

## Milestones

- [x] Reproduce the exact historical merged-master control.
- [x] Fix positive Fear expiration in a separate commit, with a rested control.
- [x] Implement finite encounter-local control, shield, charged ray and recovery.
- [x] Exercise the focused ray in the real Pygame runtime and add regressions.
- [x] Supply matched rested and linked evidence, including a no-guard sensitivity probe.

## Decisions

Keep the original ability factories available for all other users. The
Beholder ray is dangerous even when guarded, single-attempt and interruptible.
Lich's desperation Desoul retains the ordinary death contest; unlike the
Beholder ray it is not telegraphed. Core skill-result normalization fixes a
reproduced dispatcher crash when a contextual ability returns a structured
result. No changes to routes, rewards, XP or equipment/decision policies.

## Verification and handoff

See [matched evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#mid-campaign-encounter-specific-counterplay)
and [design gates](../../COMBAT_BALANCE_DESIGN_GATES.md#ordinary-floor-five-counterplay).
All 39 extended gameplay scenarios pass. Manual player acceptance and Pygame Behemoth lethal-reaction parity remain
open. Retain the correlated Templar Fear-to-ray residual cases and Lycan rested
outliers for focused review; the ray has scheduled response opportunities,
but Fear can consume them. The next linked itinerary extension must distinguish second-promotion
readiness, Cambion access, remaining relics and ordinary ending; the proposed
empowered final at 90–95 is outside this work.
