"""
Character creation screen for class selection.
"""

import pygame

from .creation_theme import draw_creation_background, draw_creation_details, draw_creation_panel
from .menu_layout import menu_unit, touch_target_height
from .shared_flow import run_screen, selection_screen

# Mapping of base classes to their available first-tier promotions
# This defines the class progression paths
PROMOTION_PATHS = {
    "Warrior": ["Weapon Master", "Paladin", "Lancer", "Sentinel"],
    "Mage": ["Sorcerer", "Warlock", "Spellblade", "Conjurer"],
    "Footpad": ["Thief", "Inquisitor", "Assassin", "Spell Stealer"],
    "Healer": ["Cleric", "Priest", "Monk", "Bard"],
    "Pathfinder": ["Druid", "Diviner", "Shaman", "Ranger"],
}


class ClassSelectionScreen:
    """
    Class selection screen with class details and filtered list.
    Left panel: Class information (description, stats, equipment restrictions, promotions)
    Right panel: List of available classes for the selected race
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
        self.available_classes = []
        self.class_data = {}
        self.race_name = ""
        self.race_instance = None

        # Calculate window positions
        self.calculate_window_rects()

    def option_rects(self, options: list[str] | None = None) -> list[pygame.Rect]:
        """Return clickable rectangles for visible class rows."""
        options = options if options is not None else self.available_classes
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

        # Left panel: Class details
        left_width = self.width // 2
        left_height = self.height - header_height
        self.details_rect = pygame.Rect(0, header_height, left_width, left_height)

        # Right panel: Class list
        right_width = self.width // 2
        right_height = self.height - header_height
        self.list_rect = pygame.Rect(left_width, header_height, right_width, right_height)

    def draw_header(self):
        """Draw the header with title."""
        draw_creation_panel(
            self.screen, self.header_rect, self.BORDER_COLOR, self.background_draw_func
        )

        title = self.normal_font.render(
            f"Select the class for your {self.race_name} character", True, self.GOLD
        )
        title_rect = title.get_rect(centerx=self.width // 2, centery=self.header_rect.centery)
        self.screen.blit(title, title_rect)

    def draw_class_details(self):
        """Draw the detailed class information panel."""
        draw_creation_panel(
            self.screen, self.details_rect, self.BORDER_COLOR, self.background_draw_func
        )

        if not self.available_classes or self.current_selection >= len(self.available_classes):
            return

        class_name = self.available_classes[self.current_selection]
        class_info = self.class_data[class_name]

        draw_creation_details(
            self.presenter,
            self.details_rect,
            class_name,
            class_info.get("description", ""),
            [
                (
                    "Starting Stats",
                    [
                        (key.replace("_", " ").title(), f"{stat['base']}({stat['bonus']:+})")
                        for key, stat in class_info.get("stats", {}).items()
                    ],
                ),
                (
                    "Equipment Restrictions",
                    [
                        f"{slot.capitalize()}: {', '.join(types)}"
                        for slot, types in class_info.get("equipment_restrictions", {}).items()
                        if types
                    ],
                ),
                (
                    "Available Promotions",
                    ([", ".join(class_info["promotions"])] if class_info.get("promotions") else []),
                ),
            ],
        )

    def draw_class_list(self):
        """Draw the class list panel."""
        draw_creation_panel(
            self.screen, self.list_rect, self.BORDER_COLOR, self.background_draw_func
        )

        if not self.available_classes:
            no_classes = self.normal_font.render("No classes available", True, self.GRAY)
            no_classes_rect = no_classes.get_rect(
                centerx=self.list_rect.centerx, centery=self.list_rect.centery
            )
            self.screen.blit(no_classes, no_classes_rect)
            return

        # Draw class list
        x = self.list_rect.left + menu_unit(self.presenter, 20)

        max_visible = 10
        option_rects = self.option_rects()
        for i, class_name in enumerate(self.available_classes[:max_visible]):
            y = option_rects[i].centery

            # Highlight selected
            if i == self.current_selection:
                highlight_rect = option_rects[i]
                pygame.draw.rect(self.screen, self.HIGHLIGHT_BG, highlight_rect)
                pygame.draw.rect(self.screen, self.GOLD, highlight_rect, 1)
                color = self.GOLD
            else:
                color = self.WHITE

            text = self.normal_font.render(class_name, True, color)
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
        self.draw_class_details()
        self.draw_class_list()
        if do_flip:
            pygame.display.flip()

    def set_classes(self, race_name, race_instance, classes_dict):
        """
        Set available classes for the selected race.

        Args:
            race_name: Name of the selected race
            race_instance: Instance of the race class
            classes_dict: Dictionary of class_name -> class_info
        """
        self.race_name = race_name
        self.race_instance = race_instance
        self.available_classes = []
        self.class_data = {}
        self.current_selection = 0

        # Get available classes for this race from cls_res['Base']
        available_for_race = []
        if hasattr(race_instance, "cls_res"):
            available_for_race = race_instance.cls_res.get("Base", [])

        for class_name, class_info_dict in classes_dict.items():
            # Check if this class is available for this race
            if available_for_race and class_name not in available_for_race:
                continue

            self.available_classes.append(class_name)

            # Extract class information
            class_obj = class_info_dict.get("class")
            if not class_obj:
                continue

            class_instance = class_obj()
            class_detail = {
                "name": class_name,
            }

            # Get description
            if hasattr(class_instance, "description"):
                class_detail["description"] = class_instance.description

            # Get stats with bonuses
            class_detail["stats"] = {
                "strength": {
                    "base": getattr(race_instance, "strength", 10)
                    + getattr(class_instance, "str_plus", 0),
                    "bonus": getattr(class_instance, "str_plus", 0),
                },
                "intelligence": {
                    "base": getattr(race_instance, "intel", 10)
                    + getattr(class_instance, "int_plus", 0),
                    "bonus": getattr(class_instance, "int_plus", 0),
                },
                "wisdom": {
                    "base": getattr(race_instance, "wisdom", 10)
                    + getattr(class_instance, "wis_plus", 0),
                    "bonus": getattr(class_instance, "wis_plus", 0),
                },
                "constitution": {
                    "base": getattr(race_instance, "con", 10)
                    + getattr(class_instance, "con_plus", 0),
                    "bonus": getattr(class_instance, "con_plus", 0),
                },
                "charisma": {
                    "base": getattr(race_instance, "charisma", 10)
                    + getattr(class_instance, "cha_plus", 0),
                    "bonus": getattr(class_instance, "cha_plus", 0),
                },
                "dexterity": {
                    "base": getattr(race_instance, "dex", 10)
                    + getattr(class_instance, "dex_plus", 0),
                    "bonus": getattr(class_instance, "dex_plus", 0),
                },
                "health": {
                    "base": (
                        getattr(race_instance, "con", 10) + getattr(class_instance, "con_plus", 0)
                    )
                    * 2,
                    "bonus": getattr(class_instance, "con_plus", 0) * 2,
                },
                "mana": {
                    "base": (
                        getattr(race_instance, "intel", 10) + getattr(class_instance, "int_plus", 0)
                    )
                    * 2,
                    "bonus": getattr(class_instance, "int_plus", 0) * 2,
                },
                "attack": {
                    "base": getattr(race_instance, "base_attack", 1)
                    + getattr(class_instance, "att_plus", 0),
                    "bonus": getattr(class_instance, "att_plus", 0),
                },
                "defense": {
                    "base": getattr(race_instance, "base_defense", 1)
                    + getattr(class_instance, "def_plus", 0),
                    "bonus": getattr(class_instance, "def_plus", 0),
                },
                "magic": {
                    "base": getattr(race_instance, "base_magic", 1)
                    + getattr(class_instance, "magic_plus", 0),
                    "bonus": getattr(class_instance, "magic_plus", 0),
                },
                "magic_defense": {
                    "base": getattr(race_instance, "base_magic_def", 1)
                    + getattr(class_instance, "magic_def_plus", 0),
                    "bonus": getattr(class_instance, "magic_def_plus", 0),
                },
            }

            # Get equipment restrictions
            class_detail["equipment_restrictions"] = {}
            if hasattr(class_instance, "restrictions"):
                class_detail["equipment_restrictions"] = class_instance.restrictions

            # Get available promotions from PROMOTION_PATHS, filtered by what this race has
            class_detail["promotions"] = []
            if class_name in PROMOTION_PATHS:
                # Get promotions available for this base class
                base_promotions = PROMOTION_PATHS[class_name]
                # Filter to only those available for this race
                available_first_tier = race_instance.cls_res.get("First", [])
                class_detail["promotions"] = [
                    p for p in base_promotions if p in available_first_tier
                ]

            self.class_data[class_name] = class_detail

    def configure(
        self, race_name, race_instance, classes_dict, flush_events=False, require_key_release=False
    ):
        """Build a native selector for the shared runtime."""
        self.set_classes(race_name, race_instance, classes_dict)
        return selection_screen(
            self,
            lambda: self.draw_all(do_flip=False),
            count=lambda: len(self.available_classes),
            index_name="current_selection",
            rows=self.option_rects,
            select=lambda index: self.available_classes[index],
            layout=self.calculate_window_rects,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )

    def navigate(
        self, race_name, race_instance, classes_dict, flush_events=False, require_key_release=False
    ):
        """Run selection from a caller outside the shared stack."""
        state = self.configure(
            race_name, race_instance, classes_dict, flush_events, require_key_release
        )
        return run_screen(state) if self.available_classes else None
