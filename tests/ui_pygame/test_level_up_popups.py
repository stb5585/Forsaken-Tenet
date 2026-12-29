#!/usr/bin/env python3
"""Focused coverage for level-up popup helpers."""

from __future__ import annotations

from types import SimpleNamespace

import pygame
import pytest

from src.ui_pygame.gui import level_up_popup


class DummySurface:
    def __init__(self, size=(64, 24), text=None):
        self._size = size
        self.text = text
        self.alpha = None
        self.fill_calls = []

    def set_alpha(self, value):
        self.alpha = value

    def fill(self, color):
        self.fill_calls.append(color)

    def get_width(self):
        return self._size[0]

    def get_height(self):
        return self._size[1]

    def get_rect(self, **kwargs):
        rect = pygame.Rect(0, 0, *self._size)
        for key, value in kwargs.items():
            setattr(rect, key, value)
        return rect


class RecordingFont:
    def __init__(self):
        self.render_calls = []

    def get_height(self):
        return 20

    def size(self, text):
        return max(8, len(text) * 8), self.get_height()

    def render(self, text, _antialias, _color):
        self.render_calls.append(text)
        return DummySurface((max(8, len(text) * 8), 20), text=text)


class RecordingScreen:
    def __init__(self, size=(640, 480)):
        self._size = size
        self.blit_calls = []
        self.fill_calls = []

    def blit(self, surface, position):
        self.blit_calls.append((surface, position))

    def fill(self, color):
        self.fill_calls.append(color)

    def copy(self):
        return "screen-copy"


def _make_presenter():
    return SimpleNamespace(
        screen=RecordingScreen(),
        width=640,
        height=480,
        title_font=RecordingFont(),
        header_font=RecordingFont(),
        normal_font=RecordingFont(),
        small_font=RecordingFont(),
        clock=SimpleNamespace(tick=lambda _fps: None),
        get_background_surface=lambda: "presenter-bg",
    )


def test_level_up_popup_prepares_draws_and_shows(monkeypatch):
    presenter = _make_presenter()
    level_info = {
        "new_level": 9,
        "health_gain": 5,
        "mana_gain": 4,
        "attack_gain": 2,
        "defense_gain": 0,
        "magic_gain": 3,
        "magic_def_gain": 1,
        "new_abilities": ["Spell: Nova"],
        "spell_upgrades": ["Spark upgraded to Spark II"],
        "skill_upgrades": ["Slash goes up a level"],
    }
    popup = level_up_popup.LevelUpPopup(presenter, level_info)

    assert ("header", "You are now level 9!") in popup.content_lines
    assert ("gain", "Attack: +2") in popup.content_lines
    assert ("gain", "Defense: +0") not in popup.content_lines
    assert ("subheader", "New Abilities:") in popup.content_lines
    assert ("ability", "Spell: Nova") in popup.content_lines
    assert ("subheader", "Upgrades:") in popup.content_lines

    draw_calls = []
    monkeypatch.setattr(
        "src.ui_pygame.gui.level_up_popup.pygame.Surface",
        lambda size, *_args, **_kwargs: DummySurface(size),
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.level_up_popup.pygame.draw.rect",
        lambda *_args, **_kwargs: draw_calls.append((_args, _kwargs)),
    )
    popup.draw_popup()
    assert "LEVEL UP!" in presenter.title_font.render_calls
    assert any("continue" in text for text in presenter.small_font.render_calls)
    assert draw_calls

    presenter.get_background_surface = lambda: "bg-surface"
    assert popup._get_background_surface() == "bg-surface"
    presenter.get_background_surface = lambda: None
    assert popup._get_background_surface() == "screen-copy"
    presenter.get_background_surface = lambda: presenter.screen
    assert popup._get_background_surface() == "screen-copy"
    presenter.get_background_surface = lambda: (_ for _ in ()).throw(RuntimeError("boom"))
    assert popup._get_background_surface() == "screen-copy"

    monkeypatch.setattr("src.ui_pygame.gui.level_up_popup.pygame.display.flip", lambda: None)
    event_batches = iter(
        [
            [],
            [SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.level_up_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    bg_calls = []
    popup.show(background_draw_func=lambda: bg_calls.append(True))
    assert bg_calls

    popup = level_up_popup.LevelUpPopup(presenter, level_info)
    event_batches = iter([[SimpleNamespace(type=pygame.MOUSEBUTTONDOWN, button=1, pos=(1, 1))]])
    monkeypatch.setattr(
        "src.ui_pygame.gui.level_up_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    popup.show(background_draw_func=lambda: bg_calls.append(True))

    presenter.get_background_surface = lambda: "bg-default"
    popup = level_up_popup.LevelUpPopup(presenter, level_info)
    event_batches = iter(
        [
            [SimpleNamespace(type=pygame.QUIT)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.level_up_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    with pytest.raises(SystemExit):
        popup.show()

    popup = level_up_popup.LevelUpPopup(presenter, level_info)
    clear_calls = []
    key_states = iter([[1], []])
    event_batches = iter(
        [
            [SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_RETURN)],
            [SimpleNamespace(type=pygame.KEYDOWN, key=pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.event.clear", lambda *args: clear_calls.append(True)
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.key.get_pressed", lambda: next(key_states, [])
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.level_up_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    popup.show(flush_events=True, require_key_release=True)
    assert clear_calls == [True]


def test_level_up_uses_combat_frame_instead_of_the_dungeon_background(monkeypatch):
    from src.ui_pygame.gui.level_up import LevelUpScreen

    pygame.init()
    try:
        screen = pygame.Surface((800, 600))
        frame = screen.copy()
        frame.fill((91, 17, 31), (620, 0, 180, 600))
        presenter = SimpleNamespace(
            screen=screen,
            width=800,
            height=600,
            title_font=pygame.font.Font(None, 48),
            normal_font=pygame.font.Font(None, 24),
            small_font=pygame.font.Font(None, 20),
            get_background_surface=lambda: pytest.fail("dungeon background used during combat"),
        )
        display = LevelUpScreen(screen, presenter)
        monkeypatch.setattr(
            display,
            "_calculate_level_up",
            lambda _player: {
                "new_level": 2,
                "health_gain": 12,
                "mana_gain": 10,
                "attack_gain": 1,
                "defense_gain": 1,
                "magic_gain": 0,
                "magic_def_gain": 0,
                "new_abilities": [],
                "spell_upgrades": [],
                "skill_upgrades": [],
            },
        )
        state = display.configure_level_up(None, None, background=frame)
        state.enter()
        state.render(screen)
        red, green, blue, _alpha = screen.get_at((790, 590))
        assert red > green and red > blue
    finally:
        pygame.quit()
