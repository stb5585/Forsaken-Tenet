"""
Town Menu screen for Pygame GUI with background image.
"""

import pygame

from src.ui_common.input import UiCommand

from .menu_layout import menu_unit, menu_viewport_size, touch_target_height
from .mouse_helpers import hit_index
from .shared_flow import run_screen, selection_screen
from .town_base import TownScreenBase, wrap_text_to_pixel_width

_TOWN_MENU_POINTER_COOLDOWN_MS = 180


class TownMenuScreen(TownScreenBase):
    """
    Town menu screen that displays the town background and location options.
    """

    LOCATION_DETAILS = {
        "Barracks": (
            "Sergeant Varr's maps, casualty ledgers, and the quartermaster's storage "
            "lockers crowd the command room."
        ),
        "Shops": (
            "Lanterns burn over the counters while Griswold, the Alchemist, the Jeweler, Seraphine Voss, and Mara Vale prepare their wares."
        ),
        "The Thirsty Dog Tavern": (
            "Patrons trade rumors in low voices, and the Busboy hears more than anyone realizes."
        ),
        "Church of Elysia": (
            "The priest keeps vigil by candlelight, ready to heal wounds and bless the road ahead."
        ),
        "Enter Dungeon": (
            "The dungeon mouth waits beyond town, cold air spilling from the stairwell below."
        ),
        "Old Warehouse": (
            "Guards watch the reinforced doors and turn away anyone without warehouse business."
        ),
        "Warp Point": (
            "Two field scientists watch the brass-ringed platform, hands never far from the lever bank."
        ),
    }

    def __init__(self, presenter):
        super().__init__(presenter)
        # Menu state
        self.current_selection = 0

    def option_rects(self, options) -> list[pygame.Rect]:
        """Return clickable rectangles for the visible town options."""
        width, height = menu_viewport_size(self.presenter)
        panel_width = min(menu_unit(self.presenter, 400), width - menu_unit(self.presenter, 48))
        panel_x = width - panel_width
        options_start_y = menu_unit(self.presenter, 130)
        instruction_height = menu_unit(self.presenter, 118)
        available_height = max(1, height - options_start_y - instruction_height)
        desired_height = touch_target_height(self.presenter) + menu_unit(self.presenter, 6)
        line_height = max(
            menu_unit(self.presenter, 42),
            min(desired_height, available_height // max(1, len(options))),
        )
        row_height = max(menu_unit(self.presenter, 38), line_height - menu_unit(self.presenter, 4))
        return [
            pygame.Rect(
                panel_x + menu_unit(self.presenter, 20),
                options_start_y + i * line_height,
                panel_width - menu_unit(self.presenter, 40),
                row_height,
            )
            for i, _option in enumerate(options)
        ]

    def draw_menu_panel(self, options):
        """Draw the semi-transparent menu panel with options."""
        width, height = menu_viewport_size(self.presenter)
        panel_width = min(menu_unit(self.presenter, 400), width - menu_unit(self.presenter, 48))
        panel_height = height
        panel_x = width - panel_width
        panel_y = 0

        # Create semi-transparent overlay
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        self.draw_semi_transparent_panel(panel_rect)

        # Draw border
        pygame.draw.rect(self.screen, self.colors.GOLD, panel_rect, 3)

        # Title
        title_text = self.title_font.render("Town of Silvana", True, self.colors.GOLD)
        title_rect = title_text.get_rect(
            centerx=panel_x + panel_width // 2, top=menu_unit(self.presenter, 40)
        )
        self.screen.blit(title_text, title_rect)

        # Options list
        option_rects = self.option_rects(options)
        for i, option in enumerate(options):
            y = option_rects[i].centery

            # Highlight selected option
            if i == self.current_selection:
                highlight_rect = option_rects[i]
                pygame.draw.rect(self.screen, self.colors.HIGHLIGHT_BG, highlight_rect)
                pygame.draw.rect(self.screen, self.colors.GOLD, highlight_rect, 2)
                color = self.colors.GOLD
            else:
                color = self.colors.WHITE

            # Option text
            option_text = self.normal_font.render(option, True, color)
            option_rect = option_text.get_rect(
                left=panel_x + menu_unit(self.presenter, 40), centery=y
            )
            self.screen.blit(option_text, option_rect)

        self.draw_location_detail(options)

        # Instructions at bottom
        instructions = ["UP/DOWN: Navigate", "ENTER: Select", "C: Character Menu", "ESC: Menu"]
        if getattr(self.presenter, "debug_mode", False):
            instructions.append("L: Debug Level Up")
        instructions_y = self.height - menu_unit(self.presenter, 120)
        for instruction in instructions:
            instr_text = self.small_font.render(instruction, True, self.colors.GRAY)
            instr_rect = instr_text.get_rect(centerx=panel_x + panel_width // 2, top=instructions_y)
            self.screen.blit(instr_text, instr_rect)
            instructions_y += menu_unit(self.presenter, 25)

    def draw_location_detail(self, options):
        """Draw contextual flavor for the currently selected town location."""
        if not options:
            return

        selected = options[max(0, min(self.current_selection, len(options) - 1))]
        detail = self.LOCATION_DETAILS.get(selected)
        if not detail:
            return

        width, height = menu_viewport_size(self.presenter)
        panel_width = min(menu_unit(self.presenter, 400), width - menu_unit(self.presenter, 48))
        menu_left = width - panel_width
        panel_margin = menu_unit(self.presenter, 24)
        detail_rect = pygame.Rect(
            panel_margin,
            height - menu_unit(self.presenter, 150),
            min(menu_unit(self.presenter, 576), menu_left - (panel_margin * 2)),
            menu_unit(self.presenter, 112),
        )
        self.draw_semi_transparent_panel(detail_rect, alpha=170)
        pygame.draw.rect(self.screen, self.colors.BORDER_COLOR, detail_rect, 2)

        title_surface = self.normal_font.render(selected, True, self.colors.GOLD)
        inset = menu_unit(self.presenter, 16)
        self.screen.blit(
            title_surface,
            (detail_rect.left + inset, detail_rect.top + menu_unit(self.presenter, 12)),
        )

        text_y = detail_rect.top + menu_unit(self.presenter, 42)
        lines = wrap_text_to_pixel_width(detail, self.small_font, detail_rect.width - inset * 2)
        for line in lines[:3]:
            line_surface = self.small_font.render(line, True, self.colors.WHITE)
            self.screen.blit(line_surface, (detail_rect.left + inset, text_y))
            text_y += menu_unit(self.presenter, 20)

    def configure(self, options, flush_events=False, require_key_release=False):
        """Build a town selector on the shared runtime."""
        self.current_selection = min(self.current_selection, max(0, len(options) - 1))

        def draw():
            self.draw_background()
            self.draw_menu_panel(options)

        def extra(event):
            if event.pressed and event.button == 1 and event.pointer is not None:
                if hit_index(self.option_rects(options), event.pointer) is not None:
                    now = pygame.time.get_ticks()
                    if now < getattr(self.presenter, "_town_menu_pointer_armed_at", 0):
                        return True
                    self.presenter._town_menu_pointer_armed_at = (
                        now + _TOWN_MENU_POINTER_COOLDOWN_MS
                    )
            if event.pressed and event.command is UiCommand.CANCEL:
                return state.finish("menu")
            if event.pressed and (event.control == pygame.K_c or event.text.lower() == "c"):
                return state.finish("character")
            if (
                event.pressed
                and (event.control == pygame.K_l or event.text == "l")
                and getattr(self.presenter, "debug_mode", False)
            ):
                game = getattr(self.presenter, "game", None)
                if game is not None:
                    native = getattr(game, "_debug_level_up_flow", None)
                    if callable(native):
                        return state.start_action(native(), lambda _result: None)
                    game.debug_level_up()
                return True
            return False

        state = selection_screen(
            self,
            draw,
            count=lambda: len(options),
            index_name="current_selection",
            rows=lambda: self.option_rects(options),
            select=lambda index: index,
            extra=extra,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        return state

    def navigate(self, options, flush_events=False, require_key_release=False):
        """Return the chosen option through the shared runtime."""
        return run_screen(self.configure(options, flush_events, require_key_release))
