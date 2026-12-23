"""Application-specific loading and transition presentation driven by the shared runtime."""

import math
from types import SimpleNamespace

import pygame

from .runtime_state import RuntimeState


class LoadProgressState(RuntimeState):
    """Show a progress frame before restoring a save exactly once.

    Save restoration remains synchronous on the main thread. Window events
    are processed before invoking work and again before committing the result.
    """

    def __init__(self, presenter, *, header, message, work, total_time=3.0, steps=20):
        super().__init__(SimpleNamespace(presenter=presenter))
        self.header = header
        self.message = message
        self.work = work
        self.duration = max(0.0, total_time)
        self.steps = max(1, steps)
        self.frames = 0
        self.elapsed = 0.0
        self.presented = False
        self.presented_complete = False
        self.work_done = False
        self.work_result = None
        self.background = presenter.screen.copy()

    def advance(self, elapsed_seconds):
        if not self.presented:
            return None
        if not self.work_done:
            self.work_result = self.work()
            self.work_done = True
            return None
        self.frames += 1
        self.elapsed += elapsed_seconds
        if self.progress >= 1.0 and self.presented_complete:
            return self.finish(self.work_result)
        return None

    @property
    def progress(self):
        if not self.work_done:
            return 0.0
        if not self.duration:
            return 1.0
        if getattr(self.presenter, "debug_mode", False):
            return min(1.0, self.frames / self.steps)
        return min(1.0, self.elapsed / self.duration)

    def render(self, surface):
        self.sync()
        source = self.background
        if source.get_size() != surface.get_size():
            source = pygame.transform.smoothscale(source, surface.get_size())
        surface.blit(source, (0, 0))
        self.presenter.draw_progress_popup_frame(self.header, self.message, self.progress)
        self.presented = True
        self.presented_complete = self.progress >= 1.0


class FunhouseEntryState(RuntimeState):
    """Render the reality-warp transition without a separate event pump."""

    def __init__(self, presenter, draw_current_screen, duration_ms=1100):
        super().__init__(SimpleNamespace(presenter=presenter))
        self.draw_current_screen = draw_current_screen
        self.duration = max(1, duration_ms) / 1000
        self.elapsed = 0.0

    def enter(self):
        super().enter()
        self.draw_current_screen()
        self.background = self.presenter.screen.copy()

    def advance(self, elapsed_seconds):
        self.elapsed += elapsed_seconds
        if self.elapsed >= self.duration:
            self.draw_current_screen()
            return self.finish()
        return None

    def render(self, surface):
        width, height = surface.get_size()
        base_surface = self.background
        if base_surface.get_size() != (width, height):
            base_surface = pygame.transform.smoothscale(base_surface, (width, height))
        t = min(1.0, self.elapsed / self.duration)
        pulse = math.sin(t * math.pi * 4.5)
        wobble = math.sin(t * math.pi * 7.0)
        angle = pulse * 5.5
        scale = 1.0 + (0.03 * math.sin(t * math.pi * 3.0)) + (0.08 * t)
        warped = pygame.transform.rotozoom(base_surface, angle, scale)
        warped_rect = warped.get_rect(
            center=(
                width // 2 + int(wobble * 18),
                height // 2 + int(math.cos(t * math.pi * 5.5) * 10),
            )
        )

        self.presenter.screen.fill((4, 0, 8))
        self.presenter.screen.blit(warped, warped_rect)

        veil = pygame.Surface((width, height), pygame.SRCALPHA)
        magenta = int(55 + 70 * max(0.0, pulse))
        cyan = int(45 + 80 * max(0.0, -pulse))
        veil.fill((magenta, 20, cyan + 20, int(35 + 65 * t)))
        self.presenter.screen.blit(veil, (0, 0))

        band_count = 6
        for index in range(band_count):
            phase = (t * 240) + (index * 37)
            band_y = int((height / band_count) * index + math.sin(phase * 0.05) * 14)
            band_h = min(height, max(24, height // 9))
            src_y = max(0, min(height - band_h, band_y))
            slice_surface = base_surface.subsurface((0, src_y, width, band_h)).copy()
            offset_x = int(math.sin((phase + index * 11) * 0.12) * (18 + 14 * t))
            alpha = int(30 + 70 * (1.0 - t))
            slice_surface.set_alpha(alpha)
            self.presenter.screen.blit(slice_surface, (offset_x, src_y))

        flash = pygame.Surface((width, height), pygame.SRCALPHA)
        flash_alpha = int(max(0, 120 * (1.0 - abs(0.5 - t) * 2.0)))
        flash.fill((255, 255, 255, flash_alpha))
        self.presenter.screen.blit(flash, (0, 0))
