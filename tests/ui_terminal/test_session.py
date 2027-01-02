"""Real-engine terminal workflow regressions, without a graphical display."""

import random
from unittest.mock import Mock

import pytest

from src.core import items, map_tiles
from src.core.enemies import GreenSlime
from src.core.player.creation import create_player_character
from src.core.progression import purchase_node
from src.core.randomness import using_random_source
from src.ui_common.input import UiCommand
from src.ui_terminal.combat import AbandonPlaytest, run_combat
from src.ui_terminal.session import TerminalApplication, map_lines, position, supported_path


class ScriptedMenu:
    """Select explicitly named options to exercise the same interactive controller."""

    def __init__(self, *choices):
        self.choices = iter(choices)
        self.messages = []

    def choose(self, title, options, **kwargs):
        choice = next(self.choices)
        if choice is None:
            return None
        return next(i for i, option in enumerate(options) if option.startswith(choice))

    def message(self, title, message):
        self.messages.append((title, message))


@pytest.fixture
def warrior():
    return create_player_character("Human", "Warrior")


def test_new_character_progression_and_opening_encounter():
    menu = ScriptedMenu("Human", "Warrior", "Piercing Strike", "Floor 1")
    with using_random_source(random.Random(1337)):
        app = TerminalApplication(menu)
        app.player_char = app.new_character()
        player = app.player_char
        assert player.player_level() == 1
        assert len(player.inventory["Health Potion"]) == 5
        assert len({id(potion) for potion in player.inventory["Health Potion"]}) == 5
        assert not player.storage
        app.progression()
        assert "Piercing Strike" in player.spellbook["Skills"]
        assert player.progression.unspent_points == 0
        app.choose_floor()
        assert isinstance(player.world_dict[position(player)], map_tiles.CavePath0)
        assert not player.main_story["arrival_scene_seen"]
    # Isolate the fight RNG from world placement/progression so combat
    # evidence is repeatable even when the map's own trap seed changes.
    menu.choices = iter(["Green Slime"] + ["Attack"] * 30)
    with using_random_source(random.Random(1337)):
        app.practice_encounter()
    assert app.last_message == "Combat: victory"
    assert player.level.exp > 0
    assert player.kill_dict["Slime"]["Green Slime"] == 1
    assert player.state == "normal"
    assert not player._active_combat
    assert player.world_dict[position(player)].enemy is None
    assert any("Combat result: victory" == title for title, _ in menu.messages)


def test_ordinary_movement_and_unsupported_interaction_boundary(warrior):
    app = TerminalApplication(ScriptedMenu())
    app.player_char = warrior
    app._random_combat = False
    warrior.change_location(1, 1, 1)
    warrior.facing = "east"
    current = map_tiles.CavePath0(1, 1, 1)
    next_tile = map_tiles.CavePath0(2, 1, 1)
    stairs = map_tiles.StairsDown(3, 1, 1)
    warrior.world_dict = {(1, 1, 1): current, (2, 1, 1): next_tile, (3, 1, 1): stairs}
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(warrior) == (2, 1, 1)
    assert next_tile.visited and stairs.near
    before = dict(warrior.gameplay_stats)
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(warrior) == (2, 1, 1)
    assert warrior.gameplay_stats == before
    assert not stairs.visited
    assert "unported" in app.last_message
    assert not supported_path(stairs)
    assert ">" in "\n".join(map_lines(warrior))
    app.move(UiCommand.DUNGEON_TURN_LEFT)
    assert warrior.facing == "north"


def test_discard_does_not_award_unfinished_combat(warrior):
    tile = map_tiles.CavePath0(1, 1, 1)
    warrior.change_location(1, 1, 1)
    warrior.world_dict[(1, 1, 1)] = tile
    tile.enemy = GreenSlime()
    warrior.state = "fight"
    menu = ScriptedMenu("Abandon playtest", "Discard")
    gold = warrior.gold
    with using_random_source(random.Random(1337)), pytest.raises(AbandonPlaytest):
        run_combat(warrior, tile, menu)
    assert warrior.level.exp == 0 and warrior.gold == gold
    assert not warrior.kill_dict


def test_declined_discard_retries_selection_without_pre_turn():
    from src.ui_terminal.combat import _select_intent

    engine = Mock()
    engine.available_actions = ["Attack"]
    engine.attacker.spellbook = {}
    engine.target_scope_for_action.return_value = "self"
    intent = object()
    engine.prepare_intent.return_value = intent
    menu = ScriptedMenu(None, "Keep playing", "Attack")
    # Stub HUD only: the actual engine path is covered above.
    from unittest.mock import patch

    with patch("src.ui_terminal.combat._combat_body", return_value=[]):
        assert _select_intent(engine, menu, []) is intent
    engine.pre_turn.assert_not_called()
    engine.prepare_intent.assert_called_once_with("Attack", None)


def test_equipment_selection_uses_player_inventory(warrior):
    item = items.Jian()
    warrior.modify_inventory(item)
    original = warrior.equipment["Weapon"]
    app = TerminalApplication(ScriptedMenu("Jian", "Equip"))
    app.player_char = warrior
    app.equip_item()
    assert warrior.equipment["Weapon"] is item
    assert item.name not in warrior.inventory
    assert original in warrior.inventory[original.name]


def test_real_cast_and_consumable_use():
    player = create_player_character("Human", "Mage")
    assert purchase_node(player, "mage.ability.firebolt").success
    potion = items.HealthPotion()
    player.modify_inventory(potion)
    tile = map_tiles.CavePath0(1, 1, 1)
    player.change_location(1, 1, 1)
    player.world_dict[(1, 1, 1)] = tile
    tile.enemy = GreenSlime()
    player.state = "fight"
    initial_mana = player.mana.current
    menu = ScriptedMenu("Item: Health Potion", *(["Spell: Firebolt"] * 30))
    with using_random_source(random.Random(1337)):
        outcome = run_combat(player, tile, menu)
    assert outcome.result == "defeat"  # the slime's real Fire resistance matters
    assert potion.name not in player.inventory
    assert player.mana.current < initial_mana
    assert "casts Firebolt" in menu.messages[-1][1]
    assert "resistance reduces damage" in menu.messages[-1][1]
