"""
Level up information popup.
Displays level up bonuses in a popup overlay.
"""

import pygame

from src.ui_common.input import UiCommand
from src.ui_common.text import wrap_text_to_width

from .menu_layout import menu_unit
from .shared_flow import SharedScreen, run_screen


class LevelUpPopup:
    """
    A popup that displays level up information.
    """

    def __init__(self, presenter, level_info):
        """
        Initialize the level up popup.

        Args:
            presenter: The pygame presenter with screen and fonts
            level_info: Dictionary containing level up information
        """
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height
        self.level_info = level_info

        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GOLD = (218, 165, 32)
        self.GRAY = (128, 128, 128)
        self.GAIN_COLOR = (100, 255, 100)
        self.POPUP_BG = (20, 20, 30)

        # Fonts
        self.title_font = (
            presenter.title_font if hasattr(presenter, "title_font") else pygame.font.Font(None, 56)
        )
        self.normal_font = (
            presenter.normal_font
            if hasattr(presenter, "normal_font")
            else pygame.font.Font(None, 28)
        )
        self.small_font = (
            presenter.small_font if hasattr(presenter, "small_font") else pygame.font.Font(None, 22)
        )

        self.content_lines = self._prepare_content()
        self.scroll_offset = 0
        self._layout()

    def _layout(self):
        """Measure all text before sizing the popup and its scrollable body."""

        def unit(value):
            return menu_unit(self.presenter, value)

        self.padding = unit(20)
        self.gap = unit(6)
        width = min(unit(600), self.width - 2 * self.padding)
        self.title_text = self.title_font.render("LEVEL UP!", True, self.GOLD)
        styles = {
            "header": (self.normal_font, self.WHITE),
            "subheader": (self.normal_font, self.WHITE),
            "gain": (self.normal_font, self.GAIN_COLOR),
            "ability": (self.normal_font, self.GOLD),
        }
        self.rows = []
        self.line_height = self.normal_font.get_height() + self.gap
        for kind, text in self.content_lines:
            if kind == "spacer":
                self.rows.append((kind, None))
                continue
            font, color = styles[kind]
            for line in wrap_text_to_width(
                text,
                lambda value, font=font: font.size(value)[0],
                width - 2 * self.padding - self.gap,
            ):
                self.rows.append((kind, font.render(line, True, color)))

        chrome_height = (
            self.title_text.get_height() + self.small_font.get_height() + 4 * self.padding
        )
        available = self.height - 2 * self.padding - chrome_height
        self.visible_count = min(len(self.rows), max(1, available // self.line_height))
        self.max_scroll = len(self.rows) - self.visible_count
        self.scroll_offset = min(self.scroll_offset, self.max_scroll)
        self.popup_width = width
        self.popup_height = chrome_height + self.visible_count * self.line_height
        self.popup_x = (self.width - width) // 2
        self.popup_y = (self.height - self.popup_height) // 2
        self.popup_rect = pygame.Rect(self.popup_x, self.popup_y, width, self.popup_height)

    def _prepare_content(self):
        """Prepare the content lines to display."""
        lines = []

        # Level line
        lines.append(("header", f"You are now level {self.level_info['new_level']}!"))
        lines.append(("spacer", ""))

        # Stats header
        lines.append(("subheader", "Stats Gained:"))

        # Stats
        lines.append(("gain", f"Health: +{self.level_info['health_gain']}"))
        lines.append(("gain", f"Mana: +{self.level_info['mana_gain']}"))

        if self.level_info["attack_gain"] > 0:
            lines.append(("gain", f"Attack: +{self.level_info['attack_gain']}"))
        if self.level_info["defense_gain"] > 0:
            lines.append(("gain", f"Defense: +{self.level_info['defense_gain']}"))
        if self.level_info["magic_gain"] > 0:
            lines.append(("gain", f"Magic: +{self.level_info['magic_gain']}"))
        if self.level_info["magic_def_gain"] > 0:
            lines.append(("gain", f"Magic Defense: +{self.level_info['magic_def_gain']}"))

        # New abilities
        if self.level_info["new_abilities"]:
            lines.append(("spacer", ""))
            lines.append(("subheader", "New Abilities:"))
            for ability in self.level_info["new_abilities"]:
                lines.append(("ability", ability))

        # Upgrades
        all_upgrades = self.level_info["spell_upgrades"] + self.level_info["skill_upgrades"]
        if all_upgrades:
            lines.append(("spacer", ""))
            lines.append(("subheader", "Upgrades:"))
            for upgrade in all_upgrades:
                lines.append(("ability", upgrade))

        return lines

    def configure(self, background_draw_func=None, flush_events=False, require_key_release=False):
        """Build an acknowledgement without repeating level-up calculations."""
        background = self._get_background_surface() if background_draw_func is None else None

        def draw():
            if background_draw_func is not None:
                background_draw_func()
            else:
                self.screen.fill(self.BLACK)
                self.screen.blit(background, (0, 0))
            self.draw_popup()

        def handle(event):
            delta = -event.scroll
            if event.pressed and event.command in (UiCommand.NAVIGATE_UP, UiCommand.NAVIGATE_DOWN):
                delta = -1 if event.command is UiCommand.NAVIGATE_UP else 1
            if delta and self.max_scroll:
                self.scroll_offset = max(0, min(self.max_scroll, self.scroll_offset + delta))
                return None
            if event.pressed and (
                event.source == "keyboard"
                or event.button == 1
                or event.command in (UiCommand.CONFIRM, UiCommand.CANCEL)
            ):
                return state.finish()
            return None

        state = SharedScreen(
            self,
            draw,
            handle,
            layout=self._layout,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        return state

    def show(self, background_draw_func=None, flush_events=False, require_key_release=False):
        """Acknowledge the existing level-up result through the shared runtime."""
        return run_screen(self.configure(background_draw_func, flush_events, require_key_release))

    def _get_background_surface(self):
        if hasattr(self.presenter, "get_background_surface"):
            try:
                surface = self.presenter.get_background_surface()
                if surface is not None and surface is not self.screen:
                    return surface
            except Exception:
                pass
        return self.screen.copy()

    def draw_popup(self):
        """Draw the level up popup over the current screen."""
        # Draw semi-transparent overlay
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(128)
        overlay.fill(self.BLACK)
        self.screen.blit(overlay, (0, 0))

        # Draw popup background
        pygame.draw.rect(self.screen, self.POPUP_BG, self.popup_rect)
        pygame.draw.rect(self.screen, self.GOLD, self.popup_rect, 3)

        title_rect = self.title_text.get_rect(
            centerx=self.popup_rect.centerx, top=self.popup_rect.top + self.padding
        )
        self.screen.blit(self.title_text, title_rect)
        y = title_rect.bottom + self.padding
        for kind, surface in self.rows[
            self.scroll_offset : self.scroll_offset + self.visible_count
        ]:
            if surface is not None:
                if kind == "header":
                    position = surface.get_rect(centerx=self.popup_rect.centerx, top=y)
                else:
                    indent = self.gap if kind in ("gain", "ability") else 0
                    position = (self.popup_rect.left + self.padding + indent, y)
                self.screen.blit(surface, position)
            y += self.line_height

        hint = (
            "Scroll for more • Enter to continue"
            if self.max_scroll
            else "Click or press any key to continue..."
        )
        instruction = self.small_font.render(hint, True, self.GRAY)
        self.screen.blit(
            instruction,
            instruction.get_rect(
                centerx=self.popup_rect.centerx, bottom=self.popup_rect.bottom - self.padding
            ),
        )
