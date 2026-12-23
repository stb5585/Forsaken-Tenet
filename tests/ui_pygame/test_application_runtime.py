"""Regressions for application-owned transitions and synchronous handoffs."""

import pygame
import pytest

from src.ui_pygame.gui.application_runtime import FunhouseEntryState, LoadProgressState
from src.ui_pygame.gui.runtime_state import FlowState, LegacyCallState, run_state
from src.ui_pygame.screen_runtime import ScreenRuntime

from .test_shared_flow_runtime import runtime
from .test_shared_flow_runtime import ui as ui


def test_load_progress_presents_before_work_and_completes_once(ui):
    presenter, _, frame, _ = ui
    observed = []
    presenter.draw_progress_popup_frame = lambda _header, _message, progress: observed.append(
        progress
    )

    def load():
        assert observed == [0.0]
        observed.append("restore")
        return "loaded"

    state = LoadProgressState(
        presenter, header="Load", message="Restoring", work=load, total_time=0
    )
    app = runtime(presenter, state)
    frame(app)
    assert observed == [0.0]
    frame(app, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert observed == [0.0, "restore", 1.0]
    assert app.running and presenter.screen.get_size() == (800, 600)
    frame(app)
    assert not app.running and state.result == "loaded"
    assert observed == [0.0, "restore", 1.0]


def test_quit_before_load_does_not_restore(ui):
    presenter, _, frame, _ = ui
    presenter.draw_progress_popup_frame = lambda *_: None
    state = LoadProgressState(
        presenter,
        header="Load",
        message="Restoring",
        work=lambda: pytest.fail("restored after quit"),
    )
    app = runtime(presenter, state)
    frame(app)
    frame(app, pygame.event.Event(pygame.QUIT))
    assert app.quit_requested and not state.work_done


def test_legacy_service_runs_only_after_frame_loop_returns(ui, monkeypatch):
    presenter, parent, _, _ = ui
    parent.presenter = presenter
    active_frame = False
    calls = []
    original = ScreenRuntime.run_frame

    def traced_frame(app):
        nonlocal active_frame
        assert not active_frame
        active_frame = True
        try:
            return original(app)
        finally:
            active_frame = False

    def service():
        assert not active_frame
        calls.append("service")
        return 42

    def flow():
        result = yield LegacyCallState(parent, service)
        calls.append(result)
        return "complete"

    monkeypatch.setattr(ScreenRuntime, "run_frame", traced_frame)
    monkeypatch.setattr("src.ui_pygame.screen_runtime._poll_pygame_events", lambda: [])
    action = flow()
    assert run_state(FlowState(parent, action, next(action))) == "complete"
    assert calls == ["service", 42]


def test_funhouse_transition_reflows_and_finishes_on_the_same_runtime(ui):
    presenter, _, frame, _ = ui
    draws = []
    state = FunhouseEntryState(
        presenter, lambda: draws.append(presenter.screen.get_size()), duration_ms=300
    )
    app = runtime(presenter, state)
    frame(app)
    frame(app, pygame.event.Event(pygame.VIDEORESIZE, size=(800, 600)))
    assert app.running and draws == [(1024, 768)]
    frame(app)
    assert not app.running and draws == [(1024, 768), (800, 600)]
