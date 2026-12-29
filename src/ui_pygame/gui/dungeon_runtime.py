"""Dedicated dungeon loading, exploration, and map states."""

import logging
from time import perf_counter

import pygame

from src.ui_common.input import UiCommand
from src.ui_common.text import wrap_text_to_width
from src.ui_pygame.input_adapter import dungeon_command_for_key

from .menu_layout import menu_unit
from .runtime_state import RuntimeState, action_result, workspace_event

_LOG = logging.getLogger(__name__)


class DungeonLoadingState(RuntimeState):
    """Use a bounded preparation budget while the entry transition remains responsive."""

    def __init__(self, manager, message, duration=1.25, preparation=None):
        super().__init__(manager)
        self.message = message
        self.duration = max(0, duration)
        self.elapsed = 0.0
        self.preparation = preparation
        self.background = manager._load_dungeon_background()
        self._veil = None

    def advance(self, elapsed_seconds):
        self.elapsed += elapsed_seconds
        if self.elapsed >= self.duration:
            return self.finish()
        deadline = perf_counter() + min(0.012, self.duration - self.elapsed)
        while self.preparation is not None and perf_counter() < deadline:
            try:
                next(self.preparation)
            except StopIteration:
                self.preparation = None
            except (OSError, pygame.error) as exc:
                # Cache warmup is optional; first-use rendering retains its own loading path.
                _LOG.warning("Dungeon entry prewarm stopped: %s", exc)
                self.preparation = None
        return None

    def render(self, surface):
        self.sync()
        width, height = self.presenter.width, self.presenter.height
        surface.fill((0, 0, 0))
        if self.background is not None:
            surface.blit(
                self.background, self.background.get_rect(center=(width // 2, height // 2))
            )
        if self._veil is None or self._veil.get_size() != (width, height):
            self._veil = pygame.Surface((width, height), pygame.SRCALPHA)
            self._veil.fill((0, 0, 0, 170))
        surface.blit(self._veil, (0, 0))

        gap = menu_unit(self.presenter, 16)
        bar_height = menu_unit(self.presenter, 34)
        border = max(2, menu_unit(self.presenter, 2))
        font = self.presenter.title_font
        lines = wrap_text_to_width(self.message, lambda value: font.size(value)[0], width - 2 * gap)
        title_step = font.get_height() + menu_unit(self.presenter, 3)
        title_height = len(lines) * title_step
        progress = min(1, self.elapsed / max(0.001, self.duration))
        label = self.presenter.small_font.render(f"{round(progress * 100)}%", True, (255, 255, 255))
        group_height = title_height + bar_height + label.get_height() + 2 * gap
        y = (height - group_height) // 2
        for line in lines:
            text = font.render(line, True, (255, 255, 255))
            surface.blit(text, text.get_rect(midtop=(width // 2, y)))
            y += title_step

        bar = pygame.Rect(width // 5, y + gap, width * 3 // 5, bar_height)
        pygame.draw.rect(surface, (31, 26, 22), bar)
        pygame.draw.rect(surface, (220, 220, 220), bar, border)
        fill = bar.inflate(-2 * border, -2 * border)
        fill.width = int(fill.width * progress)
        pygame.draw.rect(surface, (218, 165, 32), fill)
        surface.blit(label, label.get_rect(midtop=(width // 2, bar.bottom + gap)))

    def exit(self):
        try:
            if self.preparation is not None:
                close = getattr(self.preparation, "close", None)
                if callable(close):
                    close()
        finally:
            self.preparation = None
            super().exit()


class DungeonMapState(RuntimeState):
    """Display exploration geometry without advancing movement or tile effects."""

    def __init__(self, manager):
        super().__init__(manager, require_key_release=True)
        self.panel_rect = manager.hud.enlarged_map_rect()

    def reflow(self):
        self.view._cached_view = None
        self.view._mark_view_dirty()
        self.panel_rect = self.view.hud.enlarged_map_rect()

    def on_input(self, event):
        if event.pressed and (event.command is UiCommand.CANCEL or event.control == pygame.K_m):
            return self.finish()
        if event.pressed and event.button == 1 and event.pointer is not None:
            if not self.panel_rect.collidepoint(event.pointer):
                return self.finish()
        return None

    def render(self, surface):
        self.sync()
        self.view._render()
        self.panel_rect = self.view.hud.render_enlarged_minimap_modal(self.view.player_char)

    def exit(self):
        self.view.ui_dirty = True
        super().exit()


class DungeonExplorationState(RuntimeState):
    """Advance exploration only for an accepted command, preserving cached rendering."""

    quit_closes_application = False

    def __init__(self, manager):
        super().__init__(manager)
        self.started = False
        self.ready = False
        self.present_frame = True
        self.render_seconds = 0.0

    def reflow(self):
        self.view._cached_view = self.view._cached_frame = None
        self.view._mark_view_dirty()

    def _ready(self, result):
        self.ready = True
        return None

    def advance(self, elapsed_seconds):
        manager = self.view
        if not self.started:
            self.started = True
            return self.start_flow(action_result(manager._prepare_exploration_flow()), self._ready)
        if not self.ready:
            return None
        if manager.player_char.in_town() or not manager.running:
            return self.finish(not manager.player_char.quit)
        now = pygame.time.get_ticks()
        if now >= manager._last_cry_time + manager._cry_interval:
            manager._check_random_cry()
            manager._last_cry_time = now
        if getattr(manager.renderer, "damage_flash_active", False) or getattr(
            manager.renderer, "trap_feedback_active", False
        ):
            manager.ui_dirty = True
        manager._sync_health_render_state()
        return None

    def on_input(self, event):
        if not self.ready:
            return None
        manager = self.view
        native = workspace_event(event)
        if event.source == "touch" and event.pointer is not None:
            native = pygame.event.Event(
                (
                    pygame.FINGERMOTION
                    if event.pressed is None
                    else pygame.FINGERDOWN if event.pressed else pygame.FINGERUP
                ),
                x=event.pointer[0] / self.presenter.width,
                y=event.pointer[1] / self.presenter.height,
                finger_id=event.control,
            )
        if manager.playtest_controls is not None and native is not None:
            command = manager.playtest_controls.command_from_event(native)
            if command is not None:
                return self.start_flow(action_result(manager.handle_command_flow(command)))
        if event.source == "touch":
            if event.pressed is True:
                manager._touch_log_last_y = event.pointer[1]
            elif event.pressed is None:
                manager._scroll_navigation_log_from_touch(native)
            else:
                manager._touch_log_last_y = None
            return None
        if event.scroll:
            manager.scroll_message_log(-1 if event.scroll > 0 else 1)
        elif event.pressed is False and event.control is not None:
            manager._release_navigation_input(event.control)
        elif event.pressed and event.button == 1:
            rect = getattr(manager.hud, "last_minimap_rect", None)
            if rect is not None and rect.collidepoint(event.pointer):
                return self.start_flow(manager._show_enlarged_minimap_flow())
        elif native is not None and native.type == pygame.KEYDOWN:
            if not manager._navigation_input_suppressed(native.key):
                command = dungeon_command_for_key(
                    native.key, debug_mode=getattr(manager.game, "debug_mode", False)
                )
                if command is not None:
                    return self.start_flow(action_result(manager.handle_command_flow(command)))
        return None

    def resume(self, result=None):
        super().resume(result)
        self.view._cached_frame = None
        self.view._mark_view_dirty()

    def render(self, surface):
        self.sync()
        manager = self.view
        if not manager.running or manager.player_char.in_town():
            self.present_frame = False
            return
        self.present_frame = bool(
            manager.view_dirty or manager.ui_dirty or manager._cached_view is None
        )
        if self.present_frame:
            start = perf_counter()
            manager._render()
            self.render_seconds = perf_counter() - start

    def on_presented(self, seconds):
        record = getattr(self.view.renderer, "record_ui_and_present", None)
        if callable(record):
            record(self.render_seconds, seconds)

    def on_window_close(self):
        self.view.player_char.quit = True
        self.result = False

    def exit(self):
        try:
            super().exit()
        finally:
            self.view.running = False
            if self.view.player_char.in_town() or self.view.player_char.quit:
                self.view.reset_message_log()


class DungeonMaterializationState(RuntimeState):
    """Animate optional NPC artwork without blocking window events or tile logic."""

    def __init__(self, manager, image):
        super().__init__(manager)
        self.image = image
        self.elapsed = 0.0

    def advance(self, elapsed_seconds):
        self.elapsed += elapsed_seconds
        return self.finish() if self.elapsed >= 2.5 else None

    def render(self, surface):
        self.sync()
        self.view._render()
        progress = min(1, self.elapsed / 2)
        veil = pygame.Surface((self.presenter.width, self.presenter.height), pygame.SRCALPHA)
        veil.fill((0, 0, 0, int(100 * progress)))
        surface.blit(veil, (0, 0))
        scale = 0.5 + 0.5 * progress
        sprite = pygame.transform.smoothscale(self.image, (int(512 * scale), int(768 * scale)))
        sprite.set_alpha(int(255 * progress))
        metrics = getattr(self.presenter, "layout_metrics", None)
        fraction = metrics.dungeon_view_fraction if metrics is not None else 0.65
        surface.blit(
            sprite,
            sprite.get_rect(
                center=(int(self.presenter.width * fraction) // 2, self.presenter.height // 2)
            ),
        )
