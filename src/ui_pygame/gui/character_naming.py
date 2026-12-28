"""Visual character naming screen for the Pygame creation flow."""

from __future__ import annotations

import random
from pathlib import Path

import pygame

from src.ui_common.input import UiCommand
from src.ui_common.text import wrap_text_to_width
from src.ui_pygame.assets.portrait_manager import PORTRAIT_ROOT, PortraitManager

from .confirmation_popup import ConfirmationPopup
from .creation_theme import draw_creation_background, draw_creation_panel
from .menu_layout import menu_unit
from .shared_flow import SharedScreen, run_screen
from .town_base import TownColors

PORTRAIT_DIR = PORTRAIT_ROOT
MAX_NAME_LENGTH = 20
SEX_OPTIONS = ("Male", "Female")


class CharacterNamingScreen:
    """Name-entry screen that previews the selected character identity."""

    def __init__(
        self,
        presenter,
        race_name: str,
        class_name: str,
        sex: str = "Male",
        background_draw_func=None,
    ):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height
        self.race_name = race_name
        self.class_name = class_name
        self.sex = self.normalized_sex(sex)
        self.colors = TownColors
        self.title_font = presenter.title_font
        self.large_font = presenter.large_font
        self.normal_font = presenter.normal_font
        self.small_font = presenter.small_font
        self.background_draw_func = background_draw_func
        self.text = ""
        self.portrait_manager = PortraitManager()
        self.portrait_variant_count = self.portrait_manager.variant_count()
        self.selected_portrait_variant = random.randrange(self.portrait_variant_count)
        self.portrait = self.load_portrait()
        self._fitted_portrait: pygame.Surface | None = None
        self.previous_portrait_rect: pygame.Rect | None = None
        self.next_portrait_rect: pygame.Rect | None = None
        self.sex_button_rects: dict[str, pygame.Rect] = {}
        self.calculate_rects()

    @staticmethod
    def normalized_sex(sex: str) -> str:
        normalized = str(sex or "Male").strip().lower()
        return "Female" if normalized == "female" else "Male"

    @staticmethod
    def portrait_filename(race_name: str, sex: str) -> str:
        race_key = PortraitManager.normalize_key(race_name, "human")
        return f"{race_key}_base_portraits.png"

    @property
    def portrait_path(self) -> Path:
        return PORTRAIT_DIR / self.portrait_filename(self.race_name, self.sex)

    def load_portrait(self) -> pygame.Surface:
        return self.portrait_manager.get_portrait(
            self.race_name,
            self.sex,
            variant=self.selected_portrait_variant,
        )

    def cycle_portrait(self, delta: int) -> None:
        if self.portrait_variant_count <= 1:
            return
        self.selected_portrait_variant = (
            self.selected_portrait_variant + delta
        ) % self.portrait_variant_count
        self.portrait = self.load_portrait()
        self._fitted_portrait = None

    def select_sex(self, sex: str) -> None:
        selected = self.normalized_sex(sex)
        if selected == self.sex:
            return
        self.sex = selected
        self.portrait = self.load_portrait()
        self._fitted_portrait = None

    def calculate_rects(self) -> None:
        header_height = self.height // 12
        self.header_rect = pygame.Rect(0, 0, self.width, header_height)

        margin = menu_unit(self.presenter, 28)
        gap = menu_unit(self.presenter, 20)
        content_top = self.header_rect.bottom
        content_height = self.height - content_top
        panel_width = (self.width - margin * 2 - gap) // 2
        panel_height = content_height - margin * 2
        self.preview_rect = pygame.Rect(margin, content_top + margin, panel_width, panel_height)
        self.name_rect = pygame.Rect(
            self.preview_rect.right + gap, content_top + margin, panel_width, panel_height
        )

    def draw_header(self) -> None:
        draw_creation_panel(
            self.screen,
            self.header_rect,
            self.colors.BORDER_COLOR,
            self.background_draw_func,
        )
        title = self.normal_font.render("Name your character", True, self.colors.GOLD)
        title_rect = title.get_rect(centerx=self.width // 2, centery=self.header_rect.centery)
        self.screen.blit(title, title_rect)

    def portrait_preview_rect(self) -> pygame.Rect:
        source_width, source_height = (225, 400)
        if self.portrait is not None:
            source_width, source_height = self.portrait.get_size()

        max_width = max(1, self.preview_rect.width - 2 * menu_unit(self.presenter, 70))
        reserved = (
            menu_unit(self.presenter, 120)
            + self.small_font.get_height()
            + 3 * self.normal_font.get_height()
        )
        max_height = max(
            1, min(menu_unit(self.presenter, 440), self.preview_rect.height - reserved)
        )
        scale = min(max_width / source_width, max_height / source_height)
        portrait_width = max(1, int(source_width * scale))
        portrait_height = max(1, int(source_height * scale))
        portrait_rect = pygame.Rect(0, 0, portrait_width, portrait_height)
        portrait_rect.centerx = self.preview_rect.centerx
        portrait_rect.top = self.preview_rect.top + menu_unit(self.presenter, 20)
        return portrait_rect

    def draw_preview(self) -> None:
        draw_creation_panel(
            self.screen,
            self.preview_rect,
            self.colors.BORDER_COLOR,
            self.background_draw_func,
        )

        portrait_rect = self.portrait_preview_rect()
        pygame.draw.rect(self.screen, self.colors.DARK_GRAY, portrait_rect)
        pygame.draw.rect(self.screen, self.colors.BORDER_COLOR, portrait_rect, 2)

        if self.portrait is not None:
            if (
                self._fitted_portrait is None
                or self._fitted_portrait.get_size() != portrait_rect.size
            ):
                self._fitted_portrait = pygame.transform.smoothscale(
                    self.portrait, portrait_rect.size
                )
            self.screen.blit(self._fitted_portrait, portrait_rect)
            pygame.draw.rect(self.screen, self.colors.BORDER_COLOR, portrait_rect, 2)
        else:
            placeholder = self.small_font.render("Portrait", True, self.colors.GRAY)
            placeholder_rect = placeholder.get_rect(center=portrait_rect.center)
            self.screen.blit(placeholder, placeholder_rect)

        controls_bottom = self.draw_portrait_controls(portrait_rect)
        sex_bottom = self.draw_sex_buttons(controls_bottom)

        details = (
            ("Race", self.race_name),
            ("Class", self.class_name),
        )
        y = sex_bottom + menu_unit(self.presenter, 16)
        padding = menu_unit(self.presenter, 24)
        label_x = self.preview_rect.left + padding
        value_x = self.preview_rect.right - padding
        for label, value in details:
            label_text = self.normal_font.render(label, True, self.colors.GRAY)
            value_text = self.normal_font.render(value, True, self.colors.WHITE)
            self.screen.blit(label_text, (label_x, y))
            value_rect = value_text.get_rect(right=value_x, top=y)
            self.screen.blit(value_text, value_rect)
            y += self.normal_font.get_height() + menu_unit(self.presenter, 8)

    def draw_portrait_controls(self, portrait_rect: pygame.Rect) -> int:
        self.previous_portrait_rect = None
        self.next_portrait_rect = None
        count_bottom = portrait_rect.bottom
        if self.portrait_variant_count <= 1:
            return count_bottom

        button_size = menu_unit(self.presenter, 42)
        gap = menu_unit(self.presenter, 12)
        center_y = portrait_rect.centery
        self.previous_portrait_rect = pygame.Rect(
            portrait_rect.left - button_size - gap,
            center_y - button_size // 2,
            button_size,
            button_size,
        )
        self.next_portrait_rect = pygame.Rect(
            portrait_rect.right + gap,
            center_y - button_size // 2,
            button_size,
            button_size,
        )
        for label, rect in (("<", self.previous_portrait_rect), (">", self.next_portrait_rect)):
            pygame.draw.rect(self.screen, self.colors.DARK_GRAY, rect)
            pygame.draw.rect(self.screen, self.colors.GOLD, rect, 2)
            surface = self.large_font.render(label, True, self.colors.GOLD)
            self.screen.blit(surface, surface.get_rect(center=rect.center))

        count_text = self.small_font.render(
            f"Portrait {self.selected_portrait_variant + 1}/{self.portrait_variant_count}",
            True,
            self.colors.GRAY,
        )
        count_rect = count_text.get_rect(
            centerx=portrait_rect.centerx,
            top=portrait_rect.bottom + menu_unit(self.presenter, 8),
        )
        self.screen.blit(count_text, count_rect)
        return count_rect.bottom

    def draw_sex_buttons(self, top_y: int) -> int:
        gap = menu_unit(self.presenter, 16)
        button_width = min(menu_unit(self.presenter, 140), (self.preview_rect.width - gap * 3) // 2)
        button_height = max(menu_unit(self.presenter, 38), self.normal_font.get_height() + gap)
        total_width = button_width * 2 + gap
        start_x = self.preview_rect.centerx - total_width // 2
        y = top_y + menu_unit(self.presenter, 12)
        self.sex_button_rects = {}
        for index, option in enumerate(SEX_OPTIONS):
            rect = pygame.Rect(
                start_x + index * (button_width + gap), y, button_width, button_height
            )
            self.sex_button_rects[option] = rect
            selected = option == self.sex
            fill = self.colors.HIGHLIGHT_BG if selected else self.colors.DARK_GRAY
            border = self.colors.GOLD if selected else self.colors.BORDER_COLOR
            pygame.draw.rect(self.screen, fill, rect)
            pygame.draw.rect(self.screen, border, rect, 2)
            label = self.normal_font.render(
                option, True, self.colors.GOLD if selected else self.colors.WHITE
            )
            self.screen.blit(label, label.get_rect(center=rect.center))
        return y + button_height

    def draw_name_entry(self) -> None:
        draw_creation_panel(
            self.screen,
            self.name_rect,
            self.colors.BORDER_COLOR,
            self.background_draw_func,
        )

        padding = menu_unit(self.presenter, 24)
        x = self.name_rect.left + padding
        title_y = self.name_rect.top + padding
        title = self.title_font.render("Choose a Name", True, self.colors.GOLD)
        self.screen.blit(title, (x, title_y))

        input_width = self.name_rect.width - padding * 2
        input_height = self.large_font.get_height() + padding
        input_rect = pygame.Rect(
            x, title_y + title.get_height() + padding, input_width, input_height
        )
        pygame.key.set_text_input_rect(input_rect)
        pygame.draw.rect(self.screen, self.colors.DARK_GRAY, input_rect)
        pygame.draw.rect(self.screen, self.colors.GOLD, input_rect, 2)

        display_text = f"{self.text}{getattr(self, 'composition', '')}_"
        available_width = input_rect.width - padding
        entry_font = self.large_font
        if entry_font.render(display_text, True, self.colors.WHITE).get_width() > available_width:
            entry_font = self.normal_font
        if entry_font.render(display_text, True, self.colors.WHITE).get_width() > available_width:
            entry_font = self.small_font
        name_surface = entry_font.render(display_text, True, self.colors.WHITE)
        name_rect = name_surface.get_rect(
            left=input_rect.left + padding // 2, centery=input_rect.centery
        )
        self.screen.blit(name_surface, name_rect)

        hint_y = input_rect.bottom + menu_unit(self.presenter, 12)
        for line in wrap_text_to_width(
            "Enter to confirm. Backspace to delete. Esc to go back.",
            lambda text: self.small_font.size(text)[0],
            input_width,
        ):
            hint = self.small_font.render(line, True, self.colors.GRAY)
            self.screen.blit(hint, (x, hint_y))
            hint_y += hint.get_height() + menu_unit(self.presenter, 2)

        current_name = self.text if self.text else "Hero"
        preview = self.normal_font.render(f"Created as {current_name}", True, self.colors.GOLD)
        preview_rect = preview.get_rect(left=x, bottom=self.name_rect.bottom - padding)
        self.screen.blit(preview, preview_rect)

    def draw(self) -> None:
        draw_creation_background(
            self.screen,
            (self.width, self.height),
            self.background_draw_func,
            fallback_color=self.colors.BLACK,
        )
        self.draw_header()
        self.draw_preview()
        self.draw_name_entry()

    def configure(self, default="Hero", flush_events=False, require_key_release=False):
        """Build an SDL text editor with separate committed and composing text."""
        self.composition = ""

        def draw():
            state.sync()
            self.draw()

        def handle(event):
            if event.source == "composition":
                self.composition = event.text
                return None
            if event.source == "text":
                self.text += "".join(c for c in event.text if c.isprintable())[
                    : max(0, MAX_NAME_LENGTH - len(self.text))
                ]
                self.composition = ""
                return None
            if event.pressed and event.command is UiCommand.CANCEL:
                return state.finish(None)
            if (
                self.composition
                and event.pressed
                and event.command in (UiCommand.CONFIRM, UiCommand.DELETE)
            ):
                return None
            if event.pressed and event.command is UiCommand.CONFIRM:
                return state.finish(self.text.strip() or default)
            if event.pressed and event.command is UiCommand.DELETE:
                self.text = self.text[:-1]
                self.composition = ""
            if event.pressed and event.command in (
                UiCommand.NAVIGATE_LEFT,
                UiCommand.NAVIGATE_RIGHT,
            ):
                self.cycle_portrait(-1 if event.command is UiCommand.NAVIGATE_LEFT else 1)
            if event.pressed and event.button == 1 and event.pointer is not None:
                if self.previous_portrait_rect and self.previous_portrait_rect.collidepoint(
                    event.pointer
                ):
                    self.cycle_portrait(-1)
                elif self.next_portrait_rect and self.next_portrait_rect.collidepoint(
                    event.pointer
                ):
                    self.cycle_portrait(1)
                for sex, rect in self.sex_button_rects.items():
                    if rect.collidepoint(event.pointer):
                        self.select_sex(sex)
            return None

        state = SharedScreen(
            self,
            draw,
            handle,
            layout=self.calculate_rects,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        state.uses_text_input = True
        return state

    def navigate(self, default="Hero", flush_events=False, require_key_release=False):
        """Return an edited name through the shared runtime."""
        return run_screen(self.configure(default, flush_events, require_key_release))


class CompanionNamingScreen:
    """Name-entry screen for newly tamed companions."""

    def __init__(
        self, presenter, companion_name: str, species: str = "", form: str = "", special: str = ""
    ):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height
        self.companion_name = str(companion_name or "Companion")
        self.species = str(species or "")
        self.form = str(form or "")
        self.special = str(special or "")
        self.colors = TownColors
        self.title_font = presenter.title_font
        self.large_font = presenter.large_font
        self.normal_font = presenter.normal_font
        self.small_font = presenter.small_font
        self.text = ""
        self.calculate_rects()

    def calculate_rects(self) -> None:
        header_height = self.height // 12
        self.header_rect = pygame.Rect(0, 0, self.width, header_height)
        margin = max(24, self.width // 28)
        self.panel_rect = pygame.Rect(
            margin,
            self.header_rect.bottom + margin,
            self.width - margin * 2,
            self.height - self.header_rect.height - margin * 2,
        )

    def draw_header(self) -> None:
        pygame.draw.rect(self.screen, self.colors.BLACK, self.header_rect)
        pygame.draw.rect(self.screen, self.colors.BORDER_COLOR, self.header_rect, 2)
        title = self.normal_font.render("Tame Complete", True, self.colors.GOLD)
        self.screen.blit(
            title, title.get_rect(centerx=self.width // 2, centery=self.header_rect.centery)
        )

    def draw(self, background_surface: pygame.Surface | None = None) -> None:
        if background_surface is not None:
            self.screen.blit(background_surface, (0, 0))
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 170))
            self.screen.blit(overlay, (0, 0))
        else:
            self.screen.fill(self.colors.BLACK)
        self.draw_header()
        pygame.draw.rect(self.screen, (8, 8, 12), self.panel_rect)
        pygame.draw.rect(self.screen, self.colors.BORDER_COLOR, self.panel_rect, 2)

        x = self.panel_rect.left + 48
        y = self.panel_rect.top + 46
        title = self.title_font.render("Name Your Companion", True, self.colors.GOLD)
        self.screen.blit(title, (x, y))
        y += title.get_height() + 22

        details = [("Animal", self.companion_name)]
        if self.species:
            details.append(("Family", self.species))
        if self.form:
            details.append(("Form", self.form))
        if self.special:
            details.append(("Trait", self.special))
        for label, value in details:
            label_text = self.normal_font.render(label, True, self.colors.GRAY)
            value_text = self.normal_font.render(value, True, self.colors.WHITE)
            self.screen.blit(label_text, (x, y))
            self.screen.blit(value_text, (x + 150, y))
            y += self.normal_font.get_height() + 12

        input_rect = pygame.Rect(
            x, y + 18, self.panel_rect.width - 96, max(62, self.large_font.get_height() + 26)
        )
        pygame.key.set_text_input_rect(input_rect)
        pygame.draw.rect(self.screen, self.colors.DARK_GRAY, input_rect)
        pygame.draw.rect(self.screen, self.colors.GOLD, input_rect, 2)

        display_text = f"{self.text}{getattr(self, 'composition', '')}_"
        entry_font = self.large_font
        available_width = input_rect.width - 36
        if entry_font.render(display_text, True, self.colors.WHITE).get_width() > available_width:
            entry_font = self.normal_font
        if entry_font.render(display_text, True, self.colors.WHITE).get_width() > available_width:
            entry_font = self.small_font
        surface = entry_font.render(display_text, True, self.colors.WHITE)
        self.screen.blit(
            surface, surface.get_rect(left=input_rect.left + 18, centery=input_rect.centery)
        )

        preview_name = self.text.strip() or self.companion_name
        if preview_name != self.companion_name:
            preview_name = f"{preview_name} ({self.companion_name})"
        preview = self.normal_font.render(f"Known as {preview_name}", True, self.colors.GOLD)
        self.screen.blit(preview, preview.get_rect(left=x, top=input_rect.bottom + 24))

        hint = self.small_font.render(
            "ENTER: Confirm   BACKSPACE: Delete   ESC: Keep original name", True, self.colors.GRAY
        )
        self.screen.blit(hint, hint.get_rect(left=x, bottom=self.panel_rect.bottom - 36))

    def configure(
        self, default="", flush_events=False, require_key_release=False, background_surface=None
    ):
        """Build an SDL text editor with separate committed and composing text."""
        self.composition = ""

        def draw():
            state.sync()
            self.draw(background_surface)

        def handle(event):
            if event.source == "composition":
                self.composition = event.text
                return None
            if event.source == "text":
                self.text += "".join(c for c in event.text if c.isprintable())[
                    : max(0, MAX_NAME_LENGTH - len(self.text))
                ]
                self.composition = ""
                return None
            if event.pressed and event.command is UiCommand.CANCEL:
                return state.finish(default)
            if (
                self.composition
                and event.pressed
                and event.command in (UiCommand.CONFIRM, UiCommand.DELETE)
            ):
                return None
            if event.pressed and event.command is UiCommand.CONFIRM:
                chosen = self.text.strip() or default
                display_name = chosen or self.companion_name
                if chosen and chosen != self.companion_name:
                    display_name = f"{chosen} ({self.companion_name})"

                def action():
                    return (
                        yield ConfirmationPopup(
                            self.presenter, f"Keep the name {display_name}?"
                        ).configure(background_draw_func=draw, require_key_release=True)
                    )

                return state.start_action(
                    action(), lambda accepted: state.finish(chosen) if accepted else None
                )
            if event.pressed and event.command is UiCommand.DELETE:
                self.text = self.text[:-1]
                self.composition = ""
            return None

        state = SharedScreen(
            self,
            draw,
            handle,
            layout=self.calculate_rects,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        state.uses_text_input = True
        return state

    def navigate(
        self, default="", flush_events=False, require_key_release=False, background_surface=None
    ):
        """Return an edited name through the shared runtime."""
        return run_screen(
            self.configure(default, flush_events, require_key_release, background_surface)
        )
