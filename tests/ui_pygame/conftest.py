"""Keep process input state independent between simulated application sessions."""

import pytest

from src.ui_pygame import screen_runtime


@pytest.fixture(autouse=True)
def reset_pointer_transition_state(monkeypatch):
    """Each UI test starts with a fresh application's pointer filter."""
    monkeypatch.setattr(
        screen_runtime, "_pointer_press_filter", screen_runtime.PointerPressFilter()
    )
