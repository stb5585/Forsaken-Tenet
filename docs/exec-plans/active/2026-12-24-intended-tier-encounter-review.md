# Intended-tier encounter review

Status: review-ready; manual acceptance and later progression remain open.

## Scope and decisions

After PR 141, use the owner's 10/20/25/30 level targets, earned-resource
routes and matched rested cases. Owner approved 285 live Barghest HP,
Nightmare flight phases, and single-use Gold Toss. No new gates, XP,
global nerfs or changes to Liora/Tavin.

## Implementation and evidence

- [x] Diagnose Footpad/Minotaur immune disarm and airborne attack selection.
- [x] Review Barghest form AI and endurance.
- [x] Review optional Pseudodragon and implement one Gold Toss.
- [x] Develop Nightmare phase counterplay and real SDL replay.
- [x] Repeat linked routes through floor three; record subsequent blockers.

See [measured evidence](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#intended-tier-encounter-review)
and [review tool](../../../tools/encounter_balance_review.py).
The route probes still fail at Iron Golem and some ordinary enemies;
the floor-four route needs investigation. Manual acceptance lives in the
[playtest queue](../../playtest/CURRENT.md). Do not treat rested results as
earned-resource guarantees.

## Follow-up

Verify actual floor-three resources/route and Iron Golem at the next
owner-agreed milestone, including the modeled path failure. Retain the
existing later-game schedule until supported by evidence.
