# Execution plan: Application ScreenRuntime orchestration

Status: Review-ready

## Goal and scope

- Audit slice 8, following merged PR #127. Move application navigation from
  sequences of blocking screen adapters to configured states on one owning
  runtime; preserve game rules, save schema, location music and cancellation.
- Starting remote revision `4b464a4e3740f41e6474ce5861d6df73f7b16793`;
  branch `refactor/application-screen-runtime`.
- Owner: [GUI runtime contract](../../../src/ui_pygame/gui/GUI_README.md).
  This is not a mobile-hardware acceptance or agentic-driver change.

## Implementation

- [x] Compose title, settings, creation, loading, opening story, town,
  shop and character workspaces, dungeon entry and exploration on a single
  runtime. Keep standalone entry points as adapters.
- [x] Render loading and Funhouse transitions through timed states. Save
  restoration is synchronous on the main thread, begins after presentation,
  runs once, and handles window close before starting or after returning.
- [x] Compose direct relic, narrative and Jester ending dialogue, debug level-up
  and in-game save acknowledgement; preserve core mutation order.
- [x] Put the four main town shop menus and dungeon secret shop menu on the
  application stack. Shop purchases, sales, crafting and quest transactions
  still call their existing synchronous implementations.
- [x] Suspend the owning frame loop before explicit legacy location, transaction
  and identified tile UI callback handoffs; clear stale held input and resume
  with the result. No new event poller. A callback is not run twice on resume.

## Remaining boundaries

`LegacyCallState` deliberately does not pretend that older service methods are
non-blocking. Deep shop buying/selling, Thieves Guild, barracks, inn, church,
grove, warp/warehouse, arrival quest turn-in and identified core tile callbacks
still use synchronous APIs. Those services can subsequently be migrated without
rewriting the application navigation. Core rules and RNG order stay with their
existing owners; no attempt to replace every core callback with asynchronous
events or to retire the public presenter APIs. The frame harness exercises native
paths; a full manual playtest remains necessary for legacy modal chains.

## Verification

- Application state tests cover load presentation before work, one-time restore,
  resize, quit before restore, explicit legacy handoff outside the frame loop,
  and Funhouse transition completion.
- Runtime replays exercise the actual application root from title through
  cancellation/settings resize, and through isolated save restoration, town,
  character workspace, shop menu and dungeon. CI runs both alongside the prior
  scenarios.
- See [manual runtime follow-up](../../playtest/CURRENT.md#dedicated-runtime-follow-up)
  for hardware and visual checks. The next original audit target is narrow
  dependency-cycle reduction and development-tool relocation.
