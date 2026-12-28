"""
Load Game screen for Pygame GUI - matches the shop layout with character details.
"""

import pygame

from src.core.save_system import SaveManager
from src.ui_common.input import UiCommand
from src.ui_pygame.assets.portrait_manager import PortraitManager
from src.ui_pygame.screen_runtime import ScreenInput, ScreenRuntime, ScreenTransition

from .confirmation_popup import ConfirmationPopup
from .input_guards import (
    prepare_runtime_input,
    release_guard_allows_input,
    runtime_input_armed,
)
from .menu_layout import menu_unit, touch_target_height
from .mouse_helpers import hit_index


class LoadGameScreen:
    """
    Load game screen that displays save file information in a two-panel layout.
    Left panel: Character details (name, race, class, level, stats, etc.)
    Right panel: List of save files
    """

    def __init__(self, presenter):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height

        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GOLD = (218, 165, 32)
        self.GRAY = (128, 128, 128)
        self.BORDER_COLOR = (200, 200, 200)
        self.HIGHLIGHT_BG = (60, 60, 80)

        # Fonts
        self.title_font = presenter.title_font
        self.large_font = getattr(presenter, "large_font", presenter.normal_font)
        self.normal_font = presenter.normal_font
        self.small_font = presenter.small_font

        # State
        self.current_selection = 0
        self.scroll_offset = 0
        self.save_files = []
        self.save_data = []
        try:
            self.portrait_manager = PortraitManager()
        except Exception:
            self.portrait_manager = None

        # Calculate window positions (left for character info, right for file list)
        self.calculate_window_rects()
        self._pending_delete = None
        self._next_transition = None
        self.selected_file = None

    def calculate_window_rects(self):
        """Calculate the rectangles for each UI section."""
        # Top header
        header_height = self.height // 12
        self.header_rect = pygame.Rect(0, 0, self.width, header_height)

        # Left panel: Character information
        left_width = self.width // 2
        left_height = self.height - header_height
        self.char_info_rect = pygame.Rect(0, header_height, left_width, left_height)

        # Right panel: Save file list
        right_width = self.width // 2
        right_height = self.height - header_height
        self.file_list_rect = pygame.Rect(left_width, header_height, right_width, right_height)

    def draw_header(self):
        """Draw the header with title."""
        pygame.draw.rect(self.screen, self.BLACK, self.header_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.header_rect, 2)

        title = self.normal_font.render("Choose the character to load", True, self.GOLD)
        title_rect = title.get_rect(centerx=self.width // 2, centery=self.header_rect.centery)
        self.screen.blit(title, title_rect)

    def draw_char_info(self):
        """Draw the selected save in the Character Menu's portrait-and-summary style."""
        pygame.draw.rect(self.screen, self.BLACK, self.char_info_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.char_info_rect, 2)

        if not self.save_data or self.current_selection >= len(self.save_data):
            return

        info = self.save_data[self.current_selection]

        padding = menu_unit(self.presenter, 20)
        title_y = self.char_info_rect.top + menu_unit(self.presenter, 14)
        title = self.normal_font.render("Character", True, self.GOLD)
        self.screen.blit(title, (self.char_info_rect.left + padding, title_y))

        content_top = title_y + self.normal_font.get_height() + menu_unit(self.presenter, 16)
        content_left = self.char_info_rect.left + padding
        content_width = self.char_info_rect.width - 2 * padding
        max_width = min(menu_unit(self.presenter, 225), content_width * 2 // 5)
        details_x = content_left
        portrait = self._portrait_for_save_info(info)
        if portrait is not None:
            src_w, src_h = portrait.get_size()
            max_height = min(
                menu_unit(self.presenter, 400), self.char_info_rect.bottom - content_top - padding
            )
            scale = min(max_width / src_w, max_height / src_h)
            size = (max(1, int(src_w * scale)), max(1, int(src_h * scale)))
            portrait_rect = pygame.Rect((content_left, content_top), size)
            fitted = pygame.transform.smoothscale(portrait, size)
            self.screen.blit(fitted, portrait_rect)
            pygame.draw.rect(self.screen, self.BORDER_COLOR, portrait_rect, 2)
            details_x = portrait_rect.right + menu_unit(self.presenter, 18)

        details_width = self.char_info_rect.right - padding - details_x
        y = content_top
        name_text = self.large_font.render(info["name"], True, self.GOLD)
        self.screen.blit(name_text, (details_x, y))
        y += self.large_font.get_height() + 12

        summary_rows = [
            ("LEVEL", info["level"]),
            ("RACE", info["race"]),
            ("CLASS", info["class"]),
            ("SEX", info.get("sex", "Unknown")),
            ("EXPERIENCE", f"{info.get('experience', 0):,} XP"),
            ("GOLD", f"{info.get('gold', 0):,}G"),
        ]
        if info.get("location"):
            summary_rows.append(("LOCATION", info["location"]))
        y = self._draw_preview_rows(summary_rows, details_x, y, details_width)

        if info.get("stats"):
            y += 10
            section = self.normal_font.render("Core Attributes", True, self.GOLD)
            self.screen.blit(section, (details_x, y))
            y += self.normal_font.get_height() + 6
            stat_rows = list(info["stats"].items())
            y = self._draw_preview_grid(stat_rows, details_x, y, details_width)

        detail_rows = [
            *info.get("vitals", {}).items(),
            *info.get("combat_stats", {}).items(),
        ]
        if detail_rows:
            y += 10
            section = self.normal_font.render("Combat", True, self.GOLD)
            self.screen.blit(section, (details_x, y))
            y += self.normal_font.get_height() + 6
            self._draw_preview_grid(detail_rows, details_x, y, details_width)

    def _draw_preview_rows(self, rows, x, y, width):
        """Draw right-aligned value rows for the save preview."""
        for label, value in rows:
            label_text = self.small_font.render(f"{label}:", True, self.GRAY)
            value_text = self.small_font.render(str(value), True, self.WHITE)
            self.screen.blit(label_text, (x, y))
            value_x = max(x, x + width - value_text.get_width())
            self.screen.blit(value_text, (value_x, y))
            y += self.small_font.get_height() + 4
        return y

    def _draw_preview_grid(self, rows, x, y, width):
        """Draw compact preview rows, collapsing to one column on narrow screens."""
        column_count = 2 if width >= 400 else 1
        column_width = max(1, width // column_count)
        for index in range(0, len(rows), column_count):
            for column, (label, value) in enumerate(rows[index : index + column_count]):
                text = self.small_font.render(f"{label}: {value}", True, self.WHITE)
                self.screen.blit(text, (x + (column * column_width), y))
            y += self.small_font.get_height() + 4
        return y

    def _portrait_for_save_info(self, info):
        """Return a save preview portrait, falling back silently when unavailable."""
        if not info.get("loadable", True) or self.portrait_manager is None:
            return None
        try:
            return self.portrait_manager.get_portrait(
                info.get("race", "Human"),
                info.get("sex", "Male"),
                class_name=info.get("class"),
                variant=info.get("portrait_variant", 0),
            )
        except Exception:
            return None

    def draw_file_list(self):
        """Draw the save file list panel."""
        pygame.draw.rect(self.screen, self.BLACK, self.file_list_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.file_list_rect, 2)

        if not self.save_data:
            no_saves = self.normal_font.render("No save files found", True, self.GRAY)
            no_saves_rect = no_saves.get_rect(
                centerx=self.file_list_rect.centerx, centery=self.file_list_rect.centery
            )
            self.screen.blit(no_saves, no_saves_rect)
            return

        # Draw list header
        x = self.file_list_rect.left + 10
        y = self.file_list_rect.top + 10
        line_height = touch_target_height(self.presenter)

        header = self.small_font.render("Save Files", True, self.GOLD)
        self.screen.blit(header, (x, y))
        y += line_height

        hint = self.small_font.render("DEL/BACKSPACE: Delete selected save", True, self.GRAY)
        hint_rect = hint.get_rect(
            centerx=self.file_list_rect.centerx,
            bottom=self.file_list_rect.bottom - 64,
        )
        self.screen.blit(hint, hint_rect)

        self.ensure_selection_visible()
        if self.scroll_offset > 0:
            up_text = self.small_font.render("^", True, self.GRAY)
            up_rect = up_text.get_rect(
                centerx=self.file_list_rect.centerx, top=self.file_list_rect.top + 32
            )
            self.screen.blit(up_text, up_rect)
        if self.scroll_offset + self.max_visible_saves() < len(self.save_data):
            down_text = self.small_font.render("v", True, self.GRAY)
            down_rect = down_text.get_rect(
                centerx=self.file_list_rect.centerx, bottom=hint_rect.top - 8
            )
            self.screen.blit(down_text, down_rect)

        # Draw file list
        for visible_index, data in enumerate(self.visible_save_data()):
            data_index = self.scroll_offset + visible_index
            highlight_rect = self.save_row_rects()[visible_index]
            y = highlight_rect.top + 2

            # Highlight selected
            if data_index == self.current_selection:
                pygame.draw.rect(self.screen, self.HIGHLIGHT_BG, highlight_rect)
                pygame.draw.rect(self.screen, self.GOLD, highlight_rect, 1)
                color = self.GOLD
            else:
                color = self.WHITE

            # Display file name with level
            file_text = self.small_font.render(f"{data['name']} (Lvl {data['level']})", True, color)
            self.screen.blit(file_text, (x, y))

    def max_visible_saves(self) -> int:
        """Return the number of save rows rendered in the current panel."""
        row_height = touch_target_height(self.presenter)
        header_height = row_height + menu_unit(self.presenter, 20)
        footer_height = max(96, menu_unit(self.presenter, 96))
        return max(1, (self.file_list_rect.height - header_height - footer_height) // row_height)

    def max_scroll_offset(self) -> int:
        """Return the highest valid save-list scroll offset."""
        return max(0, len(self.save_data) - self.max_visible_saves())

    def visible_save_data(self) -> list[dict]:
        """Return the save rows currently visible in the file list."""
        end = self.scroll_offset + self.max_visible_saves()
        return self.save_data[self.scroll_offset : end]

    def ensure_selection_visible(self) -> None:
        """Clamp scroll state and keep the selected save inside the visible window."""
        if not self.save_data:
            self.current_selection = 0
            self.scroll_offset = 0
            return
        self.current_selection = max(0, min(self.current_selection, len(self.save_data) - 1))
        if self.current_selection < self.scroll_offset:
            self.scroll_offset = self.current_selection
        visible_count = self.max_visible_saves()
        if self.current_selection >= self.scroll_offset + visible_count:
            self.scroll_offset = self.current_selection - visible_count + 1
        self.scroll_offset = max(0, min(self.scroll_offset, self.max_scroll_offset()))

    def scroll_file_list(self, delta: int) -> None:
        """Scroll the save list and keep selection inside the resulting visible page."""
        if not self.save_data:
            self.scroll_offset = 0
            self.current_selection = 0
            return
        self.scroll_offset = max(0, min(self.scroll_offset + int(delta), self.max_scroll_offset()))
        self.current_selection = min(
            self.scroll_offset + self.max_visible_saves() - 1,
            max(self.scroll_offset, self.current_selection),
        )

    def save_row_rects(self) -> list[pygame.Rect]:
        """Return clickable rectangles for visible save rows."""
        line_height = touch_target_height(self.presenter)
        rects = []
        for i, _data in enumerate(self.visible_save_data()):
            y = (
                self.file_list_rect.top
                + line_height
                + menu_unit(self.presenter, 10)
                + i * line_height
            )
            rects.append(
                pygame.Rect(
                    self.file_list_rect.left + 5,
                    y - 2,
                    self.file_list_rect.width - 10,
                    max(48, line_height - menu_unit(self.presenter, 4)),
                )
            )
        return rects

    def draw_all(self):
        """Draw all UI elements."""
        self._sync_display()
        self.screen.fill(self.BLACK)
        self.draw_header()
        self.draw_char_info()
        self.draw_file_list()
        self.draw_controls()

    def load_save_files(self, save_files):
        """
        Load save file data.

        Args:
            save_files: List of save file paths
        """
        self.save_files = save_files
        self.save_data = []
        self.current_selection = 0
        self.scroll_offset = 0

        for save_file in save_files:
            try:
                metadata = SaveManager.describe_save_file(save_file, include_preview=True)
                if (
                    not metadata["valid"]
                    or not metadata["extension_matches_expected"]
                    or not metadata["is_file"]
                ):
                    self.save_data.append(
                        {
                            "name": "Invalid save",
                            "race": "?",
                            "sex": "?",
                            "class": "?",
                            "level": "?",
                            "file": save_file,
                            "loadable": False,
                        }
                    )
                    continue
                if metadata["empty"]:
                    self.save_data.append(
                        {
                            "name": "Corrupted save",
                            "race": "?",
                            "sex": "?",
                            "class": "?",
                            "level": "?",
                            "file": save_file,
                            "loadable": False,
                        }
                    )
                    continue
                if not metadata.get("loadable", True):
                    raw_status = metadata.get("compatibility_status", "")
                    compatibility_status = str(getattr(raw_status, "value", raw_status))
                    incompatible = compatibility_status.endswith(
                        ("pre_foundation", "unsupported_version")
                    )
                    self.save_data.append(
                        {
                            "name": "Incompatible save" if incompatible else "Corrupted save",
                            "race": "?",
                            "sex": "?",
                            "class": "?",
                            "level": "?",
                            "file": save_file,
                            "loadable": False,
                            "status_message": metadata.get(
                                "status_message", "This save cannot be loaded."
                            ),
                        }
                    )
                    continue

                player_char = metadata.get("preview_player")
                if player_char:
                    # Extract character information
                    char_data = {
                        "name": getattr(player_char, "name", "Unknown").title(),
                        "race": getattr(getattr(player_char, "race", None), "name", "Unknown"),
                        "sex": getattr(player_char, "sex", "Unknown"),
                        "class": getattr(getattr(player_char, "cls", None), "name", "Unknown"),
                        "level": (
                            getattr(player_char.level, "level", 1)
                            if hasattr(player_char, "level")
                            else 1
                        ),
                        "experience": (
                            getattr(player_char.level, "exp", 0)
                            if hasattr(player_char, "level")
                            else 0
                        ),
                        "gold": getattr(player_char, "gold", 0),
                        "portrait_variant": getattr(player_char, "portrait_variant", 0),
                        "file": save_file,
                        "loadable": True,
                    }

                    location_z = getattr(player_char, "location_z", 0)
                    char_data["location"] = (
                        "Town" if location_z == 0 else f"Dungeon Level {location_z}"
                    )
                    health = getattr(player_char, "health", None)
                    mana = getattr(player_char, "mana", None)
                    if health is not None or mana is not None:
                        char_data["vitals"] = {
                            "HP": f"{getattr(health, 'current', 0)}/{getattr(health, 'max', 0)}",
                            "MP": f"{getattr(mana, 'current', 0)}/{getattr(mana, 'max', 0)}",
                        }
                    combat = getattr(player_char, "combat", None)
                    if combat is not None:
                        char_data["combat_stats"] = {
                            "Attack": getattr(combat, "attack", 0),
                            "Defense": getattr(combat, "defense", 0),
                            "Magic": getattr(combat, "magic", 0),
                            "Magic Def": getattr(combat, "magic_def", 0),
                        }

                    # Try to get stats
                    if hasattr(player_char, "stats"):
                        stats = getattr(player_char, "stats", None)
                        if stats:
                            char_data["stats"] = {
                                "STR": getattr(stats, "strength", 0),
                                "INT": getattr(stats, "intel", 0),
                                "WIS": getattr(stats, "wisdom", 0),
                                "CON": getattr(stats, "con", 0),
                                "CHA": getattr(stats, "charisma", 0),
                                "DEX": getattr(stats, "dex", 0),
                            }

                    self.save_data.append(char_data)
                else:
                    # Corrupted save
                    self.save_data.append(
                        {
                            "name": "Corrupted save",
                            "race": "?",
                            "sex": "?",
                            "class": "?",
                            "level": "?",
                            "file": save_file,
                            "loadable": False,
                        }
                    )
            except Exception:
                # Error loading save
                self.save_data.append(
                    {
                        "name": "Error loading",
                        "race": "?",
                        "sex": "?",
                        "class": "?",
                        "level": "?",
                        "file": save_file,
                        "loadable": False,
                    }
                )

    def control_rects(self):
        """Return persistent back, delete, load, and paging touch targets."""
        left = self.file_list_rect.left + 8
        width = (self.file_list_rect.width - 32) // 3
        controls = {
            command: pygame.Rect(left + index * (width + 8), self.height - 56, width, 48)
            for index, command in enumerate((UiCommand.CANCEL, UiCommand.DELETE, UiCommand.CONFIRM))
        }
        controls[UiCommand.PAGE_PREVIOUS] = pygame.Rect(
            self.width - 112, self.header_rect.bottom + 4, 48, 48
        )
        controls[UiCommand.PAGE_NEXT] = pygame.Rect(
            self.width - 56, self.header_rect.bottom + 4, 48, 48
        )
        return controls

    def draw_controls(self):
        """Keep cancellation and destructive-action confirmation accessible by pointer."""
        labels = {
            UiCommand.CANCEL: "Back",
            UiCommand.DELETE: "Delete",
            UiCommand.CONFIRM: "Load",
            UiCommand.PAGE_PREVIOUS: "<",
            UiCommand.PAGE_NEXT: ">",
        }
        for command, rect in self.control_rects().items():
            pygame.draw.rect(self.screen, self.BORDER_COLOR, rect, 1)
            label = self.small_font.render(labels[command], True, self.WHITE)
            self.screen.blit(label, label.get_rect(center=rect.center))

    def _sync_display(self):
        self.screen = self.presenter.screen
        self.width, self.height = self.presenter.width, self.presenter.height
        self.title_font = self.presenter.title_font
        self.large_font = getattr(self.presenter, "large_font", self.presenter.normal_font)
        self.normal_font, self.small_font = self.presenter.normal_font, self.presenter.small_font
        self.calculate_window_rects()
        self.ensure_selection_visible()

    def configure(self, save_files, *, flush_events=False, require_key_release=False):
        """Prepare the load selector for a standalone runtime or an existing stack."""
        self.load_save_files(save_files)
        self._flush_events = flush_events
        self._require_key_release = require_key_release
        self._pending_delete = None
        self._next_transition = None
        self.selected_file = None
        return self

    def enter(self):
        """Guard the input that opened the selector."""
        self._sync_display()
        self._input_armed = prepare_runtime_input(
            flush_events=self._flush_events,
            require_key_release=self._require_key_release,
        )

    def _notice(self, message):
        return ScreenTransition.push(
            ConfirmationPopup(
                self.presenter,
                message,
                show_buttons=False,
            ).configure(
                background_draw_func=self.draw_all, flush_events=True, require_key_release=True
            )
        )

    def handle_input(self, event: ScreenInput):
        """Navigate saves and push child modals without starting nested event loops."""
        self._sync_display()
        self._input_armed = runtime_input_armed(
            event,
            require_key_release=self._require_key_release,
            input_armed=self._input_armed,
        )
        if not self._input_armed:
            return None
        command = event.command if event.pressed else None
        if event.scroll:
            self.scroll_file_list(-event.scroll)
            return None
        if event.pointer is not None:
            hovered = hit_index(self.save_row_rects(), event.pointer)
            if hovered is not None and event.pressed is not False:
                self.current_selection = self.scroll_offset + hovered
                if event.pressed and event.button == 1:
                    command = UiCommand.CONFIRM
            if event.pressed and event.button == 1:
                for control, rect in self.control_rects().items():
                    if rect.collidepoint(event.pointer):
                        command = control
                        break
        if command is UiCommand.CANCEL:
            return ScreenTransition.pop(None)
        if not self.save_data:
            return None
        if command is UiCommand.NAVIGATE_UP:
            self.current_selection = (self.current_selection - 1) % len(self.save_data)
        elif command is UiCommand.NAVIGATE_DOWN:
            self.current_selection = (self.current_selection + 1) % len(self.save_data)
        elif command is UiCommand.PAGE_PREVIOUS:
            self.current_selection = max(0, self.current_selection - self.max_visible_saves())
        elif command is UiCommand.PAGE_NEXT:
            self.current_selection = min(
                len(self.save_data) - 1, self.current_selection + self.max_visible_saves()
            )
        elif command is UiCommand.CONFIRM:
            selected = self.save_data[self.current_selection]
            if selected.get("loadable", True):
                self.selected_file = selected["file"]
                return ScreenTransition.pop(self.selected_file)
            return self._notice(
                selected.get(
                    "status_message",
                    f"{selected['file']} cannot be loaded.\n\nUse DEL/BACKSPACE to delete it.",
                )
            )
        elif command is UiCommand.DELETE:
            self._pending_delete = self.save_data[self.current_selection]["file"]
            return ScreenTransition.push(
                ConfirmationPopup(
                    self.presenter,
                    f"Delete {self._pending_delete}? This cannot be undone.",
                ).configure(
                    background_draw_func=self.draw_all, flush_events=True, require_key_release=True
                )
            )
        self.ensure_selection_visible()
        return None

    def update(self, elapsed_seconds):
        """Finish deferred modal work and arm after held input is released."""
        self._input_armed = release_guard_allows_input(
            self._require_key_release,
            self._input_armed,
        )
        if self._next_transition is not None:
            transition, self._next_transition = self._next_transition, None
            return transition
        if not self.save_data:
            return ScreenTransition.pop(None)
        return None

    def render(self, surface):
        """Draw at the current display size; the runtime presents the frame."""
        self._sync_display()
        self.screen = surface
        self.draw_all()

    def resume(self, result=None):
        """Apply a confirmed deletion once, or preserve the selection on cancellation."""
        save_file, self._pending_delete = self._pending_delete, None
        if save_file is not None and result is True:
            if SaveManager.delete_save(save_file):
                self.save_data = [entry for entry in self.save_data if entry["file"] != save_file]
                self.save_files = [name for name in self.save_files if name != save_file]
            else:
                self._next_transition = self._notice(f"Could not delete {save_file}.")
        self._require_key_release = True
        self._input_armed = prepare_runtime_input(require_key_release=True)
        self._sync_display()

    def exit(self):
        """Release selector-local modal state."""
        self._pending_delete = None

    def navigate(self, save_files, flush_events=False, require_key_release=False):
        """Run a standalone runtime for legacy callers and return a save or cancellation."""
        self.configure(
            save_files, flush_events=flush_events, require_key_release=require_key_release
        )
        if not self.save_data:
            return None
        runtime = ScreenRuntime(
            self.presenter.screen, self, frames_per_second=30, presenter=self.presenter
        )
        runtime.run()
        if runtime.quit_requested:
            pygame.quit()
            raise SystemExit
        return self.selected_file
