"""Lifecycle support for dedicated gameplay and workspace state machines.

This module supplies stack mechanics, not menu behavior. Concrete states own
navigation, phases, drafts, rendering, and the point at which an action commits.
"""

from __future__ import annotations

from collections.abc import Callable, Generator
from typing import Any

import pygame

from src.ui_common.input import UiCommand
from src.ui_pygame.screen_runtime import Screen, ScreenInput, ScreenRuntime, ScreenTransition

from .input_guards import prepare_runtime_input, release_guard_allows_input, runtime_input_armed
from .shared_flow import sync_view

Flow = Generator[Screen, Any, Any]


def workspace_event(event: ScreenInput) -> pygame.event.Event | None:
    """Adapt normalized input at the existing workspace event-handler boundary.

    Keyboard controls retain their exact keys (including Tab, Shift and shortcuts).
    Pointer and controller inputs use the same existing hit tests and commands.
    No event is posted to SDL or collected by this compatibility adapter.
    """
    if event.source in {"text", "composition"}:
        return None
    if event.pointer is not None:
        if event.pressed is None:
            kind = pygame.MOUSEMOTION
        else:
            kind = pygame.MOUSEBUTTONDOWN if event.pressed else pygame.MOUSEBUTTONUP
        return pygame.event.Event(kind, pos=event.pointer, button=event.button or 1)
    if event.scroll:
        return pygame.event.Event(pygame.MOUSEWHEEL, y=event.scroll, x=0)
    if event.source == "keyboard":
        key = event.control
    elif event.command is not None:
        key = {
            UiCommand.NAVIGATE_UP: pygame.K_UP,
            UiCommand.NAVIGATE_DOWN: pygame.K_DOWN,
            UiCommand.NAVIGATE_LEFT: pygame.K_LEFT,
            UiCommand.NAVIGATE_RIGHT: pygame.K_RIGHT,
            UiCommand.CONFIRM: pygame.K_RETURN,
            UiCommand.CANCEL: pygame.K_ESCAPE,
            UiCommand.DELETE: pygame.K_BACKSPACE,
            UiCommand.PAGE_PREVIOUS: pygame.K_PAGEUP,
            UiCommand.PAGE_NEXT: pygame.K_PAGEDOWN,
        }.get(event.command)
    else:
        key = None
    if key is None:
        return None
    return pygame.event.Event(
        pygame.KEYUP if event.pressed is False else pygame.KEYDOWN,
        key=key,
        unicode=event.text,
        mod=event.modifiers,
    )


class RuntimeState:
    """Provide guarded lifecycle and child actions without generic selector policy."""

    def __init__(
        self, view: Any, *, flush_events: bool = False, require_key_release: bool = False
    ) -> None:
        self.view = view
        if not hasattr(view, "width"):
            view.width, view.height = view.presenter.width, view.presenter.height
        self.presenter = view.presenter
        self.flush_events = flush_events
        self.require_key_release = require_key_release
        self.result: Any = None
        self._armed = False
        self._pending: ScreenTransition | None = None
        self._flow: Flow | None = None
        self._completion: Any = None
        self._first_layout = True
        self._layout_signature: Any = None
        self._latched: set[tuple[str, int]] = set()

    def sync(self) -> None:
        sync_view(self.view)
        signature = self.view._shared_layout_signature
        if signature != self._layout_signature or self._first_layout:
            self._layout_signature = signature
            self.reflow()
        self._first_layout = False

    def reflow(self) -> None:
        """Rebuild state-specific native layout without changing gameplay state."""

    def enter(self) -> None:
        self.sync()
        self._armed = prepare_runtime_input(
            flush_events=self.flush_events, require_key_release=self.require_key_release
        )

    def finish(self, result: Any = None) -> ScreenTransition:
        self.result = result
        return ScreenTransition.pop(result)

    def handle_input(self, event: ScreenInput) -> ScreenTransition | None:
        self.sync()
        self._armed = runtime_input_armed(
            event, require_key_release=self.require_key_release, input_armed=self._armed
        )
        if event.control is not None:
            control = (event.source, event.control)
            if event.pressed is False:
                self._latched.discard(control)
            elif control in self._latched:
                return None
        if self._armed and self._pending is None:
            return self.on_input(event)
        return None

    def latch(self, event: ScreenInput) -> None:
        """Require release before another activation of the same reveal control."""
        if event.control is not None:
            self._latched.add((event.source, event.control))

    def on_input(self, event: ScreenInput) -> ScreenTransition | None:
        """Handle state-specific normalized input."""
        return None

    def update(self, elapsed_seconds: float) -> ScreenTransition | None:
        self.sync()
        self._armed = release_guard_allows_input(self.require_key_release, self._armed)
        if self._pending is not None:
            transition, self._pending = self._pending, None
            return transition
        return self.advance(elapsed_seconds)

    def advance(self, elapsed_seconds: float) -> ScreenTransition | None:
        """Advance state-specific timing while this state is active."""
        return None

    def start_flow(self, flow: Flow, completion: Any = None) -> ScreenTransition | None:
        """Suspend a domain action on each yielded child, then handle its result."""
        if self._flow is not None:
            raise RuntimeError("a child flow is already active")
        self._flow, self._completion = flow, completion
        return self._next_child(None)

    def _next_child(self, result: Any) -> ScreenTransition | None:
        if self._flow is None:
            return None
        try:
            child = self._flow.send(result)
        except StopIteration as done:
            completion = self._completion
            self._flow = self._completion = None
            return completion(done.value) if completion is not None else None
        return ScreenTransition.push(child)

    def resume(self, result: Any = None) -> None:
        self._latched.clear()
        self.require_key_release = True
        self._armed = prepare_runtime_input(require_key_release=True)
        self.sync()
        self._pending = self._next_child(result)

    def render(self, surface: pygame.Surface) -> None:
        """Render the concrete state without presenting the display."""
        raise NotImplementedError

    def exit(self) -> None:
        flow, self._flow = self._flow, None
        if flow is not None:
            flow.close()


class LegacyCallState:
    """Mark a synchronous service boundary; never execute it from a frame handler."""

    present_frame = False

    def __init__(self, view: Any, callback: Callable[[], Any]) -> None:
        self.view = view
        self.callback = callback

    def enter(self) -> None:
        pass

    def handle_input(self, event: ScreenInput) -> ScreenTransition | None:
        return None

    def update(self, elapsed_seconds: float) -> ScreenTransition | None:
        return None

    def render(self, surface: pygame.Surface) -> None:
        pass

    def resume(self, result: Any = None) -> None:
        pass

    def exit(self) -> None:
        pass

    def execute(self) -> Any:
        return self.callback()


def run_state(state: RuntimeState, *, frames_per_second: int = 60) -> Any:
    """Run a dedicated state at a synchronous application boundary."""
    presenter = state.presenter
    app = ScreenRuntime(
        presenter.screen,
        frames_per_second=frames_per_second,
        presenter=presenter if hasattr(presenter, "handle_display_event") else None,
    )
    try:
        app.push(state)
        while app.running:
            app.run_until(lambda screen: isinstance(screen, LegacyCallState))
            pending = app.current
            if app.running and isinstance(pending, LegacyCallState):
                app.resume_external(pending.execute())
            else:
                break
    finally:
        app.quit()
    if app.quit_requested and not getattr(state, "quit_closes_application", True):
        return state.result
    if app.quit_requested:
        pygame.quit()
        raise SystemExit
    return state.result


def action_result(value: Any) -> Flow:
    """Compose domain action overrides that either return directly or yield children."""
    if isinstance(value, Generator):
        return (yield from value)
    return value


class FlowState(RuntimeState):
    """Compatibility host for one domain action, without owning a selection UI."""

    present_frame = False

    def __init__(self, view: Any, flow: Flow, first_child: Screen) -> None:
        super().__init__(view)
        self._flow = flow
        self._completion = self.finish
        self._pending = ScreenTransition.push(first_child)

    def render(self, surface: pygame.Surface) -> None:
        """Children supply their own native background drawing."""


def run_flow(view: Any, flow: Flow) -> Any:
    """Run a domain action only at a caller outside the active screen stack."""
    try:
        first = next(flow)
    except StopIteration as done:
        return done.value
    return run_state(FlowState(view, flow, first))
