"""Terminal menu keyboard/resize handling without curses initialization."""

import curses

from src.ui_terminal.menu import CursesMenu, terminal_text


class Screen:
    """Minimal terminal double that rejects any out-of-bounds draw."""

    def __init__(self, keys, size=(12, 35)):
        self.keys = iter(keys)
        self.size = size
        self.lines = []

    def keypad(self, _enabled):
        pass

    def getmaxyx(self):
        return self.size

    def erase(self):
        self.lines.clear()

    def refresh(self):
        pass

    def addnstr(self, row, col, text, limit, _attr):
        assert 0 <= row < self.size[0]
        assert col == 0 and limit < self.size[1]
        self.lines.append(text[:limit])

    def getch(self):
        key = next(self.keys)
        if key == curses.KEY_RESIZE:
            self.size = (9, 24)
        return key


def test_selection_survives_resize_and_scrolls():
    screen = Screen([curses.KEY_END, curses.KEY_RESIZE, 10])
    menu = CursesMenu(screen)
    assert menu.choose("Title", [f"Option {i}" for i in range(20)], body=["Long"] * 20) == 19
    assert any("20. Option 19" in line for line in screen.lines)


def test_numeric_selection_escape_and_empty_menu():
    menu = CursesMenu(Screen([ord("2"), 27]))
    assert menu.choose("Title", ["One", "Two"]) == 1
    assert menu.choose("Title", ["One"]) is None
    assert menu.choose("Title", []) is None


def test_scroll_message_and_safe_text():
    screen = Screen([curses.KEY_NPAGE, curses.KEY_RESIZE, 10])
    CursesMenu(screen).message("Log", "\n".join("Line " + str(i) for i in range(40)))
    assert terminal_text("hello\x1b[2J\nè") == "hello [2J ?"
    assert any("Line 10" in line for line in screen.lines)


def test_naming_handles_resize_backspace_and_cancel():
    menu = CursesMenu(Screen([127, ord("y"), curses.KEY_RESIZE, 10, 27]))
    assert menu.text("Name", default="Fox") == "Foy"
    assert menu.text("Name", default="Fairy") is None
