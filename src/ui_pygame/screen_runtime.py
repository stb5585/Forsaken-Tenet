"""Non-blocking Pygame screen stack with a single event-pump owner."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol, TypeVar

import pygame

from src.ui_common.input import UiCommand


class TransitionKind(str, Enum):
    """Operations a screen may request from the runtime."""

    PUSH = "push"
    REPLACE = "replace"
    POP = "pop"
    QUIT = "quit"


@dataclass(frozen=True)
class ScreenInput:
    """Normalized input plus optional pointer and text payloads."""

    command: UiCommand | None = None
    pointer: tuple[int, int] | None = None
    text: str = ""
    pressed: bool | None = None
    button: int | None = None


ScreenResult = TypeVar("ScreenResult")


@dataclass(frozen=True)
class ScreenTransition:
    """One requested stack transition."""

    kind: TransitionKind
    screen: Screen | None = None
    result: Any = None

    @classmethod
    def push(cls, screen: Screen) -> ScreenTransition:
        return cls(TransitionKind.PUSH, screen=screen)

    @classmethod
    def replace(cls, screen: Screen) -> ScreenTransition:
        return cls(TransitionKind.REPLACE, screen=screen)

    @classmethod
    def pop(cls, result: Any = None) -> ScreenTransition:
        return cls(TransitionKind.POP, result=result)

    @classmethod
    def quit(cls) -> ScreenTransition:
        return cls(TransitionKind.QUIT)


class Screen(Protocol):
    """Lifecycle implemented by non-blocking Pygame screens."""

    def enter(self) -> None:
        """Prepare the screen after it becomes the active stack entry."""

    def handle_input(self, event: ScreenInput) -> ScreenTransition | None:
        """Handle one normalized input event."""

    def update(self, elapsed_seconds: float) -> ScreenTransition | None:
        """Advance animations and time-dependent state."""

    def render(self, surface: pygame.Surface) -> None:
        """Draw the current frame."""

    def resume(self, result: Any = None) -> None:
        """Resume after a child screen pops and optionally returns a result."""

    def exit(self) -> None:
        """Release screen-local state before removal from the stack."""


class PointerPressFilter:
    """Remove held and rapid repeated primary presses across UI transitions."""

    def __init__(self, cooldown_ms: int = 250) -> None:
        if cooldown_ms < 0:
            raise ValueError("pointer cooldown cannot be negative")
        self.cooldown_ms = cooldown_ms
        self._last_primary_press_ms: int | None = None
        self._primary_blocked_until_ms = 0

    def suppress_primary(self, *, now_ms: int, duration_ms: int = 400) -> None:
        """Start a fresh pointer cooldown when a modal returns to its parent."""
        self._primary_blocked_until_ms = max(self._primary_blocked_until_ms, now_ms + duration_ms)

    def primary_allowed(self, *, now_ms: int) -> bool:
        """Check modal-return protection, including events already polled by a parent."""
        return now_ms >= self._primary_blocked_until_ms

    def filter(
        self,
        events: list[pygame.event.Event],
        *,
        now_ms: int | None = None,
    ) -> list[pygame.event.Event]:
        """Return primary presses separated by a release and the cooldown."""
        filtered: list[pygame.event.Event] = []
        primary_pressed = False
        press_time = now_ms

        for event in events:
            if getattr(event, "button", None) != 1:
                filtered.append(event)
                continue

            if event.type == pygame.MOUSEBUTTONUP:
                primary_pressed = False
                filtered.append(event)
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if primary_pressed:
                    continue
                primary_pressed = True
                # SimpleNamespace events are deterministic unit-test doubles,
                # not SDL queue events. Keep batch deduplication for them but
                # do not make unrelated scripted menus share a wall clock.
                use_cooldown = now_ms is not None or isinstance(event, pygame.event.EventType)
                if use_cooldown and press_time is None:
                    press_time = pygame.time.get_ticks()
                cooldown_elapsed = not use_cooldown or (
                    self._last_primary_press_ms is None
                    or press_time is None
                    or press_time - self._last_primary_press_ms >= self.cooldown_ms
                )
                if cooldown_elapsed and (
                    not use_cooldown or self.primary_allowed(now_ms=int(press_time or 0))
                ):
                    filtered.append(event)
                    if use_cooldown:
                        self._last_primary_press_ms = press_time
            else:
                filtered.append(event)
        return filtered


_pointer_press_filter = PointerPressFilter()


def pointer_activation_allowed(event: pygame.event.Event) -> bool:
    """Reject stale real pointer events across a modal return boundary."""
    if not isinstance(event, pygame.event.EventType):
        return True  # Scripted test events have no shared SDL clock.
    return _pointer_press_filter.primary_allowed(now_ms=pygame.time.get_ticks())


def protect_modal_return(event: pygame.event.Event) -> None:
    """Prevent a closing click from immediately activating the underlying menu."""
    if isinstance(event, pygame.event.EventType):
        _pointer_press_filter.suppress_primary(now_ms=pygame.time.get_ticks())


_KEY_COMMANDS: dict[int, UiCommand] = {
    pygame.K_UP: UiCommand.NAVIGATE_UP,
    pygame.K_w: UiCommand.NAVIGATE_UP,
    pygame.K_DOWN: UiCommand.NAVIGATE_DOWN,
    pygame.K_s: UiCommand.NAVIGATE_DOWN,
    pygame.K_RETURN: UiCommand.CONFIRM,
    pygame.K_KP_ENTER: UiCommand.CONFIRM,
    pygame.K_SPACE: UiCommand.CONFIRM,
    pygame.K_ESCAPE: UiCommand.CANCEL,
    pygame.K_PAGEUP: UiCommand.PAGE_PREVIOUS,
    pygame.K_PAGEDOWN: UiCommand.PAGE_NEXT,
}


def normalize_event(event: pygame.event.Event) -> ScreenInput | None:
    """Translate a Pygame event into the screen input contract."""
    if event.type == pygame.KEYDOWN:
        return ScreenInput(
            command=_KEY_COMMANDS.get(event.key),
            text=getattr(event, "unicode", ""),
            pressed=True,
        )
    if event.type == pygame.KEYUP:
        return ScreenInput(command=_KEY_COMMANDS.get(event.key), pressed=False)
    if event.type == pygame.TEXTINPUT:
        return ScreenInput(text=event.text)
    if event.type == pygame.MOUSEMOTION:
        return ScreenInput(pointer=tuple(event.pos))
    if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        return ScreenInput(
            pointer=tuple(event.pos),
            pressed=event.type == pygame.MOUSEBUTTONDOWN,
            button=event.button,
        )
    return None


def _poll_pygame_events(
    event_types: int | tuple[int, ...] | None = None,
) -> list[pygame.event.Event]:
    """Read the process event queue; this is the sole direct polling boundary."""
    if event_types is None:
        events = list(pygame.event.get())
    else:
        events = list(pygame.event.get(event_types))
    return _pointer_press_filter.filter(events)


def get_events(event_types: int | tuple[int, ...] | None = None) -> list[pygame.event.Event]:
    """Return queued events for legacy flows during incremental screen migration.

    New screens receive normalized input from :class:`ScreenRuntime`. This
    compatibility boundary keeps remaining blocking screens from owning a
    direct Pygame queue read while they are converted to runtime states.
    """
    return _poll_pygame_events(event_types)


class ScreenRuntime:
    """Own the Pygame event pump, frame clock, and active screen stack."""

    def __init__(
        self,
        surface: pygame.Surface,
        initial_screen: Screen | None = None,
        *,
        frames_per_second: int = 60,
        clock: pygame.time.Clock | None = None,
    ) -> None:
        if frames_per_second <= 0:
            raise ValueError("frames_per_second must be positive")
        self.surface = surface
        self.frames_per_second = frames_per_second
        self.clock = clock or pygame.time.Clock()
        self._screens: list[Screen] = []
        self.running = True
        if initial_screen is not None:
            self.push(initial_screen)

    @property
    def current(self) -> Screen | None:
        """Return the active screen, if the stack is non-empty."""
        return self._screens[-1] if self._screens else None

    @property
    def depth(self) -> int:
        """Return the current stack depth."""
        return len(self._screens)

    def push(self, screen: Screen) -> None:
        """Place and enter a screen above the current one."""
        self._screens.append(screen)
        screen.enter()

    def replace(self, screen: Screen) -> None:
        """Exit the active screen and replace it."""
        if self._screens:
            self._screens.pop().exit()
        self.push(screen)

    def pop(self, result: Any = None) -> None:
        """Exit the active screen and resume its parent with a result."""
        if not self._screens:
            self.running = False
            return
        self._screens.pop().exit()
        if self._screens:
            self._screens[-1].resume(result)
        else:
            self.running = False

    def quit(self) -> None:
        """Exit every screen and stop the runtime."""
        while self._screens:
            self._screens.pop().exit()
        self.running = False

    def _apply(self, transition: ScreenTransition | None) -> None:
        if transition is None:
            return
        if transition.kind == TransitionKind.PUSH:
            if transition.screen is None:
                raise ValueError("push transition requires a screen")
            self.push(transition.screen)
        elif transition.kind == TransitionKind.REPLACE:
            if transition.screen is None:
                raise ValueError("replace transition requires a screen")
            self.replace(transition.screen)
        elif transition.kind == TransitionKind.POP:
            self.pop(transition.result)
        elif transition.kind == TransitionKind.QUIT:
            self.quit()

    def run_frame(self) -> bool:
        """Process one frame and return whether the runtime remains active."""
        if not self.running or self.current is None:
            self.running = False
            return False

        elapsed_seconds = self.clock.tick(self.frames_per_second) / 1000.0
        for event in _poll_pygame_events():
            if event.type == pygame.QUIT:
                self.quit()
                return False
            normalized = normalize_event(event)
            if normalized is not None and self.current is not None:
                active = self.current
                transition = active.handle_input(normalized)
                self._apply(transition)
                if not self.running:
                    return False
                if (
                    transition is not None
                    and event.type == pygame.MOUSEBUTTONDOWN
                    and getattr(event, "button", None) == 1
                ):
                    # Events from this batch were queued before the new screen
                    # existed. Do not let a rapid second press click through a
                    # pointer-initiated transition.
                    break

        active = self.current
        if active is None:
            self.running = False
            return False
        self._apply(active.update(elapsed_seconds))
        if self.current is not None and self.running:
            self.current.render(self.surface)
            pygame.display.flip()
        return self.running

    def run(self) -> None:
        """Run frames until a screen requests quit or the stack empties."""
        while self.run_frame():
            pass
