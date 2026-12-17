"""Combat pacing constants preserve readable intrinsic animations."""

from src.ui_pygame.gui.combat_manager.constants import (
    COMBAT_START_TRANSITION_FRAMES,
    DEFEAT_PAUSE_MS,
    ENEMY_PRE_ACTION_HOLD_FRAMES,
    ENEMY_RESULT_HOLD_FRAMES,
    FLEE_PAUSE_MS,
    POST_TURN_DELAY_FRAMES,
)
from src.ui_pygame.gui.combat_manager.outcomes import POST_DEATH_PAUSE_MS
from src.ui_pygame.gui.combat_view.animator import DEATH_ANIMATION_FRAMES


def test_automatic_combat_has_readable_holds():
    assert COMBAT_START_TRANSITION_FRAMES == 12
    assert ENEMY_PRE_ACTION_HOLD_FRAMES == 18
    assert ENEMY_RESULT_HOLD_FRAMES == 42
    assert POST_TURN_DELAY_FRAMES == 6
    assert DEFEAT_PAUSE_MS == 900
    assert FLEE_PAUSE_MS == 200
    assert POST_DEATH_PAUSE_MS == 900
    assert DEATH_ANIMATION_FRAMES == 18
