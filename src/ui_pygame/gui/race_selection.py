"""
Character creation screen for race selection.
"""

import pygame

from .creation_theme import draw_creation_background, draw_creation_details, draw_creation_panel
from .menu_layout import menu_unit, touch_target_height
from .shared_flow import run_screen, selection_screen


class RaceSelectionScreen:
    """
    Race selection screen with race details and list.
    Left panel: Race information (description, stats, resistances, classes)
    Right panel: List of available races
    """

    def __init__(self, presenter, background_draw_func=None):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height

        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GOLD = (218, 165, 32)
        self.GRAY = (128, 128, 128)
        self.DARK_GRAY = (64, 64, 64)
        self.BORDER_COLOR = (200, 200, 200)
        self.HIGHLIGHT_BG = (60, 60, 80)

        # Fonts
        self.title_font = presenter.title_font
        self.normal_font = presenter.normal_font
        self.small_font = presenter.small_font
        self.background_draw_func = background_draw_func

        # State
        self.current_selection = 0
        self.races = []
        self.race_data = {}

        # Calculate window positions
        self.calculate_window_rects()

    def option_rects(self, options: list[str] | None = None) -> list[pygame.Rect]:
        """Return clickable rectangles for visible race rows."""
        options = options if options is not None else self.races
        line_height = touch_target_height(self.presenter)
        return [
            pygame.Rect(
                self.list_rect.left + menu_unit(self.presenter, 5),
                self.list_rect.top + menu_unit(self.presenter, 20) + i * line_height,
                self.list_rect.width - menu_unit(self.presenter, 10),
                line_height,
            )
            for i, _option in enumerate(options[:10])
        ]

    def calculate_window_rects(self):
        """Calculate the rectangles for each UI section."""
        # Top header
        header_height = self.height // 12
        self.header_rect = pygame.Rect(0, 0, self.width, header_height)

        # Left panel: Race details
        left_width = self.width // 2
        left_height = self.height - header_height
        self.details_rect = pygame.Rect(0, header_height, left_width, left_height)

        # Right panel: Race list
        right_width = self.width // 2
        right_height = self.height - header_height
        self.list_rect = pygame.Rect(left_width, header_height, right_width, right_height)

    def draw_header(self):
        """Draw the header with title."""
        draw_creation_panel(
            self.screen, self.header_rect, self.BORDER_COLOR, self.background_draw_func
        )

        title = self.normal_font.render("Select the race for your character", True, self.GOLD)
        title_rect = title.get_rect(centerx=self.width // 2, centery=self.header_rect.centery)
        self.screen.blit(title, title_rect)

    def draw_race_details(self):
        """Draw the detailed race information panel."""
        draw_creation_panel(
            self.screen, self.details_rect, self.BORDER_COLOR, self.background_draw_func
        )

        if not self.races or self.current_selection >= len(self.races):
            return

        race_name = self.races[self.current_selection]
        race = self.race_data[race_name]

        traits = []
        for trait in ("virtue", "sin"):
            if entry := race.get(trait):
                traits.append(f"{trait.title()}: {entry['name']}. {entry['description']}")

        draw_creation_details(
            self.presenter,
            self.details_rect,
            race_name,
            race.get("description", ""),
            [
                (
                    "Base Stats",
                    [
                        (key.replace("_", " ").title(), str(value))
                        for key, value in race.get("stats", {}).items()
                    ],
                ),
                (
                    "Resistances",
                    [
                        (key.title(), f"{value:.1f}%")
                        for key, value in race.get("resistance", {}).items()
                    ],
                ),
                (
                    "Available Base Classes",
                    (
                        [", ".join(race["available_classes"])]
                        if race.get("available_classes")
                        else []
                    ),
                ),
                ("Virtue / Sin", traits),
            ],
        )

    def draw_race_list(self):
        """Draw the race list panel."""
        draw_creation_panel(
            self.screen, self.list_rect, self.BORDER_COLOR, self.background_draw_func
        )

        if not self.races:
            no_races = self.normal_font.render("No races available", True, self.GRAY)
            no_races_rect = no_races.get_rect(
                centerx=self.list_rect.centerx, centery=self.list_rect.centery
            )
            self.screen.blit(no_races, no_races_rect)
            return

        # Draw race list
        x = self.list_rect.left + menu_unit(self.presenter, 20)

        max_visible = 10
        option_rects = self.option_rects()
        for i, race_name in enumerate(self.races[:max_visible]):
            y = option_rects[i].centery

            # Highlight selected
            if i == self.current_selection:
                highlight_rect = option_rects[i]
                pygame.draw.rect(self.screen, self.HIGHLIGHT_BG, highlight_rect)
                pygame.draw.rect(self.screen, self.GOLD, highlight_rect, 1)
                color = self.GOLD
            else:
                color = self.WHITE

            text = self.normal_font.render(race_name, True, color)
            self.screen.blit(text, text.get_rect(left=x, centery=y))

    def draw_all(self, do_flip=True):
        """Draw all UI elements."""
        draw_creation_background(
            self.screen,
            (self.width, self.height),
            self.background_draw_func,
            fallback_color=self.BLACK,
        )
        self.draw_header()
        self.draw_race_details()
        self.draw_race_list()
        if do_flip:
            pygame.display.flip()

    def set_races(self, races_dict):
        """
        Set available races.

        Args:
            races_dict: Dictionary of race_name -> race_class
        """
        self.races = []
        self.race_data = {}
        self.current_selection = 0

        for race_name, race_class in races_dict.items():
            self.races.append(race_name)

            # Extract race information
            race_instance = race_class()
            race_info = {
                "name": race_name,
            }

            # Get description if available
            if hasattr(race_instance, "description"):
                race_info["description"] = race_instance.description

            # Get stats directly from race instance
            race_info["stats"] = {
                "strength": getattr(race_instance, "strength", 10),
                "intelligence": getattr(race_instance, "intel", 10),
                "wisdom": getattr(race_instance, "wisdom", 10),
                "constitution": getattr(race_instance, "con", 10),
                "charisma": getattr(race_instance, "charisma", 10),
                "dexterity": getattr(race_instance, "dex", 10),
                "health": getattr(race_instance, "con", 10) * 2,
                "mana": getattr(race_instance, "intel", 10) * 2,
                "attack": getattr(race_instance, "base_attack", 1),
                "defense": getattr(race_instance, "base_defense", 1),
                "magic": getattr(race_instance, "base_magic", 1),
                "magic_defense": getattr(race_instance, "base_magic_def", 1),
            }

            # Get resistances if available
            if hasattr(race_instance, "resistance"):
                resistances = race_instance.resistance
                race_info["resistance"] = {
                    "fire": resistances.get("Fire", 0.0) * 100,  # Convert to percentage
                    "ice": resistances.get("Ice", 0.0) * 100,
                    "electric": resistances.get("Electric", 0.0) * 100,
                    "water": resistances.get("Water", 0.0) * 100,
                    "earth": resistances.get("Earth", 0.0) * 100,
                    "wind": resistances.get("Wind", 0.0) * 100,
                    "shadow": resistances.get("Shadow", 0.0) * 100,
                    "holy": resistances.get("Holy", 0.0) * 100,
                    "poison": resistances.get("Poison", 0.0) * 100,
                    "physical": resistances.get("Physical", 0.0) * 100,
                }

            # Get available base classes from cls_res
            if hasattr(race_instance, "cls_res"):
                cls_res = race_instance.cls_res
                if "Base" in cls_res:
                    race_info["available_classes"] = cls_res["Base"]

            # Racial traits (virtue/sin)
            virtue = getattr(race_instance, "virtue", None)
            sin = getattr(race_instance, "sin", None)
            if virtue is not None:
                race_info["virtue"] = {
                    "name": getattr(virtue, "name", ""),
                    "description": getattr(virtue, "description", ""),
                }
            if sin is not None:
                race_info["sin"] = {
                    "name": getattr(sin, "name", ""),
                    "description": getattr(sin, "description", ""),
                }

            self.race_data[race_name] = race_info

    def configure(self, races_dict, flush_events=False, require_key_release=False):
        """Build a native selector for the shared runtime."""
        self.set_races(races_dict)
        return selection_screen(
            self,
            lambda: self.draw_all(do_flip=False),
            count=lambda: len(self.races),
            index_name="current_selection",
            rows=self.option_rects,
            select=lambda index: self.races[index],
            layout=self.calculate_window_rects,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )

    def navigate(self, races_dict, flush_events=False, require_key_release=False):
        """Run selection from a caller outside the shared stack."""
        state = self.configure(races_dict, flush_events, require_key_release)
        return run_screen(state) if self.races else None
