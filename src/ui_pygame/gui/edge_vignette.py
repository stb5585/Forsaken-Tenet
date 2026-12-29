"""Viewport-sized danger cues that blend only the visible edges."""

import pygame


class EdgeVignette:
    """Draw a cached gradient with optional per-frame alpha modulation."""

    def __init__(self, color: tuple[int, int, int], *, peak_alpha: int = 255):
        self.color = color
        self.peak_alpha = peak_alpha
        self.opacity = 255
        self.size = (0, 0)
        self.edges: tuple[tuple[pygame.Surface, tuple[int, int]], ...] = ()

    def draw(self, screen, size: tuple[int, int], alpha: int = 255):
        if self.size != size:
            self.edges = self._build_edges(*size)
            self.size = size
            self.opacity = 255
        if alpha != self.opacity:
            for edge, _position in self.edges:
                edge.set_alpha(alpha)
            self.opacity = alpha
        for edge, position in self.edges:
            screen.blit(edge, position)

    def _build_edges(self, width, height):
        """Cache only the affected edge pixels for the current viewport."""
        band = min(max(16, min(width, height) // 12), min(width, height) // 2)
        if not band:
            return ()
        top = pygame.Surface((width, band), pygame.SRCALPHA)
        bottom = pygame.Surface((width, band), pygame.SRCALPHA)
        left = pygame.Surface((band, height - 2 * band), pygame.SRCALPHA)
        right = pygame.Surface(left.get_size(), pygame.SRCALPHA)
        for distance in range(band):
            alpha = round(self.peak_alpha * (1 - distance / band) ** 1.6)
            color = (*self.color, alpha)
            top.fill(color, (distance, distance, width - 2 * distance, 1))
            bottom.fill(color, (distance, band - 1 - distance, width - 2 * distance, 1))
            top.fill(color, (distance, distance, 1, band - distance))
            top.fill(color, (width - 1 - distance, distance, 1, band - distance))
            bottom.fill(color, (distance, 0, 1, band - distance))
            bottom.fill(color, (width - 1 - distance, 0, 1, band - distance))
            left.fill(color, (distance, 0, 1, left.get_height()))
            right.fill(color, (band - 1 - distance, 0, 1, right.get_height()))
        return (
            (top, (0, 0)),
            (bottom, (0, height - band)),
            (left, (0, band)),
            (right, (width - band, band)),
        )
