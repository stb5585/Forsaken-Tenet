"""Exercise authored expedition and special interactions through the terminal controller."""

import random
from collections import deque
from copy import deepcopy

import pytest

from src.core import items, map_tiles, opening_story, quest_access, quest_progress, special_dungeon
from src.core.combat.battle_engine import BattleEngine
from src.core.constants import (
    BASEMENT_BREACH,
    BASEMENT_STAIRS,
    BASEMENT_TUNNEL_ENTRY,
    CONSERVATORY_ENTRANCE,
    CONSERVATORY_EXIT,
    CONSERVATORY_GUARDS,
    CONSERVATORY_RECORDS,
    FOUNDRY_ENTRANCE,
    FOUNDRY_EXIT,
    FOUNDRY_GUARDS,
    FOUNDRY_RECORDS,
    FOUNDRY_RELEASE,
    GROTTO_CHANNEL,
    GROTTO_ENTRANCE,
    GROTTO_EXIT,
    GROTTO_POOL,
    SURVEY_CORRECTED_MARKER,
    SURVEY_ENTRANCE,
    SURVEY_EXIT,
    SURVEY_LEDGER,
    SURVEY_QUEST,
    WATCHPOST_ENTRANCE,
    WATCHPOST_EXIT,
)
from src.core.data.data_loader import get_quests
from src.core.player import DIRECTIONS
from src.core.player.creation import create_player_character
from src.core.randomness import using_random_source
from src.ui_common.input import UiCommand
from src.ui_terminal.session import TerminalApplication, position, supported_tile
from tests.ui_terminal.test_session import ScriptedMenu


@pytest.fixture
def app():
    result = TerminalApplication(ScriptedMenu())
    result.player_char = create_player_character("Human", "Warrior")
    result._random_combat = False
    return result


def stand(app, pos, facing="north"):
    """Test fixture placement, not a production travel path."""
    app.player_char.change_location(*pos)
    app.player_char.facing = facing
    return app.player_char.world_dict[pos]


def walk(app, destination):
    """Follow the actual authored graph using only terminal movement."""
    player = app.player_char
    start = position(player)
    queue = deque([start])
    parents = {start: None}
    while queue and destination not in parents:
        x, y, z = queue.popleft()
        for facing, data in DIRECTIONS.items():
            dx, dy = data["move"]
            next_pos = x + dx, y + dy, z
            tile = player.world_dict.get(next_pos)
            if next_pos not in parents and supported_tile(tile) and tile.enter:
                parents[next_pos] = ((x, y, z), facing)
                queue.append(next_pos)
    assert destination in parents, (start, destination)
    route = []
    next_pos = destination
    while parents[next_pos] is not None:
        previous, facing = parents[next_pos]
        route.append((facing, next_pos))
        next_pos = previous
    for facing, expected in reversed(route):
        player.facing = facing
        app.move(UiCommand.DUNGEON_MOVE_FORWARD)
        assert position(player) == expected, app.last_message


@pytest.mark.parametrize(
    "entrance,exit_pos",
    [
        (WATCHPOST_ENTRANCE, WATCHPOST_EXIT),
        (GROTTO_ENTRANCE, GROTTO_EXIT),
        (CONSERVATORY_ENTRANCE, CONSERVATORY_EXIT),
        (FOUNDRY_ENTRANCE, FOUNDRY_EXIT),
        (SURVEY_ENTRANCE, SURVEY_EXIT),
    ],
)
def test_authored_bidirectional_passages(app, entrance, exit_pos):
    player = app.player_char
    tile = stand(app, entrance)
    assert tile.endpoints[entrance][0] == exit_pos
    steps = player.gameplay_stats["stairs_used"]
    app.interact()
    assert position(player) == exit_pos
    assert player.facing == tile.endpoints[entrance][1]
    assert player.world_dict[exit_pos].visited
    app.interact()
    assert position(player) == entrance
    assert player.facing == tile.endpoints[exit_pos][1]
    assert player.gameplay_stats["stairs_used"] == steps
    assert player.world_dict[entrance].visited


def test_missing_counterpart_does_not_move(app):
    tile = stand(app, GROTTO_ENTRANCE)
    app.player_char.world_dict.pop(GROTTO_EXIT)
    app.interact()
    assert position(app.player_char) == GROTTO_ENTRANCE
    assert "blocked" in app.last_message
    assert not special_dungeon.traverse_passage(app.player_char, tile, confirmed=True)


def test_grotto_real_navigation_and_restoration(app):
    player = app.player_char
    stand(app, GROTTO_ENTRANCE)
    app.interact()
    walk(app, GROTTO_POOL)
    assert player.world_dict[GROTTO_POOL].read
    walk(app, GROTTO_CHANNEL)
    channel = player.world_dict[GROTTO_CHANNEL]
    assert not channel.read
    app.interact()
    assert channel.read
    app.interact()
    assert "already clear" in app.menu.messages[-1][1]
    walk(app, GROTTO_EXIT)
    app.interact()
    assert position(player) == GROTTO_ENTRANCE
    assert not quest_access.has_access(player, "floor_4_route")


def test_survey_records_require_explicit_inspection_and_ledger_first(app):
    player = app.player_char
    stand(app, SURVEY_ENTRANCE)
    definition = get_quests()["Sergeant"]["Side"]["19"][SURVEY_QUEST]
    player.quest_dict["Side"][SURVEY_QUEST] = quest_progress.prepare_quest_offer(
        player, SURVEY_QUEST, definition
    )
    app.interact()
    walk(app, SURVEY_CORRECTED_MARKER)
    marker = player.world_dict[SURVEY_CORRECTED_MARKER]
    assert not marker.read
    app.interact()
    assert not marker.read and "Read the ledger first" in app.menu.messages[-1][1]
    assert not player.quest_dict["Side"][SURVEY_QUEST]["Completed"]
    walk(app, SURVEY_LEDGER)
    assert not player.world_dict[SURVEY_LEDGER].read
    app.interact()
    assert player.world_dict[SURVEY_LEDGER].read
    walk(app, SURVEY_CORRECTED_MARKER)
    app.interact()
    assert marker.read and player.quest_dict["Side"][SURVEY_QUEST]["Completed"]
    walk(app, SURVEY_EXIT)
    app.interact()
    assert position(player) == SURVEY_ENTRANCE
    assert not quest_access.has_access(player, "floor_6_route")


def test_conservatory_record_cannot_be_credited_by_species_kill(app):
    player = app.player_char
    tile = stand(app, CONSERVATORY_RECORDS[1])
    player.kill_dict.setdefault("Insect", {})["Ankheg"] = 20
    app.interact()
    assert not tile.read
    assert "Clear the dangerous passage" in app.menu.messages[-1][1]
    player.world_dict[CONSERVATORY_GUARDS[0]].defeated = True
    app.interact()
    assert tile.read


def test_foundry_release_requires_both_guards_and_records(app):
    player = app.player_char
    release = stand(app, FOUNDRY_RELEASE)
    app.interact()
    assert not release.read and "defenders" in app.menu.messages[-1][1]
    for guard in FOUNDRY_GUARDS:
        player.world_dict[guard].defeated = True
    app.interact()
    assert not release.read and "ledgers" in app.menu.messages[-1][1]
    for record in FOUNDRY_RECORDS:
        stand(app, record)
        app.interact()
    stand(app, FOUNDRY_RELEASE)
    app.interact()
    assert release.read
    before = deepcopy(player.inventory)
    app.interact()
    assert player.inventory == before
    assert "at rest" in app.menu.messages[-1][1]


def test_basement_breach_cancel_enter_return_and_exit(app):
    player = app.player_char
    stand(app, BASEMENT_BREACH)
    app.menu.choices = iter(["Stay here", "Climb through"])
    app.interact()
    assert position(player) == BASEMENT_BREACH
    app.interact()
    assert position(player) == BASEMENT_TUNNEL_ENTRY
    app.interact()
    assert position(player) == BASEMENT_BREACH
    walk(app, BASEMENT_STAIRS)
    app.interact()
    assert player.in_town()


def test_patrol_record_arrival_and_reread(app):
    player = app.player_char
    pos = next(
        pos for pos, tile in player.world_dict.items() if type(tile) is map_tiles.PatrolEvidenceTile
    )
    tile = player.world_dict[pos]
    # Find an adjacent ordinary path so discovery runs through real movement.
    for facing, data in DIRECTIONS.items():
        dx, dy = data["move"]
        source = (pos[0] - dx, pos[1] - dy, pos[2])
        candidate = player.world_dict.get(source)
        if supported_tile(candidate) and candidate.enter:
            break
    stand(app, source, facing)
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(player) == pos and tile.read and tile.visited
    assert tile.record_text() in app.menu.messages[-1][1]
    app.interact()
    assert app.menu.messages[-1] == ("Patrol Record", tile.record_text())


def test_fixed_guard_victory_flee_and_defeat_are_local(app, monkeypatch):
    player = app.player_char
    guard_pos = CONSERVATORY_GUARDS[0]
    tile = player.world_dict[guard_pos]
    dx, dy = tile.safe_approach
    source = (guard_pos[0] + dx, guard_pos[1] + dy, guard_pos[2])
    facing = next(name for name, data in DIRECTIONS.items() if data["move"] == (-dx, -dy))

    # Force actual core escape/defeat settlement rather than inventing frontend outcomes.
    def core_outcome(result):
        def fight(player, tile, menu, **kwargs):
            engine = BattleEngine(player, tile.enemy, tile)
            engine.start_battle()
            if result == "flee":
                engine.flee = True
            else:
                player.health.current = 0
            return engine.end_battle()

        return fight

    stand(app, source, facing)
    monkeypatch.setattr("src.ui_terminal.session.run_combat", core_outcome("flee"))
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(player) == source and not tile.defeated
    assert callable(tile.enemy)
    monkeypatch.setattr("src.ui_terminal.session.run_combat", core_outcome("defeat"))
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert player.in_town() and not tile.defeated

    # The retry uses the real terminal battle driver. A weakened authored enemy
    # and high HP are deterministic test fixtures, not changes to game balance.
    from src.ui_terminal.combat import run_combat

    monkeypatch.setattr("src.ui_terminal.session.run_combat", run_combat)
    player.health.max = player.health.current = 5000
    player.combat.attack = 500
    tile.enemy = tile.enemy_factory()
    tile.enemy.health.current = 1
    stand(app, source, facing)
    app.menu.choices = iter(["Attack"] * 100)
    with using_random_source(random.Random(1337)):
        app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert tile.defeated and tile.enemy is None
    assert position(player) == guard_pos
    xp = player.progression.total_xp
    stand(app, source, facing)
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert player.progression.total_xp == xp and tile.enemy is None


def test_relic_cancel_then_claim_once(app):
    player = app.player_char
    pos, tile = next(
        (pos, tile)
        for pos, tile in player.world_dict.items()
        if pos[2] == 1 and type(tile) is map_tiles.RelicRoom
    )
    app.menu.choices = iter([None])
    for facing, data in DIRECTIONS.items():
        dx, dy = data["move"]
        source = (pos[0] - dx, pos[1] - dy, pos[2])
        if supported_tile(player.world_dict.get(source)) and player.world_dict[source].enter:
            break
    stand(app, source, facing)
    app.interact()
    assert not tile.read
    choice = next(iter(opening_story.TRIANGULUS_ANSWER_TEXT.values()))
    app.menu.choices = iter([choice])
    player.health.current = 1
    app.interact()
    relic = "Triangulus"
    assert tile.read and relic in player.special_inventory
    assert player.health.current == player.health.max
    player.health.current = 1
    app.interact()
    assert len(player.special_inventory[relic]) == 1 and player.health.current == 1


def test_warp_requires_authorization_and_consent(app):
    player = app.player_char
    pos = next(pos for pos, tile in player.world_dict.items() if type(tile) is map_tiles.WarpPoint)
    stand(app, pos)
    app.interact()
    assert position(player) == pos and "inactive" in app.last_message
    player.warp_point = True
    app.menu.choices = iter(["No", "Yes"])
    app.interact()
    assert position(player) == pos
    app.interact()
    assert player.in_town()


def test_boulder_and_vault_reward_claims_once(app):
    player = app.player_char
    boulder = next(tile for tile in player.world_dict.values() if type(tile) is map_tiles.Boulder)
    app.interact_boulder(boulder)
    assert "Excaliper" not in player.special_inventory
    player.world_dict[(4, 9, 3)].drink = True
    player.quest_dict["Side"][map_tiles.CHALICE_QUEST_NAME] = {"Completed": False}
    map_tiles.get_chalice_progress(player)["Hooded"] = True
    app.interact_boulder(boulder)
    app.interact_boulder(boulder)
    assert boulder.read and len(player.special_inventory["Excaliper"]) == 1
    assert len(player.special_inventory["Chalice Map"]) == 1
    assert map_tiles.get_chalice_progress(player)["Map"]

    stand(app, (0, 2, 6), "north")
    player.modify_inventory(items.CrypticKey())
    app.interact()
    door = player.world_dict[(0, 1, 6)]
    assert door.open and door.enter
    app.move(UiCommand.DUNGEON_MOVE_FORWARD)
    assert position(player) == (0, 1, 6)
    app.interact()
    assert player.world_dict[(0, 0, 6)].visited
    app.interact()
    assert len(player.special_inventory["Unobtainium"]) == 1


def test_loaded_live_guard_is_not_a_free_landing(app, monkeypatch):
    player = app.player_char
    guard_pos = CONSERVATORY_GUARDS[0]
    tile = stand(app, guard_pos)
    dx, dy = tile.safe_approach
    safe = (guard_pos[0] + dx, guard_pos[1] + dy, guard_pos[2])
    player.previous_location = None
    calls = []

    def forced_escape(player, tile, menu, **kwargs):
        calls.append(tile)
        engine = BattleEngine(player, tile.enemy, tile)
        engine.start_battle()
        engine.flee = True
        return engine.end_battle()

    monkeypatch.setattr("src.ui_terminal.session.run_combat", forced_escape)
    app.menu.choices = iter(["End playtest"])
    app.play()
    assert calls == [tile] and position(player) == safe and not tile.defeated


def test_cleared_main_boss_is_traversable_but_live_boss_is_not(app):
    player = app.player_char
    pos, tile = next(
        (pos, tile)
        for pos, tile in player.world_dict.items()
        if type(tile) is map_tiles.DomingoBossRoom
    )
    assert not supported_tile(tile)
    tile.defeated = True
    assert supported_tile(tile)
    stand(app, pos)
    assert app.resolve_tile_arrival(tile) == []


def test_joffrey_recovery_uses_shared_story_gate(app):
    player = app.player_char
    stand(app, quest_progress.JOFFREY_BODY_POSITION)
    player.main_story["joffrey_departed"] = False
    app.interact()
    assert "Lucky Locket" not in player.special_inventory
    player.main_story["joffrey_departed"] = True
    player.quest_dict["Main"]["A Bad Dream"] = {"Completed": False}
    app.interact()
    assert player.main_story["joffrey_found"]
    assert player.quest_dict["Main"]["A Bad Dream"]["Completed"]
    app.interact()
    assert len(player.special_inventory["Lucky Locket"]) == 1
