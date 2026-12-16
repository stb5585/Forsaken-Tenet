"""Cross-family regressions through one runtime, real views, and gameplay objects."""

from types import SimpleNamespace
from typing import get_type_hints

import pygame
import pytest

from src.core import items
from src.ui_pygame import screen_runtime
from src.ui_pygame.display_scaling import DisplayConfiguration, LayoutMetrics
from src.ui_pygame.gui.character_naming import MAX_NAME_LENGTH, CompanionNamingScreen
from src.ui_pygame.gui.church import PaladinVowSelectionPopup
from src.ui_pygame.gui.confirmation_popup import (
    ChoicePopup,
    CodeEntryPopup,
    ConfirmationPopup,
    QuantityPopup,
    RewardSelectionPopup,
)
from src.ui_pygame.gui.information_popup import InformationPopup
from src.ui_pygame.gui.popup_menus import InventoryPopupMenu, SelectionPopup
from src.ui_pygame.gui.progression_screen import ProgressionScreen
from src.ui_pygame.gui.shared_flow import SharedScreen, selection_screen, sync_view
from src.ui_pygame.gui.shop_screen import ShopScreen
from src.ui_pygame.gui.storage_screen import StorageScreen
from src.ui_pygame.gui.town_base import TownScreenBase
from src.ui_pygame.screen_runtime import ScreenRuntime
from tests.test_framework import TestGameState


class Clock:
    def tick(self, fps):
        return 100


@pytest.fixture
def ui(monkeypatch):
    pygame.font.init()
    monkeypatch.setattr(pygame.display, "flip", lambda: None)
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: [])
    monkeypatch.setattr(pygame.mouse, "get_pressed", lambda: (False, False, False))
    monkeypatch.setattr(pygame.event, "clear", lambda *args: None)
    font = pygame.font.Font(None, 22)
    presenter = SimpleNamespace(
        screen=pygame.Surface((1024, 768)),
        width=1024,
        height=768,
        title_font=font,
        large_font=font,
        normal_font=font,
        small_font=font,
        _background_provider=None,
    )

    def resize(size):
        presenter.width, presenter.height = size
        presenter.screen = pygame.Surface(size)
        presenter.layout_metrics = LayoutMetrics(
            DisplayConfiguration.for_viewport(fullscreen=False, render_size=size)
        )

    resize((1024, 768))
    presenter.get_background_surface = lambda: presenter.screen.copy()
    presenter.set_background_provider = lambda value: setattr(
        presenter, "_background_provider", value
    )

    def display(event):
        if event.type == pygame.VIDEORESIZE:
            resize(event.size)
            return True
        return False

    presenter.handle_display_event = display
    parent = SimpleNamespace(
        draw_all=lambda player, do_flip=False: presenter.screen.fill((20, 30, 40))
    )
    polls = []

    def frame(runtime, *events):
        polls.append(True)
        monkeypatch.setattr(screen_runtime, "_poll_pygame_events", lambda: list(events))
        return runtime.run_frame()

    return presenter, parent, frame, polls


def key(code, released=False, **kwargs):
    return pygame.event.Event(pygame.KEYUP if released else pygame.KEYDOWN, key=code, **kwargs)


def runtime(presenter, state):
    return ScreenRuntime(presenter.screen, state, presenter=presenter, clock=Clock())


def test_reward_decline_resize_and_confirm_use_one_pump(ui, monkeypatch):
    presenter, _, frame, polls = ui
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested event loop"))
    reward = RewardSelectionPopup(
        presenter, "Reward", [items.WaterBladder()], lambda item: item.name
    )
    state = reward.configure()
    app = runtime(presenter, state)
    frame(app, key(pygame.K_RETURN), key(pygame.K_RETURN))
    assert app.depth == 2
    frame(app, key(pygame.K_RETURN))  # The opening key is still held.
    assert app.depth == 2
    frame(app, key(pygame.K_RETURN, True), key(pygame.K_ESCAPE))
    assert app.depth == 1
    assert state.result is None
    frame(app, key(pygame.K_ESCAPE, True), key(pygame.K_RETURN))
    frame(app, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert reward.screen is presenter.screen
    assert app.current.popup_rect.center == (400, 300)
    frame(app, key(pygame.K_RETURN, True))
    frame(app, key(pygame.K_RETURN))
    assert not app.running and state.result == 0
    assert len(polls) == 7


def test_inventory_drop_cancel_then_confirm_mutates_once(ui, monkeypatch):
    presenter, parent, frame, _ = ui
    player = TestGameState.create_player()
    bladder = items.WaterBladder()
    player.inventory = {bladder.name: [bladder]}
    popup = InventoryPopupMenu(presenter, parent)
    state = popup.configure(player)
    monkeypatch.setattr(ScreenRuntime, "run", lambda self: pytest.fail("nested event loop"))
    app = runtime(presenter, state)
    frame(app, key(pygame.K_RETURN))
    assert isinstance(app.current.view, SelectionPopup)
    frame(app, key(pygame.K_RETURN, True), key(pygame.K_DOWN))  # Use -> Drop
    frame(app, key(pygame.K_RETURN))
    assert isinstance(app.current, ConfirmationPopup)
    frame(app, key(pygame.K_RETURN, True), key(pygame.K_ESCAPE))
    frame(app)  # Resume the action selector.
    assert player.inventory[bladder.name] == [bladder]
    assert app.depth == 2
    frame(app, key(pygame.K_ESCAPE, True), key(pygame.K_RETURN))
    frame(app, key(pygame.K_RETURN, True))
    frame(app, key(pygame.K_RETURN))
    frame(app)
    assert bladder.name not in player.inventory
    assert app.depth == 1
    frame(app, key(pygame.K_RETURN, True), key(pygame.K_ESCAPE))
    assert not app.running
    assert presenter._background_provider is None


def test_inventory_use_keeps_charged_item_and_does_not_repeat_on_resume(ui):
    presenter, parent, frame, _ = ui
    player = TestGameState.create_player(health=(100, 1))
    bladder = items.WaterBladder(charges=3)
    player.inventory = {bladder.name: [bladder]}
    popup = InventoryPopupMenu(presenter, parent)
    app = runtime(presenter, popup.configure(player))
    frame(app, key(pygame.K_RETURN))
    frame(app, key(pygame.K_RETURN, True))
    frame(app, key(pygame.K_RETURN))  # Use
    assert bladder.charges == 2
    frame(app, key(pygame.K_RETURN, True))
    frame(app, key(pygame.K_RETURN))  # Acknowledge result
    frame(app)
    frame(app)
    assert bladder.charges == 2
    assert player.inventory[bladder.name] == [bladder]
    app.quit()
    assert presenter._background_provider is None


def test_quit_preempts_inventory_confirmation_and_restores_provider(ui):
    presenter, parent, frame, _ = ui
    player = TestGameState.create_player()
    item = items.WaterBladder()
    player.inventory = {item.name: [item]}
    popup = InventoryPopupMenu(presenter, parent)
    app = runtime(presenter, popup.configure(player))
    frame(app, key(pygame.K_RETURN))
    frame(app, key(pygame.K_RETURN, True), key(pygame.K_DOWN))
    frame(app, key(pygame.K_RETURN))
    frame(app, key(pygame.K_RETURN, True))
    frame(app, key(pygame.K_RETURN), pygame.event.Event(pygame.QUIT))
    assert app.quit_requested and not app.running
    assert player.inventory[item.name] == [item]
    assert presenter._background_provider is None


def test_name_ime_commits_once_and_survives_declined_confirmation(ui, monkeypatch):
    presenter, _, frame, _ = ui
    sessions = []
    monkeypatch.setattr(pygame.key, "start_text_input", lambda: sessions.append("start"))
    monkeypatch.setattr(pygame.key, "stop_text_input", lambda: sessions.append("stop"))
    view = CompanionNamingScreen(presenter, "Wolf")
    state = view.configure()
    app = runtime(presenter, state)
    frame(
        app,
        key(pygame.K_a, unicode="a"),
        pygame.event.Event(pygame.TEXTEDITING, text="é", start=0, length=1),
    )
    assert view.text == "" and view.composition == "é"
    frame(app, key(pygame.K_RETURN))  # Composition is not a submitted name.
    assert app.depth == 1
    frame(app, key(pygame.K_RETURN, True), pygame.event.Event(pygame.TEXTINPUT, text="Étoile"))
    frame(app, key(pygame.K_RETURN))
    assert sessions == ["start", "stop"]
    frame(app, key(pygame.K_RETURN, True), key(pygame.K_ESCAPE))
    assert sessions == ["start", "stop", "start"]
    assert view.text == "Étoile"
    frame(app, key(pygame.K_ESCAPE, True), pygame.event.Event(pygame.TEXTINPUT, text="x" * 40))
    assert len(view.text) == MAX_NAME_LENGTH
    frame(app, key(pygame.K_RETURN))
    frame(app, key(pygame.K_RETURN, True))
    frame(app, key(pygame.K_RETURN))
    frame(app)
    assert state.result == view.text
    assert sessions[-1] == "stop"


def test_quantity_keypad_edits_and_resize_hitboxes(ui):
    presenter, _, frame, _ = ui
    popup = QuantityPopup(presenter, "Potion", max_quantity=99, default_quantity=12)
    state = popup.configure()
    app = runtime(presenter, state)
    frame(app, key(pygame.K_KP7))
    assert popup.quantity == 17
    frame(app, pygame.event.Event(pygame.TEXTINPUT, text="8"))
    assert popup.quantity == 18
    frame(app, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert popup.popup_rect.centerx == 400
    pos = popup.button_rects()["cancel"].center
    frame(app, pygame.event.Event(pygame.FINGERDOWN, finger_id=10, x=pos[0] / 800, y=pos[1] / 600))
    assert not app.running and state.result is None


def test_code_entry_preserves_leading_zero_and_accepts_controller(ui):
    presenter, _, frame, _ = ui
    popup = CodeEntryPopup(presenter, "Code", "Enter code")
    state = popup.configure()
    app = runtime(presenter, state)
    frame(app, key(pygame.K_RIGHT), key(pygame.K_KP5))
    frame(app, pygame.event.Event(pygame.TEXTINPUT, text="6"))
    frame(app, pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=1, button=0))
    assert state.result == "0600" and not app.running


def test_shop_empty_tab_and_storage_row_results(ui, monkeypatch):
    presenter, _, frame, _ = ui
    monkeypatch.setattr(TownScreenBase, "_load_background", lambda self: None)
    player = TestGameState.create_player()
    shop = ShopScreen(presenter, player, "Shop")
    shop.item_list = []
    app = runtime(presenter, shop.configure_items(flush_events=False, require_key_release=False))
    frame(app, key(pygame.K_DOWN), key(pygame.K_PAGEUP))  # No modulo-by-zero.
    frame(app, key(pygame.K_ESCAPE))
    assert not app.running
    item = items.WaterBladder(charges=8)
    player.storage = {item.name: [item]}
    storage = StorageScreen(presenter, "Storage", player_char=player)
    state = storage.configure_content(
        [(item.name, 1), ("Back", 0)], flush_events=False, require_key_release=False
    )
    app = runtime(presenter, state)
    frame(app, key(pygame.K_RETURN))
    assert state.result == 0
    assert player.storage[item.name] == [item] and item.charges == 8


def test_item_rule_exception_propagates(ui, monkeypatch):
    presenter, parent, _, _ = ui
    player = TestGameState.create_player()
    item = items.WaterBladder()
    player.inventory = {item.name: [item]}
    view = InventoryPopupMenu(presenter, parent)

    def fail(player):
        raise RuntimeError("item rule failed")

    monkeypatch.setattr(item, "use", fail)
    with pytest.raises(RuntimeError, match="item rule failed"):
        next(view._use_item_action(player, item, item.name))


def test_shared_contract_annotations_resolve():
    for function in (
        SharedScreen.__init__,
        SharedScreen.start_action,
        SharedScreen.handle_input,
        selection_screen,
        sync_view,
    ):
        assert get_type_hints(function)


def test_illustrated_notice_scrolls_and_reuses_native_art(ui, monkeypatch):
    presenter, _, frame, _ = ui
    monkeypatch.setattr(pygame.image, "load", lambda path: pygame.Surface((80, 60)))
    view = InformationPopup(presenter, "Long message. " * 300, title="Map", image_path="map.png")
    app = runtime(presenter, view.configure(require_key_release=False))
    frame(app)
    frame(app)
    assert view._scaled.stats()["hits"] >= 1
    frame(app, pygame.event.Event(pygame.MOUSEWHEEL, y=-3))
    assert view.scroll_offset == 3
    frame(app, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert view.screen is presenter.screen
    assert presenter.screen.get_rect().contains(view.popup_rect)
    frame(app, key(pygame.K_ESCAPE))
    assert not app.running


def test_missing_notice_art_preserves_message_and_cancellation(ui, monkeypatch):
    presenter, _, frame, _ = ui

    def missing(path):
        raise FileNotFoundError(path)

    monkeypatch.setattr(pygame.image, "load", missing)
    view = InformationPopup(presenter, "The clue is still readable.", image_path="missing.png")
    app = runtime(presenter, view.configure(require_key_release=False))
    frame(app)
    assert view.image is None and " ".join(view.lines) == view.message
    frame(app, key(pygame.K_ESCAPE))
    assert not app.running


def test_preconfigured_child_restores_active_parent_background_provider(ui):
    presenter, parent, _, _ = ui
    player = TestGameState.create_player()
    first = SelectionPopup(presenter, parent, options=["First"]).configure(player)
    child = SelectionPopup(presenter, parent, options=["Child"]).configure(player)
    app = runtime(presenter, first)
    provider = presenter._background_provider
    app.push(child)
    app.pop()
    assert presenter._background_provider is provider
    app.quit()
    assert presenter._background_provider is None


@pytest.mark.parametrize("owner", ("shop", "progression", None))
def test_popup_parent_layouts_and_optional_owner(ui, monkeypatch, owner):
    presenter, _, frame, _ = ui
    monkeypatch.setattr(TownScreenBase, "_load_background", lambda self: None)
    player = TestGameState.create_player()
    if owner == "shop":
        parent = ShopScreen(presenter, player, "Shop")
    elif owner == "progression":
        parent = ProgressionScreen(presenter, player)
    else:
        parent = None
    popup = SelectionPopup(presenter, parent, options=["Continue"])
    app = runtime(presenter, popup.configure(player))
    frame(app)
    frame(app, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    if parent is not None:
        assert parent.width == 800 and parent.screen is presenter.screen
    frame(app, key(pygame.K_ESCAPE))
    assert not app.running


def test_vow_selector_controller_and_resize_share_runtime(ui):
    presenter, _, frame, _ = ui
    view = PaladinVowSelectionPopup(presenter)
    state = view.configure()
    app = runtime(presenter, state)
    frame(app, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert view.panel_rect.center == (400, 300)
    frame(app, pygame.event.Event(pygame.JOYHATMOTION, instance_id=1, hat=0, value=(0, -1)))
    frame(app, pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=1, button=0))
    assert state.result == view.options[1]
