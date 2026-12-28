"""Non-blocking Pygame screen stack with a single event-pump owner."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from time import perf_counter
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
    scroll: int = 0
    source: str = "keyboard"
    control: int | None = None
    modifiers: int = 0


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
    pygame.K_LEFT: UiCommand.NAVIGATE_LEFT,
    pygame.K_RIGHT: UiCommand.NAVIGATE_RIGHT,
    pygame.K_DELETE: UiCommand.DELETE,
    pygame.K_BACKSPACE: UiCommand.DELETE,
    pygame.K_UP: UiCommand.NAVIGATE_UP,
    pygame.K_w: UiCommand.NAVIGATE_UP,
    pygame.K_DOWN: UiCommand.NAVIGATE_DOWN,
    pygame.K_s: UiCommand.NAVIGATE_DOWN,
    pygame.K_RETURN: UiCommand.CONFIRM,
    pygame.K_KP_ENTER: UiCommand.CONFIRM,
    pygame.K_SPACE: UiCommand.CONFIRM,
    pygame.K_ESCAPE: UiCommand.CANCEL,
    pygame.K_HOME: UiCommand.FIRST,
    pygame.K_END: UiCommand.LAST,
    pygame.K_PAGEUP: UiCommand.PAGE_PREVIOUS,
    pygame.K_PAGEDOWN: UiCommand.PAGE_NEXT,
}


def normalize_event(
    event: pygame.event.Event, viewport: tuple[int, int] | None = None
) -> ScreenInput | None:
    """Translate keyboard, mouse, native touch, and conventional joystick input.

    Touch coordinates use the active render surface. SDL's emulated touch mouse
    events are ignored to avoid activating a control twice. Joystick buttons use
    the existing combat convention: 0 confirm, 1 cancel, 2 delete, 4/5 paging.
    """
    if event.type in (pygame.KEYDOWN, pygame.KEYUP):
        if event.type == pygame.KEYDOWN and getattr(event, "repeat", False):
            return None
        return ScreenInput(
            command=_KEY_COMMANDS.get(event.key),
            text=getattr(event, "unicode", "")
            or {
                pygame.K_KP0: "0",
                pygame.K_KP1: "1",
                pygame.K_KP2: "2",
                pygame.K_KP3: "3",
                pygame.K_KP4: "4",
                pygame.K_KP5: "5",
                pygame.K_KP6: "6",
                pygame.K_KP7: "7",
                pygame.K_KP8: "8",
                pygame.K_KP9: "9",
            }.get(event.key, ""),
            pressed=event.type == pygame.KEYDOWN,
            control=event.key,
            modifiers=getattr(event, "mod", 0),
        )
    if event.type == pygame.TEXTINPUT:
        return ScreenInput(text=event.text, source="text")
    if event.type == pygame.TEXTEDITING:
        return ScreenInput(text=event.text, source="composition")
    if event.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION):
        if viewport is None:
            return None
        width, height = viewport
        return ScreenInput(
            pointer=(
                min(width - 1, max(0, int(event.x * width))),
                min(height - 1, max(0, int(event.y * height))),
            ),
            pressed=None if event.type == pygame.FINGERMOTION else event.type == pygame.FINGERDOWN,
            button=1,
            source="touch",
            control=event.finger_id,
        )
    if event.type in (pygame.JOYBUTTONDOWN, pygame.JOYBUTTONUP):
        return ScreenInput(
            command={
                0: UiCommand.CONFIRM,
                1: UiCommand.CANCEL,
                2: UiCommand.DELETE,
                4: UiCommand.PAGE_PREVIOUS,
                5: UiCommand.PAGE_NEXT,
            }.get(event.button),
            pressed=event.type == pygame.JOYBUTTONDOWN,
            source=f"controller:{getattr(event, 'instance_id', 0)}",
            control=event.button,
        )
    if event.type == pygame.JOYHATMOTION:
        command = {
            (0, 1): UiCommand.NAVIGATE_UP,
            (0, -1): UiCommand.NAVIGATE_DOWN,
            (-1, 0): UiCommand.NAVIGATE_LEFT,
            (1, 0): UiCommand.NAVIGATE_RIGHT,
        }.get(event.value)
        return ScreenInput(
            command=command,
            pressed=event.value != (0, 0),
            source=f"controller:{getattr(event, 'instance_id', 0)}",
            control=1000 + getattr(event, "hat", 0),
        )
    if getattr(event, "touch", False):
        return None
    if event.type == pygame.MOUSEWHEEL:
        return ScreenInput(scroll=event.y, source="mouse")
    if event.type == pygame.MOUSEMOTION:
        return ScreenInput(pointer=tuple(event.pos), source="mouse")
    if event.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
        return ScreenInput(
            pointer=tuple(event.pos),
            pressed=event.type == pygame.MOUSEBUTTONDOWN,
            button=event.button,
            source="mouse",
            control=event.button,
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


class DisplayPresenter(Protocol):
    """Display operations needed by migrated runtime screens."""

    screen: pygame.Surface

    def handle_display_event(self, event: pygame.event.Event) -> bool:
        """Refresh display metrics for a native window notification."""


class ScreenRuntime:
    """Own the Pygame event pump, frame clock, and active screen stack."""

    def __init__(
        self,
        surface: pygame.Surface,
        initial_screen: Screen | None = None,
        *,
        frames_per_second: int = 60,
        clock: pygame.time.Clock | None = None,
        presenter: DisplayPresenter | None = None,
    ) -> None:
        if frames_per_second <= 0:
            raise ValueError("frames_per_second must be positive")
        self.surface = surface
        self.presenter = presenter
        self._held_controls: set[tuple[str, int]] = set()
        self._blocked_controls: set[tuple[str, int]] = set()
        self._touches: set[int] = set()
        self._primary_touch: int | None = None
        self._text_input_active = False
        self.quit_requested = False
        self._controllers: dict[int, pygame.joystick.JoystickType] = {}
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
        self._blocked_controls.update(self._held_controls)
        self._screens.append(screen)
        screen.enter()
        self._sync_text_input()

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
        self._blocked_controls.update(self._held_controls)
        if self._screens:
            self._screens[-1].resume(result)
        else:
            self.running = False
            self._close_controllers()
        self._sync_text_input()

    def quit(self) -> None:
        """Exit every screen and stop the runtime."""
        while self._screens:
            self._screens.pop().exit()
        self.running = False
        self._close_controllers()
        self._sync_text_input()

    def _sync_text_input(self) -> None:
        """Enable SDL/IME editing only while the active state accepts text."""
        active = bool(getattr(self.current, "uses_text_input", False))
        if active != self._text_input_active:
            if active:
                pygame.key.start_text_input()
            else:
                pygame.key.stop_text_input()
            self._text_input_active = active

    def _open_controller(self, index: int) -> None:
        """Open a connected joystick; unavailable devices leave other input usable."""
        try:
            device = pygame.joystick.Joystick(index)
            device.init()
            instance = device.get_instance_id()
            self._controllers[instance] = device
            # A button held while entering/reconnecting must be released first.
            source = f"controller:{instance}"
            held = {
                (source, button)
                for button in range(device.get_numbuttons())
                if device.get_button(button)
            }
            held.update(
                (source, 1000 + hat)
                for hat in range(device.get_numhats())
                if device.get_hat(hat) != (0, 0)
            )
            self._held_controls.update(held)
            self._blocked_controls.update(held)
        except pygame.error:
            # Hot unplug and unavailable platform drivers are expected here.
            return

    def _close_controllers(self) -> None:
        for device in self._controllers.values():
            device.quit()
        self._controllers.clear()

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
        if self.presenter is not None:
            self.surface = self.presenter.screen
        events = _poll_pygame_events()
        # Window close takes precedence over any activation in the same batch,
        # especially an irreversible confirmation that was buffered before quit.
        if any(event.type == pygame.QUIT for event in events):
            self.quit_requested = True
            for screen in self._screens:
                closing = getattr(screen, "on_window_close", None)
                if callable(closing):
                    closing()
            self.quit()
            return False
        transitioned = False
        for event in events:
            if self.presenter is not None:
                handled = self.presenter.handle_display_event(event)
                self.surface = self.presenter.screen
                if handled:
                    continue
            if event.type == pygame.JOYDEVICEADDED:
                self._open_controller(event.device_index)
                continue
            if event.type == pygame.JOYDEVICEREMOVED:
                device = self._controllers.pop(event.instance_id, None)
                if device is not None:
                    device.quit()
                source = f"controller:{event.instance_id}"
                self._held_controls = {key for key in self._held_controls if key[0] != source}
                self._blocked_controls = {key for key in self._blocked_controls if key[0] != source}
                continue
            normalized = normalize_event(
                event,
                (
                    self.surface.get_size()
                    if event.type in (pygame.FINGERDOWN, pygame.FINGERUP, pygame.FINGERMOTION)
                    else None
                ),
            )
            if normalized is None:
                continue
            if normalized.source == "touch":
                finger = int(normalized.control or 0)
                if event.type == pygame.FINGERDOWN:
                    if not self._touches:
                        self._primary_touch = finger
                    self._touches.add(finger)
                primary = finger == self._primary_touch
                if event.type == pygame.FINGERUP:
                    self._touches.discard(finger)
                    if primary:
                        self._primary_touch = None
                if not primary:
                    continue
                if event.type == pygame.FINGERDOWN and not _pointer_press_filter.primary_allowed(
                    now_ms=pygame.time.get_ticks()
                ):
                    continue
            if normalized.control is not None:
                control = (normalized.source, normalized.control)
                if normalized.pressed is False:
                    self._held_controls.discard(control)
                    self._blocked_controls.discard(control)
                elif normalized.pressed:
                    self._held_controls.add(control)
                if control in self._blocked_controls:
                    continue
            # Keep system events and releases, but never dispatch a polled batch
            # into a screen that did not exist when that batch was collected.
            if transitioned or self.current is None:
                continue
            if getattr(self.current, "uses_text_input", False) and normalized.source == "keyboard":
                if normalized.control in (pygame.K_w, pygame.K_s, pygame.K_SPACE):
                    continue
            transition = self.current.handle_input(normalized)
            self._apply(transition)
            if transition is not None:
                transitioned = True
                if (
                    normalized.source in {"mouse", "touch"}
                    and normalized.pressed
                    and isinstance(event, pygame.event.EventType)
                ):
                    _pointer_press_filter.suppress_primary(now_ms=pygame.time.get_ticks())

        active = self.current
        if active is None:
            self.running = False
            return False
        self._apply(active.update(elapsed_seconds))
        if self.current is not None and self.running:
            if self.presenter is not None:
                self.surface = self.presenter.screen
            self.current.render(self.surface)
            if getattr(self.current, "present_frame", True):
                present_started = perf_counter()
                pygame.display.flip()
                presented = getattr(self.current, "on_presented", None)
                if callable(presented):
                    presented(perf_counter() - present_started)
        return self.running

    def run(self) -> None:
        """Run frames until a screen requests quit or the stack empties."""
        self.run_until(lambda _screen: False)

    def run_until(self, boundary: Callable[[Screen | None], bool]) -> None:
        """Return outside the frame loop when a caller-owned compatibility boundary is active."""
        try:
            try:
                pygame.joystick.init()
                connected = pygame.joystick.get_count()
            except pygame.error:
                # A missing platform driver must not disable keyboard/pointer input.
                connected = 0
            for index in range(connected):
                self._open_controller(index)
            while self.running and not boundary(self.current) and self.run_frame():
                pass
        finally:
            self._close_controllers()

    def resume_external(self, result: Any = None) -> None:
        """Resume after an older synchronous caller owned the event queue.

        Its input releases were not observed by this runtime. Child entry
        guards and controller reopening re-arm actual device state.
        """
        self._held_controls.clear()
        self._blocked_controls.clear()
        self._touches.clear()
        self._primary_touch = None
        self.pop(result)
