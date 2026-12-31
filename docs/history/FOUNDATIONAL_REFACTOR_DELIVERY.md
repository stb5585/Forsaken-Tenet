# Foundational Refactor Delivery Record

## Implementation Sequence

Each slice updates its owner documentation, avoids unrelated numeric tuning,
and is developed as a short sequential branch from the preceding reviewed
foundation:

1. Decision and characterization: approve all gates and freeze ability,
   contact, singleton, and Pilot 3 evidence.
2. Core contracts: add typed models, save rejection, validators, and temporary
   compatibility adapters without changing combat behavior.
3. Ability migration: migrate all 197 YAML definitions in coherent families,
   shrink the legacy allowlist, switch serialization to slugs, and gate the
   complete taxonomy in CI.
4. Resolution: fit and introduce one-roll contact, concealment/Detect,
   symmetric targeting, retarget behavior, and structured enemy areas.
5. Timeline: replace the actor cycle and migrate charges, forced actions,
   reactions, owner-turn statuses, rounds, logs, and simulator diagnostics.
6. Interface: implement shortcuts, All Actions, availability reasons,
   resources, timeline ribbon, concealed lanes, and controller parity.
7. Evidence and rollout: rerun singleton and Pilot 3 matrices and enable only
   qualifying floor-3/4 pairs at 15% behind the kill switch.
8. Closure: remove internal adapters, update baselines and playtest material,
   and record rest as deferred.

Post-foundation interface polish keeps target focus actor-ID based: hostile
lanes remain directly selectable and expose previous/next focus controls with
keyboard and controller labels. Timeline token colors are stable per hostile
lane, while the player remains blue; these colors are presentation only and do
not alter action legality or engine targeting.

Current slice status:

- Decision and characterization: complete in `8e64224`.
- Core contracts: complete; typed models, v2 registry-backed saves, atomic
  invalid-data rejection, and explicit no-v1-migration behavior are established.
- Ability migration: complete; all 197 definitions have canonical IDs,
  taxonomy, aliases, targeting policy, and registered traits. CI rejects any
  incomplete definition and new saves serialize ability slugs.
- Resolution: complete; one-roll contact, core concealment/Sight/Detect,
  canonical target-loss behavior, symmetric enemy-area results, and concealed
  area-result identity redaction are complete.
- Timeline: complete; virtual readiness owns actor scheduling with
  seeded initial jitter, bounded Luck head starts, encounter-median tempo,
  two-consecutive-turn protection, and owner opportunity round accounting.
  Charges are complete: their pending intent records the starting owner turn,
  cannot resolve or cancel on that same opportunity, preserves its committed
  target through subsequent charge ticks, and refunds nothing on cancellation
  or target loss. Forced actions are complete: canonical intents cannot bypass
  Berserk, charge, Jump, or cancellation decisions, and a cancellation stays
  enforced for its owner opportunity after clearing its charge state. If an
  actor becomes disarmed while a weapon-tagged action is charging, turn
  preparation cancels the pending intent and ability charge before it can be
  forced to release; non-weapon charges are unaffected.
  Reactions now resolve inside their triggering result without advancing
  readiness and cannot re-enter through a counter-result. Statuses now tick
  only at their owner's pre-turn readiness opportunity, including Paladin
  encounter timers. Battle logs record each event's virtual readiness, round,
  actor-turn ID, and scheduled opportunity actor. Simulator results now retain
  a bounded normal-opportunity trace, final actor readiness, monotonic-time
  check, and consecutive-actor diagnostic for deterministic investigation.
- Interface: complete; the Pygame combat surface projects six persisted typed
  shortcut slots as an icon-capable action bar, fixed compact system commands,
  and an All Actions catalog that keeps learned-but-unavailable actions visible
  with an engine-derived reason. The Character Menu Abilities workspace is the
  only shortcut editor. The HUD receives prioritized text-complete class-resource
  rows, active environmental-effect feedback, and a combined current-actor and
  six-token projection of core-owned readiness opportunities; readiness numbers
  remain diagnostic-only.
  Existing concealed enemy lanes retain their generic presence presentation.
  Keyboard menu traversal covers fixed commands rather than shortcut tiles;
  keys 1-6, mouse, and touch directly activate shortcuts. Keyboard/mouse
  operations now have controller parity for navigation, confirmation,
  cancellation, focus, All Actions, and resource details.
- Evidence and rollout: complete; the seed-1337 singleton baseline and all
  three promoted Pilot 3 matrices were regenerated against the completed
  resolution and timeline. No floor-3/4 pair met every existing aggregate
  gate, so `QUALIFIED_PILOT3_PAIR_KEYS` is intentionally empty and ordinary
  generation remains singleton. The default-on rollout kill switch, 15% gate,
  source exclusions, and roster/timeline/intent/resolution telemetry are in
  place for a future evidence-qualified pair; no local balance tuning was made.
- Closure: complete; internal engine, simulator, and Pygame combat consumers use
  `ActionIntent.action_id` and the string execution boundary is removed. The
  regenerated singleton/Pilot 3
  evidence is committed, the playtest queue is rebased onto this baseline, and
  dungeon rest remains deferred by the approved decision.

## Decision Block Template

Every phase must answer:

```text
Problem:
Current behavior:
Target behavior:
In scope:
Out of scope:
Core owner:
UI surfaces:
Stable IDs and current-save/reset policy:
Failure and fallback behavior:
Automated regression targets:
Focused manual validation:
New simulator or diagnostic evidence:
```

## Milestone Exit Criteria

The foundational refactor milestone is complete when:

- approved core contracts are implemented without unresolved compatibility
  adapters that change gameplay;
- stable identifiers and current-save behavior are validated;
- combat simulator baselines have been regenerated for the new rules;
- the supported combat UI represents every legal action and target state;
- focused automated and manual checks pass for each changed slice; and
- [`playtest/CURRENT.md`](../playtest/CURRENT.md) has been rebased onto the new
  gameplay baseline.
