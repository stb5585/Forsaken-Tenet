# Execution plan: Finale readiness and companion persistence

Status: Review-ready: full cohort and local CI verified

## Goal and scope

- Begin at merged PR #159, master `fa92f4cc9275f095370956f97d613291f436c2ae`
  (tree `4b302cf0d8dae3ae8740e76d54156e31b936317a`).
- Correct production tamed companion resources across reconstruction and
  persistence. The approved recovery design is real town rest with bond and
  identity retained, including defeated animals.
- Address the Beast Master true-final and prepared Wizard reserve findings
  through class-scoped, paid verification preparation. Do not adjust shared
  damage, encounter identities, XP curve, promotion thresholds, Golem key
  refunds, Funhouse tokens or optional realm content.
- Re-run all 88 ordinary itinerary/preparation definitions under a fixed
  prospective policy. Retain failed routes as evidence, not as invalid runs.

## Milestones

- [x] Inspect PR #159 matched receipts and the production reconstruction paths.
- [x] Implement persistent active and inactive roster resources, downed
  condition display and town recovery, without resetting identity or bond.
- [x] Add targeted regressions and the scoped prospective policy.
- [x] Complete the 88-route cohort and publish identity-checked receipts.
- [x] Record CI gates, catalog exports, and limitations for review.

## Policy

On the established continuity and Cerberus readiness prefixes, allow earned
ordinary taming only when the active class and legal action permit it. The late
reserve begins at the Cerberus departure as before. Prepared Wizards retain
the ordinary one-third gold, three-health-pool-equivalent policy; review
Wizards and other classes use the previously measured one-half gold, six-pool
policy. This decision depends on current class and the preparation contract,
never route index, seed or observed combat outcome.

At a real town visit for the finale, Beast Masters may purchase one Echo
Screen from visible Alchemist inventory if they do not already have one and
can afford it. The existing status-aware policy is used only for their true
Vesperion fight; earlier fights, other classes and production enemy stats are
unchanged. Sale and purchase accounting is verified by the normal earned
town ledger.

## Verification

See [campaign verification](../../CAMPAIGN_PROGRESSION_VERIFICATION.md).
The ordinary cohort is separate from the previously verified optional Cambion
branch. Matched diagnostic rested copies restore the hero's HP and MP only;
they do not acquire new items, heal the companion or feed resources into the
linked route.

All 88 complete, 56 endings and verified save round-trips (prior complete
cohort 33), no previous ending regressions, no execution errors or invalid
linked combat intents. All 16 Beast Master routes complete, as do both
targeted Wizard routes. Every actual Cerberus entrant settles the finale;
the remaining 32 failures are upstream. See the route, benchmark, companion
and replay CSVs linked in the owner document.

The first full test pass identified two independent verification failures:
the explicit split-module export count needed the two new companion APIs,
and the Jester replay sampled a transient warning after the action that
could consume it. The count now explicitly verifies both exports. Jester
and Iron Golem capture their warnings at the player's stable decision prior
to the next action; both real-runtime regressions passed. The final full
coverage rerun passed all 4,937 tests in 16:47, at 85.77% coverage
(required 80%). The final-source runtime sweep passed 23/23 and extended
gameplay verification passed 41/41. Static gates and the clean frozen
build with outside-checkout startup smoke passed. Catalog exports were
regenerated without tracked differences.

Manual UI/campaign acceptance remains required.
