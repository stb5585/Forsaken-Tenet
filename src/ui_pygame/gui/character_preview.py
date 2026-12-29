"""Shared portrait and details panel for creation and saved characters."""

import pygame

from .menu_layout import menu_unit
from .town_base import TownColors


def core_attribute_rows(player_char) -> list[tuple[str, str]]:
    """Return the six primary attributes in character-screen order."""
    stats = getattr(player_char, "stats", None)
    return [
        ("Strength", str(getattr(stats, "strength", 0))),
        ("Intelligence", str(getattr(stats, "intel", 0))),
        ("Wisdom", str(getattr(stats, "wisdom", 0))),
        ("Constitution", str(getattr(stats, "con", 0))),
        ("Charisma", str(getattr(stats, "charisma", 0))),
        ("Dexterity", str(getattr(stats, "dex", 0))),
    ]


def fit_preview_text(font, text, color, width):
    """Fit a preview label or item name inside its allotted column."""
    text = str(text)
    if font.size(text)[0] > width:
        while text and font.size(text + "…")[0] > width:
            text = text[:-1]
        text = text + "…" if text else ""
    return font.render(text, True, color)


def draw_character_preview(presenter, panel, portrait, name, rows, sections):
    """Draw the same proportional portrait and summary on both entry screens."""
    screen = presenter.screen
    padding = menu_unit(presenter, 16)
    gap = menu_unit(presenter, 12)
    inner = panel.inflate(-2 * padding, -2 * padding)
    detail_left = inner.left
    if portrait is not None:
        frame_width = inner.width * 43 // 100
        frame_height = inner.height
        source_width, source_height = portrait.get_size()
        scale = min(frame_width / source_width, frame_height / source_height)
        size = (max(1, int(source_width * scale)), max(1, int(source_height * scale)))
        frame = pygame.Rect((inner.left, inner.top), size)
        screen.blit(pygame.transform.smoothscale(portrait, size), frame)
        pygame.draw.rect(screen, TownColors.BORDER_COLOR, frame, 2)
        detail_left += frame_width + gap

    width = inner.right - detail_left
    y = inner.top
    name_font = getattr(presenter, "large_font", presenter.normal_font)
    title = fit_preview_text(name_font, name, TownColors.GOLD, width)
    screen.blit(title, (detail_left, y))
    y += title.get_height() + gap

    font = presenter.small_font
    row_height = font.get_height() + menu_unit(presenter, 2)
    for heading, entries in (("", rows), *sections):
        if heading:
            label = fit_preview_text(presenter.normal_font, heading, TownColors.GOLD, width)
            screen.blit(label, (detail_left, y))
            y += label.get_height() + menu_unit(presenter, 3)
        for key, value in entries:
            if y + row_height > inner.bottom:
                return
            key_width = min(font.size(key)[0], width * 3 // 5)
            label = fit_preview_text(font, key, TownColors.GRAY, key_width)
            text = fit_preview_text(font, value, TownColors.WHITE, width - key_width - gap)
            screen.blit(label, (detail_left, y))
            screen.blit(text, text.get_rect(topright=(inner.right, y)))
            y += row_height
        y += gap
