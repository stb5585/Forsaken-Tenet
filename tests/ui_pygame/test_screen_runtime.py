"""Headless tests for the single-owner Pygame screen runtime."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pygame
import pytest

from src.ui_common.input import UiCommand
from src.ui_pygame.screen_runtime import (
    PointerPressFilter,
    ScreenInput,
    ScreenRuntime,
    ScreenTransition,
)


class Clock:
    """Deterministic clock double."""

    def tick(self, frames_per_second: int) -> int:
        assert frames_per_second == 60
        return 25


@dataclass
class RecordingScreen:
    """Minimal screen implementation that records lifecycle calls."""

    transitions: list[ScreenTransition | None] = field(default_factory=list)
    calls: list[Any] = field(default_factory=list)

    def enter(self) -> None:
        self.calls.append("enter")

    def handle_input(self, event: ScreenInput) -> ScreenTransition | None:
        self.calls.append(("input", event))
        return self.transitions.pop(0) if self.transitions else None

    def update(self, elapsed_seconds: float) -> ScreenTransition | None:
        self.calls.append(("update", elapsed_seconds))
        return None

    def render(self, surface: pygame.Surface) -> None:
        self.calls.append(("render", surface.get_size()))

    def resume(self, result: Any = None) -> None:
        self.calls.append(("resume", result))

    def exit(self) -> None:
        self.calls.append("exit")


def test_runtime_push_pop_resumes_parent(monkeypatch):
    parent = RecordingScreen()
    child = RecordingScreen(transitions=[ScreenTransition.pop("accepted")])
    parent.transitions.append(ScreenTransition.push(child))
    runtime = ScreenRuntime(pygame.Surface((32, 24)), parent, clock=Clock())
    events = iter(
        [
            [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="")],
            [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="")],
        ]
    )
    monkeypatch.setattr("src.ui_pygame.screen_runtime._poll_pygame_events", lambda: next(events))
    monkeypatch.setattr("src.ui_pygame.screen_runtime.pygame.display.flip", lambda: None)

    assert runtime.run_frame() is True
    assert runtime.current is child
    assert runtime.run_frame() is True
    assert runtime.current is parent
    assert ("resume", "accepted") in parent.calls
    assert "exit" in child.calls


def test_runtime_replace_and_quit(monkeypatch):
    replacement = RecordingScreen()
    first = RecordingScreen(transitions=[ScreenTransition.replace(replacement)])
    runtime = ScreenRuntime(pygame.Surface((8, 8)), first, clock=Clock())
    monkeypatch.setattr(
        "src.ui_pygame.screen_runtime._poll_pygame_events",
        lambda: [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN, unicode="")],
    )
    monkeypatch.setattr("src.ui_pygame.screen_runtime.pygame.display.flip", lambda: None)

    assert runtime.run_frame() is True
    assert runtime.current is replacement
    assert "exit" in first.calls
    assert replacement.calls[0] == "enter"

    monkeypatch.setattr(
        "src.ui_pygame.screen_runtime._poll_pygame_events",
        lambda: [pygame.event.Event(pygame.QUIT)],
    )
    assert runtime.run_frame() is False
    assert runtime.current is None


def test_runtime_normalizes_text_and_pointer_payloads(monkeypatch):
    screen = RecordingScreen()
    runtime = ScreenRuntime(pygame.Surface((8, 8)), screen, clock=Clock())
    monkeypatch.setattr(
        "src.ui_pygame.screen_runtime._poll_pygame_events",
        lambda: [
            pygame.event.Event(pygame.TEXTINPUT, text="ø"),
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(4, 6), button=1),
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode=""),
        ],
    )
    monkeypatch.setattr("src.ui_pygame.screen_runtime.pygame.display.flip", lambda: None)

    assert runtime.run_frame() is True
    inputs = [call[1] for call in screen.calls if isinstance(call, tuple) and call[0] == "input"]
    assert inputs[0].text == "ø"
    assert inputs[1].pointer == (4, 6)
    assert inputs[1].button == 1
    assert inputs[2].command == UiCommand.CANCEL


def test_pointer_press_filter_deduplicates_within_one_queue_poll():
    press_filter = PointerPressFilter()
    events = [
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(4, 6), button=1),
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(4, 6), button=1),
        pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(4, 6), button=1),
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(9, 3), button=1),
    ]

    filtered = press_filter.filter(events, now_ms=1000)

    assert [event.type for event in filtered] == [
        pygame.MOUSEBUTTONDOWN,
        pygame.MOUSEBUTTONUP,
    ]

    next_poll = press_filter.filter(
        [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(4, 6), button=1)],
        now_ms=1249,
    )
    assert next_poll == []

    later_poll = press_filter.filter(
        [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(4, 6), button=1)],
        now_ms=1250,
    )
    assert [event.type for event in later_poll] == [pygame.MOUSEBUTTONDOWN]


def test_pointer_press_filter_rejects_invalid_cooldown():
    with pytest.raises(ValueError, match="cooldown"):
        PointerPressFilter(cooldown_ms=-1)


def test_pointer_press_filter_does_not_read_clock_without_primary_press(monkeypatch):
    press_filter = PointerPressFilter()
    monkeypatch.setattr(
        pygame.time,
        "get_ticks",
        lambda: pytest.fail("clock should only be read for a primary press"),
    )
    quit_event = pygame.event.Event(pygame.QUIT)

    assert press_filter.filter([quit_event]) == [quit_event]


def test_runtime_does_not_click_through_pointer_initiated_transition(monkeypatch):
    parent = RecordingScreen()
    child = RecordingScreen()
    parent.transitions.append(ScreenTransition.push(child))
    runtime = ScreenRuntime(pygame.Surface((32, 24)), parent, clock=Clock())
    monkeypatch.setattr(
        "src.ui_pygame.screen_runtime._poll_pygame_events",
        lambda: [
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(4, 6), button=1),
            pygame.event.Event(pygame.MOUSEBUTTONUP, pos=(4, 6), button=1),
            pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(4, 6), button=1),
        ],
    )
    monkeypatch.setattr("src.ui_pygame.screen_runtime.pygame.display.flip", lambda: None)

    assert runtime.run_frame() is True
    assert runtime.current is child
    assert len([call for call in parent.calls if call[0] == "input"]) == 1
    assert not [call for call in child.calls if isinstance(call, tuple) and call[0] == "input"]


def test_screen_runtime_is_the_only_direct_event_queue_reader():
    """Player-facing modules must consume the centralized event source."""
    package_root = Path("src/ui_pygame")
    offenders = []
    for path in package_root.rglob("*.py"):
        if path.name == "screen_runtime.py":
            continue
        if "pygame.event.get(" in path.read_text(encoding="utf-8"):
            offenders.append(path)
    assert offenders == []


def test_modal_return_blocks_new_and_previously_polled_pointer_events(monkeypatch):
    from src.ui_pygame import screen_runtime
    from src.ui_pygame.gui.input_guards import guarded_popup_result
    from src.ui_pygame.gui.mouse_helpers import is_left_click

    ticks = [1000]
    monkeypatch.setattr(pygame.time, "get_ticks", lambda: ticks[0])
    closing_click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(4, 6), button=1)
    buffered_click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(8, 9), button=1)
    assert guarded_popup_result(False, closing_click) is False
    assert not is_left_click(buffered_click)
    ticks[0] = 1399
    assert screen_runtime._pointer_press_filter.filter([buffered_click]) == []
    ticks[0] = 1400
    assert is_left_click(buffered_click)
    assert screen_runtime._pointer_press_filter.filter([buffered_click]) == [buffered_click]
