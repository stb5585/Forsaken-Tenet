from __future__ import annotations

from time import perf_counter

import pygame

from .dungeon.assets import TextureLibrary
from .dungeon.overlays import OverlayRenderer
from .dungeon.performance import DungeonPerformanceDiagnostics
from .dungeon.renderer import SceneRenderer
from .dungeon.trap_feedback import TrapImpactRenderer


class DungeonRenderer:
    """Facade for the modular dungeon renderer implementation."""

    def __init__(self, presenter, *, performance_diagnostics: bool = False):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height
        self.performance_diagnostics = DungeonPerformanceDiagnostics(performance_diagnostics)

        self.textures = TextureLibrary()
        self.scene_renderer = SceneRenderer(presenter, self.textures)
        self.scene_renderer.enable_wall_overlays = True
        self.overlays = OverlayRenderer(presenter)
        self.trap_feedback = TrapImpactRenderer(presenter)

    def _refresh_screen_refs(self) -> None:
        self.screen = self.presenter.screen
        self.width, self.height = self.screen.get_size()

    def prepare_projection_cache(self, player_char, world_dict):
        """Return the prewarm steps for the upcoming dungeon frame."""
        return self.scene_renderer.prepare_projection_cache(player_char, world_dict)

    def render_dungeon_view(
        self, player_char, world_dict, *, clip_to_viewport: bool = False, combat_background=False
    ):
        """Draw live scenery, optionally excluding pixels covered by the opaque HUD."""
        self._refresh_screen_refs()
        previous_clip = self.screen.get_clip()
        if clip_to_viewport:
            viewport = pygame.Rect((0, 0), self.scene_renderer._get_viewport_size())
            metrics = getattr(self.presenter, "layout_metrics", None)
            hud_fraction = metrics.dungeon_hud_fraction if metrics is not None else 0.35
            # HUD and view widths round independently at native resolutions.
            # Retain the possible one-pixel gap immediately before the HUD.
            viewport.width = max(viewport.width, self.width - int(self.width * hud_fraction))
            self.screen.set_clip(previous_clip.clip(viewport))
        try:
            self._render_dungeon_layers(player_char, world_dict, combat_background)
        finally:
            self.screen.set_clip(previous_clip)

    def _render_dungeon_layers(self, player_char, world_dict, combat_background):
        """Draw geometry and live overlays under the caller's clip."""
        started = perf_counter()
        self.scene_renderer.render(
            player_char, world_dict, show_world_enemies=not combat_background
        )
        self.performance_diagnostics.record("scene", perf_counter() - started)
        self.performance_diagnostics.record_projection_activity(
            *self.textures.consume_projected_cache_activity()
        )
        started = perf_counter()
        self.overlays.render_vignette()
        if not combat_background:
            self.overlays.render_low_health_vignette(player_char)
        self.performance_diagnostics.record("scene-overlay", perf_counter() - started)

    def render_message_area(self, messages, scroll_offset=0, lines_per_page=4):
        self._refresh_screen_refs()
        self.overlays.render_message_area(
            messages, scroll_offset=scroll_offset, lines_per_page=lines_per_page
        )

    def trigger_damage_flash(self, duration_ms=700, alpha=255, color=(255, 32, 16)):
        self.overlays.trigger_damage_flash(duration_ms=duration_ms, alpha=alpha, color=color)

    @property
    def damage_flash_active(self) -> bool:
        """Return whether the damage overlay needs another animation frame."""
        return self.overlays._damage_flash_active

    def render_damage_flash(self):
        self._refresh_screen_refs()
        self.overlays.render_damage_flash()

    def queue_trap_feedback(self, feedback) -> str:
        """Queue one core trap payload and return its one-shot sound identifier."""
        self.trap_feedback.queue(feedback)
        return self.trap_feedback.sound_name(feedback)

    def render_trap_feedback(self) -> bool:
        self._refresh_screen_refs()
        return self.trap_feedback.render()

    @property
    def trap_feedback_active(self) -> bool:
        return self.trap_feedback.active

    def record_ui_and_present(self, ui_elapsed_seconds: float, flip_elapsed_seconds: float) -> None:
        """Record overlay/HUD and display-present timing for the exploration loop."""
        self.performance_diagnostics.record("hud-overlay", ui_elapsed_seconds)
        self.performance_diagnostics.record("display-flip", flip_elapsed_seconds)
        self.performance_diagnostics.report_if_due()
