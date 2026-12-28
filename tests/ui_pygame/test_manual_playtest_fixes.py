"""Real runtime regressions for combat presentation and the contextual game Menu."""

from types import SimpleNamespace

import pygame
import pytest

from src.core import enemies, map_tiles
from src.ui_pygame.game import PygameGame
from src.ui_pygame.gui.combat_manager import GUICombatManager
from src.ui_pygame.gui.combat_runtime import (
    CombatDamageFlashState,
    CombatPauseState,
    combat_action_result,
)
from src.ui_pygame.gui.confirmation_popup import ChoicePopup, ConfirmationPopup
from src.ui_pygame.gui.game_menu import GameMenuState
from src.ui_pygame.screen_runtime import ScreenRuntime
from tests.test_framework import TestGameState

from .test_dedicated_screen_runtime import app, key
from .test_shared_flow_runtime import ui


def test_nested_combat_actions_present_damage_and_flash_before_result_hold():
    manager = SimpleNamespace(_runtime_presentations=[])
    result_frame, flash, hold = (SimpleNamespace(name=name) for name in ("damage", "flash", "hold"))
    actions = []

    def action():
        actions.append("damage once")
        manager._runtime_presentations.extend((result_frame, flash))
        yield hold
        return "done"

    flow = combat_action_result(manager, combat_action_result(manager, action()))
    assert next(flow) is result_frame
    assert next(flow) is flash
    assert next(flow) is hold
    with pytest.raises(StopIteration) as ended:
        next(flow)
    assert ended.value.value == "done" and actions == ["damage once"]


def test_enemy_damage_flash_does_not_wait_behind_result_hold(ui, monkeypatch):
    presenter, _, frame, _ = ui
    player = TestGameState.create_player(class_name="Warrior", level=2)
    player.state, player.encumbered = "fight", True
    player.location_z = 1
    enemy = enemies.GiantRat()
    manager = GUICombatManager(presenter, None, SimpleNamespace(debug_mode=False))
    monkeypatch.setattr(manager, "_render_combat_frame", lambda *args: None)
    monkeypatch.setattr(manager, "_refresh_combat_background", lambda *args: None)
    runtime = app(presenter, manager.configure(player, enemy, map_tiles.EmptyCavePath(2, 2, 1)))
    before = player.health.current
    damaged_at = None
    for index in range(100):
        frame(runtime)
        if manager.engine is not None:
            monkeypatch.setattr(manager.engine, "get_enemy_action", lambda: ("Attack", None))

            def hit():
                target = manager.engine.defender
                target.health.current -= 1
                return f"{enemy.name} strikes {target.name} for 1 damage.\n"

            # This checks presentation order; random contact misses would leave
            # the test waiting at the player's next decision without damage.
            monkeypatch.setattr(manager.engine, "_execute_attack", hit)
        if player.health.current < before and damaged_at is None:
            damaged_at = index
        if isinstance(runtime.current, CombatDamageFlashState):
            assert damaged_at is not None and index - damaged_at <= 2
            break
        if damaged_at is not None and isinstance(runtime.current, CombatPauseState):
            assert runtime.current.remaining == 0
    else:
        pytest.fail("enemy damage did not present a flash")
    runtime.quit()


def menu_game(presenter, in_town):
    game = PygameGame.__new__(PygameGame)
    game.presenter = presenter
    game.player_char = TestGameState.create_player(class_name="Warrior", level=2)
    game.player_char.location_z = 0 if in_town else 1
    game.debug_mode = False
    presenter.fullscreen = False
    presenter.resolution_choices = lambda: [
        ("1024 × 768", (1024, 768)),
        ("1366 × 768", (1366, 768)),
    ]
    return game


@pytest.mark.parametrize("in_town", [False, True])
def test_menu_statistics_child_resize_and_cancel_share_one_stack(ui, monkeypatch, in_town):
    presenter, _, frame, _ = ui
    game = menu_game(presenter, in_town)
    state = GameMenuState(
        SimpleNamespace(presenter=presenter), game, game.player_char, in_town=in_town
    )
    runtime = app(presenter, state)
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested runtime"))
    frame(runtime)
    assert isinstance(runtime.current.view, ChoicePopup)
    assert runtime.current.view.title == "Menu"
    assert "Character Menu" not in runtime.current.view.options
    assert "Save Game" not in runtime.current.view.options
    runtime.current.view.current_selection = runtime.current.view.options.index("Statistics")
    frame(runtime, key(pygame.K_RETURN))
    assert isinstance(runtime.current, ConfirmationPopup) and runtime.depth == 2
    assert "Adventure Statistics" in runtime.current.message
    frame(
        runtime,
        key(pygame.K_RETURN, False),
        pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)),
    )
    assert runtime.current.width == 800
    frame(runtime, key(pygame.K_ESCAPE))
    frame(runtime)
    assert not runtime.running and state.result == "statistics"


def test_menu_settings_children_apply_resize_and_return_without_nested_runtime(ui, monkeypatch):
    presenter, _, frame, _ = ui
    game = menu_game(presenter, True)
    applied = []

    def display(**kwargs):
        applied.append(kwargs)
        presenter.handle_display_event(
            pygame.event.Event(pygame.VIDEORESIZE, size=kwargs["resolution"])
        )

    presenter.apply_display_mode = display
    state = GameMenuState(
        SimpleNamespace(presenter=presenter), game, game.player_char, in_town=True
    )
    runtime = app(presenter, state)
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested runtime"))
    frame(runtime)
    runtime.current.view.current_selection = runtime.current.view.options.index("Settings")
    frame(runtime, key(pygame.K_RETURN))
    assert runtime.current.view.title == "Settings"
    runtime.current.view.current_selection = 0
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_RETURN))
    assert runtime.current.view.title == "Resolution"
    runtime.current.view.current_selection = 1
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_RETURN))
    assert applied == [{"fullscreen": False, "resolution": (1366, 768)}]
    assert runtime.current.view.width == 1366
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_ESCAPE))
    frame(runtime, key(pygame.K_ESCAPE, False), key(pygame.K_ESCAPE))
    frame(runtime)
    assert not runtime.running and state.display_changed


def test_main_menu_settings_preserves_artwork_during_and_after_display_change(ui, monkeypatch):
    from src.ui_pygame.gui.main_menu import MainMenuScreen
    from src.ui_pygame.gui.runtime_state import FlowState

    presenter, _, frame, _ = ui
    artwork = pygame.Surface((100, 100))
    artwork.fill((68, 95, 125))
    monkeypatch.setattr(MainMenuScreen, "_load_background", lambda self: artwork)
    menu = MainMenuScreen(presenter)
    menu.draw_background()
    game = menu_game(presenter, True)
    presenter.apply_display_mode = lambda **kwargs: presenter.handle_display_event(
        pygame.event.Event(pygame.VIDEORESIZE, size=kwargs["resolution"])
    )
    flow = game._display_settings_flow(background_draw_func=menu.draw_background)
    runtime = app(presenter, FlowState(menu, flow, next(flow)))
    frame(runtime)
    runtime.current.view.current_selection = 0
    frame(runtime, key(pygame.K_RETURN))
    runtime.current.view.current_selection = 1
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_RETURN))
    assert presenter.screen.get_size() == (1366, 768)
    # The new Settings modal must repaint title art across the entire new surface.
    # Settings deliberately dims the artwork, but must not replace it with black.
    assert presenter.screen.get_at((1300, 700))[:3] == (20, 28, 37)
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_ESCAPE))
    frame(runtime, key(pygame.K_ESCAPE, False), key(pygame.K_ESCAPE))
    frame(runtime)
    menu.configure(["New Game", "Settings", "Exit"])
    menu.render(presenter.screen)
    assert menu.screen is presenter.screen and menu.width == 1366
    assert presenter.screen.get_at((1300, 700))[:3] == (68, 95, 125)
    assert menu.background is artwork


def test_long_quest_rewards_are_clipped_and_details_scroll_without_changing_quest(ui):
    from src.ui_pygame.gui.popup_menus import QuestPopupMenu

    presenter, parent, frame, _ = ui
    player = TestGameState.create_player(class_name="Mage", level=14)
    player.quest_dict = {
        "Side": {
            "Long salvage contract": {
                "Type": "Collect",
                "What": "ScrapMetal",
                "Total": 8,
                "Help Text": "A long description of the missing shipment and its makers. " * 60,
                "Reward": [
                    "StrengthPotion",
                    "IntelligencePotion",
                    "WisdomPotion",
                    "ConstitutionPotion",
                    "CharismaPotion",
                    "DexterityPotion",
                ],
                "Experience": 750,
            },
            "Short contract": {"Type": "Collect", "What": "ChestLock", "Total": 5},
        }
    }
    view = QuestPopupMenu(presenter, parent)
    runtime = app(presenter, view.configure(player))
    frame(runtime)
    # The campaign objective is the initial selection; choose the long quest.
    frame(runtime, key(pygame.K_DOWN))
    frame(runtime, key(pygame.K_DOWN, False))
    assert view.detail_scroll_max > 0
    selected = view.selected_index
    initial = pygame.image.tobytes(presenter.screen.subsurface(view.details_rect), "RGBA")
    footer = pygame.Rect(
        view.details_rect.left, view.details_rect.bottom + 2, view.details_rect.width, 20
    )
    footer_before = pygame.image.tobytes(presenter.screen.subsurface(footer), "RGBA")
    frame(runtime, key(pygame.K_END))
    assert view.detail_scroll == view.detail_scroll_max
    assert view.selected_index == selected
    assert pygame.image.tobytes(presenter.screen.subsurface(view.details_rect), "RGBA") != initial
    assert pygame.image.tobytes(presenter.screen.subsurface(footer), "RGBA") == footer_before
    frame(runtime, key(pygame.K_END, False), key(pygame.K_HOME))
    assert view.detail_scroll == 0
    frame(runtime, key(pygame.K_HOME, False), key(pygame.K_PAGEDOWN))
    assert 0 < view.detail_scroll <= view.detail_scroll_max
    # Wheel over the right pane scrolls details; quest selection stays put.
    before = view.detail_scroll
    frame(
        runtime,
        pygame.event.Event(
            pygame.MOUSEMOTION,
            pos=view.details_rect.center,
            rel=(0, 0),
            buttons=(False, False, False),
        ),
        pygame.event.Event(pygame.MOUSEWHEEL, y=-1, x=0),
    )
    assert view.detail_scroll > before and view.selected_index == selected
    frame(runtime, key(pygame.K_PAGEDOWN, False), key(pygame.K_DOWN))
    assert view.selected_index != selected and view.detail_scroll == 0
    frame(runtime, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert 0 <= view.detail_scroll <= view.detail_scroll_max
    runtime.quit()


def test_fullscreen_key_refreshes_open_resolution_picker_without_selecting(ui):
    from src.ui_pygame.gui.runtime_state import FlowState

    presenter, _, frame, _ = ui
    game = menu_game(presenter, False)
    presenter.resolution_choices = lambda: (
        [("Desktop", None)] if presenter.fullscreen else [("1024 × 768", (1024, 768))]
    )

    def display(event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
            presenter.fullscreen = True
            return True
        return False

    presenter.handle_display_event = display
    flow = game._display_settings_flow()
    runtime = app(presenter, FlowState(game, flow, next(flow)))
    frame(runtime)
    frame(runtime, key(pygame.K_RETURN))
    assert runtime.current.view.options == ["1024 × 768", "Back"]
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_F11))
    frame(runtime)
    assert runtime.current.view.options == ["Desktop", "Back"]
    runtime.quit()


def test_town_loader_completion_does_not_present_a_dungeon_frame(ui):
    from src.ui_pygame.gui.dungeon_runtime import DungeonExplorationState, DungeonLoadingState

    presenter, _, frame, _ = ui
    dungeon_frames = []
    manager = SimpleNamespace(
        presenter=presenter,
        player_char=SimpleNamespace(in_town=lambda: True, quit=False),
        running=True,
        _load_dungeon_background=lambda: None,
        _render=lambda: dungeon_frames.append("dungeon"),
        _mark_view_dirty=lambda: None,
        _detach_dungeon_background_provider=lambda: None,
        reset_message_log=lambda: None,
    )
    state = DungeonExplorationState(manager)
    state.started = state.ready = True
    runtime = app(presenter, state)
    runtime.push(DungeonLoadingState(manager, "Returning to town...", duration=0))
    frame(runtime)
    assert runtime.current is state
    assert not state.present_frame
    assert dungeon_frames == []
    frame(runtime)
    assert not runtime.running
