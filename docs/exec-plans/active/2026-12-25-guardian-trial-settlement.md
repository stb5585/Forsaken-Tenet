# Guardian trial settlement and Triangulus counterplay

Status: Review-ready; full coverage CI and manual acceptance remain open.

## Scope

- Baseline: merged PR 152, master `23869bc16e8ff9314d5d4410d3b9ebd44414d432`.
- Reproduce a won Guardian Echo that does not register the trial, distinguish
  production state from verification, and prove persistence and retry safety.
- Compare level-80 rested and continuous earned-resource routes, isolate
  Triangulus-specific counterplay, and report the first subsequent blocker.
- Preserve the level/promotion curve, optional instances, four Funhouse tokens,
  Golem key drops, prior boss mechanics, and reward rules. No Infinitas,
  Reflection, Vesperion or Cambion balance/reward changes in this slice.

## Milestones

- [x] Reproduce both combat Guardian settlement failures using a legal potion.
- [x] Preserve live story state across normalization; verify completion, clue,
  answer, vignette, tile read, save/load and repeat interaction.
- [x] Measure isolated matched rested probes and implement Triangulus-only
  fixed/fractured identity opportunities.
- [x] Complete matched settlement-only and candidate earned routes and report
  subsequent trial/finale boundaries.
- [x] Complete repository static and runtime CI gates and focused regressions.
- [ ] Confirm full coverage suite and manual acceptance.

## Decisions

Normalize the existing outer story dictionary in place. The pure
`normalize_state` function and serialized schema remain unchanged; nested
mappings are normalized as before and are not stable handles. This addresses
production inventory access refresh and the harness without injecting special
completion flags. The existing authored gate flow remains the completion owner.

Keep the fixed and fractured Echo phases local to Triangulus, with bounded
Ruin, no new ability, no altered reward, and no balance change to Infinitas.
The rested comparison is a combat fixture, not earned settlement.

## Evidence and handoff

Validation completed so far: both original failure reproductions, 190
focused tests (story/combat/serializer/flow), six scheduler/presentation
tests, separate loss/save/retry regression, the 14-test hardened harness
run, 23 real-input runtime scenarios, all static Game CI gates,
repository health and review intake (zero errors, four unrelated
advisories). The catalog exports were regenerated; no generated
content changed, and no new ability or artwork was introduced.

The local complete CI coverage command was started concurrently with
the campaign simulations and exceeded the typical CI wall budget;
it was still progressing without a reported failing test when this
candidate was prepared. Full pass/coverage percentage is not claimed.
GitHub Game CI independently runs the complete check on the PR.
The later loss/save/retry test was separately validated after the
full run had already collected tests.

All 40 rested pairs and 22 earned route pairs are recorded in the
campaign evidence. All eight Liminal arrivals now complete the first
five trials; one also settles Infinitas and reaches Reflection, where it
times out. The other seven stop at Infinitas. No true-final victory
or ending is claimed.

See [campaign evidence](../../CAMPAIGN_PROGRESSION_VERIFICATION.md) and
[manual acceptance](../../playtest/CURRENT.md). Preserve the unresolved
Chalice reward design decision and Behemoth runtime parity.
