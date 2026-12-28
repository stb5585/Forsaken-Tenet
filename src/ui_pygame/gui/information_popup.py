"""Scrollable illustrated information within the shared modal family."""

import pygame

from src.ui_common.input import UiCommand
from src.ui_common.text import wrap_text_to_width
from src.ui_pygame.assets.scaled_surface_cache import ScaledSurfaceCache

from .confirmation_popup import draw_popup_close_button, popup_close_rect
from .menu_layout import menu_unit
from .shared_flow import SharedScreen


class InformationPopup:
    """Display a message and optional illustration without starting another loop."""

    def __init__(self, presenter, message, *, title="", image_path=""):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width, self.height = presenter.width, presenter.height
        self.normal_font = presenter.normal_font
        self.title_font = presenter.title_font
        self.small_font = presenter.small_font
        self.message = message
        self.title = title
        self.image_path = image_path
        self.image = None
        if image_path:
            try:
                self.image = pygame.image.load(image_path)
            except (OSError, pygame.error):
                # Artwork is optional; the complete gameplay message remains visible.
                self.image = None
        self._scaled = ScaledSurfaceCache(max_bytes=8 * 1024 * 1024)
        self.scroll_offset = 0

    def configure(self, *, background_draw_func=None, require_key_release=True, min_display_ms=0):
        """Build an information child with native layout and scrollable text."""

        elapsed_ms = 0.0

        def update(elapsed):
            nonlocal elapsed_ms
            elapsed_ms += elapsed * 1000
            return None

        def layout():
            self.popup_rect = pygame.Rect(
                self.width // 16, self.height // 12, self.width * 7 // 8, self.height * 5 // 6
            )
            self.padding = menu_unit(self.presenter, 20)
            self.title_top = self.popup_rect.top + self.padding
            self.footer_top = self.popup_rect.bottom - self.padding - self.small_font.get_height()
            top = self.title_top + self.title_font.get_height() + self.padding
            self.body_rect = pygame.Rect(
                self.popup_rect.left + self.padding,
                top,
                self.popup_rect.width - 2 * self.padding,
                self.footer_top - self.padding - top,
            )
            if self.image is not None:
                image_column = self.body_rect.width * 2 // 5
                self.body_rect.left += image_column
                self.body_rect.width -= image_column
            self.lines = wrap_text_to_width(
                self.message, lambda text: self.normal_font.size(text)[0], self.body_rect.width
            )
            self.line_height = self.normal_font.get_height() + menu_unit(self.presenter, 6)
            self.visible_count = max(1, self.body_rect.height // self.line_height)
            self.max_scroll = max(0, len(self.lines) - self.visible_count)
            self.scroll_offset = min(self.scroll_offset, self.max_scroll)

        def draw():
            if background_draw_func is not None:
                background_draw_func()
            else:
                self.screen.fill((0, 0, 0))
            overlay = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 150))
            self.screen.blit(overlay, (0, 0))
            pygame.draw.rect(self.screen, (18, 18, 24), self.popup_rect)
            pygame.draw.rect(self.screen, (200, 200, 200), self.popup_rect, 2)
            title = self.title_font.render(self.title, True, (218, 165, 32))
            self.screen.blit(title, (self.popup_rect.left + self.padding, self.title_top))
            draw_popup_close_button(self.screen, self.popup_rect, self.small_font)
            if self.image is not None:
                image_rect = pygame.Rect(
                    self.popup_rect.left + self.padding,
                    self.body_rect.top,
                    self.body_rect.left - self.popup_rect.left - 2 * self.padding,
                    self.body_rect.height,
                )
                iw, ih = self.image.get_size()
                scale = min(1.0, image_rect.width / iw, image_rect.height / ih)
                size = (max(1, int(iw * scale)), max(1, int(ih * scale)))
                # Scale only when the viewport changes; never enlarge source art.
                image = self._scaled.get(size)
                if image is None:
                    image = pygame.transform.smoothscale(self.image, size)
                    self._scaled[size] = image
                self.screen.blit(image, image.get_rect(center=image_rect.center))
            for offset, line in enumerate(
                self.lines[self.scroll_offset : self.scroll_offset + self.visible_count]
            ):
                self.screen.blit(
                    self.normal_font.render(line, True, (255, 255, 255)),
                    (self.body_rect.left, self.body_rect.top + offset * self.line_height),
                )
            hint = self.small_font.render(
                "Arrows / Wheel: Scroll   Enter / Back: Close", True, (180, 180, 180)
            )
            self.screen.blit(hint, (self.popup_rect.left + self.padding, self.footer_top))

        def handle(event):
            delta = -event.scroll
            if event.pressed and event.command in (UiCommand.NAVIGATE_UP, UiCommand.NAVIGATE_DOWN):
                delta = -1 if event.command is UiCommand.NAVIGATE_UP else 1
            if delta:
                self.scroll_offset = max(0, min(self.max_scroll, self.scroll_offset + delta))
            elif event.pressed and event.command in (UiCommand.CONFIRM, UiCommand.CANCEL):
                if event.command is UiCommand.CANCEL or elapsed_ms >= min_display_ms:
                    return state.finish()
            elif event.pressed and event.button == 1 and event.pointer is not None:
                if popup_close_rect(self.popup_rect).collidepoint(event.pointer):
                    return state.finish()
            return None

        state = SharedScreen(
            self,
            draw,
            handle,
            layout=layout,
            update=update,
            require_key_release=require_key_release,
        )
        return state
