"""
Confirmation popup for character creation decisions.
"""

import pygame

from src.ui_common.input import UiCommand
from src.ui_pygame.screen_runtime import ScreenInput, ScreenRuntime, ScreenTransition

from .input_guards import (
    prepare_runtime_input,
    release_guard_allows_input,
    runtime_input_armed,
)
from .menu_layout import menu_unit
from .mouse_helpers import hit_index, is_left_click, mouse_position
from .shared_flow import SharedScreen, run_screen, selection_screen
from .town_base import wrap_text_to_pixel_width

QUANTITY_INSTRUCTIONS = (
    "Type selected digit | BACKSPACE: Clear digit | Arrows / Scroll: Adjust | "
    "ENTER: Confirm | ESC: Cancel"
)


def _get_safe_background_surface(presenter, screen):
    """Return a copied popup background when provider output is unusable."""
    if hasattr(presenter, "get_background_surface"):
        try:
            surface = presenter.get_background_surface()
            if surface is not None and surface is not screen:
                return surface
        except Exception:
            pass
    return screen.copy()


def capture_popup_backdrop(presenter):
    """Freeze the visible scene for a modal, including across a display change."""
    frame = presenter.screen.copy()
    scaled = frame

    def draw():
        nonlocal scaled
        screen = presenter.screen
        if scaled.get_size() != screen.get_size():
            scaled = (
                frame
                if frame.get_size() == screen.get_size()
                else pygame.transform.smoothscale(frame, screen.get_size())
            )
        screen.blit(scaled, (0, 0))

    return draw


def popup_close_rect(popup_rect: pygame.Rect) -> pygame.Rect:
    """Return the shared close-button hitbox for popup chrome."""
    return pygame.Rect(popup_rect.right - 30, popup_rect.top + 8, 20, 20)


def draw_fullscreen_overlay(screen, alpha):
    """Dim the actual surface, including areas outside a caller's clip."""
    size = (
        screen.get_size()
        if hasattr(screen, "get_size")
        else (screen.get_width(), screen.get_height())
    )
    overlay = pygame.Surface(size)
    overlay.set_alpha(alpha)
    overlay.fill((0, 0, 0))
    clip = screen.get_clip() if hasattr(screen, "get_clip") else None
    if hasattr(screen, "set_clip"):
        screen.set_clip(None)
    try:
        screen.blit(overlay, (0, 0))
    finally:
        if hasattr(screen, "set_clip"):
            screen.set_clip(clip)


def draw_popup_close_button(
    screen, popup_rect: pygame.Rect, font, *, hovered: bool = False
) -> pygame.Rect:
    """Draw a compact x close button and return its hitbox."""
    rect = popup_close_rect(popup_rect)
    fill = (72, 48, 56) if hovered else (36, 32, 40)
    border = (218, 165, 32) if hovered else (150, 150, 158)
    pygame.draw.rect(screen, fill, rect)
    pygame.draw.rect(screen, border, rect, 1)
    text = font.render("x", True, border)
    screen.blit(text, text.get_rect(center=rect.center))
    return rect


def popup_close_clicked(event, popup_rect: pygame.Rect) -> bool:
    """Return whether a mouse event clicked the shared popup close button."""
    return is_left_click(event) and popup_close_rect(popup_rect).collidepoint(
        mouse_position(event) or (-1, -1)
    )


class ConfirmationPopup:
    """
    A Yes/No confirmation popup that appears over the current screen.
    """

    def __init__(
        self, presenter, message: str, show_buttons: bool = True, slow_print: bool = False
    ):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height
        self.message = message
        self.show_buttons = show_buttons
        # Slow print (typewriter) if True; disabled if debug mode is enabled
        self.slow_print = not getattr(presenter, "debug_mode", False) and slow_print
        self._start_ms = 10
        self._reveal_cps = 30  # characters per second

        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GOLD = (218, 165, 32)  # Warm gold instead of bright yellow
        self.GRAY = (128, 128, 128)
        self.BORDER_COLOR = (200, 200, 200)
        self.HIGHLIGHT_BG = (60, 60, 80)
        self.POPUP_BG = (20, 20, 30)

        # Fonts
        self.normal_font = presenter.normal_font
        self.small_font = presenter.small_font
        self.message_font = presenter.normal_font
        self.instruction_font = presenter.small_font

        # State
        self.current_selection = 0  # 0 = Yes, 1 = No
        self.options = ["Yes", "No"]

        # Calculate popup size based on message content
        self.popup_width = 500
        # First, wrap text to calculate required height
        wrapped_lines = self._wrap_text(message, self.popup_width - self._unit(40))
        self._wrapped_lines = wrapped_lines
        self._full_text = "\n".join(wrapped_lines)
        # Each line takes approximately 30 pixels in height, plus padding
        min_height = 150 if show_buttons else 180
        content_height = len(wrapped_lines) * 30
        self.popup_height = max(min_height, content_height + 100)

        self.popup_x = (self.width - self.popup_width) // 2
        self.popup_y = (self.height - self.popup_height) // 2
        self.popup_rect = pygame.Rect(
            self.popup_x, self.popup_y, self.popup_width, self.popup_height
        )

    def button_rects(self) -> list[pygame.Rect]:
        """Return clickable Yes/No button rectangles."""
        center_y = self.popup_y + self.popup_height - self._unit(60)
        return [
            pygame.Rect(
                0,
                0,
                self.normal_font.size(option)[0] + self._unit(24),
                self.normal_font.get_height() + self._unit(12),
            ).move(
                self.popup_x
                + self.popup_width // 4
                + i * (self.popup_width // 2)
                - (self.normal_font.size(option)[0] + self._unit(24)) // 2,
                center_y - (self.normal_font.get_height() + self._unit(12)) // 2,
            )
            for i, option in enumerate(self.options)
        ]

    def _get_visible_lines(self):
        if not self.slow_print or not self._full_text:
            return self._wrapped_lines
        elapsed_ms = max(0, pygame.time.get_ticks() - self._start_ms)
        visible_chars = int((elapsed_ms / 1000.0) * self._reveal_cps)
        visible_text = self._full_text[:visible_chars]
        return visible_text.split("\n")

    def _reveal_complete(self) -> bool:
        if not self.slow_print:
            return True
        elapsed_ms = max(0, pygame.time.get_ticks() - self._start_ms)
        visible_chars = int((elapsed_ms / 1000.0) * self._reveal_cps)
        return visible_chars >= len(self._full_text)

    def draw_popup(self):
        """Draw the confirmation popup over the current screen."""
        # Draw semi-transparent overlay
        draw_fullscreen_overlay(self.screen, 180)

        # Draw popup background
        pygame.draw.rect(self.screen, self.POPUP_BG, self.popup_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.popup_rect, 3)
        draw_popup_close_button(self.screen, self.popup_rect, self.small_font)

        # Original compact confirmation layout
        y = self.popup_y + self._unit(30)
        message_lines = self._get_visible_lines()
        line_height = getattr(self, "_line_height", 30)
        page = max(
            1, (self.popup_height - self._unit(110 if self.show_buttons else 100)) // line_height
        )
        scroll = min(getattr(self, "text_scroll", 0), max(0, len(message_lines) - page))
        for line in message_lines[scroll : scroll + page]:
            text = self.normal_font.render(line, True, self.WHITE)
            text_rect = text.get_rect(centerx=self.popup_x + self.popup_width // 2)
            text_rect.y = y
            self.screen.blit(text, text_rect)
            y += line_height

        if len(self._wrapped_lines) > page:
            hint = self.small_font.render("Scroll / Page Up / Page Down for more", True, self.GRAY)
            self.screen.blit(
                hint,
                (
                    self.popup_x + self._unit(20),
                    self.popup_y + self.popup_height - self._unit(24 if self.show_buttons else 52),
                ),
            )
        if self.show_buttons:
            for i, option in enumerate(self.options):
                if i == self.current_selection:
                    option_rect = self.button_rects()[i]
                    pygame.draw.rect(self.screen, self.HIGHLIGHT_BG, option_rect)
                    pygame.draw.rect(self.screen, self.GOLD, option_rect, 2)
                    color = self.GOLD
                else:
                    color = self.WHITE

                text = self.normal_font.render(option, True, color)
                text_rect = text.get_rect(center=self.button_rects()[i].center)
                self.screen.blit(text, text_rect)
        else:
            instr_text = self.small_font.render("Press any key to continue...", True, self.GRAY)
            instr_rect = instr_text.get_rect(
                centerx=self.popup_x + self.popup_width // 2,
                bottom=self.popup_y + self.popup_height - self._unit(10),
            )
            self.screen.blit(instr_text, instr_rect)

    def _wrap_text(self, text, max_width):
        """Wrap text to fit within max_width while preserving explicit line breaks."""
        lines = []
        # First split by newlines to preserve explicit line breaks
        paragraphs = text.split("\n")

        for paragraph in paragraphs:
            if not paragraph.strip():
                # Preserve empty lines
                lines.append("")
                continue

            # Then wrap each paragraph by word
            words = paragraph.split()
            current_line = []

            for word in words:
                current_line.append(word)
                line = " ".join(current_line)
                line_width = self.message_font.size(line)[0]

                if line_width > max_width:
                    current_line.pop()
                    if current_line:
                        lines.append(" ".join(current_line))
                    current_line = [word]

            if current_line:
                lines.append(" ".join(current_line))

        return lines

    def configure(
        self,
        background_draw_func=None,
        *,
        flush_events: bool = False,
        require_key_release: bool = False,
        min_display_ms: int = 0,
    ):
        """Prepare a popup for pushing onto an existing screen runtime."""
        self._background_draw_func = background_draw_func
        self._background = None
        self._flush_events = flush_events or not self.show_buttons
        self._require_key_release = require_key_release or not self.show_buttons
        self._min_display_ms = min_display_ms
        self.result = False
        self.text_scroll = 0
        return self

    def _unit(self, value: int) -> int:
        metrics = getattr(self.presenter, "layout_metrics", None)
        return max(value, metrics.unit(value)) if metrics is not None else value

    def _sync_display(self):
        self.screen = self.presenter.screen
        self.width, self.height = self.presenter.width, self.presenter.height
        self.normal_font = self.message_font = self.presenter.normal_font
        self.small_font = self.instruction_font = self.presenter.small_font
        layout_key = (self.width, self.height, id(self.normal_font), id(self.small_font))
        if getattr(self, "_layout_key", None) == layout_key:
            return
        self._layout_key = layout_key
        self._line_height = max(self._unit(30), self.normal_font.get_height() + self._unit(4))
        self.popup_width = min(self._unit(500), max(1, self.width - self._unit(32)))
        self._wrapped_lines = self._wrap_text(self.message, self.popup_width - self._unit(40))
        self._full_text = "\n".join(self._wrapped_lines)
        self.popup_height = min(
            max(1, self.height - self._unit(24)),
            max(
                self._unit(150 if self.show_buttons else 180),
                len(self._wrapped_lines) * self._line_height
                + self._unit(110 if self.show_buttons else 100),
            ),
        )
        self.popup_x = (self.width - self.popup_width) // 2
        self.popup_y = (self.height - self.popup_height) // 2
        self.popup_rect = pygame.Rect(
            self.popup_x, self.popup_y, self.popup_width, self.popup_height
        )

    def enter(self):
        """Start reveal timing and guard the activation that opened this modal."""
        if not hasattr(self, "_flush_events"):
            self.configure()
        self._sync_display()
        self._start_ms = pygame.time.get_ticks()
        self._input_armed = prepare_runtime_input(
            flush_events=self._flush_events,
            require_key_release=self._require_key_release,
        )
        if self._background_draw_func is None:
            self._background = self._get_background_surface()

    def _finish(self, result: bool):
        self.result = result
        return ScreenTransition.pop(result)

    def handle_input(self, event: ScreenInput):
        """Handle normalized choices without polling events or starting child loops."""
        self._sync_display()
        self._input_armed = runtime_input_armed(
            event,
            require_key_release=self._require_key_release,
            input_armed=self._input_armed,
        )
        if not self._input_armed:
            return None
        # Cancellation remains available while text reveals or minimum dwell time runs.
        if event.pressed and event.command is UiCommand.CANCEL:
            return self._finish(False if self.show_buttons else True)
        if event.pressed and event.button == 1 and event.pointer is not None:
            if popup_close_rect(self.popup_rect).collidepoint(event.pointer):
                return self._finish(False if self.show_buttons else True)
        if not self._reveal_complete():
            return None
        if pygame.time.get_ticks() - self._start_ms < self._min_display_ms:
            return None
        page = max(
            1,
            (self.popup_height - self._unit(110 if self.show_buttons else 100))
            // self._line_height,
        )
        if event.scroll or (
            event.pressed and event.command in (UiCommand.PAGE_PREVIOUS, UiCommand.PAGE_NEXT)
        ):
            delta = (
                -event.scroll
                if event.scroll
                else (page if event.command is UiCommand.PAGE_NEXT else -page)
            )
            self.text_scroll = min(
                max(0, len(self._wrapped_lines) - page), max(0, self.text_scroll + delta)
            )
            return None
        if event.pointer is not None:
            hovered = hit_index(self.button_rects(), event.pointer) if self.show_buttons else None
            if hovered is not None:
                self.current_selection = hovered
                if event.pressed and event.button == 1:
                    return self._finish(hovered == 0)
            elif not self.show_buttons and event.pressed and event.button == 1:
                return self._finish(True)
        if event.pressed and event.pointer is None:
            if not self.show_buttons:
                return self._finish(True)
            if event.command in (UiCommand.NAVIGATE_LEFT, UiCommand.NAVIGATE_UP):
                self.current_selection = 0
            elif event.command in (UiCommand.NAVIGATE_RIGHT, UiCommand.NAVIGATE_DOWN):
                self.current_selection = 1
            elif event.command is UiCommand.CONFIRM:
                return self._finish(self.current_selection == 0)
        return None

    def update(self, elapsed_seconds):
        """Arm once held desktop inputs are released."""
        self._input_armed = release_guard_allows_input(
            self._require_key_release,
            self._input_armed,
        )
        return None

    def render(self, surface):
        """Redraw the parent and modal; the runtime owns display presentation."""
        self._sync_display()
        self.screen = surface
        if self._background_draw_func is not None:
            self._background_draw_func()
        elif self._background is not None:
            self.screen.fill(self.BLACK)
            self.screen.blit(self._background, (0, 0))
        self.draw_popup()

    def resume(self, result=None):
        """Satisfy the runtime lifecycle; confirmations have no children."""

    def exit(self):
        """Restore the background for synchronous legacy callers."""
        if self._background_draw_func is not None:
            self._background_draw_func()
        elif self._background is not None:
            self.screen.blit(self._background, (0, 0))

    def show(
        self,
        background_draw_func=None,
        flush_events: bool = False,
        require_key_release: bool = False,
        min_display_ms: int = 0,
    ) -> bool:
        """Run a standalone runtime for callers outside an existing screen stack."""
        self.configure(
            background_draw_func,
            flush_events=flush_events,
            require_key_release=require_key_release,
            min_display_ms=min_display_ms,
        )
        runtime = ScreenRuntime(
            self.presenter.screen, self, frames_per_second=30, presenter=self.presenter
        )
        runtime.run()
        if runtime.quit_requested:
            pygame.quit()
            raise SystemExit
        return self.result

    def _get_background_surface(self):
        return _get_safe_background_surface(self.presenter, self.screen)


class ChoicePopup:
    """Popup for selecting one option from a list."""

    def __init__(
        self,
        presenter,
        title: str,
        options: list[str],
        header_message: str | None = None,
        *,
        allow_cancel: bool = True,
        show_close: bool = True,
    ):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height
        self.title = title
        self.options = options
        self.header_message = header_message or ""
        self.allow_cancel = allow_cancel
        self.show_close = show_close

        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GOLD = (218, 165, 32)
        self.GRAY = (128, 128, 128)
        self.BORDER_COLOR = (200, 200, 200)
        self.HIGHLIGHT_BG = (60, 60, 80)
        self.POPUP_BG = (20, 20, 30)

        # Fonts
        self.title_font = getattr(presenter, "title_font", None) or presenter.large_font
        self.normal_font = presenter.normal_font
        self.small_font = presenter.small_font

        # State
        self.current_selection = 0
        self._first_visible = 0

        # Layout
        self._layout()

    def option_rects(self) -> list[pygame.Rect]:
        """Return clickable option rectangles."""
        heights = [
            min(height, self._options_height) + self.row_gap for height in self.option_heights
        ]
        first = min(self._first_visible, self.current_selection)
        while (
            sum(heights[first : self.current_selection + 1]) - self.row_gap > self._options_height
        ):
            first += 1
        self._first_visible = first
        rows = [pygame.Rect(0, 0, 0, 0) for _ in self.options]
        y = self._options_top
        for index in range(first, len(rows)):
            height = heights[index] - self.row_gap
            if y + height > self._options_top + self._options_height:
                break
            rows[index] = pygame.Rect(
                self.popup_rect.left + self._padding,
                y,
                self.popup_width - 2 * self._padding,
                height,
            )
            y += heights[index]
        return rows

    def _get_background_surface(self):
        return _get_safe_background_surface(self.presenter, self.screen)

    def _draw_lines(self, lines, font, color, y):
        for line in lines:
            surface = font.render(line, True, color)
            self.screen.blit(surface, surface.get_rect(centerx=self.popup_rect.centerx, top=y))
            y += font.get_height()

    def draw_popup(self, background_surface, do_flip: bool = True):
        if background_surface is not self.screen:
            self.screen.blit(background_surface, (0, 0))
        draw_fullscreen_overlay(self.screen, 180)
        pygame.draw.rect(self.screen, self.POPUP_BG, self.popup_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.popup_rect, 2)
        if self.allow_cancel and self.show_close:
            draw_popup_close_button(self.screen, self.popup_rect, self.small_font)

        self._draw_lines(self.prompt_lines, self.title_font, self.GOLD, self._title_top)
        self._draw_lines(self._header_lines, self.normal_font, self.WHITE, self._header_top)
        for index, (rect, lines) in enumerate(zip(self.option_rects(), self.option_lines)):
            if not rect.height:
                continue
            selected = index == self.current_selection
            if selected:
                pygame.draw.rect(self.screen, self.HIGHLIGHT_BG, rect)
            outline = self.GOLD if selected else (96, 96, 104)
            pygame.draw.rect(self.screen, outline, rect, 2)
            line_count = max(
                1, (rect.height - 2 * self.row_padding) // self.normal_font.get_height()
            )
            visible_lines = self._limit_lines(
                lines, self.normal_font, rect.width - 2 * self._padding, line_count
            )
            top = rect.centery - len(visible_lines) * self.normal_font.get_height() // 2
            self._draw_lines(
                visible_lines, self.normal_font, self.GOLD if selected else self.WHITE, top
            )

        self._draw_lines(self._footer_lines, self.small_font, self.BORDER_COLOR, self._footer_top)
        if do_flip:
            pygame.display.flip()

    def configure(
        self, flush_events=False, require_key_release=False, *, background_draw_func=None
    ):
        """Build a selector with an optional live background across display changes."""
        background = self._get_background_surface() if background_draw_func is None else None

        def draw():
            state.sync()
            self.screen.fill((0, 0, 0))
            if background_draw_func is not None:
                background_draw_func()
                self.draw_popup(self.screen, do_flip=False)
            else:
                self.draw_popup(background, do_flip=False)

        def select(index):
            return index

        def extra(event):
            if not self.allow_cancel and event.pressed and event.command is UiCommand.CANCEL:
                return True
            if (
                self.allow_cancel
                and self.show_close
                and event.pressed
                and event.button == 1
                and event.pointer is not None
                and popup_close_rect(self.popup_rect).collidepoint(event.pointer)
            ):
                return state.finish()
            return False

        state = selection_screen(
            self,
            draw,
            count=lambda: len(self.options),
            index_name="current_selection",
            rows=self.option_rects,
            select=select,
            layout=self._layout,
            extra=extra,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        return state

    def show(self, flush_events=False, require_key_release=False):
        """Run the selector from a caller outside the shared stack."""
        if not self.options:
            return None
        return run_screen(self.configure(flush_events, require_key_release))

    @staticmethod
    def _limit_lines(lines, font, width, count):
        """Keep unusually long text inside its allocated section."""
        visible = list(lines[:count])
        for index, line in enumerate(visible):
            if font.size(line)[0] <= width and (index != count - 1 or len(lines) <= count):
                continue
            while line and font.size(line + "...")[0] > width:
                line = line[:-1]
            visible[index] = line.rstrip() + "..."
        return visible

    def _layout(self):
        """Measure header, responses, and footer against the active display."""
        self._padding = menu_unit(self.presenter, 16)
        self.row_padding = menu_unit(self.presenter, 5)
        self.row_gap = menu_unit(self.presenter, 4)
        gap = menu_unit(self.presenter, 10)
        self.popup_width = round(self.width * 0.54)
        text_width = max(1, self.popup_width - 2 * self._padding)
        title_width = max(1, text_width - (40 if self.show_close else 0))
        option_width = max(1, text_width - 2 * self._padding)
        max_height = self.height - 2 * gap
        title_h = self.title_font.get_height()
        body_h = self.normal_font.get_height()
        foot_h = self.small_font.get_height()

        instructions = "Up/Down: Choose | Enter: Confirm"
        if self.allow_cancel:
            instructions += " | Esc: Return"
        self._footer_lines = wrap_text_to_pixel_width(instructions, self.small_font, text_width)
        footer_h = len(self._footer_lines) * foot_h
        text_budget = max(
            title_h,
            max_height - 2 * self._padding - 3 * gap - footer_h - body_h - 2 * self.row_padding,
        )
        self.prompt_lines = self._limit_lines(
            wrap_text_to_pixel_width(self.title, self.title_font, title_width),
            self.title_font,
            title_width,
            max(1, (text_budget - (body_h if self.header_message else 0)) // title_h),
        )
        self._header_lines = self._limit_lines(
            (
                wrap_text_to_pixel_width(self.header_message, self.normal_font, text_width)
                if self.header_message
                else []
            ),
            self.normal_font,
            text_width,
            max(1, (text_budget - len(self.prompt_lines) * title_h) // body_h),
        )
        self.option_lines = [
            wrap_text_to_pixel_width(option, self.normal_font, option_width) or [""]
            for option in self.options
        ]
        self.option_heights = [
            len(lines) * body_h + 2 * self.row_padding for lines in self.option_lines
        ]
        fixed_height = (
            2 * self._padding
            + 2 * gap
            + len(self.prompt_lines) * title_h
            + footer_h
            + (gap + len(self._header_lines) * body_h if self._header_lines else 0)
        )
        requested_height = sum(self.option_heights) + self.row_gap * max(0, len(self.options) - 1)
        self._options_height = min(requested_height, max(body_h, max_height - fixed_height))
        self.popup_rect = pygame.Rect(0, 0, self.popup_width, fixed_height + self._options_height)
        self.popup_rect.center = (self.width // 2, self.height // 2)
        self._title_top = self.popup_rect.top + self._padding
        self._header_top = self._title_top + len(self.prompt_lines) * title_h + gap
        self._options_top = self._header_top + (
            len(self._header_lines) * body_h + gap if self._header_lines else 0
        )
        self._footer_top = self._options_top + self._options_height + gap


class RewardSelectionPopup:
    """Popup for selecting a reward with details and inline confirmation."""

    def __init__(self, presenter, title: str, items: list, detail_provider):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height
        self.title = title
        self.items = items
        self.detail_provider = detail_provider

        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GOLD = (218, 165, 32)
        self.GRAY = (128, 128, 128)
        self.BORDER_COLOR = (200, 200, 200)
        self.HIGHLIGHT_BG = (60, 60, 80)
        self.POPUP_BG = (20, 20, 30)

        # Fonts
        self.title_font = presenter.title_font
        self.normal_font = presenter.normal_font
        self.small_font = presenter.small_font

        # State
        self.selected_index = 0

        # Layout
        self._layout()

    def row_rects(self) -> list[pygame.Rect]:
        """Return clickable reward-list row rectangles."""
        return [
            pygame.Rect(
                self.list_rect.left + 8,
                self.list_rect.top + 8 + (idx * self.line_height) - 2,
                self.list_rect.width - 16,
                self.line_height,
            )
            for idx, _item in enumerate(self.items)
        ]

    def _get_background_surface(self):
        return _get_safe_background_surface(self.presenter, self.screen)

    def _wrap_text(self, text: str, max_width: int) -> list[str]:
        if not text:
            return []
        lines = []
        for paragraph in text.split("\n"):
            if not paragraph.strip():
                lines.append("")
                continue
            words = paragraph.split()
            current_line = []
            for word in words:
                current_line.append(word)
                line = " ".join(current_line)
                if self.normal_font.size(line)[0] > max_width:
                    current_line.pop()
                    if current_line:
                        lines.append(" ".join(current_line))
                    current_line = [word]
            if current_line:
                lines.append(" ".join(current_line))
        return lines

    def draw_popup(self, background_surface, do_flip: bool = True):
        self.screen.blit(background_surface, (0, 0))

        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        pygame.draw.rect(self.screen, self.POPUP_BG, self.popup_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.popup_rect, 2)
        draw_popup_close_button(self.screen, self.popup_rect, self.small_font)

        title_text = self.title_font.render(self.title, True, self.GOLD)
        self.screen.blit(
            title_text,
            (self.popup_rect.centerx - title_text.get_width() // 2, self.popup_rect.top + 16),
        )

        pygame.draw.rect(self.screen, self.BLACK, self.list_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.list_rect, 2)
        pygame.draw.rect(self.screen, self.BLACK, self.details_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.details_rect, 2)

        # List
        y = self.list_rect.top + 8
        text_max_width = self.list_rect.width - 32
        for idx, item in enumerate(self.items):
            name = getattr(item, "name", str(item))
            if self.normal_font.size(name)[0] > text_max_width:
                while name and self.normal_font.size(name + "...")[0] > text_max_width:
                    name = name[:-1]
                name = f"{name}..."
            row_rect = self.row_rects()[idx]
            if idx == self.selected_index:
                pygame.draw.rect(self.screen, self.HIGHLIGHT_BG, row_rect)
                color = self.GOLD
            else:
                color = self.WHITE
            text = self.normal_font.render(name, True, color)
            self.screen.blit(text, (self.list_rect.left + 16, y))
            y += self.line_height

        # Details
        if self.items:
            current_item = self.items[self.selected_index]
            details = self.detail_provider(current_item)
            x = self.details_rect.left + 12
            y = self.details_rect.top + 10
            max_width = self.details_rect.width - 24
            for line in self._wrap_text(details, max_width):
                text = self.normal_font.render(line, True, self.WHITE)
                self.screen.blit(text, (x, y))
                y += self.line_height

        help_str = "UP/DOWN: Navigate  ENTER: Select  ESC: Cancel"
        help_text = self.small_font.render(help_str, True, self.GRAY)
        self.screen.blit(
            help_text,
            (self.popup_rect.left + 16, self.popup_rect.bottom - help_text.get_height() - 12),
        )

        if do_flip:
            pygame.display.flip()

    def configure(self, flush_events=False, require_key_release=False):
        """Build a selector that can be pushed onto the active screen stack."""
        background = self._get_background_surface()

        def draw():
            state.sync()
            self.screen.fill((0, 0, 0))
            self.draw_popup(background, do_flip=False)

        def select(index):
            def action():
                item = self.items[index]
                name = getattr(item, "name", str(item))
                return (
                    yield ConfirmationPopup(self.presenter, f"Take {name}?").configure(
                        background_draw_func=draw, require_key_release=True
                    )
                )

            return state.start_action(
                action(), lambda accepted: state.finish(index) if accepted else None
            )

        def extra(event):
            if (
                event.pressed
                and event.button == 1
                and event.pointer is not None
                and popup_close_rect(self.popup_rect).collidepoint(event.pointer)
            ):
                return state.finish()
            return False

        state = selection_screen(
            self,
            draw,
            count=lambda: len(self.items),
            index_name="selected_index",
            rows=self.row_rects,
            select=select,
            layout=self._layout,
            extra=extra,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        return state

    def show(self, flush_events=False, require_key_release=False):
        """Run the selector from a caller outside the shared stack."""
        if not self.items:
            return None
        return run_screen(self.configure(flush_events, require_key_release))

    def _layout(self):
        """Reflow modal geometry on the active display."""
        metrics = getattr(self.presenter, "layout_metrics", None)
        unit = metrics.unit if metrics is not None else int
        self.popup_rect = pygame.Rect(
            self.width // 10, self.height // 8, self.width * 8 // 10, self.height * 3 // 4
        )
        self.list_rect = pygame.Rect(
            self.popup_rect.left + unit(24),
            self.popup_rect.top + unit(72),
            self.popup_rect.width * 2 // 5,
            self.popup_rect.height - unit(120),
        )
        self.details_rect = pygame.Rect(
            self.popup_rect.left + self.popup_rect.width * 2 // 5 + unit(40),
            self.popup_rect.top + unit(72),
            self.popup_rect.width * 3 // 5 - unit(64),
            self.popup_rect.height - unit(160),
        )
        self.line_height = max(unit(24), self.normal_font.get_height() + unit(4))


def confirm_yes_no(presenter, message) -> bool:
    """
    Convenience helper for simple Yes/No confirmations.

    Args:
        presenter: Active presenter with screen/clock/fonts
        message: Prompt to display

    Returns:
        bool: True for Yes, False for No (ESC also returns False)
    """
    popup = ConfirmationPopup(presenter, message)
    return popup.show(flush_events=True, require_key_release=True)


class QuantityPopup:
    """
    Select a quantity by editing the highlighted digit.
    Typing replaces that digit; Backspace clears it. Arrows and scrolling also adjust it.
    """

    def __init__(
        self, presenter, item_name, unit_cost=0, max_quantity=999, action="buy", default_quantity=0
    ):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height
        self.item_name = item_name
        self.unit_cost = unit_cost
        self.max_quantity = max_quantity
        self.action = action  # "buy", "store", "retrieve", "sell"

        # Colors
        self.BLACK = (0, 0, 0)
        self.WHITE = (255, 255, 255)
        self.GOLD = (218, 165, 32)
        self.GRAY = (128, 128, 128)
        self.BORDER_COLOR = (200, 200, 200)
        self.HIGHLIGHT_BG = (60, 60, 80)
        self.POPUP_BG = (20, 20, 30)

        # Fonts
        self.title_font = presenter.title_font
        self.normal_font = presenter.normal_font
        self.small_font = presenter.small_font
        self.metrics = presenter.layout_metrics

        # State - quantity as [tens, ones], initialized from default_quantity
        default_quantity = min(default_quantity, max_quantity)  # Clamp to max
        self.tens = default_quantity // 10
        self.ones = default_quantity % 10
        self.selected_place = 0  # 0 = ones, 1 = tens
        self.focus_control = "ones"

        self._layout = self._calculate_layout()
        self.popup_rect = self._layout["popup_rect"]
        self.popup_width = self.popup_rect.width
        self.popup_height = self.popup_rect.height
        self.popup_x = self.popup_rect.x
        self.popup_y = self.popup_rect.y

    def _title(self) -> str:
        action = {"store": "Store", "retrieve": "Retrieve", "sell": "Sell"}.get(self.action, "Buy")
        return f"{action} {self.item_name}"

    @staticmethod
    def _wrap_text(text: str, font, max_width: int) -> list[str]:
        """Wrap text at word boundaries using the active rendered font."""
        lines: list[str] = []
        line = ""
        for word in text.split():
            if font.size(word)[0] > max_width:
                if line:
                    lines.append(line)
                    line = ""
                fragment = ""
                for character in word:
                    candidate = f"{fragment}{character}"
                    if fragment and font.size(candidate)[0] > max_width:
                        lines.append(fragment)
                        fragment = character
                    else:
                        fragment = candidate
                line = fragment
                continue
            candidate = word if not line else f"{line} {word}"
            if line and font.size(candidate)[0] > max_width:
                lines.append(line)
                line = word
            else:
                line = candidate
        if line:
            lines.append(line)
        return lines or [text]

    def _calculate_layout(self) -> dict[str, object]:
        """Measure all popup geometry from fonts and responsive padding."""
        unit = self.metrics.unit
        outer_margin = unit(24)
        horizontal_padding = unit(32)
        vertical_padding = unit(18)
        button_width = max(unit(110), self.small_font.size("Confirm")[0] + unit(28))
        button_height = self.small_font.get_height() + unit(16)
        digit_width = max(
            unit(52), self.title_font.size(str(max(9, self.max_quantity // 10)))[0] + unit(28)
        )
        digit_height = self.title_font.get_height() + unit(16)
        control_gap = unit(18)
        quantity_label_width = self.normal_font.size("Quantity:")[0]
        controls_width = quantity_label_width + unit(24) + (digit_width * 2) + control_gap
        button_row_width = (button_width * 2) + unit(24)
        desired_width = max(
            unit(500),
            controls_width + (horizontal_padding * 2),
            button_row_width + (horizontal_padding * 2),
            self.title_font.size(self._title())[0] + (horizontal_padding * 2),
            self.small_font.size(QUANTITY_INSTRUCTIONS)[0] + (horizontal_padding * 2),
        )
        popup_width = min(max(unit(280), desired_width), self.width - (outer_margin * 2))
        text_width = max(unit(80), popup_width - (horizontal_padding * 2))
        title_lines = self._wrap_text(self._title(), self.title_font, text_width)
        instruction_lines = self._wrap_text(QUANTITY_INSTRUCTIONS, self.small_font, text_width)
        title_height = len(title_lines) * self.title_font.get_height()
        instruction_height = len(instruction_lines) * self.small_font.get_height()
        cost_height = (
            self.normal_font.get_height()
            if self.unit_cost > 0 and self.action in {"buy", "sell"}
            else 0
        )
        popup_height = (
            (vertical_padding * 4)
            + title_height
            + digit_height
            + cost_height
            + button_height
            + instruction_height
            + unit(54)
        )
        popup_height = min(max(unit(220), popup_height), self.height - (outer_margin * 2))
        popup_rect = pygame.Rect(
            (self.width - popup_width) // 2,
            (self.height - popup_height) // 2,
            popup_width,
            popup_height,
        )
        title_top = popup_rect.top + vertical_padding
        quantity_y = title_top + title_height + vertical_padding
        digits_left = popup_rect.centerx - ((digit_width * 2) + control_gap) // 2
        digits = [
            pygame.Rect(digits_left, quantity_y, digit_width, digit_height),
            pygame.Rect(
                digits_left + digit_width + control_gap, quantity_y, digit_width, digit_height
            ),
        ]
        cost_y = quantity_y + digit_height + unit(12)
        button_y = cost_y + cost_height + unit(18)
        buttons = {
            "confirm": pygame.Rect(
                popup_rect.centerx - unit(12) - button_width, button_y, button_width, button_height
            ),
            "cancel": pygame.Rect(
                popup_rect.centerx + unit(12), button_y, button_width, button_height
            ),
        }
        instruction_top = buttons["confirm"].bottom + vertical_padding
        return {
            "popup_rect": popup_rect,
            "title_lines": title_lines,
            "title_top": title_top,
            "quantity_y": quantity_y,
            "digits": digits,
            "buttons": buttons,
            "cost_y": cost_y,
            "instruction_lines": instruction_lines,
            "instruction_top": instruction_top,
            "text_width": text_width,
        }

    def digit_rects(self) -> list[pygame.Rect]:
        """Return clickable tens/ones rectangles in index order [tens, ones]."""
        return list(self._layout["digits"])

    def button_rects(self) -> dict[str, pygame.Rect]:
        """Return clickable Confirm/Cancel button rectangles."""
        return dict(self._layout["buttons"])

    @property
    def quantity(self):
        """Get current quantity."""
        return self.tens * 10 + self.ones

    def _type_quantity(self, text: str) -> None:
        """Replace only the selected decimal digit when the result is in stock."""
        if self.focus_control not in {"tens", "ones"}:
            return
        digit = int(text)
        place = 10 if self.selected_place else 1
        current_digit = (self.quantity // place) % 10
        value = self.quantity + (digit - current_digit) * place
        if value <= self.max_quantity:
            self.tens, self.ones = divmod(value, 10)

    def _backspace_quantity(self) -> None:
        """Clear the selected digit without changing focus or the other digits."""
        self._type_quantity("0")

    def _focus_order(self) -> list[str]:
        return ["tens", "ones", "confirm", "cancel"]

    def _set_focus(self, control: str) -> None:
        if control not in self._focus_order():
            return
        self.focus_control = control
        if control == "tens":
            self.selected_place = 1
        elif control == "ones":
            self.selected_place = 0

    def _move_focus(self, delta: int) -> None:
        order = self._focus_order()
        index = order.index(self.focus_control) if self.focus_control in order else 1
        self._set_focus(order[(index + delta) % len(order)])

    def draw_popup(self, background_draw_func=None):
        """Draw the quantity popup over the current screen."""
        # Draw background if provided
        if background_draw_func:
            background_draw_func()
        else:
            self.screen.fill(self.BLACK)

        # Draw semi-transparent overlay
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        # Draw popup background
        pygame.draw.rect(self.screen, self.POPUP_BG, self.popup_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.popup_rect, 3)
        draw_popup_close_button(self.screen, self.popup_rect, self.small_font)

        title_y = self._layout["title_top"]
        for title_line in self._layout["title_lines"]:
            title_text = self.title_font.render(title_line, True, self.GOLD)
            title_rect = title_text.get_rect(centerx=self.popup_rect.centerx, top=title_y)
            self.screen.blit(title_text, title_rect)
            title_y += title_text.get_height()

        # Quantity selector with tens and ones
        qty_label = self.normal_font.render("Quantity:", True, self.WHITE)
        label_rect = qty_label.get_rect(
            right=self.digit_rects()[0].left - self.metrics.unit(24),
            centery=self.digit_rects()[0].centery,
        )
        self.screen.blit(qty_label, label_rect)

        # Tens place
        tens_highlight, ones_highlight = self.digit_rects()
        if self.focus_control == "tens":
            pygame.draw.rect(self.screen, self.HIGHLIGHT_BG, tens_highlight)
            pygame.draw.rect(self.screen, self.GOLD, tens_highlight, 2)
            tens_color = self.GOLD
        else:
            tens_color = self.WHITE

        tens_text = self.title_font.render(str(self.tens), True, tens_color)
        self.screen.blit(tens_text, tens_text.get_rect(center=tens_highlight.center))

        # Ones place
        if self.focus_control == "ones":
            pygame.draw.rect(self.screen, self.HIGHLIGHT_BG, ones_highlight)
            pygame.draw.rect(self.screen, self.GOLD, ones_highlight, 2)
            ones_color = self.GOLD
        else:
            ones_color = self.WHITE

        ones_text = self.title_font.render(str(self.ones), True, ones_color)
        self.screen.blit(ones_text, ones_text.get_rect(center=ones_highlight.center))

        # Total cost/value
        cost_y = self._layout["cost_y"]
        if self.unit_cost > 0:
            total_value = self.quantity * self.unit_cost
            if self.action == "sell":
                cost_text = self.normal_font.render(f"Total Value: {total_value}g", True, self.GOLD)
            elif self.action == "buy":
                cost_text = self.normal_font.render(f"Total Cost: {total_value}g", True, self.GOLD)
            else:
                cost_text = None

            if cost_text:
                cost_rect = cost_text.get_rect(centerx=self.popup_rect.centerx, top=cost_y)
                self.screen.blit(cost_text, cost_rect)

        # Instructions
        instr_y = self._layout["instruction_top"]
        for instruction_line in self._layout["instruction_lines"]:
            instruction = self.small_font.render(instruction_line, True, self.GRAY)
            instr_rect = instruction.get_rect(centerx=self.popup_rect.centerx, top=instr_y)
            self.screen.blit(instruction, instr_rect)
            instr_y += instruction.get_height()

        for label, rect in self.button_rects().items():
            focused = self.focus_control == label
            disabled_confirm = label == "confirm" and self.quantity <= 0
            fill_color = self.HIGHLIGHT_BG if focused else self.POPUP_BG
            border_color = self.GOLD if focused else self.BORDER_COLOR
            text_color = self.GRAY if disabled_confirm else (self.GOLD if focused else self.WHITE)
            pygame.draw.rect(self.screen, fill_color, rect)
            pygame.draw.rect(self.screen, border_color, rect, 2)
            text = self.small_font.render(label.title(), True, text_color)
            text_rect = text.get_rect(center=rect.center)
            self.screen.blit(text, text_rect)

    def configure(self, background_draw_func=None, flush_events=False, require_key_release=False):
        """Build a guarded numeric editor on the shared runtime."""
        background = self._get_background_surface() if background_draw_func is None else None

        def draw_background():
            if background_draw_func is not None:
                background_draw_func()
            else:
                self.screen.fill((0, 0, 0))
                self.screen.blit(background, (0, 0))

        def draw():
            self.draw_popup(draw_background)

        def layout():
            self.metrics = self.presenter.layout_metrics
            self._layout = self._calculate_layout()
            self.popup_rect = self._layout["popup_rect"]
            self.popup_width, self.popup_height = self.popup_rect.size
            self.popup_x, self.popup_y = self.popup_rect.topleft

        def adjust(delta):
            if self.focus_control not in {"ones", "tens"}:
                return
            old = self.quantity
            if self.selected_place == 0:
                self.ones = max(0, min(9, self.ones + delta))
            else:
                self.tens = max(0, min(self.max_quantity // 10, self.tens + delta))
            if self.quantity > self.max_quantity:
                self.tens, self.ones = divmod(old, 10)

        def handle(event):
            if event.pressed and event.command is UiCommand.CANCEL:
                return state.finish()
            if event.pressed and event.command is UiCommand.CONFIRM:
                return (
                    state.finish(None if self.focus_control == "cancel" else self.quantity)
                    if self.focus_control == "cancel" or self.quantity > 0
                    else None
                )
            if event.pressed and event.command in (
                UiCommand.NAVIGATE_LEFT,
                UiCommand.NAVIGATE_RIGHT,
            ):
                delta = -1 if event.command is UiCommand.NAVIGATE_LEFT else 1
                self._move_focus(delta)
            if event.pressed and event.command in (UiCommand.NAVIGATE_UP, UiCommand.NAVIGATE_DOWN):
                adjust(1 if event.command is UiCommand.NAVIGATE_UP else -1)
            if event.scroll:
                adjust(1 if event.scroll > 0 else -1)
            if event.pressed and event.command is UiCommand.DELETE:
                self._backspace_quantity()
            if (
                (event.pressed or event.source == "text")
                and len(event.text) == 1
                and event.text in "0123456789"
            ):
                self._type_quantity(event.text)
            if event.pointer is not None and event.pressed is not False:
                if (
                    event.pressed
                    and event.button == 1
                    and popup_close_rect(self.popup_rect).collidepoint(event.pointer)
                ):
                    return state.finish()
                hit = hit_index(self.digit_rects(), event.pointer)
                if hit is not None:
                    self._set_focus("tens" if hit == 0 else "ones")
                for label, rect in self.button_rects().items():
                    if rect.collidepoint(event.pointer):
                        self._set_focus(label)
                        if event.pressed and event.button == 1:
                            if label == "cancel":
                                return state.finish()
                            return state.finish(self.quantity) if self.quantity > 0 else None
            return None

        state = SharedScreen(
            self,
            draw,
            handle,
            layout=layout,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        return state

    def show(self, background_draw_func=None, flush_events=False, require_key_release=False):
        """Run the editor from a caller outside the shared stack."""
        return run_screen(self.configure(background_draw_func, flush_events, require_key_release))

    def _get_background_surface(self):
        return _get_safe_background_surface(self.presenter, self.screen)


class CodeEntryPopup:
    """Popup for entering a 4-digit code."""

    def __init__(self, presenter, title: str, message: str):
        self.presenter = presenter
        self.screen = presenter.screen
        self.width = presenter.width
        self.height = presenter.height
        self.title = title
        self.message = message
        self.digits = [0, 0, 0, 0]
        self.selected_digit = 0

        self.WHITE = (255, 255, 255)
        self.GOLD = (218, 165, 32)
        self.GRAY = (128, 128, 128)
        self.BORDER_COLOR = (200, 200, 200)
        self.HIGHLIGHT_BG = (60, 60, 80)
        self.POPUP_BG = (20, 20, 30)

        self.title_font = presenter.title_font
        self.normal_font = presenter.normal_font
        self.small_font = presenter.small_font

        self._layout()

    def digit_rects(self) -> list[pygame.Rect]:
        """Return clickable code digit rectangles."""
        digit_y = self.popup_y + 130
        spacing = 72
        start_x = self.popup_rect.centerx - (spacing * 3) // 2
        return [
            pygame.Rect(start_x + idx * spacing - 24, digit_y - 8, 48, 64)
            for idx in range(len(self.digits))
        ]

    def button_rects(self) -> dict[str, pygame.Rect]:
        """Return clickable Confirm/Cancel button rectangles."""
        button_y = self.popup_y + 204
        return {
            "confirm": pygame.Rect(self.popup_rect.centerx - 150, button_y, 130, 34),
            "cancel": pygame.Rect(self.popup_rect.centerx + 20, button_y, 130, 34),
        }

    def draw_popup(self, background_draw_func):
        if background_draw_func:
            background_draw_func()

        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(180)
        overlay.fill((0, 0, 0))
        self.screen.blit(overlay, (0, 0))

        pygame.draw.rect(self.screen, self.POPUP_BG, self.popup_rect)
        pygame.draw.rect(self.screen, self.BORDER_COLOR, self.popup_rect, 3)
        draw_popup_close_button(self.screen, self.popup_rect, self.small_font)

        title_text = self.title_font.render(self.title, True, self.GOLD)
        title_rect = title_text.get_rect(centerx=self.popup_rect.centerx, top=self.popup_y + 18)
        self.screen.blit(title_text, title_rect)

        message_text = self.normal_font.render(self.message, True, self.WHITE)
        message_rect = message_text.get_rect(centerx=self.popup_rect.centerx, top=self.popup_y + 72)
        self.screen.blit(message_text, message_rect)

        self.popup_y + 130
        spacing = 72
        start_x = self.popup_rect.centerx - (spacing * 3) // 2
        for idx, digit in enumerate(self.digits):
            start_x + idx * spacing
            rect = self.digit_rects()[idx]
            if idx == self.selected_digit:
                pygame.draw.rect(self.screen, self.HIGHLIGHT_BG, rect)
                pygame.draw.rect(self.screen, self.GOLD, rect, 2)
                color = self.GOLD
            else:
                pygame.draw.rect(self.screen, self.POPUP_BG, rect)
                pygame.draw.rect(self.screen, self.BORDER_COLOR, rect, 1)
                color = self.WHITE
            digit_text = self.title_font.render(str(digit), True, color)
            digit_rect = digit_text.get_rect(center=rect.center)
            self.screen.blit(digit_text, digit_rect)

        instructions = self.small_font.render(
            "UP/DOWN: Adjust | LEFT/RIGHT: Move | ENTER: Confirm | ESC: Cancel",
            True,
            self.GRAY,
        )
        instructions_rect = instructions.get_rect(
            centerx=self.popup_rect.centerx, top=self.popup_y + 220
        )
        self.screen.blit(instructions, instructions_rect)

        for label, rect in self.button_rects().items():
            pygame.draw.rect(
                self.screen, self.HIGHLIGHT_BG if label == "confirm" else self.POPUP_BG, rect
            )
            pygame.draw.rect(
                self.screen, self.GOLD if label == "confirm" else self.BORDER_COLOR, rect, 2
            )
            text = self.small_font.render(
                label.title(), True, self.GOLD if label == "confirm" else self.WHITE
            )
            text_rect = text.get_rect(center=rect.center)
            self.screen.blit(text, text_rect)

    def configure(self, background_draw_func=None, flush_events=False, require_key_release=False):
        """Build a guarded numeric editor on the shared runtime."""
        background = self._get_background_surface() if background_draw_func is None else None

        def draw_background():
            if background_draw_func is not None:
                background_draw_func()
            else:
                self.screen.fill((0, 0, 0))
                self.screen.blit(background, (0, 0))

        def draw():
            self.draw_popup(draw_background)

        layout = self._layout

        def adjust(delta):
            self.digits[self.selected_digit] = max(
                0, min(9, self.digits[self.selected_digit] + delta)
            )

        def handle(event):
            if event.pressed and event.command is UiCommand.CANCEL:
                return state.finish()
            if event.pressed and event.command is UiCommand.CONFIRM:
                return state.finish("".join(map(str, self.digits)))
            if event.pressed and event.command in (
                UiCommand.NAVIGATE_LEFT,
                UiCommand.NAVIGATE_RIGHT,
            ):
                delta = -1 if event.command is UiCommand.NAVIGATE_LEFT else 1
                self.selected_digit = max(0, min(3, self.selected_digit + delta))
            if event.pressed and event.command in (UiCommand.NAVIGATE_UP, UiCommand.NAVIGATE_DOWN):
                adjust(1 if event.command is UiCommand.NAVIGATE_UP else -1)
            if event.scroll:
                adjust(1 if event.scroll > 0 else -1)
            if event.pressed and event.command is UiCommand.DELETE:
                self.digits[self.selected_digit] = 0
            if (
                (event.pressed or event.source == "text")
                and len(event.text) == 1
                and event.text in "0123456789"
            ):
                self.digits[self.selected_digit] = int(event.text)
            if event.pointer is not None and event.pressed is not False:
                if (
                    event.pressed
                    and event.button == 1
                    and popup_close_rect(self.popup_rect).collidepoint(event.pointer)
                ):
                    return state.finish()
                hit = hit_index(self.digit_rects(), event.pointer)
                if hit is not None:
                    self.selected_digit = hit
                for label, rect in self.button_rects().items():
                    if rect.collidepoint(event.pointer):
                        pass
                        if event.pressed and event.button == 1:
                            if label == "cancel":
                                return state.finish()
                            return state.finish("".join(map(str, self.digits)))
            return None

        state = SharedScreen(
            self,
            draw,
            handle,
            layout=layout,
            flush_events=flush_events,
            require_key_release=require_key_release,
        )
        return state

    def show(self, background_draw_func=None, flush_events=False, require_key_release=False):
        """Run the editor from a caller outside the shared stack."""
        return run_screen(self.configure(background_draw_func, flush_events, require_key_release))

    def _get_background_surface(self):
        return _get_safe_background_surface(self.presenter, self.screen)

    def _layout(self):
        """Reflow modal geometry on the active display."""
        self.popup_width = 560
        self.popup_height = 260
        self.popup_x = (self.width - self.popup_width) // 2
        self.popup_y = (self.height - self.popup_height) // 2
        self.popup_rect = pygame.Rect(
            self.popup_x, self.popup_y, self.popup_width, self.popup_height
        )
