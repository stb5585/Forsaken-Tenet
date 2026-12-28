"""Shared title-backdrop treatment for the new-character flow."""

from __future__ import annotations

from collections.abc import Callable

import pygame

from src.ui_common.text import wrap_text_to_width

from .menu_layout import menu_unit

BackgroundDrawFunc = Callable[[], object]


def draw_creation_background(
    screen: pygame.Surface,
    size: tuple[int, int],
    background_draw_func: BackgroundDrawFunc | None,
    *,
    fallback_color: tuple[int, int, int] = (0, 0, 0),
) -> None:
    """Draw the title backdrop beneath a restrained readability veil."""
    if background_draw_func is None:
        screen.fill(fallback_color)
        return
    background_draw_func()
    veil = pygame.Surface(size, pygame.SRCALPHA)
    veil.fill((0, 0, 0, 42))
    screen.blit(veil, (0, 0))


def draw_creation_panel(
    screen: pygame.Surface,
    rect: pygame.Rect,
    border_color: tuple[int, int, int],
    background_draw_func: BackgroundDrawFunc | None,
    *,
    fill_color: tuple[int, int, int] = (0, 0, 0),
    alpha: int = 150,
) -> None:
    """Draw an opaque fallback or translucent panel over the title art."""
    if background_draw_func is None:
        pygame.draw.rect(screen, fill_color, rect)
    else:
        panel = pygame.Surface(rect.size, pygame.SRCALPHA)
        panel.fill((*fill_color, alpha))
        screen.blit(panel, rect.topleft)
    pygame.draw.rect(screen, border_color, rect, 2)


def draw_creation_details(
    presenter,
    rect: pygame.Rect,
    name: str,
    description: str,
    sections: list[tuple[str, list[str | tuple[str, str]]]],
) -> None:
    """Flow detail sections using the active fonts and panel width."""
    screen = presenter.screen
    font = presenter.small_font
    gold = (218, 165, 32)
    white = (255, 255, 255)
    padding = menu_unit(presenter, 16)
    gap = menu_unit(presenter, 8)
    left = rect.left + padding
    width = rect.width - 2 * padding
    y = rect.top + padding
    title = presenter.normal_font.render(name, True, gold)
    screen.blit(title, (left, y))
    y += title.get_height() + gap

    def draw_lines(text: str, x: int, available_width: int, top: int) -> int:
        for line in wrap_text_to_width(text, lambda value: font.size(value)[0], available_width):
            surface = font.render(line, True, white)
            screen.blit(surface, (x, top))
            top += surface.get_height() + menu_unit(presenter, 2)
        return top

    if description:
        y = draw_lines(description, left, width, y)
    for heading, entries in sections:
        if not entries:
            continue
        y += gap
        header = font.render(heading, True, gold)
        screen.blit(header, (left, y))
        y += header.get_height() + menu_unit(presenter, 3)
        if isinstance(entries[0], str):
            for entry in entries:
                if isinstance(entry, str):
                    y = draw_lines(entry, left, width, y)
            continue

        column_width = (width - gap) // 2
        lines = [f"{entry[0]}: {entry[1]}" for entry in entries if isinstance(entry, tuple)]
        if max(font.size(line)[0] for line in lines) > column_width:
            for line in lines:
                y = draw_lines(line, left, width, y)
            continue
        split = (len(lines) + 1) // 2
        right_y = y
        for line in lines[split:]:
            right_y = draw_lines(line, left + column_width + gap, column_width, right_y)
        for line in lines[:split]:
            y = draw_lines(line, left, column_width, y)
        y = max(y, right_y)
