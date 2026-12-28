# Mobile And Multi-Platform Roadmap

Status: `In Progress — Phase 2 native-resolution and adaptive-layout migration`

This document defines the eventual path from the current desktop Pygame game to
a supported desktop-and-Android release. It deliberately begins with frontend
work that improves the existing game even if Android support is never shipped.
It does not promote mobile work above the current gameplay stabilization and
manual-playtest priorities in [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md).

## Outcome And Scope

The target is a landscape Android version that preserves the existing game
rules, content, and local-save contract while remaining a first-class desktop
release. Desktop Pygame remains supported throughout. Android is the first
mobile target; iOS, browser/WebAssembly, and a separate engine frontend are not
part of this roadmap.

The target experience must provide:

- a readable, touch-first landscape UI on typical Android phones and tablets;
- the same core gameplay, content definitions, and versioned saves as desktop;
- keyboard, mouse, and controller support on desktop without regressions;
- durable local saves that survive Android pause, background, and resume;
- reproducible signed Android builds and a tested desktop distribution path.

The project must not create a second gameplay engine, move Pygame behavior into
`src/core/`, or fork content rules by platform. Platform adaptation belongs at
the presentation, input, resource, and distribution boundaries.

## Current Constraints

The current architecture is a strong starting point: `src/core/` is independent
of Pygame and owns the game rules, persistence, content, and combat state. The
supported frontend is Pygame under `src/ui_pygame/`.

The frontend is not yet mobile-ready. Dungeon exploration and its shared layout
metrics render at native resolution, but many remaining screens still use the
1024x768 reference geometry, keyboard-first flows, and nested screen/modal
loops that use the centralized event compatibility boundary. Mouse support is broad but is not
equivalent to a complete touch UX. The runtime asset set is also large enough
that Android package size, load time, and bitmap memory need explicit ownership.

These are presentation and delivery problems, not a reason to rewrite core
gameplay. They should be addressed in bounded layers, with each layer retaining
desktop value and passing its own evidence gate before the next begins.

## Principles And Guardrails

1. **Preserve one core.** `src/core/` remains free of Pygame, Android, and
   frontend-specific target-legality rules. The existing action and event
   contracts remain the source of gameplay truth.
2. **Share semantics, not raw events.** Keyboard keys, mouse clicks, controller
   buttons, and touch gestures must map into named presentation commands rather
   than being interpreted independently by every screen.
3. **Use a logical canvas.** Screens render in a named logical coordinate space
   and are scaled/letterboxed by a single display boundary. No screen may own
   ad-hoc device-pixel conversion.
4. **Keep migration incremental.** Do not convert every UI screen at once.
   Replace one reusable screen family or modal primitive at a time behind
   preserved behavior and focused tests.
5. **Landscape first.** The first Android target is landscape phone and tablet.
   Portrait, foldables, split screen, and iOS remain explicitly deferred.
6. **No packaging commitment before evidence.** The Android feasibility phase
   may validate Pygame-CE with python-for-android/Buildozer, but a production
   toolchain is selected only after it builds, runs, saves, resumes, and is
   maintainable in CI.
7. **Do not delay current gameplay work.** A phase is promoted only when the
   roadmap priority permits it; this document does not authorize incidental
   mobile changes inside combat tuning, story, or content work.

## Dependency Order

```mermaid
flowchart TD
    A["Phase 0: Baseline"] --> B["Phase 1: Semantic Input"]
    B --> C["Phase 2: Display Scaling"]
    C --> D["Phase 3: Screen Runtime"]
    D --> E["Phase 4: Asset and Save Readiness"]
    E --> F["Phase 5: Touch UX"]
    F --> G["Phase 6: Android Feasibility"]
    G --> H["Phase 7: Supported Releases"]
```

Phases 0 through 4 are desktop-maintenance investments. Phase 5 creates a
mobile-quality interaction layer but remains runnable on desktop. Phase 6 is a
bounded go/no-go experiment. Only Phase 7 commits the project to ongoing Android
support.

## Phase 0 — Baseline And Ownership

State: `In Progress — audit inventory captured; formal platform matrix and smoke route remain`

Purpose: establish an evidence-backed baseline before presentation behavior is
changed.

Deliverables:

- Inventory the current event-loop owners, modal primitives, hard-coded
  geometry, direct keyboard checks, mouse helpers, and save-write locations.
- Record the supported desktop resolutions and one or more representative
  landscape Android device profiles for regression testing.
- Add a platform-support matrix covering desktop Linux, Android ARM64, input
  methods, save behavior, audio behavior, and required manual checks.
- Record runtime asset size by category and identify source-only assets that do
  not belong in a shipped build.
- Establish a representative smoke route: launch, create or load a character,
  navigate town and dungeon, enter combat, save, quit, and reload.

Exit gate:

- The inventory names the first migration owners and identifies no hidden
  `src/core/` dependency on Pygame.
- The representative route has focused automated coverage where practical and
  a concise manual checklist where rendering/input must be observed.

## Phase 1 — Semantic Input Boundary

State: `In Progress — dungeon command boundary`

Purpose: replace duplicated raw-device handling with shared, screen-appropriate
commands. This improves desktop keyboard/controller consistency immediately and
prevents mobile controls from becoming a parallel rule system.

Scope:

- Define a small presentation-owned command vocabulary, such as navigation,
  confirm, cancel, inspect, interact, map, menu, page, and contextual combat
  actions.
- Introduce a single input adapter that turns Pygame keyboard, mouse, and
  controller events into commands plus logical pointer data.
- Migrate shared menu, popup, and combat-selection primitives first; retain
  temporary adapters for unmigrated screens.
- Centralize fresh-input/release guards so touch, mouse, and controller input
  cannot accidentally dismiss newly opened acknowledgement screens.
- Preserve each screen's existing shortcuts and controller parity where those
  controls already exist.

Current implementation:

- `src/ui_common.input.UiCommand` owns the initial vocabulary for common
  navigation plus dungeon actions.
- `src.ui_pygame.input_adapter` maps current dungeon keyboard shortcuts to
  those commands.
- `DungeonManager.handle_command()` is the device-neutral dispatch point for
  dungeon movement, turns, interaction, stairs, map/menu, paging, and the
  existing debug shortcut.
- `--remote-playtest-controls` enables an opt-in Pygame dungeon overlay for
  forwarded mouse clicks, mouse-emulated touch, and native `FINGERDOWN`
  presses. Native touch coordinates are converted from SDL's normalized space;
  a paired native/mouse event for the same tap is dispatched only once. It
  provides move/turn, interact, map/menu, and message-log paging without
  changing normal desktop controls or layouts.
- `--remote-playtest-input-diagnostics` may be combined with the overlay flag
  during local hardware investigation. It prints the relevant event type and
  pointer fields only for supported dungeon press events.
- `--remote-playtest-performance-diagnostics` may be combined with the overlay
  flag to report scene, HUD/overlay, and display-present timings plus
  projection-cache hit/miss activity. It is a local measurement aid, not
  telemetry.
- This overlay is confined to dungeon exploration. The main-menu runtime,
  load-game selector and shared selector/modal family also translate native
  touch and conventional joystick input through `ScreenInput`. Load-game has
  pointer-accessible Back/Delete/Load and paging controls. Other menus, popup
  families, combat, and targeting still need deliberate touch UX migration;
  this does not establish general mobile readiness.

Out of scope:

- No virtual touch controls yet.
- No change to `BattleEngine`, action legality, target resolution, or save
  serialization.

Exit gate:

- The migrated primitives have unit tests for keyboard, pointer, and controller
  command translation.
- The desktop smoke route behaves identically using keyboard and mouse.
- New frontend code does not directly map raw keys to gameplay decisions outside
  the input adapter or an explicitly documented compatibility boundary.

## Phase 2 — Logical Canvas And Adaptive Layout

State: `In Progress — native-resolution dungeon exploration`

The desktop game starts fullscreen at the active desktop or virtual-display
resolution and draws directly to that native Pygame surface. F11 changes
display mode. The Resolution setting applies to the active mode. `pygame.SCALED` is not used by
the migrated rendering path. The 1024x768 reference size is layout vocabulary,
not a low-resolution frame that is enlarged after drawing. `DisplayConfiguration`
and `LayoutMetrics` define the render viewport, aspect ratio, breakpoint, and
native font/primitive measurements. Dungeon exploration, HUD, message area,
and remote playtest controls use those metrics for 4:3, landscape, and
extra-wide landscape layouts.

The main menu, Town of Silvana menu, shop chooser, load-game save list, and
race/class/sex creation lists now share native layout measurements with
practical 54-reference-pixel touch rows (never below 48 native pixels). Their
rows, spacing, and hit targets grow from display metrics rather than from
completed-frame scaling, while preserving ordinary keyboard and mouse
navigation. Most specialty menus, popups, and targeting remain legacy
fixed-layout screens in this slice. They draw directly to the native surface
(and therefore do not use whole-frame scaling), but their placement and
touch-target density have not yet been adaptively migrated.
In-place dungeon combat is the limited exception: its battlefield, enemy
sprite, action-card icons, turn ribbon, and timeline badges use the active
native metrics. Its broader side-panel layout is still a later migration.

Purpose: make the desktop UI robust at different window sizes and establish the
coordinate model required by Android.

Scope:

- Keep one reference layout vocabulary and native-pixel display configuration;
  do not use a logical canvas as a raster render target.
- Use identity native-pointer coordinates for migrated fullscreen screens.
- Make font sizes, row heights, panels, and hit targets derive from the logical
  layout rather than from one-off physical-pixel constants.
- Convert reusable popup, menu, combat, dungeon HUD, and Character Menu layout
  primitives before individual specialty screens.
- Add supported smaller desktop resolutions to manual and screenshot checks.

Expected desktop value:

- Resizable-window support and clearer layout ownership.
- Better controller/couch-play presentation on televisions or handheld PCs.
- Fewer regressions when menus gain rows, icons, or text.

Exit gate:

- The smoke route remains legible and clickable at every supported desktop
  resolution.
- Hit testing uses the active native render coordinates.
- No migrated screen depends on its caller having a 1024x768 physical display
  or enlarges a completed 1024x768 game frame.

### Raster Asset Policy And Streaming Note

- Larger source art may be downscaled once and cached for a viewport. Existing
  low-resolution art is never treated as a lossless fullscreen asset; filtering
  cannot restore detail lost from an upscaled source.
- Scaled shop art and enemy sprites each have a 24 MiB pixel-buffer budget.
  Each dialogue scene has an 8 MiB budget for its scaled portraits. These
  budgets count retained scaled surfaces by pitch and height. Source images,
  transient transforms, and other caches contribute separately to process RAM.
- The repeatable headless session uses 32 shop items, 24 enemy sprites, and
  three dialogue portraits at 1024×768, 1280×720, and 1920×1080, then returns
  to 1024×768. At the third size, shop and enemy caches retained 67.9 MiB
  before the change and 47.5 MiB afterward. All repeated recent requests
  hit at each size. On returning to the first size, its older variants had
  been evicted and were rebuilt once. The 1080p dialogue retained 3.3 MiB
  and required three scales over 36 frames, down from 108.
  Run `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m tools.profile_scaled_art`
  to reproduce the rendering sample.
- `town@2x.png` and `dungeon@2x.png` are the current landscape presentation
  variants. They use aspect-preserving cover placement, so their viewport has
  no black frame. The supplied/generated sources are 1672x941, however, so a
  1920x1080 display needs a small enlargement; they are interim art, not a
  substitute for a 1920x1080-or-larger master. The legacy 1024x768 originals
  remain intentionally matted rather than upscaled.
- The first-person dungeon view is rendered from individual projected textures
  and native Pygame primitives, not from an enlarged completed 1024x768 frame.
  Resolution variants should use the same asset name plus a documented
  resolution suffix when higher-resolution source art is supplied.
- A 1366x768 Sunshine host stream can still be enlarged by a 2340x1080 phone.
  That transport/client scaling is separate from in-game rendering. When
  available, manually test with a 1920x1080 virtual or native Sunshine host to
  verify the game itself draws text and controls at 1080p before streaming.
- The main-menu Display Settings entry offers native windowed 1024x768,
  1366x768, and 1920x1080 modes plus active-display fullscreen. It recreates
  the Pygame surface and metrics before a new screen is entered. It uses the
  established popup style and is also available from the Town and Dungeon
  menus.
- The dungeon playtest overlay uses a cursor-key arrangement (Menu at the
  upper-left; Up above Left/Down/Right), omits the redundant Map and Log
  buttons, and supports navigation-log mouse-wheel and finger-drag scrolling.
  Town menu pointer selections have a short re-entry guard to prevent a
  closing click from selecting the next town option.
- Character-menu Action Layout now uses the same bordered popup treatment and
  explicit close affordance as the other character popups; click-outside is no
  longer a special exit path. Its shortcut icons, rows, and targets, plus
  Progression-tree nodes and combat status/timeline badges, use native layout
  metrics. Other character and town menus still need a deliberate touch-target
  migration before they can be called mobile-ready.
- Exploration no longer rebuilds the full 3D scene solely for cosmetic idle
  animation. Movement, mouse, touch, keyboard, damage-flash, and other actual
  state changes still invalidate and draw immediately. The cached vignette is
  allocation/fill cleanup only; it does not address the principal native
  software/PIL perspective-projection cost. Use performance diagnostics on the
  target Sunshine host to determine whether projection-cache misses align with
  movement stalls before adding a complete-scene cache or precomputing panels.
- Dungeon entry uses the existing loading transition to prepare textures and
  projected panels. It prepares the entry view first, then the immediate left
  and right views while time remains. The normal draw completes any unfinished
  preparation. Door changes still resolve through the current scene and its
  projection cache keys.
- In five paired headless runs at 1920×1080, median loading time stayed near
  1.26 seconds with entry preparation enabled. Median first dungeon-view draw
  fell from 677 ms to 69 ms, and median loading-plus-first-draw time fell from
  1.93 to 1.33 seconds. The first left-turn draw at the entrance fell from
  164 ms to 56 ms. These measurements cover the loading loop and renderer.
  They exclude the existing navigation input guard and streaming latency.
- In-place dungeon combat now follows the dungeon viewport width for enemy
  sprites and battlefield overlays. Its former right-column enemy info card is
  intentionally suppressed because it overlapped the responsive dungeon HUD;
  detailed combat-side panels remain a later combat-layout migration.

### Cold-frame profiling

Run the transition replay from the repository root.

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m tools.profile_cold_frames
```

The baseline ran before dungeon entry preparation was added. Each of five sessions per resolution starts with a new dungeon renderer and
cleared item, enemy, and NPC art caches. It draws the real floor-one entrance,
then changes the camera to an authored door, turns, opens the door, and samples
combat, one shop item, and a dialogue scene. It measures renderer work with
authored state changes. It excludes modal waits, the loading animation, display
presentation, and network streaming. OS file caches may be warm. The tool
reports median and max wall time and separately counts image loads, smooth
scales, and structural panel projection work. The categories leave out work
such as alpha conversion, background compositing, and combat UI drawing.

| Phase | 1024×768 median | 1920×1080 median | 1080p repeat |
| --- | ---: | ---: | ---: |
| First dungeon entrance draw | 420 ms | 671 ms | 12 ms |
| Door approach draw | 89 ms | 209 ms | 12 ms |
| First turn draw | 66 ms | 167 ms | 12 ms |
| Opened door draw | 31 ms | 84 ms | 11 ms |
| Prepare combat art | 8 ms | 15 ms | — |
| First combat draw after preparation | 7 ms | 14 ms | 13 ms |
| Shop setup | 16 ms | 77 ms | — |
| First Bastard Sword preview | 10 ms | 9 ms | <1 ms |
| Dialogue setup | 31 ms | 53 ms | — |
| First dialogue draw | 6 ms | 10 ms | 7 ms |

The 1080p entrance drew 32 new structural panels. Projection took 332 ms and
35 image loads took 157 ms. The first turn generated four new projections
(107 ms) and opening the door generated one (29 ms). Repeated draws generated
none. The entry preparation results above measure the subsequent change against
a separate paired sample. Later turns and door openings remain useful targets
for profiling nearby panels. Combat preparation already warms the first enemy
sprite. Shop and dialogue costs were mostly in setup, where background loading,
fitting, and portrait decoding account for much of the work.

### Runtime art in the desktop build

PyInstaller stages display-sized PNGs for oversized individual item art,
enemy combat sprites, and full-body player dialogue cutouts. The build uses
the same resource names and mapping files. As of the December 18 runtime PNG
export, checkout runs use the same display-sized artwork; original source
art is recoverable via the [asset provenance inventory](ASSET_PROVENANCE.md#runtime-png-export).
The exporter preserves the full canvas, aspect ratio, and alpha channel.

| Art | Maximum bundled dimensions |
| --- | --- |
| Item art | 640×512 |
| Enemy combat sprites | 768×900 |
| Vesperion combat sprite | 1024×1280 |
| Full-body player dialogue | 512×840 |

The onedir artifact measured 402.4 MiB before staging and 339.1 MiB after
staging. In nine fresh-manager samples per image at a 1080p display size,
median decode-and-scale time fell from 8.6 to 3.3 ms for Bastard Sword,
23.5 to 8.4 ms for Health Potion, 33.7 to 10.2 ms for Acolyte, 29.9 to
17.8 ms for Vesperion, and 11.2 to 6.8 ms for a human player cutout. The
headless sample uses the shipped loaders with warm OS file caches and
excludes display presentation. Fullscreen visual review above 1080p is
pending. Larger display slots may upscale the staged art.

### Floor streaming decision

The current desktop build loads the whole world. Keep that approach while
world construction and retention are a small part of the load-time and
memory budgets on target hardware. Re-run the baseline after substantial
map growth or when save restoration becomes a visible pause on a supported
low-memory device.

```bash
./.venv/bin/python -m tools.profile_world_loading
```

The sample covers 3,510 tiles across nine floors and a 1.02 MiB save
with a changed door. Measurements are from 15 Linux workspace runs
per operation with warm OS file caches. Allocation tracing was performed
separately and measures Python allocations, excluding native memory such
as decoded Pygame surfaces. Timings exclude display and network work.

| Operation | Median | Retained Python memory | Peak Python memory |
| --- | ---: | ---: | ---: |
| Build a player and the full world | 14.5 ms | 2.50 MiB | 2.63 MiB |
| Read a save and restore the full world | 48.3 ms | 2.96 MiB | 4.52 MiB |
| Read the same save with tile restoration skipped | 4.7 ms | 0.05 MiB | 2.61 MiB |

Skipping tiles provides a comparison for the cost of world restoration.
A streamed implementation would still build the current floor and pay
transition costs elsewhere. If target-hardware measurements justify that
tradeoff, prototype lazy floor construction before adding eviction:

- Preserve existing seeded trap, gathering, and mimic assignments across
  load order. The current generators draw from world-wide streams.
- Keep coordinate-keyed save state available for unloaded floors, including
  doors, boss outcomes, and gathering progress. Round-trip a save through
  stairs, warp points, and side realms in both directions.
- Move cross-floor reads and updates onto explicit world queries or state
  records. Town boss checks, dropped-body markers, and Funhouse teleporter
  deactivation currently inspect the loaded world.
- Compare first load, repeated floor transitions, and retained memory on the
  target device before enabling streaming by default.

## Phase 3 — Screen Runtime And Modal Migration

State: `In Progress — shared families and dedicated gameplay/workspace states migrated`

Purpose: replace nested event loops with an explicit screen stack and a single
top-level frame/update loop. This reduces input bugs on desktop and makes pause,
resume, and future browser/mobile lifecycle work tractable.

Scope:

- Define a presentation `Screen`/state contract with enter, handle-command,
  update, render, and exit responsibilities.
- Add stack operations for push, replace, return, and acknowledgement modal
  behavior.
- Route Pygame event collection through one top-level loop, then migrate shared
  popups and menu families incrementally.
- Preserve blocking call adapters only while a caller is being migrated; remove
  each adapter once its owning flow uses the stack directly.
- Keep frame timing, animation, combat outcome sequencing, and event-bus
  subscriptions behaviorally equivalent.

Risks to control:

- Avoid broad rewrites of combat or dungeon behavior under the guise of UI
  cleanup.
- Preserve fresh-input guards and return values for existing callers until their
  migration is complete.
- Test state transitions, especially save/load, combat entry/outcome, level up,
  story cards, and quit behavior.

Exit gate:

- The representative route uses one event-poll owner and an explicit state
  stack for its migrated screens.
- Nested loops are materially reduced and remaining ones are inventoried with a
  removal owner.
- Focused regression tests cover stack navigation and at least the primary
  combat, dungeon, menu, and save transitions.

September 2026 status: `ScreenRuntime` now owns the sole direct event-queue
read, the 60 FPS clock, normalized key/text/pointer payloads, and tested
push/replace/pop/quit semantics. Existing blocking flows consume events through
the centralized compatibility boundary. Their conversion into native stack
states—and transition tests for the complete representative route—remains the
Phase 3 exit work.

December 2026 shared-family slice: load-game and Yes/No/information confirmations
now implement the runtime lifecycle. Deletion, cancellation, invalid-save notices,
and failed-delete recovery stay on one stack and event pump. Synchronous public
adapters remain for unmigrated callers. The runtime translates native finger
coordinates, filters SDL's duplicate touch mouse events, and maps conventional
joystick buttons/hats; analog axes and configurable layouts remain deferred.
Transitions discard stale batch input, retain held-control release guards, and
continue processing quit/display events. Connected controllers are opened and
closed with runtime sessions; reconnecting held controls cannot activate a modal.
Display changes update native surfaces, parent backgrounds, popup text layout,
and hitboxes without flipping from screen draw helpers. The
[GUI runtime contract](../src/ui_pygame/gui/GUI_README.md#load-and-confirmation-runtime-contract)
records extension rules and compatibility limits. The dedicated-state follow-up
below extends this slice; application orchestration and hardware/visual acceptance
remain Phase 3 work.

Shared-family follow-up: choice/reward and story-choice popups, `BasePopupMenu`
descendants, town/location/shop/storage selectors, race/class/vow/promotion previews,
level-up/loot/created-character/companion-detail acknowledgements, quantity/code
forms, and naming editors now expose configured states. Their child selection and
confirmation chains use the same stack. Illustrated map notices retain optional
artwork without a nested presenter loop. Naming separates committed Unicode text
from IME composition and suspends SDL text input while a confirmation is active.
Existing synchronous entry points remain boundaries for unmigrated managers.

Dedicated-state follow-up: story sequencing/history/fades, spatial town navigation,
character/progression/shortcut workspaces, dungeon entry/exploration/map, and combat
encounter/decision/presentation now have lifecycle controllers. They retain their
own navigation and phase rules rather than adopting selector policy. Rendering
components and gameplay services stay separate. The application root composes title,
creation, save restoration, opening story, town/shop menus, settings, character workspace and
dungeon entry/exploration. Location services with synchronous managers use explicit
frame-loop handoffs; deeper shop, quest and core tile callbacks remain synchronous.
Town and dungeon
now share `GameMenuState`, including Statistics and child display-settings flows
with cancellation and display reflow on the same runtime stack. Desktop
headless coverage is not native hardware acceptance or a complete mobile UX.
The [shared family contract](../src/ui_pygame/gui/GUI_README.md#shared-selector-and-modal-family)
records state factories, return values, and editing behavior.

## Phase 4 — Resource, Save, And Distribution Readiness

State: `Deferred`

Purpose: make runtime resources and persistence reliable outside the current
desktop PyInstaller model.

Scope:

- Keep [`src.paths`](../src/paths.py) as the sole resource and writable-data
  authority; extend it through tested platform adapters rather than scattered
  Android checks.
- Define an explicit save checkpoint policy: safe foreground transitions,
  return-to-menu, and Android pause/background must not leave a partial save.
- Separate production runtime assets from source atlases, review sheets, and
  generation inputs.
- Establish asset budgets for compressed package size, first-load time, and
  bitmap/audio memory. Convert or recompress oversized audio and art only with
  perceptual review.
- Keep the current desktop PyInstaller build reproducible while introducing a
  platform-neutral release manifest and smoke-test contract.

Exit gate:

- Resource and writable-data tests pass for checkout, frozen desktop, and a
  mocked mobile platform path.
- Interrupted saves remain atomic and versioned-save behavior is unchanged.
- The runtime asset manifest is explicit, reviewable, and does not include
  source-only files.
- Desktop distribution smoke tests continue to pass.

## Phase 5 — Touch-First Presentation Layer

State: `Deferred`

Purpose: implement Android-quality interaction while retaining the same Pygame
frontend on desktop. This phase must be usable with a mouse before an APK
exists.

Scope:

- Add touch event normalization to the Phase 1 input boundary, including tap,
  press/release, drag, long-press only where it materially improves inspection,
  and safe scrolling.
- Provide contextual on-screen controls: movement/turn/interact in dungeon
  navigation; visible confirm/back and target controls in combat; direct taps
  for menus and inventory.
- Use the side space created by a centered landscape logical canvas for mobile
  controls rather than shrinking core gameplay panels beyond readability.
- Ensure all primary actions are reachable with one hand where practical and
  use touch targets appropriate for a phone, not desktop button dimensions.
- Add an on-screen menu/back affordance rather than relying on a hardware
  keyboard or Android system Back behavior alone.
- Review character naming and other text-entry flows with the Android soft
  keyboard in mind.

Non-goals:

- Do not require portrait orientation.
- Do not reproduce hover-only information architecture; touch must have an
  explicit inspection path.
- Do not replace desktop mouse/keyboard UI with oversized mobile controls when
  a pointer-capable layout is clearer.

Exit gate:

- The full representative route can be completed using touch simulation or a
  touch-capable desktop device without a keyboard.
- Dungeon navigation, all combat action/target selection, scrolling, modal
  acknowledgement, menus, and text entry have explicit touch behavior.
- Manual readability review passes on at least one phone-class and one
  tablet-class logical profile.

## Phase 6 — Android Feasibility Spike

State: `Spec Gate`

Purpose: prove the selected packaging route before the project promises Android
support. This is a time-boxed experiment, not a production release.

Candidate route:

- Evaluate Pygame-CE with python-for-android/Buildozer and an SDL2-based
  Android bootstrap, pinned to reproducible versions. The existing `pygame`
  imports may remain compatible with Pygame-CE, but desktop parity must be
  verified before any dependency replacement is accepted.

Required spike outcomes:

1. Build an ARM64 debug APK from a clean Linux environment.
2. Install it on a physical Android phone.
3. Complete the representative route with real touch input.
4. Create, reload, and safely preserve a local save across background/resume.
5. Verify orientation lock, audio startup/fallback, soft keyboard, resource
   loading, and graceful low-memory behavior.
6. Record build duration, output size, runtime memory observations, known
   patches, and reproducibility steps.

Decision gate:

- **Promote Pygame Android support** only if the toolchain can be pinned,
  rebuilt from scratch, and exercised on real hardware without maintaining an
  unbounded fork of its native dependencies.
- **Pause Android delivery** if the package path requires recurring upstream
  patching, breaks core dependencies, or produces unacceptable stability or
  memory behavior. Retain Phases 1–5 because they still improve desktop.
- **Consider a separate mobile frontend** only through a new approved proposal
  that preserves `src/core/` and explicitly budgets the presentation rewrite.

## Phase 7 — Supported Desktop And Android Releases

State: `Deferred — Requires Phase 6 Promotion`

Purpose: turn a successful prototype into a maintainable released product.

Scope:

- Add a pinned Android build configuration, release manifest, signing process,
  version-code policy, and secret-free local build instructions.
- Add CI jobs for linting/package validation plus a manual or release-triggered
  signed Android build. Keep expensive artifact generation off ordinary source
  pushes unless a later CI policy changes that decision.
- Maintain a device matrix covering at least one current Android phone, one
  small/older phone profile, one tablet, and the supported desktop target.
- Add release smoke and manual certification checklists for install, upgrade,
  save compatibility, offline play, background/resume, audio, and touch.
- Decide distribution separately: internal testing/sideloading first, then a
  signed Android App Bundle and store requirements only when public release is
  approved.
- Define support policy for bug triage: gameplay rules remain shared; platform
  regressions receive frontend/distribution ownership and reproduction steps.

Exit gate:

- Desktop and Android artifacts are reproducible from documented pinned inputs.
- A versioned-save compatibility test demonstrates desktop-to-Android and
  Android-to-desktop transfer only if that transfer is explicitly supported;
  otherwise the UI clearly communicates platform-local saves.
- The release candidate completes the device matrix without blocker defects.
- The Android release path has an owner for SDK/toolchain updates and signing.

## Future Decisions Explicitly Deferred

The following require a separate proposal after Android support is stable:

- iOS or iPadOS support.
- Browser/WebAssembly distribution.
- Portrait mode, foldable-specific layouts, and split-screen support.
- Cloud saves, accounts, cross-device synchronization, achievements, or
  telemetry.
- A new Godot, Kivy, Flutter, native Android, or other non-Pygame frontend.
- Store monetization, purchases, ads, online services, or platform-specific
  social features.

## Validation Matrix

Every promoted phase must state which rows it changes and run focused evidence.

| Area | Desktop keyboard/mouse | Desktop controller | Android touch | Required evidence |
| --- | --- | --- | --- | --- |
| Menu and modal navigation | Required | Required where supported | Required after Phase 5 | Unit transitions plus manual route |
| Dungeon navigation | Required | Required where supported | Required after Phase 5 | Input and manual route |
| Combat action and target selection | Required | Required where supported | Required after Phase 5 | Focused combat regressions plus manual route |
| Character and inventory screens | Required | Preferred | Required after Phase 5 | Layout and touch inspection |
| Save/load and interruption | Required | N/A | Required after Phase 6 | Persistence regression and device test |
| Audio and lifecycle | Required | N/A | Required after Phase 6 | Manual device test and fallback coverage |
| Distribution | PyInstaller remains required | N/A | Required after Phase 7 | Clean-build smoke test |

## Relationship To Existing Documents

- [`ARCHITECTURE.md`](ARCHITECTURE.md) remains the authority for runtime
  boundaries, paths, saves, and current distribution behavior. Update it when
  a phase changes a shipped boundary.
- [`DEVELOPMENT_ROADMAP.md`](DEVELOPMENT_ROADMAP.md) owns when this work may be
  promoted. Update its state in the same change as any phase promotion or
  completion.
- [`PRESENTATION_ASSET_DESIGN_GATES.md`](PRESENTATION_ASSET_DESIGN_GATES.md)
  owns presentation and asset decisions; use it for concrete asset changes.
- [`SOUND_SYSTEM.md`](SOUND_SYSTEM.md) owns audio routing and fallback behavior.
- [`FOUNDATIONAL_REFACTOR_PLAN.md`](FOUNDATIONAL_REFACTOR_PLAN.md) remains the
  authority for combat action, targeting, timing, visibility, and save-boundary
  contracts. Mobile work must not reopen those decisions by inference.

When implementation begins, each pull request should name its phase, preserve
the current core/save contracts, update the applicable owner document, and
include the focused automated and manual validation it ran.
