#!/usr/bin/env python3
"""Focused coverage for shared pygame popup helpers."""

from __future__ import annotations

from types import SimpleNamespace

import pygame
import pytest

from src.ui_pygame.display_scaling import DisplayConfiguration, LayoutMetrics
from src.ui_pygame.gui import confirmation_popup
from src.ui_pygame.gui.input_guards import (
    prepare_guarded_input,
    release_guard_allows_input,
    update_input_armed_from_event,
)

from .runtime_helpers import CompletedScreen


class RenderedText:
    def __init__(self, text):
        self.text = text

    def get_width(self):
        return max(8, len(self.text) * 8)

    def get_height(self):
        return 18

    def get_rect(self, **kwargs):
        rect = SimpleNamespace(x=0, y=0, width=self.get_width(), height=self.get_height())
        for key, value in kwargs.items():
            setattr(rect, key, value)
        return rect


class RecordingFont:
    def __init__(self):
        self.render_calls = []

    def render(self, text, _antialias, _color):
        self.render_calls.append(text)
        return RenderedText(text)

    def get_height(self):
        return 18

    def size(self, text):
        return (max(8, len(text) * 8), 18)


class RecordingScreen:
    def __init__(self):
        self.blit_calls = []
        self.fill_calls = []

    def get_size(self):
        return getattr(self, "_size", (640, 480))

    def blit(self, surface, position):
        self.blit_calls.append((surface, position))

    def fill(self, color):
        self.fill_calls.append(color)

    def copy(self):
        return "copied-surface"


def _make_presenter(*, debug_mode=False, size=(640, 480)):
    metrics = LayoutMetrics(DisplayConfiguration.for_viewport(fullscreen=False, render_size=size))
    return SimpleNamespace(
        screen=RecordingScreen(),
        handle_display_event=lambda event: False,
        width=size[0],
        height=size[1],
        title_font=RecordingFont(),
        large_font=RecordingFont(),
        normal_font=RecordingFont(),
        small_font=RecordingFont(),
        debug_mode=debug_mode,
        clock=SimpleNamespace(tick=lambda _fps: None),
        layout_metrics=metrics,
    )


def _event(event_type, key=None, **attributes):
    evt = SimpleNamespace(type=event_type, **attributes)
    if key is not None:
        evt.key = key
    return evt


def _mouse_event(event_type, pos, button=1, y=0):
    return SimpleNamespace(type=event_type, pos=pos, button=button, y=y)


def _scripted_events(batches):
    iterator = iter(batches)

    def next_batch():
        try:
            return next(iterator)
        except StopIteration as error:
            raise AssertionError("scripted event queue exhausted") from error

    return next_batch


def _patch_visuals(monkeypatch):
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.draw.rect", lambda *_args, **_kwargs: None
    )
    monkeypatch.setattr("src.ui_pygame.gui.confirmation_popup.pygame.display.flip", lambda: None)


def test_confirmation_popup_wrap_visible_lines_and_background_helpers(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.ConfirmationPopup(
        presenter,
        "Alpha beta gamma delta epsilon zeta eta theta\n\nSecond paragraph",
        show_buttons=False,
        slow_print=True,
    )

    assert popup.popup_height >= 180
    assert "" in popup._wrapped_lines

    tick_values = iter([popup._start_ms + 100, popup._start_ms + 10000])
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.time.get_ticks", lambda: next(tick_values)
    )
    visible = popup._get_visible_lines()
    assert visible[0].startswith("Al")
    assert popup._reveal_complete() is True

    presenter.get_background_surface = lambda: "bg-surface"
    assert popup._get_background_surface() == "bg-surface"
    presenter.get_background_surface = lambda: None
    assert popup._get_background_surface() == "copied-surface"
    presenter.get_background_surface = lambda: presenter.screen
    assert popup._get_background_surface() == "copied-surface"
    presenter.get_background_surface = lambda: (_ for _ in ()).throw(RuntimeError("boom"))
    assert popup._get_background_surface() == "copied-surface"


def test_release_guard_allows_input_after_buffered_keys_clear(monkeypatch):
    pressed_states = iter([[1], [], [1]])
    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.event.pump", lambda: None)
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.key.get_pressed",
        lambda: next(pressed_states, []),
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.mouse.get_pressed",
        lambda: (False, False, False),
    )

    assert release_guard_allows_input(True, False) is False
    assert release_guard_allows_input(True, False) is True
    assert release_guard_allows_input(True, True) is True
    assert release_guard_allows_input(False, False) is True


def test_release_guard_pumps_events_before_reading_key_state(monkeypatch):
    held = {"value": True}
    pump_calls = []

    def fake_pump():
        pump_calls.append(True)
        held["value"] = False

    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.event.pump", fake_pump)
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.key.get_pressed",
        lambda: [1] if held["value"] else [],
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.mouse.get_pressed",
        lambda: (False, False, False),
    )

    assert release_guard_allows_input(True, False) is True
    assert pump_calls == [True]


def test_release_guard_waits_for_mouse_button_release(monkeypatch):
    """A popup must not accept the mouse-down event that opened it."""
    mouse_states = iter([(True, False, False), (False, False, False)])
    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.event.pump", lambda: None)
    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.key.get_pressed", lambda: [])
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.mouse.get_pressed",
        lambda: next(mouse_states),
    )

    assert release_guard_allows_input(True, False) is False
    assert release_guard_allows_input(True, False) is True


def test_prepare_guarded_input_waits_for_held_mouse_by_default(monkeypatch):
    mouse_states = iter([(True, False, False), (False, False, False)])
    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.event.pump", lambda: None)
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.mouse.get_pressed",
        lambda: next(mouse_states),
    )

    assert prepare_guarded_input() is False
    assert release_guard_allows_input(False, False) is True


def test_shared_input_guard_prepare_and_event_release(monkeypatch):
    clear_calls = []
    key_is_held = {"value": True}
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.event.clear", lambda *args: clear_calls.append(True)
    )
    monkeypatch.setattr("src.ui_pygame.gui.input_guards.pygame.event.pump", lambda: None)
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.key.get_pressed",
        lambda: [1] if key_is_held["value"] else [],
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.input_guards.pygame.mouse.get_pressed",
        lambda: (False, False, False),
    )

    assert prepare_guarded_input(flush_events=True, require_key_release=True) is False
    assert clear_calls == [True]
    assert (
        update_input_armed_from_event(_event(pygame.KEYDOWN, pygame.K_RETURN), True, False) is False
    )
    key_is_held["value"] = False
    assert update_input_armed_from_event(_event(pygame.KEYUP, pygame.K_RETURN), True, False) is True


def test_all_popup_background_helpers_reject_live_or_empty_provider(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()

    popups = [
        confirmation_popup.ConfirmationPopup(presenter, "Proceed?"),
        confirmation_popup.ChoicePopup(presenter, "Pick", ["Alpha"]),
        confirmation_popup.RewardSelectionPopup(
            presenter,
            "Rewards",
            [SimpleNamespace(name="Potion")],
            detail_provider=lambda item: item.name,
        ),
        confirmation_popup.QuantityPopup(presenter, "Potion"),
        confirmation_popup.CodeEntryPopup(presenter, "Vault", "Enter code"),
    ]

    for popup in popups:
        presenter.get_background_surface = lambda: "provided-background"
        assert popup._get_background_surface() == "provided-background"
        presenter.get_background_surface = lambda: None
        assert popup._get_background_surface() == "copied-surface"
        presenter.get_background_surface = lambda: presenter.screen
        assert popup._get_background_surface() == "copied-surface"
        presenter.get_background_surface = lambda: (_ for _ in ()).throw(RuntimeError("boom"))
        assert popup._get_background_surface() == "copied-surface"


def test_confirmation_popup_show_handles_navigation_and_message_only(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.ConfirmationPopup(presenter, "Proceed?")
    clear_calls = []
    draw_calls = []
    popup.draw_popup = lambda: draw_calls.append("drawn")

    event_batches = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_RIGHT)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.clear",
        lambda *args: clear_calls.append(True),
    )
    monkeypatch.setattr("src.ui_pygame.gui.confirmation_popup.pygame.time.get_ticks", lambda: 1000)

    bg_calls = []
    assert (
        popup.show(background_draw_func=lambda: bg_calls.append("bg"), flush_events=True) is False
    )
    assert clear_calls == [True]
    assert draw_calls
    assert bg_calls[-1] == "bg"

    message_popup = confirmation_popup.ConfirmationPopup(presenter, "Notice", show_buttons=False)
    message_popup.draw_popup = lambda: None
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get",
        lambda: [_event(pygame.KEYDOWN, pygame.K_SPACE)],
    )
    assert message_popup.show() is True


def test_confirmation_popup_show_respects_require_release_slow_print_and_min_display(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.ConfirmationPopup(presenter, "Slow reveal test", slow_print=True)
    popup.draw_popup = lambda: None

    tick_values = iter([1000, 1005, 1010, 4000, 4000, 4000, 4000])
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.time.get_ticks", lambda: next(tick_values)
    )

    pressed_states = iter([[1], [], []])
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.key.get_pressed",
        lambda: next(pressed_states, []),
    )

    event_batches = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )

    assert popup.show(require_key_release=True, min_display_ms=2000) is True


def test_choice_popup_draw_and_show_cover_wrap_navigation_and_escape(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.ChoicePopup(
        presenter,
        "Pick One",
        ["Alpha", "Beta", "Gamma"],
        header_message="This is a long header that should wrap across multiple lines.",
    )

    popup.draw_popup("background", do_flip=False)
    assert len(popup._header_lines) >= 1
    assert "Up/Down: Choose | Enter: Confirm | Esc: Return" in " ".join(
        presenter.small_font.render_calls
    )

    event_batches = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_DOWN)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert popup.show() == 1

    popup.current_selection = 0
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get",
        lambda: [_event(pygame.KEYDOWN, pygame.K_ESCAPE)],
    )
    assert popup.show() is None


def test_popup_mouse_paths_select_confirm_and_adjust(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.clear", lambda *args: None
    )
    monkeypatch.setattr("src.ui_pygame.gui.confirmation_popup.pygame.key.get_pressed", lambda: [])
    monkeypatch.setattr("src.ui_pygame.gui.confirmation_popup.pygame.display.flip", lambda: None)

    confirm = confirmation_popup.ConfirmationPopup(presenter, "Proceed?")
    no_pos = confirm.button_rects()[1].center
    event_batches = iter(
        [
            [_mouse_event(pygame.MOUSEMOTION, no_pos, button=0)],
            [_mouse_event(pygame.MOUSEBUTTONDOWN, no_pos)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert confirm.show() is False

    choice = confirmation_popup.ChoicePopup(presenter, "Pick", ["Alpha", "Beta"])
    beta_pos = choice.option_rects()[1].center
    event_batches = iter(
        [
            [_mouse_event(pygame.MOUSEBUTTONDOWN, beta_pos)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert choice.show() == 1

    quantity = confirmation_popup.QuantityPopup(
        presenter, "Potion", max_quantity=9, default_quantity=1
    )
    event_batches = iter(
        [
            [_mouse_event(pygame.MOUSEWHEEL, (0, 0), button=0, y=1)],
            [_mouse_event(pygame.MOUSEBUTTONDOWN, quantity.button_rects()["confirm"].center)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert quantity.show() == 2

    code = confirmation_popup.CodeEntryPopup(presenter, "Vault", "Enter code")
    digit_pos = code.digit_rects()[1].center
    event_batches = iter(
        [
            [_mouse_event(pygame.MOUSEBUTTONDOWN, digit_pos)],
            [_mouse_event(pygame.MOUSEWHEEL, digit_pos, button=0, y=1)],
            [_mouse_event(pygame.MOUSEBUTTONDOWN, code.button_rects()["confirm"].center)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert code.show() == "0100"


def test_popup_close_x_returns_cancel_or_dismiss(monkeypatch):
    presenter = _make_presenter()
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.clear", lambda *args: None
    )
    monkeypatch.setattr("src.ui_pygame.gui.confirmation_popup.pygame.key.get_pressed", lambda: [])
    monkeypatch.setattr("src.ui_pygame.gui.confirmation_popup.pygame.display.flip", lambda: None)

    confirm = confirmation_popup.ConfirmationPopup(presenter, "Proceed?")
    confirm.draw_popup = lambda: None
    close_pos = confirmation_popup.popup_close_rect(confirm.popup_rect).center
    event_batches = iter([[_mouse_event(pygame.MOUSEBUTTONDOWN, close_pos)]])
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert confirm.show() is False

    message = confirmation_popup.ConfirmationPopup(presenter, "Read this.", show_buttons=False)
    message.draw_popup = lambda: None
    close_pos = confirmation_popup.popup_close_rect(message.popup_rect).center
    event_batches = iter([[_mouse_event(pygame.MOUSEBUTTONDOWN, close_pos)]])
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert message.show() is True

    choice = confirmation_popup.ChoicePopup(presenter, "Pick", ["Alpha", "Beta"])
    choice.draw_popup = lambda *_args, **_kwargs: None
    close_pos = confirmation_popup.popup_close_rect(choice.popup_rect).center
    event_batches = iter([[_mouse_event(pygame.MOUSEBUTTONDOWN, close_pos)]])
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert choice.show() is None

    quantity = confirmation_popup.QuantityPopup(
        presenter, "Potion", max_quantity=9, default_quantity=1
    )
    quantity.draw_popup = lambda *_args, **_kwargs: None
    close_pos = confirmation_popup.popup_close_rect(quantity.popup_rect).center
    event_batches = iter([[_mouse_event(pygame.MOUSEBUTTONDOWN, close_pos)]])
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert quantity.show() is None


def test_reward_selection_popup_draw_and_show_confirm_branch(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    long_name = "Very Long Reward Name That Needs Truncation"
    items = [SimpleNamespace(name=long_name), SimpleNamespace(name="Potion")]
    popup = confirmation_popup.RewardSelectionPopup(
        presenter,
        "Rewards",
        items,
        detail_provider=lambda item: f"Details for {item.name}\nSecond line",
    )

    popup.draw_popup("background", do_flip=False)
    assert any(text.endswith("...") for text in presenter.normal_font.render_calls)

    class FakeConfirm:
        def __init__(self, _presenter, message, show_buttons=True):
            self.message = message
            self.show_buttons = show_buttons

        def show(self, **_kwargs):
            return True

        def configure(self, *args, **kwargs):
            return CompletedScreen(self.show(*args, **kwargs))

    monkeypatch.setattr(confirmation_popup, "ConfirmationPopup", FakeConfirm)
    event_batches = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_DOWN)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert popup.show() == 1

    empty_popup = confirmation_popup.RewardSelectionPopup(
        presenter, "Rewards", [], lambda _item: ""
    )
    assert empty_popup.show() is None


def test_reward_selection_popup_mouse_selects_and_confirms(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.RewardSelectionPopup(
        presenter,
        "Rewards",
        [SimpleNamespace(name="Gold"), SimpleNamespace(name="Potion")],
        detail_provider=lambda item: item.name,
    )

    class FakeConfirm:
        def __init__(self, _presenter, message, show_buttons=True):
            self.message = message
            self.show_buttons = show_buttons

        def show(self, **_kwargs):
            return True

        def configure(self, *args, **kwargs):
            return CompletedScreen(self.show(*args, **kwargs))

    monkeypatch.setattr(confirmation_popup, "ConfirmationPopup", FakeConfirm)
    monkeypatch.setattr("src.ui_pygame.gui.confirmation_popup.pygame.key.get_pressed", lambda: [])
    click_pos = popup.row_rects()[1].center
    event_batches = iter(
        [
            [_mouse_event(pygame.MOUSEBUTTONDOWN, click_pos)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )

    assert popup.show() == 1


def test_reward_selection_popup_can_flush_and_wait_for_key_release(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.RewardSelectionPopup(
        presenter,
        "Rewards",
        [SimpleNamespace(name="Potion")],
        detail_provider=lambda item: item.name,
    )

    class FakeConfirm:
        def __init__(self, _presenter, _message, show_buttons=True):
            pass

        def show(self, **_kwargs):
            return True

        def configure(self, *args, **kwargs):
            return CompletedScreen(self.show(*args, **kwargs))

    clear_calls = []
    pressed_states = iter([[1], []])
    event_batches = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(confirmation_popup, "ConfirmationPopup", FakeConfirm)
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.clear",
        lambda *args: clear_calls.append(True),
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.key.get_pressed",
        lambda: next(pressed_states, []),
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )

    assert popup.show(flush_events=True, require_key_release=True) == 0
    assert clear_calls == [True]


def test_quantity_popup_draw_and_show_cover_adjustment_confirmation_and_cancel(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.QuantityPopup(
        presenter,
        "Potion",
        unit_cost=5,
        max_quantity=12,
        action="sell",
        default_quantity=27,
    )

    popup.draw_popup(background_draw_func=lambda: presenter.screen.fill((1, 2, 3)))
    assert popup.quantity == 12
    assert "Sell Potion" in presenter.title_font.render_calls
    assert "Total Value: 60g" in presenter.normal_font.render_calls

    event_batches = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_UP)],
            [_event(pygame.KEYDOWN, pygame.K_LEFT)],
            [_event(pygame.KEYDOWN, pygame.K_DOWN)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert popup.show() == 2

    cancel_popup = confirmation_popup.QuantityPopup(presenter, "Potion", max_quantity=9)
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get",
        lambda: [_event(pygame.KEYDOWN, pygame.K_ESCAPE)],
    )
    assert cancel_popup.show() is None

    arrow_cancel_popup = confirmation_popup.QuantityPopup(
        presenter, "Potion", max_quantity=9, default_quantity=1
    )
    arrow_cancel_events = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_RIGHT)],
            [_event(pygame.KEYDOWN, pygame.K_RIGHT)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get",
        lambda: next(arrow_cancel_events, []),
    )
    assert arrow_cancel_popup.show() is None


def test_quantity_popup_measures_long_content_inside_scaled_popup(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter(size=(1920, 1080))
    popup = confirmation_popup.QuantityPopup(
        presenter,
        "Elixir of the Unbroken Moon and the Last Forgotten Kingdom",
        action="retrieve",
    )
    assert popup.popup_rect.left >= 0
    assert popup.popup_rect.right <= presenter.width
    assert popup.popup_rect.top >= 0
    assert popup.popup_rect.bottom <= presenter.height
    assert all(
        popup.popup_rect.contains(rect)
        for rect in [*popup.digit_rects(), *popup.button_rects().values()]
    )
    title_width = popup.popup_rect.width - (presenter.layout_metrics.unit(32) * 2)
    assert all(
        presenter.title_font.size(line)[0] <= title_width for line in popup._layout["title_lines"]
    )
    assert all(
        presenter.small_font.size(line)[0] <= title_width
        for line in popup._layout["instruction_lines"]
    )

    events = _scripted_events([[_event(pygame.KEYDOWN, pygame.K_ESCAPE)]])
    monkeypatch.setattr("src.ui_pygame.gui.confirmation_popup.pygame.event.get", events)
    assert popup.show() is None


def test_quantity_popup_can_flush_and_wait_for_key_release(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.QuantityPopup(presenter, "Potion", max_quantity=9)
    clear_calls = []

    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.clear",
        lambda *args: clear_calls.append(True),
    )
    pressed_states = iter([[1], [], []])
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.key.get_pressed",
        lambda: next(pressed_states, []),
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.mouse.get_pressed",
        lambda: (False, False, False),
    )
    event_batches = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
            [_event(pygame.KEYDOWN, pygame.K_UP)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )

    assert popup.show(flush_events=True, require_key_release=True) == 1
    assert clear_calls == [True]


def test_code_entry_popup_draw_and_show_cover_digit_navigation(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.CodeEntryPopup(presenter, "Vault", "Enter code")

    popup.draw_popup(background_draw_func=lambda: presenter.screen.fill((0, 0, 0)))
    assert "Enter code" in presenter.normal_font.render_calls

    event_batches = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_UP)],
            [_event(pygame.KEYDOWN, pygame.K_RIGHT)],
            [_event(pygame.KEYDOWN, pygame.K_UP)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )
    assert popup.show() == "1100"

    cancel_popup = confirmation_popup.CodeEntryPopup(presenter, "Vault", "Enter code")
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get",
        lambda: [_event(pygame.KEYDOWN, pygame.K_ESCAPE)],
    )
    assert cancel_popup.show() is None


def test_code_entry_popup_can_flush_and_wait_for_key_release(monkeypatch):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.CodeEntryPopup(presenter, "Vault", "Enter code")
    clear_calls = []

    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.clear",
        lambda *args: clear_calls.append(True),
    )
    pressed_states = iter([[1], [], []])
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.key.get_pressed",
        lambda: next(pressed_states, []),
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.mouse.get_pressed",
        lambda: (False, False, False),
    )
    event_batches = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
            [_event(pygame.KEYDOWN, pygame.K_UP)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(
        "src.ui_pygame.gui.confirmation_popup.pygame.event.get", lambda: next(event_batches, [])
    )

    assert popup.show(flush_events=True, require_key_release=True) == "1000"
    assert clear_calls == [True]


def test_confirm_yes_no_helper_delegates_to_popup(monkeypatch):
    presenter = _make_presenter()

    class FakeConfirm:
        def __init__(self, received_presenter, message):
            self.received_presenter = received_presenter
            self.message = message
            self.show_kwargs = None

        def show(self, **kwargs):
            self.show_kwargs = kwargs
            return True

        def configure(self, *args, **kwargs):
            return CompletedScreen(self.show(*args, **kwargs))

    monkeypatch.setattr(confirmation_popup, "ConfirmationPopup", FakeConfirm)
    assert confirmation_popup.confirm_yes_no(presenter, "Continue?") is True


def test_confirm_yes_no_uses_stale_input_guard(monkeypatch):
    presenter = _make_presenter()
    created = []

    class FakeConfirm:
        def __init__(self, received_presenter, message):
            self.received_presenter = received_presenter
            self.message = message
            self.show_kwargs = None
            created.append(self)

        def show(self, **kwargs):
            self.show_kwargs = kwargs
            return False

        def configure(self, *args, **kwargs):
            return CompletedScreen(self.show(*args, **kwargs))

    monkeypatch.setattr(confirmation_popup, "ConfirmationPopup", FakeConfirm)

    assert confirmation_popup.confirm_yes_no(presenter, "Quit?") is False
    assert created[0].show_kwargs == {
        "flush_events": True,
        "require_key_release": True,
    }


def test_exit_no_blocks_the_underlying_menu_until_return_cooldown_expires(monkeypatch):
    from src.ui_pygame.gui.mouse_helpers import is_left_click

    _patch_visuals(monkeypatch)
    presenter = _make_presenter()
    popup = confirmation_popup.ConfirmationPopup(presenter, "Exit Game?")
    popup.draw_popup = lambda: None
    ticks = [1000]
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: ticks[0])
    no_click = pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, button=1, pos=popup.button_rects()[1].center
    )
    buffered_parent_click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(30, 30))
    monkeypatch.setattr("src.ui_pygame.screen_runtime._poll_pygame_events", lambda: [no_click])
    assert popup.show() is False
    assert not is_left_click(buffered_parent_click)
    ticks[0] = 1399
    assert not is_left_click(buffered_parent_click)
    ticks[0] = 1400
    assert is_left_click(buffered_parent_click)


@pytest.mark.parametrize("action", ("buy", "sell", "store", "retrieve"))
def test_quantity_popup_typing_edits_selected_digit_without_moving_focus(monkeypatch, action):
    _patch_visuals(monkeypatch)
    popup = confirmation_popup.QuantityPopup(
        _make_presenter(), "Scrap Metal", max_quantity=999, action=action, default_quantity=45
    )
    original_rects = popup.digit_rects()
    events = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_1, unicode="1")],
            [_event(pygame.KEYDOWN, pygame.K_2, unicode="2")],
            [_event(pygame.KEYDOWN, pygame.K_LEFT)],
            [_event(pygame.KEYDOWN, pygame.K_3, unicode="3")],
            [_event(pygame.KEYDOWN, pygame.K_BACKSPACE)],
            [_event(pygame.KEYDOWN, pygame.K_4, unicode="4")],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(confirmation_popup.pygame.event, "get", lambda: next(events))
    assert popup.show() == 42
    assert popup.focus_control == "tens"
    assert popup.digit_rects() == original_rects


def test_quantity_popup_keypad_rejects_excess_without_changing_other_digit(monkeypatch):
    _patch_visuals(monkeypatch)
    popup = confirmation_popup.QuantityPopup(
        _make_presenter(), "Potion", max_quantity=23, default_quantity=23
    )
    events = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_KP9)],
            [_event(pygame.KEYDOWN, pygame.K_LEFT)],
            [_event(pygame.KEYDOWN, pygame.K_KP9)],
            [_event(pygame.KEYDOWN, pygame.K_a, unicode="a")],
            [_event(pygame.KEYDOWN, pygame.K_MINUS, unicode="-")],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
        ]
    )
    monkeypatch.setattr(confirmation_popup.pygame.event, "get", lambda: next(events))
    assert popup.show() == 23


def test_quantity_popup_preserves_hundreds_and_ignores_typing_on_buttons(monkeypatch):
    _patch_visuals(monkeypatch)
    popup = confirmation_popup.QuantityPopup(
        _make_presenter(), "Potion", max_quantity=500, default_quantity=124
    )
    popup._set_focus("tens")
    popup._type_quantity("3")
    assert popup.quantity == 134
    popup._set_focus("confirm")
    popup._type_quantity("9")
    popup._backspace_quantity()
    assert popup.quantity == 134


def test_quantity_popup_zero_cannot_confirm(monkeypatch):
    _patch_visuals(monkeypatch)
    popup = confirmation_popup.QuantityPopup(
        _make_presenter(), "Potion", max_quantity=9, default_quantity=4
    )
    events = iter(
        [
            [_event(pygame.KEYDOWN, pygame.K_DELETE)],
            [_event(pygame.KEYDOWN, pygame.K_RETURN)],
            [_event(pygame.KEYDOWN, pygame.K_ESCAPE)],
        ]
    )
    monkeypatch.setattr(confirmation_popup.pygame.event, "get", lambda: next(events))
    assert popup.show() is None


@pytest.mark.parametrize("size", [(640, 480), (1024, 768), (1366, 768)])
def test_confirmation_highlight_fits_and_centers_on_each_option(monkeypatch, size):
    _patch_visuals(monkeypatch)
    presenter = _make_presenter(size=size)
    popup = confirmation_popup.ConfirmationPopup(presenter, "Confirm this choice?")
    popup._sync_display()
    popup.draw_popup()
    for option, button in zip(popup.options, popup.button_rects()):
        label = next(
            destination
            for surface, destination in presenter.screen.blit_calls
            if getattr(surface, "text", None) == option
        )
        assert label.center == button.center
        width, height = presenter.normal_font.size(option)
        assert width < button.width <= width + 32
        assert height < button.height <= height + 20
        assert popup.popup_rect.contains(button)
