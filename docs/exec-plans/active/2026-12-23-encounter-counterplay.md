# Execution plan: Required encounter balance and counterplay

Status: Review-ready; linked-route and manual acceptance pending

## Scope and acceptance

PR #135 was merged into master at `f98e4b2330bf48162119a2df0b7d6943ea4e420e`.
The user approved the next encounter-specific balance/counterplay slice based
on the readiness report. The local candidate tree from PR #135 is
`97fcfea4d06718cbe4d85091f68d25bb7b9dd541`.

- Prioritize required Wendigo and Domingo; evaluate optional Cockatrice
  separately. Preserve Liora, relic/quest/reward gates, world topology, and
  shared player ability/item coefficients.
- Establish readable defensive windows, reduce repeated oppressive control
  and healing, and make preparation accessible without requiring optional zones.
- Compare matched, legal actual-room probes against PR #135; run an
  additional skip-expansion profile, validate retry/charge lifecycle and
  guard behavior in the real engine, and document residual risk.
- Do not claim a linked playthrough or optimize against the selected seeds
  alone. Manual acceptance and later campaign progression remain gated.

## Milestones

- [x] Analyze PR #135 outcomes, enemy actions, offhand procs, spell and charge rules.
- [x] Implement encounter-local adjustments and counterplay.
- [x] Validate matched and alternate-route combat evidence and all CI gates.
- [ ] Submit reviewed candidate to master via pull request.

## Design notes

Wendigo's Demon Claw II silently invokes Desoul on its special attack;
remove the unintended instant-death channel from this required fight
without changing the weapon globally. Bound regeneration and control and
retain Fire weakness/Ice and Poison immunities. Domingo's four-projectile
Photon Sphere can recur immediately through Doublecast; replace its
direct encounter action with a two-opportunity charged, guardable version,
retain ordinary offensive magic and finite mana/shield pressure, and
make the warning explicit. Cockatrice's gaze can similarly offer a
universal response before the original post-victory pendant reward.

## Verification

- [Encounter comparison](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#encounter-specific-balance-and-counterplay)
  and [170-row evidence](../../../reports/campaign_progression/2026-12-23-encounter-counterplay.csv):
  matched tactical wins 7/10 Cockatrice, 8/10 Wendigo, 9/10 Liora and
  10/10 Domingo; combined-route holdout 4/5, 5/5, 4/5, 5/5 respectively.
  Named-only mandatory encounters remain 1/10, 3/10, 5/10.
  Zero invalid intents; five counted timeouts. Twelve initial snapshots
  differ in projected XP/gold from PR #135 (seed-42 Footpad); levels,
  prepared gear/supplies and battle seeds match.
- Targeted engine tests cover all three charge windows and actual guard,
  interruption including expiring stun, mana commitment and retry, class
  overrides, temporary silence, Wizard research and shared ability boundaries.
- Regenerated the existing ability atlas/manifest (728 portraits), vector
  source and catalog exports. No new source art or shared ability tuning.
- All 14 runtime scenario replays and 32 extended verification cases passed.
- Full partitioned test rerun: 4,629 passing, 85.32% combined source
  coverage (80% minimum). Frozen onedir build and startup smoke test
  outside the checkout passed.
- Black, isort, Ruff, context, dependencies, documentation, asset budget,
  taxonomy (202 typed definitions), deterministic contact, typing, syntax
  and diff checks passed.

## Handoff

Proceed to linked campaign resource verification and ordinary exploration
versus optional-instance paths. The existing independent shopping model
does not establish affordability, and the named-only route is still
underleveled. Manual playtest acceptance remains with the owner.
