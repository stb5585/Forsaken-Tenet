"""Dedicated state-machine regressions through one real runtime and core services."""

from types import SimpleNamespace

import pygame
import pytest

from src.core import enemies, map_tiles
from src.ui_pygame.gui.combat_manager import GUICombatManager
from src.ui_pygame.gui.combat_runtime import CombatInputState, CombatTurnState
from src.ui_pygame.gui.modern_character_screen import ModernCharacterScreen
from src.ui_pygame.gui.progression_screen import ProgressionScreen
from src.ui_pygame.gui.story_runtime import StoryHistoryState
from src.ui_pygame.gui.story_scene import StoryBeat, StorySceneScreen
from src.ui_pygame.gui.town_navigation import TownNavigationScreen
from src.ui_pygame.screen_runtime import ScreenRuntime
from tests.test_framework import TestGameState

from .test_shared_flow_runtime import ui


class Clock:
    def tick(self, fps):
        return 100


def key(code, pressed=True):
    return pygame.event.Event(pygame.KEYDOWN if pressed else pygame.KEYUP, key=code)


def app(presenter, state):
    return ScreenRuntime(presenter.screen, state, clock=Clock(), presenter=presenter)


def test_dialogue_reveal_history_resume_and_resize_do_not_replay_beats(ui, monkeypatch):
    presenter, _, frame, _ = ui
    presenter.story_dialogue_cps = 10
    view = StorySceneScreen(presenter, "Story")
    state = view.configure_dialogue(
        (StoryBeat("Narrator", "A long first sentence."), StoryBeat("Narrator", "Second."))
    )
    runtime = app(presenter, state)
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested runtime"))
    frame(runtime, key(pygame.K_RETURN))
    assert state.force_complete and len(view.transcript) == 1
    frame(runtime, key(pygame.K_RETURN))  # Still held; cannot advance.
    assert len(view.transcript) == 1
    frame(runtime, key(pygame.K_h))
    assert isinstance(runtime.current, StoryHistoryState)
    elapsed = state.elapsed_ms
    frame(runtime, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert state.elapsed_ms == elapsed and len(view.transcript) == 1
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_h, False), key(pygame.K_ESCAPE))
    frame(runtime, key(pygame.K_ESCAPE, False), key(pygame.K_RETURN))
    assert len(view.transcript) == 2 and view.width == 800
    runtime.quit()


def test_spatial_town_state_preserves_node_across_resize(ui):
    presenter, _, frame, _ = ui
    view = TownNavigationScreen(presenter)
    runtime = app(presenter, view.configure())
    frame(runtime, pygame.event.Event(pygame.JOYHATMOTION, instance_id=1, hat=0, value=(1, 0)))
    assert view.current_node_key == "Shops"
    frame(runtime, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert view.current_node_key == "Shops"
    frame(runtime, pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=1, button=0))
    assert not runtime.running


def test_progression_declined_discard_preserves_draft_and_points(ui, monkeypatch):
    presenter, _, frame, _ = ui
    player = TestGameState.create_player(class_name="Warrior", level=2)
    view = ProgressionScreen(presenter, player)
    view.pending_attributes = {"strength": 1}
    before = (player.stats.strength, player.progression.unspent_attribute_points)
    runtime = app(presenter, view.configure())
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested runtime"))
    frame(runtime, key(pygame.K_ESCAPE))
    assert runtime.depth == 2
    frame(runtime, key(pygame.K_ESCAPE, False), key(pygame.K_RIGHT))
    frame(runtime, key(pygame.K_RETURN))  # No
    assert view.pending_attributes == {"strength": 1}
    assert (player.stats.strength, player.progression.unspent_attribute_points) == before
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_ESCAPE))
    frame(runtime, key(pygame.K_ESCAPE, False), key(pygame.K_RETURN))  # Yes
    assert not runtime.running and not view.pending_attributes
    assert (player.stats.strength, player.progression.unspent_attribute_points) == before


def test_character_inventory_child_uses_same_stack_and_returns_to_same_tab(ui, monkeypatch):
    presenter, _, frame, _ = ui
    player = TestGameState.create_player(class_name="Warrior", level=2)
    view = ModernCharacterScreen(presenter)
    runtime = app(presenter, view.configure(player, flush_events=False, require_key_release=False))
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested runtime"))
    view.current_selection = view.menu_options.index("Inventory")
    tab = view.active_tab.key
    frame(runtime, key(pygame.K_RETURN))
    assert runtime.depth == 2
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_ESCAPE))
    assert runtime.depth == 1 and view.active_tab.key == tab
    runtime.quit()


@pytest.mark.parametrize("controller", [False, True])
def test_real_combat_wait_and_decision_do_not_execute_on_resize_or_cancel(
    ui, monkeypatch, controller
):
    presenter, _, frame, _ = ui
    player = TestGameState.create_player(class_name="Warrior", level=2)
    player.location_x, player.location_y, player.location_z = 2, 2, 1
    player.state = "fight"
    enemy = enemies.GiantRat()
    manager = GUICombatManager(presenter, None, SimpleNamespace(debug_mode=False))
    # Exercise the real engine and manager policy without loading scene art.
    monkeypatch.setattr(manager, "_render_combat_frame", lambda *args: None)
    monkeypatch.setattr(manager, "_refresh_combat_background", lambda *args: None)
    runtime = app(presenter, manager.configure(player, enemy, map_tiles.EmptyCavePath(2, 2, 1)))
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested runtime"))
    for _ in range(100):
        frame(runtime)
        if isinstance(runtime.current, CombatTurnState):
            break
    assert isinstance(runtime.current, CombatTurnState)
    before = (player.health.current, enemy.health.current, manager.engine.attacker)
    frame(runtime, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert (player.health.current, enemy.health.current, manager.engine.attacker) == before

    def control(button, pressed=True):
        return pygame.event.Event(
            pygame.JOYBUTTONDOWN if pressed else pygame.JOYBUTTONUP, instance_id=1, button=button
        )

    frame(runtime, control(3) if controller else key(pygame.K_y))
    assert isinstance(runtime.current, CombatInputState)
    frame(
        runtime,
        control(3, False) if controller else key(pygame.K_y, False),
        control(1) if controller else key(pygame.K_ESCAPE),
    )
    assert isinstance(runtime.current, CombatTurnState)
    assert (player.health.current, enemy.health.current, manager.engine.attacker) == before
    executions = []
    original_execute = manager.engine.execute_intent

    def execute(intent, **kwargs):
        executions.append(manager.engine.attacker)
        return original_execute(intent, **kwargs)

    monkeypatch.setattr(manager.engine, "execute_intent", execute)
    frame(
        runtime,
        control(1, False) if controller else key(pygame.K_ESCAPE, False),
        key(pygame.K_RETURN),
    )
    frame(runtime, key(pygame.K_RETURN, False))
    for _ in range(100):
        frame(runtime)
        if isinstance(runtime.current, CombatTurnState):
            break
    assert sum(actor is player for actor in executions) == 1
    runtime.quit()
    assert not manager.running and not manager._runtime_combat_active


def test_shortcut_drag_resize_cancels_without_changing_assignment(ui):
    from src.core.combat.action_interface import shortcut_presentations

    presenter, _, frame, _ = ui
    player = TestGameState.create_player(class_name="Warrior", level=2, spells=["Fireball"])
    view = ModernCharacterScreen(presenter)
    state = view.configure_action_layout(player)
    runtime = app(presenter, state)
    before = shortcut_presentations(player)
    assert state.action_rows
    position = state.action_rows[0][2].center
    frame(runtime, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position))
    assert state.dragged_action is not None
    frame(runtime, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert state.dragged_action is None
    frame(
        runtime, pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=state.slot_rows[0].center)
    )
    assert shortcut_presentations(player) == before
    frame(runtime, key(pygame.K_ESCAPE))
    assert not runtime.running


def test_loading_budget_and_quit_close_preparation(ui, monkeypatch):
    from src.ui_pygame.gui import dungeon_runtime

    presenter, _, frame, _ = ui
    work, closed = [], []

    def prepare():
        try:
            while True:
                work.append(True)
                yield
        finally:
            closed.append(True)

    times = iter((0, 0.001, 0.006, 0.013))
    monkeypatch.setattr(dungeon_runtime, "perf_counter", lambda: next(times))
    manager = SimpleNamespace(presenter=presenter, _load_dungeon_background=lambda: None)
    state = dungeon_runtime.DungeonLoadingState(manager, "Loading", preparation=prepare())
    runtime = app(presenter, state)
    frame(runtime)
    assert len(work) == 2
    frame(runtime, pygame.event.Event(pygame.QUIT))
    assert closed == [True] and runtime.quit_requested


def test_loading_only_handles_expected_asset_errors(ui, caplog):
    from src.ui_pygame.gui.dungeon_runtime import DungeonLoadingState

    presenter, _, _, _ = ui
    manager = SimpleNamespace(presenter=presenter, _load_dungeon_background=lambda: None)

    def failing(error):
        yield
        raise error

    state = DungeonLoadingState(manager, "Loading", preparation=failing(OSError("asset")))
    state.update(0.1)
    assert state.preparation is None and "prewarm stopped" in caplog.text
    state = DungeonLoadingState(manager, "Loading", preparation=failing(ValueError("contract")))
    with pytest.raises(ValueError, match="contract"):
        state.update(0.1)
    state.exit()


def test_story_fades_remain_responsive_to_resize_cancel_and_quit(ui):
    from src.ui_pygame.gui.presentation_asset_screens import StoryCardSequence
    from src.ui_pygame.gui.story_runtime import BlackFadeState

    presenter, _, frame, _ = ui
    view = StoryCardSequence(presenter, ["First passage", "Second passage"])
    runtime = app(presenter, view.configure(fade_in_ms=1000))
    frame(runtime, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert view.width == 800 and view.page_index == 0
    frame(runtime, key(pygame.K_ESCAPE))
    assert not runtime.running
    state = BlackFadeState(presenter, 1000, 500)
    runtime = app(presenter, state)
    frame(runtime)
    frame(runtime, pygame.event.Event(pygame.QUIT))
    assert runtime.quit_requested and not runtime.running


def test_slot_result_is_rolled_once_across_resize_and_timed_reveal(ui, monkeypatch):
    from src.ui_pygame.gui.combat_manager import core

    presenter, _, frame, _ = ui
    player = TestGameState.create_player(class_name="Warrior", level=2)
    player.state = "fight"
    enemy = enemies.GiantRat()
    manager = GUICombatManager(presenter, None, SimpleNamespace(debug_mode=False))
    rolls = []
    monkeypatch.setattr(
        core.random, "sample", lambda deck, count: rolls.append(count) or list(deck[:count])
    )
    monkeypatch.setattr(manager, "_slot_symbol_surfaces", lambda: [])
    state = manager._configure_slot_reveal(player, enemy)
    draws = []
    state.draw = lambda count, final=False: draws.append((count, final))
    runtime = app(presenter, state)
    frame(runtime, key(pygame.K_RETURN))  # Cannot acknowledge before reveal completes.
    assert runtime.running
    frame(
        runtime,
        key(pygame.K_RETURN, False),
        pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)),
    )
    for _ in range(12):
        frame(runtime)
    assert draws[-1] == (3, True) and rolls == [3]
    frame(runtime, key(pygame.K_RETURN))
    assert not runtime.running and state.result == state.spin and rolls == [3]


def test_parent_reflows_after_child_rebinds_the_same_view(ui):
    from src.ui_pygame.gui.runtime_state import RuntimeState
    from src.ui_pygame.screen_runtime import ScreenTransition

    presenter, _, frame, _ = ui
    layouts = []
    view = SimpleNamespace(presenter=presenter)

    class State(RuntimeState):
        def reflow(self):
            layouts.append((self, self.view.width))

        def render(self, surface):
            pass

        def on_input(self, event):
            if event.pressed:
                return ScreenTransition.pop()
            return None

    parent = State(view)
    child = State(view)
    runtime = app(presenter, parent)
    runtime.push(child)
    frame(runtime, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    frame(runtime, key(pygame.K_ESCAPE))
    assert runtime.current is parent
    assert (parent, 800) in layouts
    runtime.quit()


def test_dungeon_idle_map_movement_and_quit_use_one_runtime(ui, monkeypatch):
    from src.ui_pygame.gui.dungeon_manager import DungeonManager, core
    from src.ui_pygame.gui.dungeon_runtime import DungeonLoadingState, DungeonMapState

    presenter, _, frame, _ = ui
    player = TestGameState.create_player(class_name="Warrior", level=2)
    player.location_x, player.location_y, player.location_z = 2, 2, 1
    player.facing = "north"
    player.world_dict = {(2, y, 1): map_tiles.EmptyCavePath(2, y, 1) for y in (1, 2)}
    monkeypatch.setattr(core, "DungeonRenderer", lambda presenter: SimpleNamespace())
    manager = DungeonManager(
        presenter, player, SimpleNamespace(debug_mode=False, player_char=player)
    )
    monkeypatch.setattr(manager, "_load_dungeon_background", lambda: None)
    monkeypatch.setattr(manager, "_suppress_navigation_input", lambda **kwargs: None)
    monkeypatch.setattr(manager, "_check_random_cry", lambda: None)

    def loading(*args, **kwargs):
        yield DungeonLoadingState(manager, "Entry", duration=0)

    monkeypatch.setattr(manager, "_show_dungeon_loading_screen_flow", loading)
    renders, flips = [], []

    def render():
        renders.append(True)
        manager._cached_view = presenter.screen.copy()
        manager.view_dirty = manager.ui_dirty = False

    monkeypatch.setattr(manager, "_render", render)
    monkeypatch.setattr(pygame.display, "flip", lambda: flips.append(True))
    state = manager.configure()
    runtime = app(presenter, state)
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested runtime"))
    for _ in range(5):
        frame(runtime)
    assert state.ready
    initial = len(flips)
    frame(runtime)
    frame(runtime)
    assert len(flips) == initial
    frame(runtime, key(pygame.K_m))
    assert isinstance(runtime.current, DungeonMapState)
    position = (player.location_x, player.location_y, player.location_z)
    frame(runtime, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    frame(runtime, key(pygame.K_m, False), key(pygame.K_ESCAPE))
    assert (player.location_x, player.location_y, player.location_z) == position
    frame(runtime, key(pygame.K_ESCAPE, False), key(pygame.K_w))
    assert (player.location_x, player.location_y, player.location_z) == (2, 1, 1)
    frame(runtime, pygame.event.Event(pygame.QUIT))
    assert player.quit and not manager.running and runtime.depth == 0


def test_real_combat_victory_rewards_once_across_resize_and_acknowledgement(ui, monkeypatch):
    presenter, _, frame, _ = ui
    player = TestGameState.create_player(class_name="Warrior", level=2)
    player.location_x, player.location_y, player.location_z = 2, 2, 1
    player.state = "fight"
    enemy = enemies.GiantRat()
    manager = GUICombatManager(presenter, None, SimpleNamespace(debug_mode=True))
    monkeypatch.setattr(manager, "_render_combat_frame", lambda *args: None)
    monkeypatch.setattr(manager, "_refresh_combat_background", lambda *args: None)
    monkeypatch.setattr(manager, "_persist_debug_battle_log", lambda *args: None)
    runtime = app(presenter, manager.configure(player, enemy, map_tiles.EmptyCavePath(2, 2, 1)))
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested runtime"))
    for _ in range(100):
        frame(runtime)
        if isinstance(runtime.current, CombatTurnState):
            break
    assert isinstance(runtime.current, CombatTurnState)
    outcomes = []
    original = manager.engine.end_battle

    def end_battle():
        result = original()
        outcomes.append(result)
        return result

    monkeypatch.setattr(manager.engine, "end_battle", end_battle)
    frame(runtime, key(pygame.K_k))
    for _ in range(100):
        frame(runtime)
        if outcomes:
            break
    assert len(outcomes) == 1 and outcomes[0].result == "victory"
    gold = player.gold
    frame(runtime, key(pygame.K_k, False), pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    for _ in range(10):
        frame(runtime)
    assert len(outcomes) == 1 and player.gold == gold
    frame(runtime, key(pygame.K_RETURN))
    for _ in range(10):
        if not runtime.running:
            break
        frame(runtime)
    assert not runtime.running and len(outcomes) == 1 and player.gold == gold


def test_dedicated_runtime_annotations_resolve():
    import inspect
    from typing import get_type_hints

    from src.ui_pygame.gui import runtime_state

    for value in vars(runtime_state).values():
        if inspect.isfunction(value) and value.__module__ == runtime_state.__name__:
            get_type_hints(value)
    for value in vars(runtime_state.RuntimeState).values():
        if inspect.isfunction(value):
            get_type_hints(value)
