# September 2026 Repository Audit Hardening

### September 2026 Repository Audit Hardening

Status: `Complete — Approved Follow-ups Landed; Residual Backlog Tracked`

The post-foundation repository audit covered gameplay correctness, persistence,
runtime contracts, frontend loops, stale code, assets, static-analysis scope,
and active documentation. The current bounded implementation completed the
following work without choosing new combat or compatibility behavior:

- Fixed the Devil's reachable Regen crash and neutral fallback for unrecognized
  damage types, with direct final-boss regressions.
- Made foundational event, result, action-queue, and base-effect annotations
  runtime-resolvable through a dependency-free combatant protocol; broader
  effect-module annotation cleanup remains incremental.
- Stopped atomic saves from stringifying unsupported runtime objects and kept
  failed writes from replacing the prior save.
- Isolated raw cached quest JSON from runtime reward compilation.
- Removed silent exception suppression from Soul Vessel, player gold bonuses,
  and shield-block class-kit/event rules, preserving their existing tested
  behavior.
- Replaced quadratic inventory flattening in loot and Bestiary presentation,
  and throttled the confirmed busy loop in the empty-chest popup.
- Made the Warlock familiar specialization regression deterministic by fixing
  its previously uncontrolled spell-contact roll.
- Reconciled the root status, mobile status, ability ownership, GUI launch, save
  history, and tracked-tools documentation with the current repository.

The approved follow-up delivered schema-version 2 registries and atomic invalid
save rejection, neutral (`0.0`) ultimate Physical resistance, typed combat
intents and explicit forced-action cancellation, context-local deterministic
randomness for combat-reachable core draws, and narrow exception handling in
save/progression/combat/simulator paths. Version-1 saves are intentionally
rejected with a restart message.

The Pygame frontend now has a typed screen stack, normalized pointer/text/key
input, a 60 FPS owner clock, and a single direct event-queue boundary. Legacy
blocking screens use the centralized compatibility event source while their
state-by-state conversion continues. Verified-unused tutorial, standalone
sex/stat screens, generic sprite tools, alternate presenters, composite-effect
facade, and the completed taxonomy migration script were removed.

CI now checks Ruff B004/B023/B039, strict types for the new stable contracts,
and a committed asset budget: a 243,029,529-byte baseline, 50 MiB aggregate
allowance, and 4 MiB per-file cap. The allowance includes the complete set of
70 appearance-matched, transparent player dialogue cutouts. The baseline also
includes the requested 2,310,839-byte War Turtle shell-stance sprite; its
addition preserves the existing allowance and remaining headroom.
