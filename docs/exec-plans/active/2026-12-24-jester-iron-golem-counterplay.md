# Jester and Iron Golem intended-tier counterplay

Status: Review-ready implementation; manual acceptance outstanding

## Goal and scope

Current remote master is f80f273 (PRs 145 and 146, including owner large-display
and reviewed agent changes). The owner requested encounter-specific balance
and counterplay at Jester 45 and Iron Golem 50. Preserve five Jester forms,
adaptive choice and luck mechanics, Funhouse token/reward and exit gates,
Iron Golem's construct identity, guarded descent, weaknesses, loot, and the
existing experience curve. No changes to shared combat coefficients, ordinary
enemies, preparation economy, mandatory story or save schema.

## Milestones

- [x] Match the current master tree and reproduce fixed-budget target-level
  baseline for all 24 Human promotion paths, seeds 42/1337.
- [x] Develop explicit active-enemy-opportunity form/vent windows and
  finite recovery/control, with regression tests for settlement/retry.
- [x] Recompare rested probes, repeat earned-resource routes and exercise the
  real runtime presentation.
- [x] Update owner design, evidence and manual acceptance checklist.
- [ ] Submit PR after CI-equivalent validation; owner manual acceptance remains open.

## Decisions

The previous baseline used 5,000 assigned gold, not campaign earnings.
Jester won 5/48; Iron Golem won 4/48 at 50. The former form change and turtle
mechanics were defender reactions, driven by the player's actions;
turtle could repeatedly heal 25% of max HP while the golem waited.
Jester's Silence was permanent and the Mirror Image II stack key was wrong.
Active-enemy-turn phases, bounded local control/sustain, and clear warnings
yielded 21/48 and 38/48 wins respectively; all 19 reached Iron Golems
fell in the matched linked routes. Keep the optional Jester distinct from
the required Iron Golem; actual token Mimics remain a readiness bottleneck.

## Verification and handoff

Record the matched comparison, real earned route results and final checks in
[progression verification](../../CAMPAIGN_PROGRESSION_VERIFICATION.md).
