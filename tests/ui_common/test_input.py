"""Tests for platform-neutral presentation commands."""

from src.ui_common.input import UiCommand


def test_ui_commands_have_stable_serializable_values() -> None:
    assert UiCommand.DUNGEON_MOVE_FORWARD == "dungeon_move_forward"
    assert UiCommand.OPEN_MENU == "open_menu"


def test_dungeon_and_menu_commands_round_trip_through_serialized_values() -> None:
    commands = (
        (UiCommand.DUNGEON_MOVE_FORWARD, "dungeon_move_forward"),
        (UiCommand.DUNGEON_TURN_LEFT, "dungeon_turn_left"),
        (UiCommand.DUNGEON_TURN_RIGHT, "dungeon_turn_right"),
        (UiCommand.DUNGEON_TURN_AROUND, "dungeon_turn_around"),
        (UiCommand.DUNGEON_USE_STAIRS_UP, "dungeon_use_stairs_up"),
        (UiCommand.DUNGEON_USE_STAIRS_DOWN, "dungeon_use_stairs_down"),
        (UiCommand.DUNGEON_INTERACT, "dungeon_interact"),
        (UiCommand.OPEN_MAP, "open_map"),
        (UiCommand.OPEN_CHARACTER, "open_character"),
        (UiCommand.OPEN_MENU, "open_menu"),
        (UiCommand.DEBUG_LEVEL_UP, "debug_level_up"),
    )

    for command, serialized in commands:
        assert command.value == serialized
        assert UiCommand(serialized) is command
