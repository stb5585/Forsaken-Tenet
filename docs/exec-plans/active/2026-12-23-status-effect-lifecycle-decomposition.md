# Execution plan: Status-effect lifecycle decomposition

Status: Review-ready

## Goal and scope

- Audit slice 7 following merged PR #126. Decompose the monolithic owner-turn
  status tick without changing application/stacking rules, timing, numerical
  balance, event semantics, save schemas, or agentic-driver integration.
- Preserve the existing `Character.effects(end=False)` API, the reset of the
  bleed-tick marker on every invocation, end-of-combat cleanup, failure
  propagation and the shared context-local RNG.
- Owner: [Combat Balance Design Gates](../../COMBAT_BALANCE_DESIGN_GATES.md).
- Starting remote revision `e66c222a355f6536afd4dddd83b2e91e5317d964`;
  branch `refactor/status-effect-lifecycle`.

## Milestones

- [x] Establish mixed-effect event ordering, mutation and early-stop
  characterization against the merged baseline.
- [x] Extract ordered opening, periodic damage, expiry and recovery phases.
- [x] Preserve the existing class hook/cleanup owner through a typed
  interface; pass dependency guard without expanding the cycle baseline.
- [x] Reconcile owner documentation and extend the strict typing targets.

## Decisions

- `status_turn.py` explicitly sequences each tick. It does not normalize
  durations, add new survival checks, deduplicate effect application, or
  introduce a second effects registry.
- Early stops are distinct: stasis (including its final tick), Doom,
  lethal delayed bolts/toxins, and ongoing Ice Block skip later ticks.
  Later periodic damage historically continues through recovery; preserve it.
- Class integration stays in `status_lifecycle.py`. The internal
  `StatusTickHooks` protocol permits phase extraction without introducing
  new edges into the existing cyclic dependency component.
- Keep end-of-combat cleanup, protection, stun application, and other producer
  behavior intact. No change to agentic execution; the shared strict-mypy
  verification target list is synchronized with CI and its documentation.

## Verification and handoff

The characterization tests assert exact mixed-effect messages, event sequence,
observed effect state at removal, resource arithmetic, post-stun immunity,
indefinite Silence, transient cleanup, and stasis/Doom/toxin/Ice Block
short-circuits. All five passed on the pre-refactor baseline and extracted
implementation. The 118 focused tests passed. A local differential
characterization invoked both implementations on freshly constructed
Warrior, Knight Enchanter, Archbishop, Dragoon, Lycan and Crusader characters
for mixed, stasis, Doom, toxin, Ice Block, shackles, fracture and haunting
profiles using seeds 7, 42 and 1337. Three owner ticks and one cleanup per
scenario produced 576 matching snapshots of messages, resources, effect maps,
event calls, selected transient state and RNG state (144 scenarios).
The one-off comparison is supporting evidence; the committed regression
tests are the durable acceptance gate. See PR validation for broader checks. Headless replay evidence is not manual visual
acceptance. Next audit slice: remaining ScreenRuntime application orchestration.
