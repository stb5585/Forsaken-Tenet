"""Dedicated story states with interruptible fades, reveal, and transcript review."""

from __future__ import annotations

from types import SimpleNamespace

import pygame

from src.ui_common.input import UiCommand
from src.ui_pygame.screen_runtime import ScreenInput, ScreenTransition

from .runtime_state import RuntimeState
from .story_models import PLAYER_PORTRAIT_KEY, StoryBeat


def _activate(event: ScreenInput) -> bool:
    return bool(event.pressed and (event.command is UiCommand.CONFIRM or event.button == 1))


def _veil(view, alpha: int) -> None:
    if alpha <= 0:
        return
    veil = pygame.Surface((view.width, view.height), pygame.SRCALPHA)
    veil.fill((0, 0, 0, max(0, min(255, alpha))))
    view.screen.blit(veil, (0, 0))


class StoryCardsState(RuntimeState):
    """Keep card reveal and fades responsive to quit, cancellation, and resizing."""

    def __init__(self, view, *, fade_in_ms=0, fade_out_ms=None, **guards):
        super().__init__(view, **guards)
        self.fade_in_ms = max(0, fade_in_ms)
        self.fade_out_ms = self.fade_in_ms if fade_out_ms is None else max(0, fade_out_ms)
        self.phase = "fade_in" if self.fade_in_ms else "reveal"
        self.elapsed_ms = 0.0
        self.reveal_ms = 0.0
        self._activated = False

    def enter(self):
        super().enter()
        self.view._page_complete = False
        self.view._page_started_ms = 0

    def advance(self, elapsed_seconds):
        self._activated = False
        if not self.view.pages:
            return self.finish(True)
        self.elapsed_ms += elapsed_seconds * 1000
        if self.phase == "fade_in" and self.elapsed_ms >= self.fade_in_ms:
            self.phase, self.elapsed_ms = "reveal", 0.0
        elif self.phase == "fade_out" and self.elapsed_ms >= self.fade_out_ms:
            if self.view.page_index >= len(self.view.pages) - 1:
                return self.finish(True)
            self.view.page_index += 1
            self.view._page_complete = False
            self.reveal_ms = 0.0
            self.phase = "fade_in" if self.fade_in_ms else "reveal"
            self.elapsed_ms = 0.0
        elif self.phase == "reveal":
            self.reveal_ms += elapsed_seconds * 1000
        return None

    def on_input(self, event):
        if event.pressed and event.command is UiCommand.CANCEL:
            return self.finish(False)
        if self.phase != "reveal" or self._activated or not _activate(event):
            return None
        self._activated = True
        self.latch(event)
        if not self.view._reveal_complete(int(self.reveal_ms)):
            self.view._page_complete = True
        else:
            self.phase, self.elapsed_ms = "fade_out", 0.0
        return None

    def render(self, surface):
        self.sync()
        self.view.screen = surface
        self.view.draw(
            now_ms=int(self.reveal_ms),
            hide_text=self.phase == "fade_in",
            force_complete=self.phase == "fade_out",
        )
        if self.phase == "fade_in":
            _veil(self.view, round(255 * (1 - self.elapsed_ms / max(1, self.fade_in_ms))))
        elif self.phase == "fade_out":
            _veil(self.view, round(255 * self.elapsed_ms / max(1, self.fade_out_ms)))


class StoryHistoryState(RuntimeState):
    """Review a transcript without advancing or revealing the suspended dialogue."""

    def __init__(self, owner):
        super().__init__(owner.view, require_key_release=True)
        self.owner = owner

    def enter(self):
        super().enter()
        self.view._history_open, self.view._history_scroll = True, 0

    def on_input(self, event):
        if event.pressed and (
            event.command in (UiCommand.CANCEL, UiCommand.CONFIRM)
            or event.control in (pygame.K_h, pygame.K_TAB)
            or event.button == 1
        ):
            return self.finish()
        delta = event.scroll * 3
        if event.pressed and event.command in (UiCommand.NAVIGATE_UP, UiCommand.PAGE_PREVIOUS):
            delta = 3
        elif event.pressed and event.command in (UiCommand.NAVIGATE_DOWN, UiCommand.PAGE_NEXT):
            delta = -3
        limit = len(self.view._history_render_lines(self.view.transcript, self.view.width))
        self.view._history_scroll = min(limit, max(0, self.view._history_scroll + delta))
        return None

    def render(self, surface):
        self.owner.render(surface)

    def exit(self):
        self.view._history_open, self.view._history_scroll = False, 0
        super().exit()


class StoryDialogueState(RuntimeState):
    """Sequence authored beats exactly once with protected reveal and history."""

    def __init__(self, view, beats, *, fade_in_ms=0, fade_hold_ms=0):
        super().__init__(view, flush_events=True, require_key_release=True)
        self.beats = tuple(beats)
        self.index = 0
        self.elapsed_ms = 0.0
        self.fade_in_ms, self.fade_hold_ms = max(0, fade_in_ms), max(0, fade_hold_ms)
        self._fade_duration = self.fade_in_ms
        self.force_complete = bool(getattr(view.presenter, "debug_mode", False))
        self._activated = False

    def enter(self):
        super().enter()
        if self.beats:
            self._enter_beat()

    def _enter_beat(self):
        beat = self.beats[self.index]
        self.view.current_beat = beat
        self.view.transcript.append(beat)
        self.view._stage_for_beat(beat, self.beats[self.index + 1 :])
        self.elapsed_ms = 0.0
        self.force_complete = bool(getattr(self.presenter, "debug_mode", False))

    @property
    def visible_characters(self):
        length = len(self.view._wrapped_beat_text(self.beats[self.index]))
        cps = max(0, int(getattr(self.presenter, "story_dialogue_cps", 35)))
        return (
            length
            if self.force_complete or cps == 0
            else min(length, int(self.elapsed_ms * cps / 1000))
        )

    def on_input(self, event):
        if event.pressed and event.control in (pygame.K_h, pygame.K_TAB):
            return ScreenTransition.push(StoryHistoryState(self))
        if not self.beats or self._activated or not _activate(event):
            return None
        if self.fade_in_ms or self.fade_hold_ms:
            return None
        self._activated = True
        self.latch(event)
        if self.visible_characters < len(self.view._wrapped_beat_text(self.beats[self.index])):
            self.force_complete = True
        else:
            self.index += 1
            if self.index >= len(self.beats):
                return self.finish()
            self._enter_beat()
        return None

    def advance(self, elapsed_seconds):
        self._activated = False
        if not self.beats:
            return self.finish()
        elapsed = elapsed_seconds * 1000
        if self.fade_hold_ms:
            self.fade_hold_ms = max(0, self.fade_hold_ms - elapsed)
        elif self.fade_in_ms:
            self.fade_in_ms = max(0, self.fade_in_ms - elapsed)
        else:
            self.elapsed_ms += elapsed
        return None

    def render(self, surface):
        self.sync()
        self.view.screen = surface
        if not self.beats or self.index >= len(self.beats):
            return
        self.view.draw_frame(
            self.beats[self.index],
            transcript=self.view.transcript,
            visible_characters=self.visible_characters if not self.fade_in_ms else 0,
            do_flip=False,
        )
        if self.fade_hold_ms:
            _veil(self.view, 255)
        elif self.fade_in_ms:
            _veil(self.view, round(255 * self.fade_in_ms / max(1, self._fade_duration)))


class StoryConversationChoiceState(RuntimeState):
    """Compose a spoken choice and its optional echo on the existing story stack."""

    present_frame = False

    def __init__(
        self,
        view,
        prompt,
        options,
        *,
        popup_factory,
        speaker="You",
        portrait_name=None,
        record_selection=None,
        allow_cancel=True,
    ):
        super().__init__(view)
        self.popup_factory = popup_factory
        self.prompt, self.options = prompt, options
        self.speaker, self.portrait_name = speaker, portrait_name
        self.record_selection, self.allow_cancel = record_selection, allow_cancel
        self.started = False

    def advance(self, elapsed_seconds):
        if self.started:
            return None
        self.started = True
        return self.start_flow(self._choose(), self.finish)

    def _choose(self):
        view = self.view
        record = self.record_selection
        if record is None:
            player_name = str(getattr(view.player_char, "name", "You"))
            record = bool(view.participants) or any(
                beat.speaker not in {"Narrator", "You", player_name} and beat.portrait_name != ""
                for beat in view.transcript
            )
        prompt = StoryBeat(self.speaker, self.prompt, self.portrait_name)

        def draw():
            self.sync()
            view.draw_frame(prompt, transcript=[*view.transcript, prompt], do_flip=False)

        choice = yield self.popup_factory(
            self.presenter,
            self.prompt,
            self.options,
            background_draw_func=draw,
            allow_cancel=self.allow_cancel,
        ).configure(flush_events=True, require_key_release=True)
        if choice is not None and record:
            name = str(getattr(view.player_char, "name", self.speaker) or self.speaker)
            beat = StoryBeat(
                name,
                self.options[choice],
                PLAYER_PORTRAIT_KEY if view.player_char is not None else self.portrait_name,
            )
            yield view.configure_dialogue((beat,))
        return choice

    def render(self, surface):
        """Configured children render the choice and spoken response."""


class BlackFadeState(RuntimeState):
    """Fade a captured frame and hold black while continuing to process window events."""

    def __init__(self, presenter, duration_ms=650, hold_ms=0):
        if duration_ms < 0 or hold_ms < 0:
            raise ValueError("fade and hold durations cannot be negative")
        super().__init__(SimpleNamespace(presenter=presenter))
        self.source = presenter.screen.copy()
        self.duration = duration_ms / 1000
        self.hold = hold_ms / 1000
        self.elapsed = 0.0
        self.presented_black = False

    def advance(self, elapsed_seconds):
        self.elapsed += elapsed_seconds
        if self.presented_black and self.elapsed >= self.duration + self.hold:
            return self.finish()
        return None

    def render(self, surface):
        self.sync()
        if self.elapsed >= self.duration:
            surface.fill((0, 0, 0))
            self.presented_black = True
            return
        source = self.source
        if source.get_size() != surface.get_size():
            source = pygame.transform.smoothscale(source, surface.get_size())
        surface.blit(source, (0, 0))
        _veil(self.view, round(255 * self.elapsed / max(0.001, self.duration)))
