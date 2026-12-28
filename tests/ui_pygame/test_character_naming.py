#!/usr/bin/env python3
"""Focused coverage for the character naming screen."""

from __future__ import annotations

from types import SimpleNamespace

import pygame
import pytest

from src.ui_pygame.gui import character_naming

from .runtime_helpers import CompletedScreen


class DummySurface:
    def __init__(self, size=(64, 24), text=None):
        self._size = size
        self.text = text

    def get_width(self):
        return self._size[0]

    def get_height(self):
        return self._size[1]

    def get_size(self):
        return self._size

    def get_rect(self, **kwargs):
        rect = pygame.Rect(0, 0, *self._size)
        for key, value in kwargs.items():
            setattr(rect, key, value)
        return rect


class RecordingFont:
    def __init__(self, height=24):
        self.render_calls = []
        self._height = height

    def render(self, text, _antialias, _color):
        self.render_calls.append(text)
        return DummySurface((max(8, len(text) * 8), self._height), text=text)

    def get_height(self):
        return self._height

    def size(self, text):
        return (max(8, len(text) * 8), self._height)


class RecordingScreen:
    def __init__(self):
        self.blit_calls = []
        self.fill_calls = []

    def blit(self, surface, position):
        self.blit_calls.append((surface, position))

    def fill(self, color):
        self.fill_calls.append(color)


def _make_presenter():
    return SimpleNamespace(
        screen=RecordingScreen(),
        width=1000,
        height=760,
        title_font=RecordingFont(32),
        large_font=RecordingFont(28),
        normal_font=RecordingFont(22),
        small_font=RecordingFont(18),
        clock=SimpleNamespace(tick=lambda _fps: None),
    )


def test_character_naming_draws_identity_and_default_preview(monkeypatch):
    presenter = _make_presenter()
    draw_calls = []
    manager_calls = []
    real_portrait_manager = character_naming.PortraitManager

    class FakePortraitManager:
        @staticmethod
        def normalize_key(value, default="unknown"):
            return real_portrait_manager.normalize_key(value, default)

        def variant_count(self):
            return 2

        def get_portrait(self, race, gender, variant=0):
            manager_calls.append((race, gender, variant))
            return pygame.Surface((225, 400), pygame.SRCALPHA)

    monkeypatch.setattr(character_naming, "PortraitManager", FakePortraitManager)
    monkeypatch.setattr(character_naming.random, "randrange", lambda count: count - 1)
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.draw.rect",
        lambda *_args, **_kwargs: draw_calls.append((_args, _kwargs)),
    )

    screen = character_naming.CharacterNamingScreen(
        presenter, "Half Elf", "Spellblade", sex="Female"
    )
    screen.draw()

    assert manager_calls == [("Half Elf", "Female", 1)]
    assert screen.selected_portrait_variant == 1
    assert screen.portrait_path.name == "half_elf_base_portraits.png"
    assert "Name your character" in presenter.normal_font.render_calls
    assert {"Male", "Female", "Race", "Class", "Half Elf", "Spellblade"}.issubset(
        set(presenter.normal_font.render_calls)
    )
    assert "Choose a Name" in presenter.title_font.render_calls
    assert "Created as Hero" in presenter.normal_font.render_calls
    assert "Portrait 2/2" in presenter.small_font.render_calls
    assert draw_calls


def test_character_naming_cycles_portrait_variants(monkeypatch):
    presenter = _make_presenter()
    manager_calls = []
    real_portrait_manager = character_naming.PortraitManager

    class FakePortraitManager:
        @staticmethod
        def normalize_key(value, default="unknown"):
            return real_portrait_manager.normalize_key(value, default)

        def variant_count(self):
            return 3

        def get_portrait(self, race, gender, variant=0):
            manager_calls.append((race, gender, variant))
            return pygame.Surface((225, 400), pygame.SRCALPHA)

    monkeypatch.setattr(character_naming, "PortraitManager", FakePortraitManager)
    monkeypatch.setattr(character_naming.random, "randrange", lambda _count: 1)

    screen = character_naming.CharacterNamingScreen(presenter, "Human", "Warrior", sex="Male")
    screen.cycle_portrait(1)
    screen.cycle_portrait(1)
    screen.cycle_portrait(-1)

    assert screen.selected_portrait_variant == 2
    assert manager_calls == [
        ("Human", "Male", 1),
        ("Human", "Male", 2),
        ("Human", "Male", 0),
        ("Human", "Male", 2),
    ]


def test_character_naming_sex_buttons_switch_portrait(monkeypatch):
    presenter = _make_presenter()
    manager_calls = []
    real_portrait_manager = character_naming.PortraitManager

    class FakePortraitManager:
        @staticmethod
        def normalize_key(value, default="unknown"):
            return real_portrait_manager.normalize_key(value, default)

        def variant_count(self):
            return 2

        def get_portrait(self, race, gender, variant=0):
            manager_calls.append((race, gender, variant))
            return pygame.Surface((225, 400), pygame.SRCALPHA)

    monkeypatch.setattr(character_naming, "PortraitManager", FakePortraitManager)
    monkeypatch.setattr(character_naming.random, "randrange", lambda _count: 1)
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.draw.rect", lambda *_args, **_kwargs: None
    )

    screen = character_naming.CharacterNamingScreen(presenter, "Human", "Warrior", sex="Male")
    screen.draw()
    female_pos = screen.sex_button_rects["Female"].center
    monkeypatch.setattr("src.ui_pygame.gui.character_naming.pygame.display.flip", lambda: None)
    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.key.get_pressed", lambda: [])
    event_batches = iter(
        [
            [SimpleNamespace(type=pygame.MOUSEBUTTONDOWN, button=1, pos=female_pos)],
            [SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.event.get", lambda: next(event_batches, [])
    )

    assert screen.navigate() == "Hero"
    assert screen.sex == "Female"
    assert manager_calls == [("Human", "Male", 1), ("Human", "Female", 1)]


def test_character_naming_portrait_preview_preserves_aspect_ratio():
    presenter = _make_presenter()
    screen = character_naming.CharacterNamingScreen(presenter, "Human", "Warrior", sex="Male")
    screen.portrait = DummySurface((225, 400))

    portrait_rect = screen.portrait_preview_rect()

    assert portrait_rect.width == int(portrait_rect.height * 225 / 400)
    assert screen.preview_rect.contains(portrait_rect)


def test_character_naming_navigation_confirm_and_cancel(monkeypatch):
    presenter = _make_presenter()
    screen = character_naming.CharacterNamingScreen(presenter, "Human", "Warrior", sex="Male")
    monkeypatch.setattr(screen, "draw", lambda: None)
    monkeypatch.setattr("src.ui_pygame.gui.character_naming.pygame.display.flip", lambda: None)
    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.key.get_pressed", lambda: [])

    event_batches = iter(
        [
            [SimpleNamespace(type=pygame.TEXTINPUT, text="A")],
            [SimpleNamespace(type=pygame.TEXTINPUT, text="d")],
            [SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_BACKSPACE)],
            [SimpleNamespace(type=pygame.TEXTINPUT, text="a")],
            [SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.event.get", lambda: next(event_batches, [])
    )
    assert screen.navigate() == "Aa"

    screen.text = ""
    event_batches = iter([[SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_RETURN)]])
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.event.get", lambda: next(event_batches, [])
    )
    assert screen.navigate(default="Hero") == "Hero"

    event_batches = iter([[SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_ESCAPE)]])
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.event.get", lambda: next(event_batches, [])
    )
    assert screen.navigate() is None


def test_character_naming_allows_m_and_f_as_name_characters(monkeypatch):
    presenter = _make_presenter()
    screen = character_naming.CharacterNamingScreen(presenter, "Human", "Warrior", sex="Male")
    monkeypatch.setattr(screen, "draw", lambda: None)
    monkeypatch.setattr("src.ui_pygame.gui.character_naming.pygame.display.flip", lambda: None)
    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.key.get_pressed", lambda: [])

    event_batches = iter(
        [
            [SimpleNamespace(type=pygame.TEXTINPUT, text="m")],
            [SimpleNamespace(type=pygame.TEXTINPUT, text="f")],
            [SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.event.get", lambda: next(event_batches, [])
    )

    assert screen.navigate() == "mf"
    assert screen.sex == "Male"


def test_companion_naming_uses_background_and_confirmation(monkeypatch):
    presenter = _make_presenter()
    screen = character_naming.CompanionNamingScreen(
        presenter,
        "Giant Hornet",
        species="Hornet",
        form="Stingwing",
        special="Wingbeat",
    )
    background = pygame.Surface((1000, 760))
    background.fill((12, 34, 56))
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.draw.rect", lambda *_args, **_kwargs: None
    )
    monkeypatch.setattr("src.ui_pygame.gui.character_naming.pygame.display.flip", lambda: None)
    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.key.get_pressed", lambda: [])
    draw_backgrounds = []
    original_draw = screen.draw

    def draw_spy(background_surface=None):
        draw_backgrounds.append(background_surface)
        original_draw(background_surface)

    screen.draw = draw_spy

    class FakePopup:
        def __init__(self, _presenter, message, show_buttons=True):
            assert message == "Keep the name Needle (Giant Hornet)?"
            assert show_buttons is True

        def show(self, **kwargs):
            kwargs["background_draw_func"]()
            return True

        def configure(self, *args, **kwargs):
            return CompletedScreen(self.show(*args, **kwargs))

    monkeypatch.setattr("src.ui_pygame.gui.character_naming.ConfirmationPopup", FakePopup)
    event_batches = iter(
        [
            [SimpleNamespace(type=pygame.TEXTINPUT, text="N")],
            [SimpleNamespace(type=pygame.TEXTINPUT, text="e")],
            [SimpleNamespace(type=pygame.TEXTINPUT, text="e")],
            [SimpleNamespace(type=pygame.TEXTINPUT, text="d")],
            [SimpleNamespace(type=pygame.TEXTINPUT, text="l")],
            [SimpleNamespace(type=pygame.TEXTINPUT, text="e")],
            [SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.event.get", lambda: next(event_batches, [])
    )

    assert screen.navigate(background_surface=background) == "Needle"
    assert background in draw_backgrounds
    assert "Tame Complete" in presenter.normal_font.render_calls
    assert "Known as Needle (Giant Hornet)" in presenter.normal_font.render_calls


def test_character_naming_quit_exits(monkeypatch):
    presenter = _make_presenter()
    screen = character_naming.CharacterNamingScreen(presenter, "Human", "Warrior", sex="Male")
    quit_calls = []
    monkeypatch.setattr(screen, "draw", lambda: None)
    monkeypatch.setattr("src.ui_pygame.gui.character_naming.pygame.display.flip", lambda: None)
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.quit", lambda: quit_calls.append(True)
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.character_naming.pygame.event.get",
        lambda: [SimpleNamespace(type=pygame.QUIT)],
    )

    with pytest.raises(SystemExit):
        screen.navigate()
    assert quit_calls
