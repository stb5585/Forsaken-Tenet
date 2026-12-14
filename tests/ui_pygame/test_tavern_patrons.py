"""Selection and composition contracts for the tavern room."""

import pygame
import pytest

from src.ui_pygame.gui import location_menu, tavern_patrons
from tests.ui_pygame.test_location_menu import _make_presenter


def _view(size=(1024, 768)):
    pygame.init()
    presenter = _make_presenter(size)
    presenter.screen = pygame.display.set_mode(size)
    for name, size in (
        ("title_font", 32),
        ("large_font", 28),
        ("normal_font", 22),
        ("small_font", 18),
    ):
        setattr(presenter, name, pygame.font.Font(None, size))
    return tavern_patrons.TavernPatronScreen(presenter)


@pytest.mark.parametrize("size", ((900, 700), (1920, 1080), (1080, 1920)))
def test_room_only_draws_present_patrons_with_stable_disjoint_hotspots(monkeypatch, size):
    view = _view(size)
    view.options_list = ["Oren", "Liora", "Pell", "Tavin", "Joffrey", "Hooded Figure", "Back"]
    rects = dict(zip(view.options_list, view.option_rects()))
    assert all(view.screen.get_rect().contains(rect) for rect in rects.values())
    assert all(
        not first.colliderect(second)
        for index, first in enumerate(rects.values())
        for second in list(rects.values())[index + 1 :]
    )
    view.draw_frame()  # Exercise real transparent artwork at each supported aspect ratio.
    drawn = []
    monkeypatch.setattr(view, "_draw_patron", drawn.append)
    view.options_list = ["Oren", "Pell", "Tavin’s notes", "Duty Soldier", "Back"]
    view.draw_frame()
    assert set(drawn) == {"Oren", "Pell", "Tavin’s notes", "Duty Soldier"}
    remaining = dict(zip(view.options_list, view.option_rects()))
    assert remaining["Oren"] == rects["Oren"]
    assert remaining["Pell"] == rects["Pell"]
    assert remaining["Duty Soldier"] == rects["Joffrey"]
    view._draw_patron = tavern_patrons.TavernPatronScreen._draw_patron.__get__(view)
    view.draw_frame()  # Notes and the duty soldier render without a Tavin/Joffrey portrait.


def test_spatial_keyboard_navigation_and_return_selection(monkeypatch):
    view = _view()
    view.options_list = ["Oren", "Pell", "Joffrey", "Back"]
    assert view._move_option_selection(pygame.K_RIGHT)
    assert view.options_list[view.current_option] == "Pell"
    assert view._move_option_selection(pygame.K_LEFT)
    assert view.options_list[view.current_option] == "Oren"
    assert view._move_option_selection(pygame.K_LEFT)
    assert view.current_option != 0  # Wrap to the opposite side of the room.
    view.current_option = 1
    monkeypatch.setattr(view, "draw_all", lambda: None)
    monkeypatch.setattr(
        location_menu,
        "get_events",
        lambda: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)],
    )
    assert view.navigate(["Oren", "Liora", "Pell", "Back"], reset_cursor=False) == 2


@pytest.mark.parametrize("blocked", (False, True))
def test_patron_mouse_selection_respects_inherited_release_guard(monkeypatch, blocked):
    view = _view()
    view.options_list = ["Oren", "Pell", "Back"]
    click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=view.option_rects()[1].center)
    events = iter([[click], [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE)]])
    monkeypatch.setattr(location_menu, "get_events", lambda: next(events))
    monkeypatch.setattr(view, "draw_all", lambda: None)
    monkeypatch.setattr(location_menu, "prepare_guarded_input", lambda **_: not blocked)
    monkeypatch.setattr(location_menu, "release_guard_allows_input", lambda *_: not blocked)
    monkeypatch.setattr(location_menu, "update_input_armed_from_event", lambda *_: True)
    # The release event arms the next input, but a held opening click must not activate a patron.
    if blocked:
        states = iter([False, True])
        monkeypatch.setattr(location_menu, "update_input_armed_from_event", lambda *_: next(states))
    assert view.navigate(view.options_list, require_key_release=True) == (None if blocked else 1)


def test_duty_soldier_dialogue_uses_normal_dialogue_and_correct_art(monkeypatch):
    view = _view()
    calls = []
    monkeypatch.setattr(
        location_menu.LocationMenuScreen,
        "display_quest_text",
        lambda self, text, **kwargs: calls.append((self.location_name, text, kwargs)),
    )
    view.display_quest_text("Report to the barracks.", npc_name="Duty Soldier")
    assert calls == [
        (
            "The Thirsty Dog — Duty Soldier",
            "Report to the barracks.",
            {"npc_name": "Soldier", "image_path": ""},
        )
    ]


def test_full_viewport_background_has_no_letterbox_margins(monkeypatch):
    view = _view()
    assert view.room_rect() == view.screen.get_rect()
    background_color = (70, 85, 100)
    view._room_background = pygame.Surface(view.room_rect().size)
    view._room_background.fill(background_color)
    view.options_list = ["Back"]
    view.draw_frame()
    for point in ((0, view.height // 2), (view.width - 1, view.height // 2), (0, view.height - 1)):
        assert view.screen.get_at(point)[:3] == background_color


def test_highlight_changes_portrait_brightness_without_nameplates(monkeypatch):
    view = _view()
    view.options_list = ["Oren", "Pell", "Back"]
    source = pygame.Surface((20, 40), pygame.SRCALPHA)
    source.fill((255, 255, 255, 255))
    monkeypatch.setattr(view, "npc_portrait_surface", lambda **_: source)
    view._room_background = pygame.Surface(view.room_rect().size)
    view._room_background.fill((70, 85, 100))
    font = view.normal_font
    labels = []

    class FontRecorder:
        def get_height(self):
            return font.get_height()

        def render(self, text, *args):
            labels.append(text)
            return font.render(text, *args)

    view.normal_font = FontRecorder()
    points = {
        name: (view._patron_art_rect(name).centerx, view._patron_art_rect(name).bottom - 2)
        for name in ("Oren", "Pell")
    }
    view.draw_frame()
    assert view.screen.get_at(points["Oren"])[:3] == (255, 255, 255)
    assert view.screen.get_at(points["Pell"])[:3] == (100, 100, 100)
    view.current_option = 1
    view.draw_frame()
    assert view.screen.get_at(points["Oren"])[:3] == (100, 100, 100)
    assert view.screen.get_at(points["Pell"])[:3] == (255, 255, 255)
    assert labels == ["Back", "Back"]
    for name in points:
        art = view._patron_art_rect(name)
        assert view.screen.get_at((art.centerx, art.bottom + 2))[:3] == (70, 85, 100)


@pytest.mark.parametrize(("name", "title"), [("Oren", "Oren"), ("Joffrey", "Scout Joffrey")])
def test_selected_patron_name_appears_in_dialogue_title(monkeypatch, name, title):
    view = _view()
    calls = []
    monkeypatch.setattr(
        location_menu.LocationMenuScreen,
        "display_quest_text",
        lambda self, text, **kwargs: calls.append((self.location_name, text)),
    )
    view.display_quest_text("Quest: An existing quest heading\nUnchanged dialogue.", npc_name=name)
    assert calls == [
        (f"The Thirsty Dog — {title}", "Quest: An existing quest heading\nUnchanged dialogue.")
    ]
