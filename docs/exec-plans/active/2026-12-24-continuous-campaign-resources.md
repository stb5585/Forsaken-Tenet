# Execution plan: Continuous campaign resource verification

Status: Review-ready

## Goal and scope

- Owner instruction: after PR #136, verify continuous campaign resource
  availability and compare ordinary exploration with/without optional
  instances, not independent rested encounter probes.
- Starting master: `462abddd35999a0bde6ed3c4a34c6103e5679bde`,
  tree `195a9f3f2cb39d43ef05f7af9754ceed1d3030cd`.
- Owners: [campaign verification](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#continuous-campaign-resource-verification),
  [roadmap](../../DEVELOPMENT_ROADMAP.md), and [manual playtest queue](../../playtest/CURRENT.md).
- Preserve runtime mechanics, maps, rewards, save rules, optional instances,
  and the complete Joffrey/Liora/Tavin sequence. No balance tuning or new
  mandatory detours. This is a checkout-only measurement tool.

## Milestones

- [x] Separate actual linked outcomes from reward projections.
- [x] Follow bounded map routes, use actual ordinary encounter entries,
  spend keys and resources, and settle real rewards and town recovery.
- [x] Compare matched weak-first, broad and ordinary-contract routes with
  and without optional instances; stop on real failure.
- [x] Exercise later route mechanics with a clearly labelled overleveled
  test fixture, not representative evidence of normal balance.
- [x] Verify final evidence and record validation.

## Decisions and blockers

- Town healing is free in the shipped game; the cost of returning is
  travel exposure, supplies and missed progression, not a fictional fee.
- Model known routes, rather than pretending to verify every dialogue,
  offer delay and secret discovery. No generated quest or victory income.
- Use the physical Iron Golem descent and floor-five transit before the
  fourth-floor pens in this itinerary; do not alter the story or dungeon.
- The normal routes stop on failure rather than respawning and farming
  until success. Report later checkpoints as unreached, not failed
  encounter probes. See the owner document for limitations.

## Verification

Evidence and commands are recorded in the owner document. Exact final
measurement: 60 matched ledgers (30 distinct opening paths), 464 actual
battles, 404 wins, 60 defeats, zero invalid intents/timeouts. All paired
streams and event boundaries match; no normal run reaches floor two.
Both overleveled route/settlement fixtures complete through Luna; the
instances fixture is now an automated regression.

Full source-coverage run during implementation: 4,637 passed (85.35%,
above the 80% gate), with the initial eight new tool regressions. After
final cache isolation, contract policy and fixture changes, 61 focused
tests passed (12 linked-resource, 11 prior combat-readiness, 38
documentation-drift tests). All repository Black/isort checks, Ruff,
agent context, dependency boundaries, asset budget, 202 typed abilities,
deterministic contact, strict typing, compileall and diff checks passed.
The full exact final candidate remains the PR CI gate; no production
runtime files or assets changed. Manual playtest and the complete
campaign remain unverified.

## Handoff

Address demonstrated early resource and combat pacing before tuning the
remaining floors or forcing optional content. Manual acceptance remains
with the owner.
