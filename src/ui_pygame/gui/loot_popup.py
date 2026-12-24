"""
Loot Popup Interface for Pygame.
Displays chest contents with visual flair.
"""

import pygame

from src.ui_common.input import UiCommand
from src.ui_pygame.assets.item_render_manager import get_item_render_manager

from .confirmation_popup import draw_fullscreen_overlay
from .menu_layout import menu_unit
from .shared_flow import SharedScreen, run_screen, selection_screen


class LootPopup:
    """Display loot from chests with an attractive popup."""

    def __init__(self, screen, presenter):
        self.screen = screen
        self.presenter = presenter
        self.width = screen.get_width()
        self.height = screen.get_height()

        # Colors
        self.bg_overlay = (0, 0, 0, 180)  # Semi-transparent black
        self.panel_bg = (40, 30, 20)  # Dark wood color
        self.panel_border = (139, 90, 43)  # Light wood/bronze
        self.gold_color = (255, 215, 0)
        self.text_color = (220, 220, 220)
        self.rarity_colors = {
            "common": (200, 200, 200),
            "uncommon": (100, 255, 100),
            "rare": (100, 150, 255),
            "epic": (200, 100, 255),
            "legendary": (255, 165, 0),
            "ultimate": (255, 50, 50),
        }

        # Fonts
        self.title_font = pygame.font.Font(None, 48)
        self.item_font = pygame.font.Font(None, 36)
        self.desc_font = pygame.font.Font(None, 24)
        self.small_font = pygame.font.Font(None, 20)
        self.item_render_manager = get_item_render_manager()

        # Animation
        self.animation_time = 0
        self.max_animation_time = 30  # frames

    def _unit(self, value):
        if not hasattr(self.presenter, "layout_metrics"):
            return value
        return menu_unit(self.presenter, value)

    def _layout(self):
        # SharedScreen refreshes presenter fonts on display changes.
        if hasattr(self.presenter, "large_font"):
            self.item_font = self.presenter.large_font
        if hasattr(self.presenter, "normal_font"):
            self.desc_font = self.presenter.normal_font

    def configure_loot(
        self,
        items,
        chest_type="Chest",
        background_draw_func=None,
        flush_events=False,
        require_key_release=False,
    ):
        """Build an animated acknowledgement of loot already awarded by gameplay."""
        items = items if isinstance(items, list) else [items] if items else []
        items = [item for item in items if item is not None]
        background = self._get_background_surface() if background_draw_func is None else None
        self.animation_time = 0

        def draw():
            if background_draw_func is not None:
                background_draw_func()
            else:
                self.screen.fill((0, 0, 0))
                self.screen.blit(background, (0, 0))
            if items:
                self._render_loot_popup(items, chest_type)
            else:
                self._render_empty_chest(chest_type)

        def update(elapsed):
            self.animation_time = min(self.max_animation_time, self.animation_time + elapsed * 60)
            return None

        def handle(event):
            if event.pressed and (
                event.source == "keyboard"
                or event.button == 1
                or event.command in (UiCommand.CONFIRM, UiCommand.CANCEL)
            ):
                if not items or self.animation_time >= self.max_animation_time:
                    return state.finish()
            return None

        state = SharedScreen(
            self,
            draw,
            handle,
            update=update,
            layout=self._layout,
            frames_per_second=60,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        return state

    def show_loot(
        self,
        items,
        chest_type="Chest",
        background_draw_func=None,
        flush_events=False,
        require_key_release=False,
    ):
        """Acknowledge loot through the shared runtime."""
        return run_screen(
            self.configure_loot(
                items, chest_type, background_draw_func, flush_events, require_key_release
            )
        )

    def _show_empty_chest(
        self, chest_type, background_draw_func=None, flush_events=False, require_key_release=False
    ):
        return self.show_loot(
            [], chest_type, background_draw_func, flush_events, require_key_release
        )

    def _render_loot_popup(self, items, chest_type):
        """Render the loot popup with items."""
        # Create semi-transparent overlay
        draw_fullscreen_overlay(self.screen, 180)

        # Calculate popup size based on number of items
        popup_width = self._unit(600)
        popup_height = self._unit(min(500, 200 + len(items) * 150))
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2

        # Animation: scale in
        if self.animation_time < self.max_animation_time:
            scale = self.animation_time / self.max_animation_time
            scale = self._ease_out_back(scale)  # Bouncy effect
            current_width = int(popup_width * scale)
            current_height = int(popup_height * scale)
            popup_x = (self.width - current_width) // 2
            popup_y = (self.height - current_height) // 2
        else:
            current_width = popup_width
            current_height = popup_height

        # Draw popup panel with border
        border_rect = pygame.Rect(
            popup_x - self._unit(5),
            popup_y - self._unit(5),
            current_width + self._unit(10),
            current_height + self._unit(10),
        )
        pygame.draw.rect(self.screen, self.panel_border, border_rect, border_radius=self._unit(10))
        panel_rect = pygame.Rect(popup_x, popup_y, current_width, current_height)
        pygame.draw.rect(self.screen, self.panel_bg, panel_rect, border_radius=self._unit(8))

        if self.animation_time < self.max_animation_time:
            return  # Don't draw contents during animation

        # Title
        title_text = self.title_font.render(
            self._format_loot_title(chest_type), True, self.gold_color
        )
        title_rect = title_text.get_rect(
            centerx=popup_x + current_width // 2, top=popup_y + self._unit(20)
        )
        self.screen.blit(title_text, title_rect)

        # Draw items
        y = popup_y + self._unit(80)
        for item in items:
            y = self._render_item(item, popup_x, y, current_width)
            y += self._unit(20)  # Spacing between items

        # Footer instruction
        if self.animation_time >= self.max_animation_time:
            footer = self.small_font.render("Press any key to continue...", True, self.text_color)
            footer_rect = footer.get_rect(
                centerx=popup_x + current_width // 2,
                bottom=popup_y + current_height - self._unit(15),
            )
            self.screen.blit(footer, footer_rect)

    def _render_item(self, item, x, y, panel_width):
        """Render a single item in the loot display."""
        # Determine rarity color
        rarity_color = self.text_color
        if hasattr(item, "rarity"):
            # Rarity is a float between 0-1, convert to category
            if item.rarity <= 0.1:
                rarity_color = self.rarity_colors["legendary"]
            elif item.rarity <= 0.3:
                rarity_color = self.rarity_colors["epic"]
            elif item.rarity <= 0.5:
                rarity_color = self.rarity_colors["rare"]
            elif item.rarity <= 0.7:
                rarity_color = self.rarity_colors["uncommon"]
            else:
                rarity_color = self.rarity_colors["common"]

        art_rect = pygame.Rect(x + self._unit(30), y, self._unit(82), self._unit(118))
        render = self.item_render_manager.get_scaled_render(item, art_rect.size)
        self.screen.blit(render, art_rect)
        text_left = art_rect.right + self._unit(16)
        text_width = panel_width - (text_left - x) - self._unit(30)
        text_center_x = text_left + max(0, text_width // 2)

        # Item name
        name_text = self.item_font.render(item.name, True, rarity_color)
        name_rect = name_text.get_rect(centerx=text_center_x, top=y)
        self.screen.blit(name_text, name_rect)
        y += self._unit(40)

        # Item description (wrapped)
        if hasattr(item, "description") and item.description:
            from src.ui_common.text import wrap_text_to_width

            if hasattr(self.desc_font, "size"):
                desc_lines = wrap_text_to_width(
                    item.description, lambda text: self.desc_font.size(text)[0], text_width
                )
            else:
                desc_lines = item.description.split("\n")
            for line in desc_lines[:4]:
                desc_text = self.desc_font.render(line.strip(), True, self.text_color)
                desc_rect = desc_text.get_rect(centerx=text_center_x, top=y)
                self.screen.blit(desc_text, desc_rect)
                y += self._unit(25)

        # Item stats
        stats = []
        if hasattr(item, "value") and item.value > 0:
            stats.append(f"Value: {item.value}g")

        if hasattr(item, "damage"):
            stats.append(f"Damage: {item.damage}")
        if hasattr(item, "armor"):
            stats.append(f"Armor: {item.armor}")
        if hasattr(item, "subtyp"):
            stats.append(f"Type: {item.subtyp}")

        if stats:
            y += self._unit(5)
            stats_text = " | ".join(stats)
            stats_render = self.small_font.render(stats_text, True, self.gold_color)
            stats_rect = stats_render.get_rect(centerx=text_center_x, top=y)
            self.screen.blit(stats_render, stats_rect)
            y += self._unit(25)

        return max(y, art_rect.bottom)

    @staticmethod
    def _format_loot_title(chest_type):
        if str(chest_type).endswith("Reward"):
            return str(chest_type)
        return f"{chest_type} Opened!"

    def _render_empty_chest(self, chest_type):
        """Render empty chest message."""
        # Semi-transparent overlay
        draw_fullscreen_overlay(self.screen, 180)

        # Popup panel
        popup_width = self._unit(400)
        popup_height = self._unit(200)
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2

        border_rect = pygame.Rect(
            popup_x - self._unit(5),
            popup_y - self._unit(5),
            popup_width + self._unit(10),
            popup_height + self._unit(10),
        )
        pygame.draw.rect(self.screen, self.panel_border, border_rect, border_radius=self._unit(10))
        panel_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(self.screen, self.panel_bg, panel_rect, border_radius=self._unit(8))

        # Title
        title_text = self.title_font.render("Empty Chest", True, (150, 150, 150))
        title_rect = title_text.get_rect(
            centerx=popup_x + popup_width // 2, top=popup_y + self._unit(40)
        )
        self.screen.blit(title_text, title_rect)

        # Message
        msg_text = self.desc_font.render(
            "The chest contains nothing of value.", True, self.text_color
        )
        msg_rect = msg_text.get_rect(
            centerx=popup_x + popup_width // 2, top=popup_y + self._unit(90)
        )
        self.screen.blit(msg_text, msg_rect)

        # Footer
        footer = self.small_font.render("Press any key to continue...", True, self.text_color)
        footer_rect = footer.get_rect(
            centerx=popup_x + popup_width // 2, bottom=popup_y + popup_height - self._unit(20)
        )
        self.screen.blit(footer, footer_rect)

    def _ease_out_back(self, t):
        """Easing function for bouncy animation."""
        c1 = 1.70158
        c3 = c1 + 1
        return 1 + c3 * pow(t - 1, 3) + c1 * pow(t - 1, 2)

    def configure_unlock(
        self,
        locked_type="chest",
        background_draw_func=None,
        flush_events=False,
        require_key_release=False,
    ):
        """Build the key-use selector on the shared runtime."""
        options = ["Use Old Key" if locked_type == "door" else "Use Key", "Cancel"]
        self.current_selection = 0
        background = self._get_background_surface() if background_draw_func is None else None

        def draw():
            if background_draw_func is not None:
                background_draw_func()
            else:
                self.screen.blit(background, (0, 0))
            self._render_unlock_prompt(locked_type, options, self.current_selection)

        def extra(event):
            if event.pressed and event.command is UiCommand.CANCEL:
                return state.finish(False)
            return False

        def rows():
            return [
                pygame.Rect(
                    (self.width - self._unit(400)) // 2 + self._unit(50),
                    (self.height - self._unit(250)) // 2 + self._unit(130) + i * self._unit(45),
                    self._unit(300),
                    self._unit(35),
                )
                for i in range(2)
            ]

        state = selection_screen(
            self,
            draw,
            count=lambda: 2,
            layout=self._layout,
            index_name="current_selection",
            rows=rows,
            select=lambda index: index == 0,
            extra=extra,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        return state

    def show_unlock_prompt(
        self,
        locked_type="chest",
        background_draw_func=None,
        flush_events=False,
        require_key_release=False,
    ):
        """Return whether the player explicitly confirmed key use."""
        return run_screen(
            self.configure_unlock(
                locked_type, background_draw_func, flush_events, require_key_release
            )
        )

    def _get_background_surface(self):
        if hasattr(self.presenter, "get_background_surface"):
            try:
                surface = self.presenter.get_background_surface()
                if surface is not None:
                    return surface
            except Exception:
                pass
        return self.screen.copy()

    def _render_unlock_prompt(self, locked_type, options, selected):
        """Render the unlock prompt."""
        # Semi-transparent overlay
        draw_fullscreen_overlay(self.screen, 180)

        # Popup panel
        popup_width = self._unit(400)
        popup_height = self._unit(250)
        popup_x = (self.width - popup_width) // 2
        popup_y = (self.height - popup_height) // 2

        border_rect = pygame.Rect(
            popup_x - self._unit(5),
            popup_y - self._unit(5),
            popup_width + self._unit(10),
            popup_height + self._unit(10),
        )
        pygame.draw.rect(self.screen, self.panel_border, border_rect, border_radius=self._unit(10))
        panel_rect = pygame.Rect(popup_x, popup_y, popup_width, popup_height)
        pygame.draw.rect(self.screen, self.panel_bg, panel_rect, border_radius=self._unit(8))

        # Title
        title_text = self.title_font.render("Locked!", True, (255, 100, 100))
        title_rect = title_text.get_rect(
            centerx=popup_x + popup_width // 2, top=popup_y + self._unit(20)
        )
        self.screen.blit(title_text, title_rect)

        # Message
        msg = f"This {locked_type} is locked."
        msg_text = self.desc_font.render(msg, True, self.text_color)
        msg_rect = msg_text.get_rect(
            centerx=popup_x + popup_width // 2, top=popup_y + self._unit(70)
        )
        self.screen.blit(msg_text, msg_rect)

        msg2_text = self.desc_font.render("Use a Key to unlock it?", True, self.text_color)
        msg2_rect = msg2_text.get_rect(
            centerx=popup_x + popup_width // 2, top=popup_y + self._unit(95)
        )
        self.screen.blit(msg2_text, msg2_rect)

        # Options
        y = popup_y + self._unit(135)
        for i, option in enumerate(options):
            if i == selected:
                # Highlight
                highlight_rect = pygame.Rect(
                    popup_x + self._unit(50),
                    y - self._unit(5),
                    popup_width - self._unit(100),
                    self._unit(35),
                )
                pygame.draw.rect(self.screen, self.panel_border, highlight_rect)
                pygame.draw.rect(self.screen, self.gold_color, highlight_rect, 2)

            option_text = self.item_font.render(option, True, self.text_color)
            option_rect = option_text.get_rect(centerx=popup_x + popup_width // 2, top=y)
            self.screen.blit(option_text, option_rect)
            y += self._unit(45)

        # Instructions
        footer = self.small_font.render(
            "Arrow Keys: Navigate | Enter: Select | ESC: Cancel", True, self.text_color
        )
        footer_rect = footer.get_rect(
            centerx=popup_x + popup_width // 2, bottom=popup_y + popup_height - self._unit(10)
        )
        self.screen.blit(footer, footer_rect)
