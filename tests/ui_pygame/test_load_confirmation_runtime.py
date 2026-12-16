"""Exercise load/confirmation stacks using real saves and normalized device events."""

from types import SimpleNamespace
from typing import get_type_hints

import pygame
import pytest

from src.ui_pygame import screen_runtime
from src.ui_pygame.gui.confirmation_popup import ConfirmationPopup
from src.ui_pygame.gui.input_guards import prepare_runtime_input
from src.ui_pygame.gui.load_game import LoadGameScreen
from src.ui_pygame.screen_runtime import ScreenRuntime, normalize_event


class Clock:
    """Advance deterministic frames without waiting on the display."""

    def tick(self, frames_per_second):
        return 16


@pytest.fixture
def ui(monkeypatch):
    pygame.font.init()
    monkeypatch.setattr(pygame.display, "flip", lambda: None)
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: [])
    monkeypatch.setattr(pygame.mouse, "get_pressed", lambda: (False, False, False))
    monkeypatch.setattr(
        screen_runtime, "_pointer_press_filter", screen_runtime.PointerPressFilter()
    )
    font = pygame.font.Font(None, 20)
    presenter = SimpleNamespace(
        screen=pygame.Surface((800, 600)),
        width=800,
        height=600,
        title_font=font,
        large_font=font,
        normal_font=font,
        small_font=font,
        handle_display_event=lambda event: False,
    )
    polls = []
    flips = []
    monkeypatch.setattr(pygame.display, "flip", lambda: flips.append(True))

    def frame(runtime, *events):
        def poll():
            polls.append(True)
            return list(events)

        monkeypatch.setattr(screen_runtime, "_poll_pygame_events", poll)
        return runtime.run_frame()

    return presenter, frame, polls, flips


def key(keycode, pressed=True):
    return pygame.event.Event(pygame.KEYDOWN if pressed else pygame.KEYUP, key=keycode)


def save_selector(tmp_path, monkeypatch, presenter):
    from src.core.save_system import SaveManager

    monkeypatch.setattr(SaveManager, "SAVE_DIR", str(tmp_path))
    monkeypatch.setattr(SaveManager, "TMP_DIR", str(tmp_path / "tmp"))
    (tmp_path / "broken.save").write_text("not a valid save\n")
    selector = LoadGameScreen(presenter).configure(["broken.save"])
    runtime = ScreenRuntime(presenter.screen, selector, clock=Clock(), presenter=presenter)
    return selector, runtime


@pytest.mark.parametrize("confirm", [False, True])
def test_real_save_deletion_requires_child_result_and_polls_once_per_frame(
    tmp_path, monkeypatch, ui, confirm
):
    presenter, frame, polls, flips = ui
    selector, runtime = save_selector(tmp_path, monkeypatch, presenter)
    frame(runtime, key(pygame.K_DELETE), key(pygame.K_RETURN))
    assert runtime.depth == 2
    assert isinstance(runtime.current, ConfirmationPopup)
    assert (tmp_path / "broken.save").exists()
    assert len(polls) == len(flips) == 1

    frame(runtime, key(pygame.K_DELETE, False), key(pygame.K_RETURN, False))
    frame(runtime, key(pygame.K_RETURN if confirm else pygame.K_ESCAPE))
    assert (tmp_path / "broken.save").exists() is not confirm
    if confirm:
        assert not runtime.running
        assert not selector.save_data
    else:
        assert runtime.current is selector
        assert selector.current_selection == 0
        frame(runtime, key(pygame.K_ESCAPE))  # A held cancel cannot dismiss the parent.
        assert runtime.current is selector
        frame(runtime, key(pygame.K_ESCAPE, False), key(pygame.K_ESCAPE))
        assert not runtime.running


def test_delete_failure_pushes_notice_and_cannot_repeat_the_delete(tmp_path, monkeypatch, ui):
    from src.core.save_system import SaveManager

    presenter, frame, _, _ = ui
    selector, runtime = save_selector(tmp_path, monkeypatch, presenter)
    calls = []
    monkeypatch.setattr(SaveManager, "delete_save", lambda name: calls.append(name) or False)
    frame(runtime, key(pygame.K_DELETE))
    frame(runtime, key(pygame.K_DELETE, False), key(pygame.K_RETURN))
    assert runtime.depth == 2
    assert runtime.current.message == "Could not delete broken.save."
    frame(runtime, key(pygame.K_RETURN))
    assert runtime.depth == 2
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_SPACE))
    assert runtime.current is selector
    assert calls == ["broken.save"]
    assert (tmp_path / "broken.save").exists()


def test_invalid_save_notice_returns_to_selection_and_preserves_quit(tmp_path, monkeypatch, ui):
    presenter, frame, _, _ = ui
    selector, runtime = save_selector(tmp_path, monkeypatch, presenter)
    frame(runtime, key(pygame.K_RETURN))
    assert isinstance(runtime.current, ConfirmationPopup)
    assert not runtime.current.show_buttons
    assert selector.selected_file is None
    frame(runtime, key(pygame.K_RETURN, False), key(pygame.K_SPACE))
    assert runtime.current is selector
    frame(runtime, key(pygame.K_DELETE), pygame.event.Event(pygame.QUIT))
    assert runtime.quit_requested and not runtime.running
    assert runtime.depth == 0
    assert (tmp_path / "broken.save").exists()


def test_native_touch_and_synthetic_mouse_do_not_duplicate_activation(tmp_path, monkeypatch, ui):
    presenter, frame, _, _ = ui
    selector, runtime = save_selector(tmp_path, monkeypatch, presenter)
    frame(runtime, key(pygame.K_DELETE))
    popup = runtime.current
    x, y = popup.button_rects()[1].center
    finger = pygame.event.Event(pygame.FINGERDOWN, finger_id=11, x=x / 800, y=y / 600)
    emulated = pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=(x, y), button=1, touch=True)
    assert normalize_event(emulated, (800, 600)) is None
    frame(runtime, finger, emulated)
    assert runtime.current is selector
    assert (tmp_path / "broken.save").exists()
    # A second finger must not activate the parent while the first is still down.
    frame(runtime, pygame.event.Event(pygame.FINGERDOWN, finger_id=12, x=0.75, y=0.95))
    assert runtime.current is selector


def test_controller_navigation_confirm_cancel_and_release_guards(tmp_path, monkeypatch, ui):
    presenter, frame, _, _ = ui
    selector, runtime = save_selector(tmp_path, monkeypatch, presenter)

    def button(number, pressed=True):
        return pygame.event.Event(
            pygame.JOYBUTTONDOWN if pressed else pygame.JOYBUTTONUP, instance_id=3, button=number
        )

    frame(runtime, button(2))
    assert isinstance(runtime.current, ConfirmationPopup)
    frame(runtime, pygame.event.Event(pygame.JOYHATMOTION, instance_id=3, hat=0, value=(1, 0)))
    assert runtime.current.current_selection == 1
    frame(runtime, button(0))  # No
    assert runtime.current is selector
    frame(runtime, button(0))
    assert runtime.current is selector  # Held confirm cannot open the corrupted-save notice.
    frame(runtime, button(0, False), button(1))
    assert not runtime.running
    assert (tmp_path / "broken.save").exists()


def test_display_replacement_updates_modal_parent_and_touch_hitboxes(tmp_path, monkeypatch, ui):
    presenter, frame, _, flips = ui
    selector, runtime = save_selector(tmp_path, monkeypatch, presenter)
    frame(runtime, key(pygame.K_DELETE))
    popup = runtime.current
    replacement = pygame.Surface((1200, 720))

    def resize(event):
        if event.type == pygame.WINDOWSIZECHANGED:
            presenter.screen = replacement
            presenter.width, presenter.height = replacement.get_size()
            return True
        return False

    presenter.handle_display_event = resize
    before = len(flips)
    frame(runtime, pygame.event.Event(pygame.WINDOWSIZECHANGED, x=1200, y=720))
    assert len(flips) == before + 1
    assert runtime.surface is popup.screen is selector.screen is replacement
    assert popup.popup_rect.center == (600, 360)
    assert selector.file_list_rect.right == 1200
    x, y = popup.button_rects()[1].center
    frame(runtime, pygame.event.Event(pygame.FINGERDOWN, finger_id=8, x=x / 1200, y=y / 720))
    assert runtime.current is selector
    assert (tmp_path / "broken.save").exists()


def test_popup_remains_cancellable_during_reveal_and_dwell(ui):
    presenter, frame, _, _ = ui
    popup = ConfirmationPopup(presenter, "Slow text", slow_print=True).configure(
        min_display_ms=5000
    )
    runtime = ScreenRuntime(presenter.screen, popup, clock=Clock(), presenter=presenter)
    frame(runtime, key(pygame.K_RETURN))
    assert runtime.current is popup
    frame(runtime, key(pygame.K_ESCAPE))
    assert not runtime.running
    assert popup.result is False


def test_long_popup_fits_smaller_display_and_scrolls(ui):
    presenter, frame, _, _ = ui
    presenter.screen = pygame.Surface((640, 360))
    presenter.width, presenter.height = presenter.screen.get_size()
    popup = ConfirmationPopup(presenter, "\n".join(["A line of text"] * 25)).configure()
    runtime = ScreenRuntime(presenter.screen, popup, clock=Clock(), presenter=presenter)
    frame(runtime, key(pygame.K_PAGEDOWN))
    assert presenter.screen.get_rect().contains(popup.popup_rect)
    assert popup.text_scroll > 0
    assert popup.popup_rect.contains(popup.button_rects()[0])


def test_runtime_flush_keeps_system_events_and_releases(monkeypatch):
    captured = []
    monkeypatch.setattr(pygame.event, "clear", lambda types: captured.extend(types))
    prepare_runtime_input(flush_events=True, require_key_release=True)
    assert pygame.KEYDOWN in captured
    assert pygame.TEXTEDITING in captured
    assert not {
        pygame.QUIT,
        pygame.WINDOWSIZECHANGED,
        pygame.KEYUP,
        pygame.FINGERUP,
        pygame.JOYBUTTONUP,
    }.intersection(captured)


def test_controller_connection_blocks_held_buttons_until_release(monkeypatch, ui):
    presenter, frame, _, _ = ui
    device = SimpleNamespace(
        init=lambda: None,
        quit=lambda: None,
        get_instance_id=lambda: 9,
        get_numbuttons=lambda: 2,
        get_button=lambda button: button == 0,
        get_numhats=lambda: 0,
    )
    monkeypatch.setattr(pygame.joystick, "Joystick", lambda index: device)
    popup = ConfirmationPopup(presenter, "Continue?").configure()
    runtime = ScreenRuntime(presenter.screen, popup, clock=Clock(), presenter=presenter)
    runtime._open_controller(0)
    frame(runtime, pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=9, button=0))
    assert runtime.current is popup
    frame(
        runtime,
        pygame.event.Event(pygame.JOYBUTTONUP, instance_id=9, button=0),
        pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=9, button=0),
    )
    assert not runtime.running


def test_new_runtime_annotations_resolve():
    for target in (
        normalize_event,
        ScreenRuntime.__init__,
        ConfirmationPopup.handle_input,
        LoadGameScreen.handle_input,
    ):
        get_type_hints(target)


def test_touch_paging_back_and_mouse_wheel_remain_usable(ui):
    from src.ui_common.input import UiCommand

    presenter, frame, _, _ = ui
    selector = LoadGameScreen(presenter).configure([])
    selector.save_data = [
        {"name": "Hero", "level": 1, "race": "Human", "class": "Warrior", "file": f"{i}.save"}
        for i in range(30)
    ]
    runtime = ScreenRuntime(presenter.screen, selector, clock=Clock(), presenter=presenter)
    frame(runtime, pygame.event.Event(pygame.MOUSEWHEEL, y=-3))
    assert selector.scroll_offset == 3
    assert selector.current_selection >= selector.scroll_offset
    frame(runtime)
    assert selector.scroll_offset == 3  # Rendering must not undo wheel scrolling.
    for command in (UiCommand.PAGE_NEXT, UiCommand.CANCEL):
        rect = selector.control_rects()[command]
        assert min(rect.size) >= 48
        frame(
            runtime,
            pygame.event.Event(
                pygame.FINGERDOWN, finger_id=1, x=rect.centerx / 800, y=rect.centery / 600
            ),
        )
        frame(
            runtime,
            pygame.event.Event(
                pygame.FINGERUP, finger_id=1, x=rect.centerx / 800, y=rect.centery / 600
            ),
        )
    assert not runtime.running
    assert selector.selected_file is None
    assert all(rect.height >= 48 for rect in selector.save_row_rects())


def test_missing_controller_driver_leaves_keyboard_usable(monkeypatch, ui):
    presenter, _, _, _ = ui
    popup = ConfirmationPopup(presenter, "Continue?").configure()
    runtime = ScreenRuntime(presenter.screen, popup, clock=Clock(), presenter=presenter)

    def unavailable():
        raise pygame.error("no joystick driver")

    monkeypatch.setattr(pygame.joystick, "init", unavailable)
    monkeypatch.setattr(screen_runtime, "_poll_pygame_events", lambda: [key(pygame.K_ESCAPE)])
    runtime.run()
    assert not runtime.running
    assert popup.result is False


def test_short_confirmation_renders_every_wrapped_line_at_native_font_size(ui):
    presenter, frame, _, _ = ui
    presenter.screen = pygame.Surface((1920, 1080))
    presenter.width, presenter.height = presenter.screen.get_size()
    font = pygame.font.Font(None, 34)
    rendered = []

    def render(text, *args):
        rendered.append(text)
        return font.render(text, *args)

    presenter.normal_font = SimpleNamespace(
        get_height=font.get_height, size=font.size, render=render
    )
    popup = ConfirmationPopup(presenter, "Delete broken.save? This cannot be undone.").configure()
    runtime = ScreenRuntime(presenter.screen, popup, clock=Clock(), presenter=presenter)
    frame(runtime)
    assert len(popup._wrapped_lines) > 1
    assert all(line in rendered for line in popup._wrapped_lines)
    assert not any("for more" in text for text in rendered)


def test_display_mode_replacement_is_seen_without_a_window_notification(tmp_path, monkeypatch, ui):
    presenter, frame, _, _ = ui
    selector, runtime = save_selector(tmp_path, monkeypatch, presenter)
    frame(runtime, key(pygame.K_DELETE))
    replacement = pygame.Surface((1024, 768))
    presenter.screen = replacement
    presenter.width, presenter.height = replacement.get_size()
    frame(runtime)
    assert runtime.surface is runtime.current.screen is selector.screen is replacement
    assert runtime.current.popup_rect.center == (512, 384)


def test_quit_preempts_a_buffered_destructive_confirmation(tmp_path, monkeypatch, ui):
    presenter, frame, _, _ = ui
    _, runtime = save_selector(tmp_path, monkeypatch, presenter)
    frame(runtime, key(pygame.K_DELETE))
    assert runtime.depth == 2
    frame(
        runtime, key(pygame.K_DELETE, False), key(pygame.K_RETURN), pygame.event.Event(pygame.QUIT)
    )
    assert runtime.quit_requested
    assert not runtime.running
    assert (tmp_path / "broken.save").exists()


def test_delivered_release_arms_modal_when_remote_key_state_lags(tmp_path, monkeypatch, ui):
    presenter, frame, _, _ = ui
    _, runtime = save_selector(tmp_path, monkeypatch, presenter)
    monkeypatch.setattr(pygame.key, "get_pressed", lambda: [1])
    frame(runtime, key(pygame.K_DELETE))
    assert isinstance(runtime.current, ConfirmationPopup)
    assert runtime.current._input_armed is False
    frame(runtime, key(pygame.K_DELETE, False), key(pygame.K_RETURN))
    assert not runtime.running
    assert not (tmp_path / "broken.save").exists()
