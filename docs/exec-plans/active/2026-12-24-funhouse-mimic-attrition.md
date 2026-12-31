# Funhouse attrition and mid-campaign blocker investigation

Status: Review ready; manual acceptance pending

## Goal and scope

Baseline: master `63e6d3d08bc39da51d05ff1134ef6ba24fc53f39` (PR 147).
The owner requested token-Mimic encounter-specific improvements followed by
ordinary mid-campaign blocker investigation. Preserve four distinct earned
tokens, the optional detour and victory exit, existing boss encounters,
equipment and XP/quest progression targets (Jester 45, Iron Golem 50,
Domingo/Red Dragon 60, Cerberus 70, Vesperion about 80).

## Milestones

- [x] Reconcile the prior matched evidence and reproduce linked baseline.
- [x] Implement distinct token-chest behavior and regression tests.
- [x] Compare fixed-budget rested probes and continuous earned routes.
- [x] Classify ordinary terminal fights by matched copied-battle replays.
- [x] Record evidence, limitations, owner checks and review-ready PR.

## Decisions

Token Mimics retain their tier-four minimum, tier-five intended-level stats,
poison immunity, randomized stats, attacks, Lick, Gold Toss, Slot Machine
and existing reward formulas. Cap only the token variant's progression tier
at five, permit one attempt at each special per battle, and bound its Lick
and card-pair control/damage lottery. Doom remains dangerous but has a
six-tick countdown; no new potion, free rest, mandatory route or exit is
introduced. Ordinary chest Mimics retain the original scaling and mechanics.
Token credit follows actual victory even if the optional random loot is empty.

The copied-battle diagnostic replays exactly the reached build with restored
HP/MP (not items, money, attribute points or levels), and separately uses
a status-curing policy that may spend only already-owned, currently legal
items or learned Cleanse. The original run retains the exact review policy
and stops on any failure. No replay grants credit or continues the route.

## Verification and handoff

See [matched results and reproduction](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#funhouse-token-mimic-attrition-and-ordinary-encounter-diagnosis).
All 44 token fights are won in the eleven entering routes; six beat Jester.
All 30 non-Funhouse route summaries match the original. Thirteen selected
ordinary failure observations (including Earth Myrmidon) persist when rested;
ten original observations clear with HP/MP alone, and two Xorn
observations are among the persistent failures. Owned alternate
weapons clear the representative Xorn and Earth Myrmidon timeouts;
War Turtle clears with better action selection. No ordinary enemy stats
were changed. The original route continues to use the review policy.
Follow-up: broader policy/gear tests and persistent Brain Gorger, Beholder,
Lich investigations, then later campaign continuity. Manual acceptance
remains in [CURRENT.md](../../playtest/CURRENT.md).
