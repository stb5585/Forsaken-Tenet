"""Shared runtime states for selectors, acknowledgements, and modal action sequences.

Views keep their drawing and domain-specific state. This module owns guards and
screen composition; action generators yield children and resume with their results.
They never collect events or start a second runtime.
"""

from __future__ import annotations

from collections.abc import Callable, Generator
from typing import Any

import pygame

from src.ui_common.input import UiCommand
from src.ui_pygame.screen_runtime import Screen, ScreenInput, ScreenRuntime, ScreenTransition

from .input_guards import prepare_runtime_input, release_guard_allows_input, runtime_input_armed

Action = Generator[Screen, Any, Any]


def sync_view(view: Any) -> bool:
    """Rebind a view's native surface/fonts and report a display-layout change."""
    presenter = view.presenter
    signature = (
        getattr(presenter, "width", view.width),
        getattr(presenter, "height", view.height),
        id(getattr(presenter, "normal_font", None)),
        id(getattr(presenter, "small_font", None)),
        id(getattr(presenter, "title_font", None)),
        id(getattr(presenter, "large_font", None)),
        id(getattr(presenter, "header_font", None)),
        id(getattr(presenter, "layout_metrics", None)),
    )
    changed = getattr(view, "_shared_layout_signature", None) != signature
    view.screen = presenter.screen
    view.width, view.height = signature[:2]
    for name in ("title_font", "large_font", "normal_font", "small_font", "header_font"):
        if hasattr(presenter, name) and hasattr(view, name):
            setattr(view, name, getattr(presenter, name))
    if changed and hasattr(view, "_load_background"):
        view._load_background()
    view._shared_layout_signature = signature
    return changed


class SharedScreen:
    """Compose a guarded view and normalized handlers on the shared screen stack."""

    def __init__(
        self,
        view: Any,
        draw: Callable[[], None],
        handle: Callable[[ScreenInput], ScreenTransition | None],
        *,
        layout: Callable[[], None] | None = None,
        flush_events: bool = False,
        require_key_release: bool = False,
        enter: Callable[[], None] | None = None,
        update: Callable[[float], ScreenTransition | None] | None = None,
        exit: Callable[[], None] | None = None,
        frames_per_second: int = 30,
    ) -> None:
        self.frames_per_second = frames_per_second
        self.view = view
        self.presenter = view.presenter
        self.draw = draw
        self.handler = handle
        self.layout = layout
        self.flush_events = flush_events
        self.require_key_release = require_key_release
        self.on_enter = enter
        self.on_update = update
        self.on_exit = exit
        self.result_transform: Callable[[Any], Any] = lambda value: value
        self.uses_text_input = False
        self.result: Any = None
        self._needs_layout = True
        self._armed = False
        self._action: Action | None = None
        self._completion: Callable[[Any], ScreenTransition | None] | None = None
        self._pending: ScreenTransition | None = None

    def sync(self) -> None:
        """Refresh layout before hit testing and painting a replacement display."""
        changed = sync_view(self.view)
        if (changed or self._needs_layout) and self.layout is not None:
            self.layout()
        self._needs_layout = False

    def enter(self) -> None:
        self.sync()
        self._armed = prepare_runtime_input(
            flush_events=self.flush_events, require_key_release=self.require_key_release
        )
        if self.on_enter is not None:
            self.on_enter()

    def finish(self, result: Any = None) -> ScreenTransition:
        """Complete this state with a result for its parent or legacy adapter."""
        self.result = self.result_transform(result)
        return ScreenTransition.pop(self.result)

    def handle_input(self, event: ScreenInput) -> ScreenTransition | None:
        self.sync()
        self._armed = runtime_input_armed(
            event, require_key_release=self.require_key_release, input_armed=self._armed
        )
        if self._armed and self._pending is None:
            return self.handler(event)
        return None

    def update(self, elapsed_seconds: float) -> ScreenTransition | None:
        self._armed = release_guard_allows_input(self.require_key_release, self._armed)
        if self._pending is not None:
            transition, self._pending = self._pending, None
            return transition
        return self.on_update(elapsed_seconds) if self.on_update is not None else None

    def render(self, surface: pygame.Surface) -> None:
        self.sync()
        self.view.screen = surface
        self.draw()

    def start_action(
        self, action: Action, completion: Callable[[Any], ScreenTransition | None]
    ) -> ScreenTransition | None:
        """Yield the first child of an action without running another event loop."""
        if self._action is not None:
            raise RuntimeError("a modal action is already active")
        self._action, self._completion = action, completion
        return self._advance_action(None)

    def _advance_action(self, result: Any) -> ScreenTransition | None:
        if self._action is None:
            return None
        try:
            child = self._action.send(result)
        except StopIteration as done:
            completion = self._completion
            self._action = self._completion = None
            return completion(done.value) if completion is not None else None
        return ScreenTransition.push(child)

    def resume(self, result: Any = None) -> None:
        self.require_key_release = True
        self._armed = prepare_runtime_input(require_key_release=True)
        self.sync()
        self._pending = self._advance_action(result)

    def exit(self) -> None:
        action, self._action = self._action, None
        try:
            if action is not None:
                action.close()
        finally:
            if self.on_exit is not None:
                self.on_exit()


def run_screen(screen: SharedScreen) -> Any:
    """Compatibility boundary for callers outside a running screen stack."""
    presenter = screen.presenter
    runtime = ScreenRuntime(
        presenter.screen,
        frames_per_second=screen.frames_per_second,
        presenter=presenter if hasattr(presenter, "handle_display_event") else None,
    )
    try:
        runtime.push(screen)
        runtime.run()
    finally:
        runtime.quit()
    if runtime.quit_requested:
        pygame.quit()
        raise SystemExit
    return screen.result


def selection_screen(
    view: Any,
    draw: Callable[[], None],
    *,
    count: Callable[[], int],
    index_name: str,
    rows: Callable[[], list[pygame.Rect]],
    select: Callable[[int], Any],
    layout: Callable[[], None] | None = None,
    move: Callable[[int], None] | None = None,
    extra: Callable[[ScreenInput], bool | ScreenTransition] | None = None,
    **guards: Any,
) -> SharedScreen:
    """Build a selector while retaining each view's return-value and navigation rules."""
    state: SharedScreen

    def handle(event: ScreenInput) -> ScreenTransition | None:
        if extra is not None:
            outcome = extra(event)
            if isinstance(outcome, ScreenTransition):
                return outcome
            if outcome:
                return None
        if event.pressed and event.command is UiCommand.CANCEL:
            return state.finish()
        size = count()
        if not size:
            return None
        activate = event.pressed and event.command is UiCommand.CONFIRM
        if event.pointer is not None and event.pressed is not False:
            hit = next(
                (i for i, rect in enumerate(rows()) if rect.collidepoint(event.pointer)), None
            )
            if hit is not None:
                setattr(view, index_name, hit)
                activate = bool(event.pressed and event.button == 1)
        direction = 0
        if event.pressed and event.command is UiCommand.NAVIGATE_UP:
            direction = -1
        elif event.pressed and event.command is UiCommand.NAVIGATE_DOWN:
            direction = 1
        elif event.scroll:
            direction = -event.scroll
        if direction:
            if move is not None:
                move(direction)
            else:
                setattr(view, index_name, (getattr(view, index_name) + direction) % size)
        if activate:
            result = select(getattr(view, index_name))
            return result if isinstance(result, ScreenTransition) else state.finish(result)
        return None

    state = SharedScreen(view, draw, handle, layout=layout, **guards)
    return state


def run_action(view: Any, action: Action) -> Any:
    """Run a domain action at a legacy boundary while sharing one runtime."""
    state: SharedScreen
    started = False

    def update(elapsed: float) -> ScreenTransition | None:
        nonlocal started
        if not started:
            started = True
            return state.start_action(action, state.finish)
        return None

    state = SharedScreen(view, lambda: None, lambda event: None, update=update)
    return run_screen(state)
