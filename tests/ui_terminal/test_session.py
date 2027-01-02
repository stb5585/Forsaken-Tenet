"""Real-engine terminal workflow regressions, without a graphical display."""

import random
from unittest.mock import Mock

import pytest

from src.core import abilities, dungeon_interactions, items, map_tiles
from src.core.enemies import GreenSlime
from src.core.player.creation import create_player_character
from src.core.progression import purchase_node
from src.core.randomness import using_random_source
from src.ui_common.input import UiCommand
from src.ui_terminal.combat import AbandonPlaytest, run_combat
from src.ui_terminal.session import TerminalApplication, map_lines, position, supported_path
from tests.test_framework import TestGameState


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
    menu = ScriptedMenu(
        "Human",
        "Warrior",
        "Retrieve items",
        "Health Potion",
        "Maximum",
        "Confirm 5",
        "Retrieve items",
        "Mana Potion",
        "Maximum",
        "Confirm 2",
        None,
        "Piercing Strike",
        "Floor 1",
    )
    with using_random_source(random.Random(1337)):
        app = TerminalApplication(menu)
        app.player_char = app.new_character()
        player = app.player_char
        assert player.player_level() == 1
        assert len(player.storage["Health Potion"]) == 5
        assert "Health Potion" not in player.inventory
        from src.ui_terminal.town import barracks

        barracks(player, menu)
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
    assert "stair landing" in app.last_message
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
    # This verifies abandonment at the first player choice, not survival of
    # an enemy-first opening hit on a freshly generated low-level character.
    warrior.health.current = warrior.health.max = 1000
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
    engine.encounter.living_members = []
    engine.attacker.spellbook = {}
    engine.target_scope_for_action.return_value = "self"
    intent = object()
    engine.prepare_intent.return_value = intent
    menu = ScriptedMenu(None, "Keep playing", "Attack")
    # Stub HUD only: the actual engine path is covered above.
    from unittest.mock import patch

    with patch("src.ui_terminal.combat._combat_body", return_value=[]):
        assert _select_intent(engine, menu, []).intent is intent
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
    with using_random_source(random.Random(1337)):
        player = create_player_character("Human", "Mage")
        assert purchase_node(player, "mage.ability.firebolt").success
        potion = items.HealthPotion()
        player.modify_inventory(potion)
        # A real potion target that also survives an enemy-first opening hit.
        player.health.max = max(40, player.health.max)
        player.health.current = player.health.max - 10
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


def test_door_cancel_then_unlock_and_enter(warrior):
    app = TerminalApplication(ScriptedMenu("Cancel", "Use Old Key"))
    app.player_char = warrior
    app._random_combat = False
    warrior.change_location(1, 1, 1)
    warrior.facing = "east"
    door = map_tiles.LockedDoor(2, 1, 1)
    warrior.world_dict = {(1, 1, 1): map_tiles.EmptyCavePath(1, 1, 1), (2, 1, 1): door}
    warrior.modify_inventory(items.OldKey())
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(warrior) == (1, 1, 1)
    assert "locked door" in app.last_message
    app.interact()
    assert door.locked and len(warrior.inventory["Old Key"]) == 1
    app.interact()
    assert door.open and not door.locked and "Old Key" not in warrior.inventory
    app.interact()  # No additional cost.
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(warrior) == (2, 1, 1) and door.visited


def test_locked_chest_consumes_key_only_on_consent_and_rewards_once(warrior):
    app = TerminalApplication(ScriptedMenu("Cancel", "Use Key"))
    app.player_char = warrior
    warrior.change_location(1, 1, 1)
    warrior.facing = "east"
    chest = map_tiles.LockedChestRoom(2, 1, 1)
    chest.mimic_outcome = False
    chest.loot = items.HealthPotion
    warrior.world_dict = {(1, 1, 1): map_tiles.EmptyCavePath(1, 1, 1), (2, 1, 1): chest}
    warrior.modify_inventory(items.Key())
    app.interact()
    assert chest.locked and not chest.open and len(warrior.inventory["Key"]) == 1
    app.interact()
    assert chest.open and chest.lock_recovered and "Key" not in warrior.inventory
    assert len(warrior.inventory["Health Potion"]) == 1
    assert len(warrior.special_inventory["Chest Lock"]) == 1
    app.interact()
    assert len(warrior.inventory["Health Potion"]) == 1
    assert len(warrior.special_inventory["Chest Lock"]) == 1


def test_chest_mimic_victory_required_before_loot(warrior, monkeypatch):
    app = TerminalApplication(ScriptedMenu())
    app.player_char = warrior
    warrior.change_location(1, 1, 1)
    chest = map_tiles.UnlockedChestRoom(2, 1, 1)
    chest.loot = items.HealthPotion
    chest.mimic_outcome = True
    warrior.world_dict = {(1, 1, 1): map_tiles.EmptyCavePath(1, 1, 1), (2, 1, 1): chest}

    def flee(*args, **kwargs):
        assert chest.enemy.name == "Mimic"
        assert not chest.open
        return Mock(result="flee")

    monkeypatch.setattr("src.ui_terminal.session.run_combat", flee)
    app.interact_chest(chest)
    assert not chest.open and chest.mimic_outcome
    assert "Health Potion" not in warrior.inventory
    assert dungeon_interactions.complete_chest(warrior, chest, type(chest).__name__) == ((), ())

    # Real engine settlement against a deliberately weakened test mimic, not a balance claim.
    original = dungeon_interactions.chest_mimic

    def weakened(*args):
        enemy = original(*args)
        enemy.health.current = 1
        return enemy

    monkeypatch.setattr("src.ui_terminal.session.run_combat", run_combat)
    monkeypatch.setattr(dungeon_interactions, "chest_mimic", weakened)
    app.menu.choices = iter(["Attack"] * 50)
    with using_random_source(random.Random(1337)):
        app.interact_chest(chest)
    assert chest.open and chest.enemy is None
    assert len(warrior.inventory["Health Potion"]) >= 1
    assert warrior.kill_dict["Aberration"]["Mimic"] == 1


def test_authored_stair_route_and_ladders(warrior):
    app = TerminalApplication(ScriptedMenu())
    app.player_char = warrior
    app._random_combat = False
    warrior.change_location(3, 1, 1)
    warrior.facing = "north"
    start = warrior.gameplay_stats["stairs_used"]
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(warrior) == (3, 1, 2)
    assert warrior.world_dict[(3, 0, 1)].visited
    assert warrior.world_dict[position(warrior)].visited
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(warrior) == (3, 1, 1)
    assert warrior.gameplay_stats["stairs_used"] == start + 2
    warrior.change_location(0, 19, 2)
    app.use_stairs(1)
    assert position(warrior) == (0, 19, 3)
    app.use_stairs(-1)
    assert position(warrior) == (0, 19, 2)
    assert warrior.gameplay_stats["stairs_used"] == start + 4


def test_stair_landing_on_unported_tile_refused_before_stepping(warrior):
    app = TerminalApplication(ScriptedMenu())
    app.player_char = warrior
    warrior.change_location(1, 1, 1)
    warrior.facing = "east"
    stair = map_tiles.StairsDown(2, 1, 1)
    warrior.world_dict = {
        (1, 1, 1): map_tiles.EmptyCavePath(1, 1, 1),
        (2, 1, 1): stair,
        (2, 1, 2): map_tiles.StairsUp(2, 1, 2),
        (3, 1, 2): map_tiles.FinalBlocker(3, 1, 2),
    }
    before = dict(warrior.gameplay_stats)
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(warrior) == (1, 1, 1)
    assert not stair.visited and warrior.gameplay_stats == before
    assert "stair landing" in app.last_message


def test_trap_warning_then_one_use_damage(warrior):
    app = TerminalApplication(ScriptedMenu())
    app.player_char = warrior
    app._random_combat = False
    warrior.change_location(1, 1, 2)
    warrior.facing = "east"
    warrior.spellbook["Skills"]["Find Traps"] = abilities.FindTraps()
    trap = map_tiles.EmptyCavePath(2, 1, 2)
    trap.trap_type = "Tripwire"
    warrior.world_dict = {(1, 1, 2): map_tiles.EmptyCavePath(1, 1, 2), (2, 1, 2): trap}

    class TrapRng(random.Random):
        def random(self):
            return 0.0

    health = warrior.health.current
    with using_random_source(TrapRng(1337)):
        app.move(UiCommand.DUNGEON_MOVE_FORWARD)
        assert position(warrior) == (1, 1, 2)
        assert trap.trap_warned and not trap.trap_triggered
        assert "stops before entering" in app.last_message
        app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert trap.trap_triggered and warrior.health.current < health
    assert "arrow" in app.last_message
    assert map_tiles.pop_trap_feedback(warrior) == []
    after = warrior.health.current
    app.move(UiCommand.DUNGEON_TURN_AROUND)
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    app.move(UiCommand.DUNGEON_TURN_AROUND)
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert warrior.health.current == after


def test_gathering_uses_specialist_and_one_time_rules(warrior):
    druid = TestGameState.create_player(class_name="Druid", level=30)
    tile = map_tiles.EmptyCavePath(1, 1, 1)
    tile.gathering_resource = "acorn"
    tile.gathering_available = True
    app = TerminalApplication(ScriptedMenu())
    for player in (warrior, druid):
        player.change_location(1, 1, 1)
        player.world_dict = {(1, 1, 1): tile}
        app.player_char = player
        app.interact()
    assert "Acorn" not in warrior.inventory
    assert len(druid.inventory["Acorn"]) == 1 and tile.gathering_harvested
    app.interact()
    assert len(druid.inventory["Acorn"]) == 1


def test_fire_damage_resolves_before_encounter(warrior):
    app = TerminalApplication(ScriptedMenu())
    app.player_char = warrior
    app._random_combat = False
    warrior.change_location(1, 1, 1)
    warrior.facing = "east"
    warrior.health.current = 1
    fire = map_tiles.FirePath(2, 1, 1)
    warrior.world_dict = {(1, 1, 1): map_tiles.EmptyCavePath(1, 1, 1), (2, 1, 1): fire}
    with using_random_source(random.Random(1337)):
        app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert warrior.in_town()
    assert any(title == "Defeat" for title, _ in app.menu.messages)
