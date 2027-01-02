"""Resize-safe curses menu recovered from the archived reverse-highlight selector.

The original PopupMenu used fixed overlapping curses windows. Retain its
arrow/Enter selection semantics but draw into the current screen bounds.
"""

import curses
from textwrap import wrap

from src.ui_common.input import UiCommand

KEY_COMMANDS = {
    curses.KEY_UP: UiCommand.NAVIGATE_UP,
    ord("w"): UiCommand.NAVIGATE_UP,
    curses.KEY_DOWN: UiCommand.NAVIGATE_DOWN,
    ord("s"): UiCommand.NAVIGATE_DOWN,
    curses.KEY_HOME: UiCommand.FIRST,
    curses.KEY_END: UiCommand.LAST,
    curses.KEY_PPAGE: UiCommand.PAGE_PREVIOUS,
    curses.KEY_NPAGE: UiCommand.PAGE_NEXT,
    curses.KEY_ENTER: UiCommand.CONFIRM,
    10: UiCommand.CONFIRM,
    13: UiCommand.CONFIRM,
    27: UiCommand.CANCEL,
    ord("q"): UiCommand.CANCEL,
}


def terminal_text(value):
    """Keep output safe in character-cell terminals, including old SSH clients."""
    normalized = str(value).encode("ascii", errors="replace").decode("ascii")
    return "".join(char if char.isprintable() else " " for char in normalized)


class CursesMenu:
    """One blocking, resize-aware selector; never advances gameplay while idle."""

    def __init__(self, screen):
        self.screen = screen
        self.screen.keypad(True)

    def _line(self, row, content, attr=0):
        height, width = self.screen.getmaxyx()
        if 0 <= row < height and width > 1:
            try:
                self.screen.addnstr(row, 0, terminal_text(content), width - 1, attr)
            except curses.error:
                # A PTY may shrink between getmaxyx and addnstr. Only absorb
                # the resize race, not unrelated curses failures.
                if self.screen.getmaxyx() == (height, width):
                    raise

    def choose(self, title, options, *, body=(), cancel=True):
        """Return a selected index, or None when cancelled (including empty menus)."""
        if not options:
            return None
        selected = 0
        while True:
            height, width = self.screen.getmaxyx()
            self.screen.erase()
            if height < 7 or width < 24:
                self._line(0, "Resize terminal (24x7 min)")
                self.screen.refresh()
                if KEY_COMMANDS.get(self.screen.getch()) == UiCommand.CANCEL and cancel:
                    return None
                continue
            self._line(0, title, curses.A_BOLD)
            # Reserve at least two option rows, even in short phone panes.
            body_limit = max(0, height - 6)
            rows = tuple(body)
            # Keep the HP/turn header visible; spend remaining space on map
            # or recent action results rather than dropping the header.
            head = min(2, body_limit)
            tail = body_limit - head
            visible_body = (
                rows if len(rows) <= body_limit else rows[:head] + (rows[-tail:] if tail else ())
            )
            for index, line in enumerate(visible_body, 1):
                self._line(index, line)
            top = 1 + len(visible_body)
            page_size = max(1, height - top - 2)
            offset = min((selected // page_size) * page_size, max(0, len(options) - page_size))
            for index in range(offset, min(len(options), offset + page_size)):
                marker = "> " if index == selected else "  "
                self._line(
                    top + index - offset,
                    marker + f"{index + 1}. " + options[index],
                    curses.A_REVERSE if index == selected else 0,
                )
            self._line(
                height - 1,
                f"{selected + 1}/{len(options)} Up/Down Enter 1-9"
                + (" Esc/Q Back" if cancel else ""),
            )
            self.screen.refresh()
            key = self.screen.getch()
            if ord("1") <= key <= ord("9") and key - ord("1") < len(options):
                return key - ord("1")
            command = KEY_COMMANDS.get(key)
            if command == UiCommand.NAVIGATE_UP:
                selected = (selected - 1) % len(options)
            elif command == UiCommand.NAVIGATE_DOWN:
                selected = (selected + 1) % len(options)
            elif command == UiCommand.FIRST:
                selected = 0
            elif command == UiCommand.LAST:
                selected = len(options) - 1
            elif command == UiCommand.PAGE_PREVIOUS:
                selected = max(0, selected - page_size)
            elif command == UiCommand.PAGE_NEXT:
                selected = min(len(options) - 1, selected + page_size)
            elif command == UiCommand.CONFIRM:
                return selected
            elif command == UiCommand.CANCEL and cancel:
                return None

    def message(self, title, message):
        """Display a scrollable text report without truncating long combat logs."""
        offset = 0
        while True:
            height, width = self.screen.getmaxyx()
            lines = [
                line
                for paragraph in str(message).splitlines()
                for line in (wrap(terminal_text(paragraph), max(1, width - 1)) or [""])
            ]
            page_size = max(1, height - 2)
            offset = min(offset, max(0, len(lines) - page_size))
            self.screen.erase()
            self._line(0, title, curses.A_BOLD)
            for row, line in enumerate(lines[offset : offset + page_size], 1):
                self._line(row, line)
            self._line(height - 1, "Up/Down Scroll  Enter/Esc Back")
            self.screen.refresh()
            command = KEY_COMMANDS.get(self.screen.getch())
            if command in {UiCommand.CONFIRM, UiCommand.CANCEL}:
                return
            if command == UiCommand.NAVIGATE_UP:
                offset = max(0, offset - 1)
            elif command == UiCommand.NAVIGATE_DOWN:
                offset = min(max(0, len(lines) - page_size), offset + 1)
            elif command == UiCommand.PAGE_PREVIOUS:
                offset = max(0, offset - page_size)
            elif command == UiCommand.PAGE_NEXT:
                offset = min(max(0, len(lines) - page_size), offset + page_size)

    def text(self, title, *, default="", max_length=20):
        """Enter a short ASCII name; Escape cancels instead of committing it."""
        value = terminal_text(default)[:max_length]
        while True:
            self.screen.erase()
            self._line(0, title, curses.A_BOLD)
            self._line(2, value, curses.A_REVERSE)
            self._line(4, "Enter Confirm | Esc Cancel | Backspace Edit")
            self.screen.refresh()
            key = self.screen.getch()
            if key in (10, 13, curses.KEY_ENTER):
                return value.strip()
            if key == 27:
                return None
            if key in (curses.KEY_BACKSPACE, 8, 127):
                value = value[:-1]
            elif 32 <= key <= 126 and len(value) < max_length:
                value += chr(key)
