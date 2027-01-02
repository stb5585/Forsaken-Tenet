# Architecture

This document describes the supported runtime boundaries after the
`improvements` stabilization pass. Design-gate documents own future gameplay
decisions; this document owns the shape of the application.

## Runtime Boundaries

Allowed dependency direction (arrows point from caller to dependency):

```text
game_pygame.py   --> ui_pygame   --> core, ui_common
game_terminal.py --> ui_terminal --> core, ui_common
core, ui_common  --> contracts (no runtime dependencies)
```

The table below is the complete internal layer policy, including shared paths.
Each layer may depend on itself. The two frontend entry points are separate;
no runtime layer may import either entry point.

| Importing layer | Permitted internal dependencies | Permitted third-party import roots |
| --- | --- | --- |
| Foundation (`src`, `src.paths`) | Foundation | None |
| Contracts (`src.core.contracts`) | Contracts | None |
| Core (`src.core` excluding contracts) | Foundation, contracts, core | `numpy`, `yaml` |
| Shared UI (`src.ui_common`) | Foundation, contracts, shared UI | None |
| Pygame (`src.ui_pygame`) | Foundation, contracts, core, shared UI, Pygame | `PIL`, `numpy`, `pygame` |
| Desktop entry point (`game_pygame.py`) | Foundation, contracts, core, shared UI, Pygame, desktop entry point | None |
| Terminal (`src.ui_terminal`) | Foundation, contracts, core, shared UI, terminal | None |
| Terminal entry point (`game_terminal.py`) | Terminal, terminal entry point | None |

The standard library is available in every layer, except known display/device
modules (Pygame, curses, tkinter and related roots) are excluded from
foundation, contracts, core and shared UI. Curses belongs to the terminal layer;
Pygame and other graphics libraries are not permitted in terminal runtime code.
Neither frontend may import the other. Third-party roots correspond to
declared runtime dependencies in [pyproject.toml](../pyproject.toml).
A new dependency or architectural layer requires a reviewed change to this
policy; do not use unqualified imports or dynamic loading to bypass it.

`src/ui_common/` contains reusable frontend helpers and dungeon view models.
`src/paths.py` provides shared resource and writable-data paths. The
[dependency inventory](DEPENDENCY_INVENTORY.md) records the measured graph,
existing circular groups and the enforcement baseline.

`src/core/` is the UI-independent game engine. It owns characters, progression,
combat, encounters, items, quests, maps, persistence, events, and content
loading. Core code must not render, poll Pygame input, or require a display.

Raw JSON access and its shared cache live in `src/core/data/content_store.py`;
`data_loader.py` builds gameplay-aware values and re-exports raw loading for
existing consumers. Quest identity uses only the raw store. Bestiary drop hints
depend on an inventory protocol, not the concrete enemy implementation.

Checkout-only analysis and export tools live in `tools/analytics/` and
`tools/spreadsheet_exports.py`; the combat presenter preview is also a tool.
Tools may import runtime modules, but runtime modules may not import tools.
Distribution packaging does not include these development tools.

`story_models.py` owns shared story presentation data, and the story scene
injects its choice popup factory into the runtime choice state. The runtime
does not import the scene.

`src/ui_pygame/` is the supported player-facing frontend. It translates input
into core operations and renders core state and results. The original
curses UI remains in Git history at commit `a980649`.
The new [terminal playtest frontend](TERMINAL_PLAYTEST.md) is a checkout-only
development surface under `src/ui_terminal`, not a supported campaign runtime.
Its input loop adapts the archived selector to shared `UiCommand` values,
calls the same character factory, progression and battle APIs, and isolates
all writable data before importing the core. The retired callback
compatibility layer is not restored.

Shared dungeon interaction policy lives in
`src/core/dungeon_interactions.py`: movement commitment, terrain/door checks,
stair landing, lock consent and consumption, mimic setup, and staged chest
rewards. Frontends own modal timing, battle display and loot presentation;
unported scripted story flows are blocked by the terminal allowlist. Existing
trap, gathering and quest-location services remain authoritative.
`src/core/special_dungeon.py` coordinates fixed instance passage consent,
record/environment inspection, passive notices, local guard retreat,
warp authorization, relic and vault collection. Boulder reward eligibility
and claims live with their tile implementation. Both frontends call these
operations; tile and quest APIs retain the authored gates, coordinates and
persisted flags. No frontend calls the other.

`src/core/combat/action_interface.py` owns shared combat selector eligibility
and option catalogs (spells, skills, scrolls, summons and contract terms).
Both frontends retain presentation, stage secondary choices before executing
a core intent, and clear temporary weapon/contract parameters after the
attempt. Terminal support turns use the BattleEngine owner-support API;
target scopes derive from the actual acting ability owner. Permanent class
choices use the shared promotion preview and `purchase_node` transaction,
including the familiar type catalog and Xenid validation; no terminal-only
progression rules are introduced.

`src/core/town_services.py` owns the shared public shop catalogs, price and
quantity quotes, purchase/sale and locker transfers, quartermaster milestone
deposits and crafting/service eligibility. `src/core/character_management.py`
shares inventory use eligibility, discard and unequip operations. The existing
inventory transfer primitive preserves actual carried instances and the core
equipment transaction rejects replacements that cannot be returned to
inventory. Both frontends retain their presentation and confirmations; town
services rely on the existing progression, quest and class-system contracts.
Terminal town recovery calls the existing Player town-rest operation on arrival.

`ScreenRuntime` owns the Pygame event pump and migrated screen lifecycle. The
main menu and shared selector/modal family use normalized input and explicit stack
transitions. This includes load, choice/reward, popup menus, town/shop/storage
selectors, creation/promotion selection, acknowledgements, numeric forms, and
Unicode naming. Nested selectors and confirmations share their parent's runtime;
legacy `navigate()`/`show()` adapters start standalone sessions for unmigrated callers.
The runtime forwards display notifications through the presenter, and migrated
screens rebind the active surface and layout before hit testing and rendering.
See the [GUI runtime contract](../src/ui_pygame/gui/GUI_README.md#load-and-confirmation-runtime-contract)
and [mobile roadmap](MOBILE_PLATFORM_ROADMAP.md#phase-3--screen-runtime-and-modal-migration)
for the remaining conversion boundary. `SharedScreen` composes view callbacks and
domain action generators that yield child states; it never owns a second event
pump. SDL text-input sessions follow the active editor across child transitions.

Dedicated states in `story_runtime.py`, `town_runtime.py`, `workspace_runtime.py`,
`dungeon_runtime.py`, and `combat_runtime.py` share lifecycle infrastructure without
using selector policy. Existing views render; core managers retain rule ownership.
Child continuations preserve drafts, encounter identity, and one-time mutations.
Main-story normalization retains the live outer dictionary: inventory/quest-access
refresh may occur while a story flow is suspended in combat. Nested values are
normalized anew; callers should read them from the live mapping when needed.
Dungeon presentation remains conditional on dirty state. The production
application flow now owns title, creation, save restoration, opening story, town
selection, shop menus, settings, character workspace and dungeon entry/exploration on one
stack. Synchronous service calls at application location, shop transaction and identified tile boundaries suspend the
frame loop before invoking legacy managers; their deeper shop/quest and core
tile callback APIs retain compatibility behavior. `GameMenuState` composes
contextual town/dungeon navigation, Statistics, confirmations,
and display settings on the same stack. Town opens Menu with Esc and Character
Menu with C; debug saves remain restricted to debug mode. Combat effects drain before the next result hold,
so impact presentation starts with the damage frame without resolving actions twice.

## Domain map

Use this table to find the runtime owner and the first relevant verification
surface; the [documentation index](README.md) points to the design authority
for each domain.

| Domain | Runtime / data owner | Verification entry point |
| --- | --- | --- |
| Ability identity and progression | [contracts](../src/core/contracts/), [abilities](../src/core/abilities/), [YAML](../src/core/data/abilities/), [loader](../src/core/data/ability_loader/), [progression](../src/core/progression/) | [Foundational contracts](../tests/core/test_foundational_contracts.py), [data-driven abilities](../tests/test_data_driven_abilities.py) |
| Combat, targeting and effects | [combat](../src/core/combat/), [effects](../src/core/effects/), [enemies](../src/core/enemies/) | [Battle engine](../tests/core/test_battle_engine.py), [action interface](../tests/core/test_combat_action_interface.py), [contact](../tests/core/test_contact_resolution.py) |
| Story, quests and world | [story](../src/core/main_story.py), [quest access](../src/core/quest_access.py), [quest progress](../src/core/quest_progress.py), [content](../src/core/data/content/), [maps](../src/core/data/maps/), [tiles](../src/core/map_tiles/) | [Campaign checkpoints](../tests/integration/test_campaign_checkpoints.py), [quest progress](../tests/core/test_quest_progress.py) |
| Items and town | [items](../src/core/items/), [town](../src/core/town.py), [town services](../src/core/town_services.py) | [Equipment](../tests/core/test_equipment.py), [town](../tests/core/test_town.py) |
| Persistence and application paths | [save system](../src/core/save_system/), [paths](../src/paths.py) | [Save manager](../tests/integration/test_save_system_manager.py), [project paths](../tests/test_project_paths.py) |
| Rendering and input | [screen runtime](../src/ui_pygame/screen_runtime.py), [GUI](../src/ui_pygame/gui/), [shared UI helpers](../src/ui_common/) | [Runtime](../tests/ui_pygame/test_screen_runtime.py), [dedicated states](../tests/ui_pygame/test_dedicated_screen_runtime.py), [render smoke](../tests/ui_pygame/test_dungeon_renderer_smoke.py) |

## Public Package APIs

Callers should import package-owned types from stable package entry points when
one exists, including `src.core.character`, `src.core.abilities`,
`src.core.combat.battle_engine`, `src.core.events`, and
`src.core.save_system`. Their `__init__.py` imports are intentional public or
compatibility re-exports, so lint configuration exempts only package
initializers from unused-import reporting.

Compatibility re-exports are transitional, but they must not be removed just
because an implementation was split into modules. A later cleanup should first
inventory external and internal callers, document a replacement import for
each symbol, add a deprecation period where practical, and remove the alias in
a separately announced breaking release.

## Foundational Contracts

Dependency-free contracts in `src/core/contracts` define ability identity and
taxonomy, actor-relative targeting, action references and availability,
timeline entries, visibility observations, and combat-resource presentation.
Core systems and Pygame may depend on these models; the contracts do not depend
on either runtime. This keeps validation, persistence, simulation, and
presentation on one vocabulary.

The contract layer may import only Python standard-library modules and other
modules within `src.core.contracts`. The [context checker](../tools/check_agent_context.py)
checks static Python imports in that package, including relative imports;
CI retains this existing invariant and runs the broader
[dependency gate](../tools/check_dependencies.py) for all runtime Python modules.
The gate forbids reverse layer dependencies in every import scope, rejects
unapproved external imports, and rejects every new eager cycle. All-scope
cycles that include deferred or type-only imports are tracked by exact strongly
connected component membership in [the baseline](../tools/dependency_baseline.json).
Those groups may shrink or split, but may not grow, merge, or be joined by new
cycles without an explicitly reviewed architecture decision. When debt shrinks,
remove stale members from the baseline in the same change; do not expand the
baseline to make CI pass.

Use `./.venv/bin/python tools/check_dependencies.py --report /tmp/dependencies.json`
to inspect resolved module edges, import scopes, source lines, and cycle groups.
The checker is static and intentionally does not prove full Python initialization
order, dynamic dispatch, or transitive third-party dependency behavior.

The YAML taxonomy validator enforces complete closed enum values and registered
namespaced traits for migrated definitions. Its exact legacy allowlist must
shrink whenever a family migrates and becomes an error once complete
validation is enabled.

## Combat Actions And Targets

The Pygame combat manager drives `BattleEngine`; the engine owns the combat
state and never reads input. A requested action is represented by an immutable
`ActionIntent` containing an action ID, optional migration choice, and stable
encounter target IDs. The internal dispatcher uses `engine_action` to resolve
canonical IDs to command names. Canonical `TargetScope` values are
actor-relative: no target, self, single opponent, and all opponents.
`TargetLossPolicy` determines whether a committed action stays locked,
retargets to focus, or uses a roster snapshot. Runtime, ability configuration,
results, events, and UI share the contract enums. Only legacy YAML ingestion
normalizes enemy-named scope strings; no separate runtime enum exists.

The engine validates the intent, expands and resolves targets against the live
`CombatEncounter`, executes the action, and returns an `ActionResult` with a
machine-readable validation code when rejected. The actor cycle now owns
virtual readiness timestamps: initial seeded jitter and bounded Luck head
starts determine the first opportunity, while current effective Speed advances
readiness against the encounter-start median. Pre-turn and post-turn results
carry status and resolution effects, and `BattleOutcome` carries final
settlement. Events and the battle logger observe this flow without becoming the
source of combat truth.

Selected shield, Mage, Oath and status/healing hooks propagate unexpected rule
exceptions instead of returning ordinary combat results. Neutral eligibility
outcomes remain explicit guards. The exact migrated paths and remaining audit
scope are in [Combat Mechanic Failure Boundaries](COMBAT_BALANCE_DESIGN_GATES.md#combat-mechanic-failure-boundaries).
This boundary adds no transaction rollback or automatic retry after partial
HP/MP/reaction mutations. Optional event subscribers keep their separate logged,
bounded dispatch-failure diagnostics.

Status-effect resolution now delegates to ordered, focused tick phases from
`Character.effects()`. A typed lifecycle-hook boundary keeps class integrations
in the existing lifecycle owner without expanding the all-scope cyclic
component baseline. The refactor retains existing effect-map mutation and
early-exit semantics. More extensive typed modifier pipelines (including weapon
damage and explicit combat context/result models) remain deferred pending
compatibility tests and design approval.

## Saves

Save files are stamped with root `schema_version: 3`. Unmarked, version-1,
version-2, and unknown-version saves remain visible with an explanatory status
but cannot be loaded; the pre-release campaign reset has no migration path.
Version 3
uses canonical registries and stores six typed action-bar slots as ability-slug
or item-ID references. Unknown IDs reject the entire load without rewriting the
file. Missing item inventory never deletes the assignment. Combat
timelines, visibility observations, encounters, and mid-combat state remain
runtime-only. Optional `additional_transient_companions` state preserves the
extra Plural Conjuration helper.
Locked-chest tile state stores `lock_recovered` so quest materials cannot repeat;
older opened chests without the flag permit one recovery. Unturned Loose Ends
objectives refresh to Chest Locks, while turned-in history remains unchanged.

`SaveManager` uses typed result codes and atomic replacement so an interrupted
write does not leave a partially written current save. Any future schema change
must explicitly choose a new reset or migration before implementation.

## Resources And Writable Data

`src.paths` is the path authority. In a checkout, resources resolve from the
repository root; in a PyInstaller process they resolve from `sys._MEIPASS`.
Packaged maps live under `src/core/data/maps/`, and Pygame assets live under
`src/ui_pygame/assets/`. Runtime code must not use the current working directory
to find either category.

Saves, temporary files, configuration, and debug logs use the platform user-data
directory: `%LOCALAPPDATA%` on Windows, `~/Library/Application Support` on
macOS, and `$XDG_DATA_HOME` or `~/.local/share` on Linux. The
`FORSAKEN_TENET_DATA_DIR` environment variable provides an explicit test and
development override.

## Distribution

The supported portable model is a PyInstaller onedir application built from
`packaging/forsaken_tenet.spec` with
`./.venv/bin/python tools/build_distribution.py --clean`. The bundle includes
runtime maps and assets but excludes documentation review sheets. Its
`--smoke-test` mode initializes headless Pygame, checks representative images
and maps, and verifies writable user-data directories without entering an
interactive loop.

Ordinary CI pushes validate source only. Artifact construction, headless frozen
startup, and artifact upload run only for a manual workflow dispatch or a
published release. Linux is the only verified artifact target during
development; Windows and macOS packaging are deferred until the
pre-distribution milestone.
