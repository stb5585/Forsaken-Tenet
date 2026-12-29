# The Forsaken Tenet Pygame Frontend

Pygame is the supported player-facing frontend. It owns menus, town and dungeon
presentation, combat presentation, input adaptation, audio routing, and
save/load screens; gameplay rules remain under `src/core/`.

## Launch

From the repository root, using the project virtual environment:

```bash
./launch.sh
```

The direct entry point is:

```bash
./.venv/bin/python game_pygame.py
```

Useful development variants are documented in the root
[`README.md`](../../../README.md), including the Character Menu preview, debug
launch, and remote-playtest controls.

## Current Architecture

- `src/ui_pygame/gui/` contains screens and gameplay presentation flows.
- `src/ui_pygame/presentation/pygame_presenter.py` owns shared presentation and
  event subscriptions.
- `src/ui_pygame/input_adapter.py` maps supported inputs to semantic commands.
- `src/ui_pygame/screen_runtime.py` owns direct event polling, normalized
  screen input, the frame clock, and push/replace/pop/quit transitions. The
  main menu, load-game selector, and Yes/No/information confirmations use runtime
  states. Load-game deletion and invalid-save notices push children onto the same
  stack; they never call a nested `show()` loop. Remaining legacy loops use its
  `get_events()` compatibility boundary while they are migrated.
- `src/ui_pygame/assets/` contains runtime managers and packaged visual assets.
- `src/core/events/` exposes UI-agnostic events consumed by presentation code.

The frontend includes the complete playable combat, exploration, character,
shop, quest, save/load, victory, defeat, and ending flows. Current migration
work focuses on native/adaptive layout and converting centralized legacy modal
loops into non-blocking `ScreenRuntime` states. See
[`docs/MOBILE_PLATFORM_ROADMAP.md`](../../../docs/MOBILE_PLATFORM_ROADMAP.md).

## Development Rules

- Keep Pygame imports and input decisions out of `src/core/`.
- Load runtime assets through the specialized managers and paths in `src.paths`;
  the unused generic sprite generator/manager has been removed.
- Preserve keyboard and mouse behavior when adding controller or touch input.
- Add a frame limiter to any temporary modal loop and prefer the shared screen
  runtime as it becomes available.
- Run focused tests under `tests/ui_pygame/` for changed screens before the full
  suite.

Headless tests use SDL's dummy drivers where needed. Interactive play still
requires a graphical environment.

## Load And Confirmation Runtime Contract

`LoadGameScreen.configure(save_files, ...)` and `ConfirmationPopup.configure(...)`
prepare states that an existing runtime can push. A confirmation pops its boolean
result into the selector's `resume()`; only a positive deletion result calls the
save manager. Failure pushes an information notice, and cancellation retains the
save and selection. `navigate()` and `show()` remain synchronous compatibility
adapters for callers that have not yet migrated; they run a standalone runtime.
New runtime states must push children rather than call these adapters.

The runtime owns event collection, frame pacing, and display flips. Migrated draw
helpers do not flip. Pass the presenter to `ScreenRuntime` so display notifications
and surface replacements are forwarded before input hit testing and rendering.
The desktop game starts fullscreen at the desktop resolution. F11 switches
modes before screen input is dispatched. Settings > Resolution changes the
active mode’s resolution. Each mode remembers its own resolution for the
session. `--windowed` starts a windowed session.
The selector and its modal rebind fonts, dimensions, and hitboxes, including parent
background rendering while a modal is active. A standalone legacy confirmation
with a captured background keeps that still image; a redraw callback is required
for live parent reflow. Long confirmations scroll inside the current viewport.

Keyboard, mouse, wheel, native finger events, and conventional joystick controls
share `ScreenInput`. Touch uses render coordinates and one primary finger; SDL
mouse events marked as touch-generated are ignored. Joystick button 0 confirms,
1 cancels, 2 requests deletion, and 4/5 page; hats navigate. Devices are opened for
runtime sessions, hotplug is handled, and held buttons on connection wait for
release. Analog axes and configurable controller layouts remain future work.

Any stack transition discards later input from the already-polled batch while
still processing quit, display, and release events. Held activation controls must
be released before acting on the newly exposed screen. Delivered releases are
authoritative even when remote device state lags, and a queued window close
preempts buffered confirmations. Standalone input flushing
clears activation presses only; it preserves system events and releases. Escape,
controller Back, and the close button can cancel even during text reveal or dwell
time. Desktop keyboard/mouse behavior, including informational dismissal, remains
available. Native hardware and visual checks are in
[`docs/playtest/CURRENT.md`](../../../docs/playtest/CURRENT.md).

## Shared Selector And Modal Family

`SharedScreen` in `shared_flow.py` provides lifecycle, display rebinding, guards,
and result handling for the following views. `configure*()` builds a state;
`navigate()`/`show()` are adapters for callers outside an active runtime.

| View | State factory | Result / cancellation |
| --- | --- | --- |
| Choice, reward, story choice | `configure()` | Option index / `None`; required story choices ignore Back. |
| Inventory, equipment, journal, bestiary, familiar/class popup menus | `configure(player)` | Existing selection tuple / `None`; domain actions can keep the popup open. |
| Town, shop selection, location, tavern patrons | `configure(options, ...)` | Option index / existing view-specific Back result. |
| Shop | `configure_options()`, `configure_items()` | Option string or item tuple / `Leave` or `None`. |
| Storage | `configure()`, `configure_content()` | Original option/transfer-row index / `None`. |
| Race, class, Paladin vow, promotion preview | `configure(...)` | Selected name / `None`; promotion requires a child confirmation. |
| Quantity, four-digit code | `configure(...)` | Positive quantity or code preserving leading zeros / `None`. |
| Character/companion naming | `configure(...)` | Edited name / `None` or the companion's supplied default. |
| Level-up, character-created, companion details | `configure(...)` | Existing acknowledgement result. |
| Loot / empty chest / key use | `configure_loot(...)`, `configure_unlock(...)` | Acknowledgement / explicit key-use boolean. |
| Illustrated information | `InformationPopup.configure(...)` | Scrollable acknowledgement, with optional artwork. |

Inventory action menus, equipment selection, reward/promotion confirmation,
companion-name confirmation, exploration-spell prompts, and map-inspection notices
push child states. A domain action generator yields a configured child, receives
its result on resume, and performs gameplay work once. It never polls events or
calls `show()`/`navigate()`. Runtime errors in item use and map inspection propagate;
optional missing notice artwork falls back to the complete text message.

Popup menus cache the owning workspace background until layout or content changes.
Child redraw callbacks rebind parent geometry before painting; snapshots remain
still images when their legacy caller supplies no redraw callback. Drawing,
resuming, and display changes do not award loot, levels, purchases, or promotions.
Those operations remain with their gameplay managers.

Naming uses SDL `TEXTINPUT` for committed Unicode and `TEXTEDITING` for a separate
composition preview. Printable `KEYDOWN` text is not appended a second time, and
letters/space do not act as navigation/confirmation shortcuts while editing. Names
append printable committed text up to 20 code points; Backspace removes the last
committed code point when no composition is active. IME composition cannot submit
a name. The runtime starts/stops SDL text input with the active editor, suspends it
for confirmations, and restores it on return. Portrait arrows and pointer sex
controls keep their existing roles. Numeric forms retain digit focus, keypad input,
clamping, and arrow/controller adjustments.

## Dedicated Gameplay And Workspace States

These flows use `ScreenRuntime` without inheriting generic selector behavior.
`runtime_state.py` supplies guarded lifecycle, per-state display rebinding, and
child-action continuations. Each controller owns its own navigation and phases.

| Flow | State factory / owner | Preserved responsibilities |
| --- | --- | --- |
| Story cards, dialogue, history, spoken choices | `StoryCardSequence.configure()`, `StorySceneScreen.configure_dialogue()` / `configure_choice()`; `story_runtime.py` | Elapsed-time fades and reveal, release before advancing again, transcript appended once, suspended history review. |
| Spatial town | `TownNavigationScreen.configure()`; `town_runtime.py` | Directional node graph and location hitboxes, including controller navigation. |
| Character and progression | `ModernCharacterScreen.configure()`, `ProgressionScreen.configure()`; `workspace_runtime.py` | Tabs, staged point distribution, explicit apply/discard, child inventory and class menus. |
| Shortcut editor | `configure_action_layout()`; `ActionLayoutState` | Selection and drag state; core shortcut services validate assignments. Resize cancels an unfinished drag. |
| Dungeon | `DungeonManager.configure()`; `dungeon_runtime.py` | Entry preparation, command dispatch, map overlay, optional materialization, health/effect invalidation, and conditional presentation of cached frames. |
| Combat | `GUICombatManager.configure()`; `combat_runtime.py` | Encounter sequencing, decisions, guarded submenus, timed holds, slot reveal, and outcomes around the existing `BattleEngine`. |

Owned action flows yield configured children. Rendering and resizing do not commit
moves, attacks, point spending, rewards, or reroll slot results. A child result resumes
the suspended action once. History and map views suspend their parent; close/quit
unwinds continuations and entry preparation. Optional cache warmup gets at most a
12 ms scheduling budget per update, between generator steps; a single asset decode
is not preemptible. Expected asset errors stop optional warmup with a warning.

Combat delays use elapsed presentation time rather than polling loops. The engine's
synchronous slot callback rolls once and queues its already chosen visual result;
that presentation runs after the engine step returns, before the next timed hold
or decision. Queued impacts drain once in FIFO order across nested composers;
result flushing adds no intermediate frame before the impact. Intent identity, targeting,
virtual readiness, contact, reward rules, and numeric balance remain in core.
Combat retains its X/Y and shoulder controller bindings alongside general menu input.
Player damage flashes use a timed combat state; the view's old flash helper remains
a compatibility path for callers outside an encounter runtime.

`game_menu.py` owns the shared town/dungeon Menu flow. Statistics, display settings, and save/quit confirmations yield configured children
on the same runtime; cancellation returns to the caller and display changes rebind
its background. Save Game appears only in debug mode. The dungeon caller rebuilds
its renderer/HUD after display changes, including combat-manager references.

HUDs, renderers, asset managers, gameplay services, and embedded progression drawing
remain components. Public `show()`/`navigate()`/`start_combat()` entry points remain
synchronous adapters for standalone callers. The application root in
`game.py` yields configured title, creation, save restoration, story, town,
shop selection and individual shop menus, settings, character workspace and dungeon states. `LoadProgressState` presents
before synchronous restoration and completes once; `FunhouseEntryState` owns
elapsed-time presentation. Direct relic and narrative callbacks compose into
the owning dungeon flow. `LegacyCallState` suspends the frame pump before
invoking still-blocking location, transaction and identified tile callbacks and resumes with their result.
Deep shop, quest and core tile APIs retain synchronous compatibility; the entire
application is not yet free of blocking callbacks. Those remaining boundaries,
Android lifecycle, adaptive mobile layout, analog sticks,
controller keyboards, and remapping remain follow-up work. See the
[manual acceptance queue](../../../docs/playtest/CURRENT.md#dedicated-runtime-follow-up).

## Ability Portraits And Playtest Presentation

Town Esc opens the shared Menu without a Menu row among the locations.
`AbilityIconManager` loads the generic 32 px category atlas and dedicated 64 px
ability portraits lazily, caching native and scaled surfaces. Quick slots and
ability lists use `ability:<slug>` keys. Progression cards cache dedicated ability
artwork keys while generic stat/talent/promotion nodes keep category icons and
unrevealed nodes keep the question mark. See `tools/build_ability_icons.py` for
retained painted motifs, catalog coverage, and reproducible PNG/SVG/JSON output.

Main-menu Settings supplies a live title-art renderer to its choice children;
the title view rebinds display metrics and fonts while retaining its source
artwork. Title options use the shared serif display face over the illustration.
Race and class details wrap against the panel width and advance by rendered font
heights. Portraits preserve their aspect ratio and leave room for the carousel
and selection controls. The Bestiary summary has its own row below the title.
A return-to-town notice freezes the last scene, then yields town loading before
town dialogue. Timmy’s discovery restores the story artwork for that notice.
Combat displays causal action/post-turn text before defeat announcements and
holds victory results for 900 ms after the death fade before opening rewards.
Player defeat uses a 900 ms hold before its popup.

Town C opens Character Menu directly; Esc continues to open Menu. Quest details
record text/icon draw operations before clipping them to their viewport, avoiding
an unbounded offscreen bitmap. Page Up/Down, Home/End, a hovered-pane wheel, and
scrollbar clicks expose long descriptions and every reward without painting over
the border/footer. A quest change resets the offset and resize clamps it.

Dedicated ability portraits now use the retained painted motif sheet, with metallic
surfaces and magical glow shared with category, stat, and promotion icons. The builder
composes painted secondary motifs and rank badges without name abbreviations; source assets
stay under `tools/artwork/`, outside the runtime asset payload.

Character and load portraits fit the available panel while preserving their
aspect ratio. The save-load progress and level-up dialogs measure their text
and reserve separate regions for headings, body text, and controls.
Information popups reserve a body between the title and scroll hint.
Combat banners size from the active display metrics and rendered text.
Character Created and Load Game share a proportional portrait and summary.
Character Created uses its second panel for starting equipment. Intro cards
draw shadowed text on the artwork. Dungeon transition titles, bars, and
percentages have distinct scaled rows. Combat level-up acknowledgements
reuse the settled combat frame with its HUD. Live map-boss sprites draw
during exploration, while combat backgrounds leave enemy drawing to the
combat renderer. The critical-health cue caches just the viewport edges.

### Large-display layout follow-up

Simple choices and story responses share a centered panel that uses about half
the viewport width. Prompt, response rows, and control hints each reserve
space based on the active fonts. Rows wrap and follow selection when they
exceed the available height. The Character workspace centers tab and action
labels, and progression nodes show check and plus marks for learned and
available nodes. Character Created uses the same six core attributes as the
Character workspace alongside its starting equipment preview.

Choice and confirmation dialogs, reward selectors, and the shared character
popup use display-scaled spacing and font-measured row heights. Shop and storage
browsers place columns from scaled padding and measured labels, wrap descriptions
by rendered width, and derive the visible row count from available height. The
tavern patron room refreshes its cached background when the viewport changes.
Settings separates Window Size and Dialogue Speed into child selectors. The
dungeon HUD scales its character rows, bars and compass with the fonts, and
keeps the minimap below the compass. Other specialized popups still require
individual large-display review; do not
assume these fixes cover every modal.

Chest loot and key-use dialogs scale their panel geometry, type and hit targets
with display metrics. Fullscreen dimming uses the actual surface extent and
restores any caller clip. Character action rows and town detail spacing use the
same display metrics as their fonts. Quest details expose the authored giver;
the town's Escape menu owns the route to the main menu.
