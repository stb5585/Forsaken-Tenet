"""Regression boundaries for the linked resource measurement (not balance gates)."""

import json

import pytest

from src.core import enemies, items, map_tiles, quest_progress
from src.core.constants import GROTTO_ENTRANCE, GROTTO_EXIT, WATCHPOST_ENTRANCE, WATCHPOST_EXIT
from src.core.items import catalog
from tools import campaign_progression as campaign
from tools import campaign_resources as resources
from tools import combat_readiness as readiness

ROUTE = next(route for route in campaign.class_routes() if route[-1] == "Grandmaster of Arms")


def test_event_history_shares_equal_snapshots_and_serializes_every_state():
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        initial = resources.snapshot(run.player)
        run.player.gold += 10
        run.log("milestone", "first", initial)
        unchanged = resources.snapshot(run.player)
        run.player.gold += 20
        run.log("milestone", "second", unchanged)
        run.player.gold += 30
        changed = resources.snapshot(run.player)
        run.log("milestone", "third", changed)

    first, second, third = run.events
    assert second["before"] is first["after"]
    assert third["before"] is changed
    assert third["before"] != second["after"]
    assert json.loads(json.dumps(run.events)) == run.events


def test_door_requires_real_key_and_spends_it_once():
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        door = next(
            tile
            for tile in run.world.values()
            if isinstance(tile, map_tiles.LockedDoor) and tile.z == 1
        )
        assert not run.unlock(door)
        assert not door.open
        run.player.modify_inventory(items.OldKey())
        assert run.unlock(door)
        assert door.open and not door.locked
        assert "Old Key" not in run.player.inventory
        assert run.events[-1]["before"]["inventory"]["Old Key"] == 1
        assert run.events[-1]["after"]["inventory"].get("Old Key", 0) == 0


@pytest.mark.parametrize(
    "entrance,exit", [(WATCHPOST_ENTRANCE, WATCHPOST_EXIT), (GROTTO_ENTRANCE, GROTTO_EXIT)]
)
def test_instance_travel_uses_authored_endpoints(entrance, exit):
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "instances", 42)
        run.player.change_location(*entrance)
        assert resources.route_path(run.world, entrance, exit, entrance[2], run.player) == [exit]
        run.step(exit, search_chests=False)
        assert resources.position(run.player) == exit
        run.step(entrance, search_chests=False)
        assert resources.position(run.player) == entrance


def test_chest_uses_real_inventory_and_never_awards_twice():
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        run.player.change_location(1, 1, 1)
        chest = map_tiles.LockedChestRoom(2, 1, 1)
        chest.mimic_outcome = False
        chest.loot = items.HealthPotion
        run.world = {(2, 1, 1): chest}
        run.player.modify_inventory(items.Key())
        run.adjacent_chests()
        assert chest.open and chest.lock_recovered
        assert "Key" not in run.player.inventory
        assert len(run.player.inventory["Health Potion"]) == 1
        run.adjacent_chests()
        assert len(run.player.inventory["Health Potion"]) == 1
        assert [event["kind"] for event in run.events] == ["unlock", "chest"]


def test_failed_mimic_does_not_award_chest_loot(monkeypatch):
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        run.player.change_location(1, 1, 1)
        chest = map_tiles.UnlockedChestRoom(2, 1, 1)
        chest.mimic_outcome = True
        chest.loot = items.HealthPotion
        run.world = {(2, 1, 1): chest}

        def defeat(*args):
            raise resources.RouteStopped("defeat: Mimic")

        monkeypatch.setattr(run, "battle", defeat)
        with pytest.raises(resources.RouteStopped, match="defeat: Mimic"):
            run.adjacent_chests()
        assert not chest.open
        assert "Health Potion" not in run.player.inventory


def test_uncompleted_quest_does_not_settle():
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        run.accept("The Butcher")
        before = resources.snapshot(run.player)
        with (
            resources.headless_settlement(run),
            pytest.raises(resources.RouteStopped, match="uncompleted quest"),
        ):
            run.settle("The Butcher")
        assert resources.snapshot(run.player) == before
        assert not run.events


def test_revised_optional_quest_xp_is_settled_only_once():
    from src.core.progression import award_experience, cumulative_experience_for_level

    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        award_experience(run.player, cumulative_experience_for_level(35))
        run.accept("Lapidation")
        before = run.player.progression.total_xp
        with resources.headless_settlement(run):
            with pytest.raises(resources.RouteStopped, match="uncompleted quest"):
                run.settle("Lapidation")
            quest_progress.record_defeat(run.player, "Cockatrice")
            run.settle("Lapidation")
            assert run.player.progression.total_xp == before + 10000
            assert run.player.progression.level > 35
            assert "Gorgon Pendant" in run.player.inventory
            with pytest.raises(resources.RouteStopped, match="uncompleted quest"):
                run.settle("Lapidation")
        assert run.player.progression.total_xp == before + 10000
        assert len(run.player.inventory["Gorgon Pendant"]) == 1


def test_actual_failed_battle_stops_before_reward_or_next_milestone():
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        run.accept("The Butcher")
        tile = run.world[run.rooms["Minotaur"][0]]
        run.player.change_location(tile.x, tile.y, tile.z)
        run.player.health.current = 1
        run.player.mana.current = 0
        before = resources.snapshot(run.player)
        with pytest.raises(resources.RouteStopped, match="defeat: Minotaur"):
            run.battle(tile, enemies.Minotaur(), "named", 42)
        assert not tile.defeated
        assert not run.completed
        assert len(run.events) == 1
        event = run.events[0]
        assert not event["won"]
        assert event["before"] == before
        assert event["after"]["xp"] == before["xp"]
        assert event["after"]["gold"] <= before["gold"]
        assert not run.player.quest_dict["Progression"]["The Butcher"]["Completed"]


def test_linked_pair_is_equal_until_the_optional_branch(monkeypatch):
    monkeypatch.setattr(catalog, "_rarity_table_cache", None)
    route = next(r for r in campaign.class_routes() if r[-1] == "Ninja")
    first = resources.measure(route, "ordinary", 1337)
    second = resources.measure(route, "instances", 1337)
    first_events, second_events = first["events"], second["events"]
    # The current benchmark diverges only at the optional watchpost. If
    # balance changes, do not require permanent failure at the first boss.
    common = min(
        next(
            (i for i, e in enumerate(second_events) if e["kind"] == "interaction"),
            len(second_events),
        ),
        len(first_events),
        len(second_events),
    )
    # Compare up to the first possible detour, not its travel.
    common = min(
        common,
        next(
            (
                i
                for i, e in enumerate(first_events)
                if e["kind"] == "travel" and e["after"]["position"][2] == 2
            ),
            len(first_events),
        ),
    )
    assert first_events[:common] == second_events[:common]
    assert common
    for report in (first, second):
        for previous, following in zip(report["events"], report["events"][1:]):
            assert previous["after"] == following["before"]
        for event in report["events"]:
            assert event["after"]["gold"] >= 0
            if event["kind"] == "shop":
                assert event["before"]["gold"] - event["after"]["gold"] == sum(
                    purchase["price"] for purchase in event["purchases"]
                )
        if report["failure"] and report["events"][-1]["kind"] == "battle":
            assert not report["events"][-1]["won"]


def test_ordinary_contracts_use_eligible_authored_offers_and_real_turn_in():
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42, "contracts")
        before = resources.snapshot(run.player)
        with resources.headless_settlement(run):
            run.early_contracts()
        assert "Rat Trap" in run.player.quest_dict["Side"]
        assert "A Candle for the Descent" in run.player.quest_dict["Side"]
        assert resources.snapshot(run.player) == before
        assert not run.events


def test_runtime_roster_is_not_collapsed_into_a_single_enemy():
    from src.core.combat.encounter import CombatEncounter

    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        tile = run.world[run.rooms["Minotaur"][0]]
        # Keep the battle a regular encounter so a failed roster cannot mark
        # an authored fixed room as defeated.
        tile = map_tiles.CavePath0(tile.x, tile.y, tile.z)
        run.player.change_location(tile.x, tile.y, tile.z)
        first, second = enemies.Skeleton(), enemies.Skeleton()
        first._runtime_combat_encounter = CombatEncounter.from_enemies((first, second))
        run.player.health.current = 1
        run.player.mana.current = 0
        with pytest.raises(resources.RouteStopped):
            run.battle(tile, first, "ordinary", 42)
        assert run.events[-1]["roster"] == ["Skeleton", "Skeleton"]
        assert not run.events[-1]["won"]


def test_later_route_fixture_reaches_luna_with_actual_settlements():
    """Validate harness reachability, not normal character readiness."""
    from src.core.progression import award_experience, cumulative_experience_for_level

    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "instances", 42)
        # Deliberately overlevel and provision this test-only fixture so an
        # early balance blocker cannot leave later harness branches untested.
        award_experience(run.player, cumulative_experience_for_level(65))
        run.player.gold = 100000
        run.player.modify_inventory(items.OldKey(), num=30)
        run.player.modify_inventory(items.Key(), num=30)
        run.game._random_combat = False
        with resources.headless_settlement(run):
            run.run()
        assert {
            "Triangulus",
            "Quadrata",
            "Hexagonum",
            "Luna",
        } <= run.player.special_inventory.keys()
        assert run.player.warp_point
        assert "Joffrey's Letter" in run.player.special_inventory
        assert run.player.quest_dict["Main"]["Something to Cry About"]["Turned In"]
        assert run.player.quest_dict["Side"][campaign.WATCHPOST_QUEST]["Turned In"]
        assert run.player.quest_dict["Side"][campaign.GROTTO_QUEST]["Turned In"]
        assert all(event["invalid"] == 0 for event in run.events if event["kind"] == "battle")


def test_collection_target_cache_does_not_disturb_matched_runs():
    from src.core.map_tiles.rules import _enemy_names_for_collection_item

    _enemy_names_for_collection_item.cache_clear()
    route = next(r for r in campaign.class_routes() if r[-1] == "Ninja")
    first = resources.measure(route, "ordinary", 1337, "contracts")
    second = resources.measure(route, "instances", 1337, "contracts")
    first_events, second_events = first["events"], second["events"]
    # Before optional floor-two travel, the paired resource streams must agree
    # even when collection-target discovery was cold at the start of the run.
    common = min(
        next(
            (i for i, event in enumerate(first_events) if event["after"]["position"][2] == 2),
            len(first_events),
        ),
        next(
            (i for i, event in enumerate(second_events) if event["after"]["position"][2] == 2),
            len(second_events),
        ),
    )
    assert first_events[:common] == second_events[:common]
    assert common


def test_shapeshifting_boss_failure_retains_authored_encounter_identity():
    from src.core.combat.action_queue import ActionPriority

    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        tile = run.world[run.rooms["Barghest"][0]]
        run.player.change_location(tile.x, tile.y, tile.z)
        run.player.health.current = 1
        run.player.mana.current = 0
        enemy = enemies.Barghest()
        enemy.single_use_abilities.add("Shapeshift")
        enemy.action_stack = [
            {"ability": "Shapeshift", "priority": ActionPriority.HIGH, "opening": True},
            {"ability": "Attack", "priority": ActionPriority.NORMAL},
        ]
        with pytest.raises(resources.RouteStopped, match="defeat: Barghest"):
            run.battle(tile, enemy, "named", 42)
        event = run.events[-1]
        assert event["label"] == "Barghest"
        assert event["roster"] == ["Barghest"]
        assert event["terminal_form"] in {"Goblin", "Direwolf"}
        assert not run.completed


def test_linked_locker_grants_existing_butcher_supplies_exactly_once():
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        run.accept("The Butcher")
        before = resources.snapshot(run.player)
        with resources.headless_settlement(run):
            run.claim_milestone_storage()
            assert resources.snapshot(run.player) == before
            run.player.quest_dict["Progression"]["The Butcher"]["Turned In"] = True
            run.claim_milestone_storage()
            run.claim_milestone_storage()
        events = [event for event in run.events if event["kind"] == "storage"]
        assert len(events) == 1
        assert events[0]["before"]["storage"] == before["storage"]
        assert (
            events[0]["after"]["storage"]["Health Potion"] == before["storage"]["Health Potion"] + 3
        )
        assert events[0]["after"]["storage"]["Mana Potion"] == before["storage"]["Mana Potion"] + 1
        assert events[0]["before"]["gold"] == events[0]["after"]["gold"]
        assert events[0]["before"]["xp"] == events[0]["after"]["xp"]


def test_expedition_prefers_calmer_known_route_without_changing_default():
    world = {
        (0, 0, 1): map_tiles.EmptyCavePath(0, 0, 1),
        (1, 0, 1): map_tiles.CavePath2(1, 0, 1),
        (2, 0, 1): map_tiles.EmptyCavePath(2, 0, 1),
        (0, 1, 1): map_tiles.EmptyCavePath(0, 1, 1),
        (1, 1, 1): map_tiles.EmptyCavePath(1, 1, 1),
        (2, 1, 1): map_tiles.EmptyCavePath(2, 1, 1),
    }
    start, target = (0, 0, 1), (2, 0, 1)
    assert resources.route_path(world, start, target, 1) == [(1, 0, 1), target]
    assert resources.route_path(world, start, target, 1, risk_aware=True) == [
        (0, 1, 1),
        (1, 1, 1),
        (2, 1, 1),
        target,
    ]


@pytest.mark.parametrize("keys", [0, 1, 2])
def test_batched_path_lengths_match_weighted_search_and_boss_access(keys):
    start, boss, beyond_boss = (0, 0, 1), (1, 0, 1), (2, 0, 1)
    first_door, second_door, beyond_doors = (0, 1, 1), (0, 2, 1), (0, 3, 1)
    world = {
        start: map_tiles.EmptyCavePath(*start),
        boss: map_tiles.BossRoom(*boss),
        beyond_boss: map_tiles.EmptyCavePath(*beyond_boss),
        first_door: map_tiles.LockedDoor(*first_door),
        second_door: map_tiles.LockedDoor(*second_door),
        beyond_doors: map_tiles.EmptyCavePath(*beyond_doors),
    }
    targets = {boss, beyond_boss, first_door, beyond_doors}
    lengths = resources.route_path_lengths(world, start, targets, 1, 1, None, key_budget=keys)
    expected = {boss: 1}
    if keys >= 1:
        expected[first_door] = 1
    if keys >= 2:
        expected[beyond_doors] = 3
    assert lengths == expected
    for target in targets - expected.keys():
        with pytest.raises(resources.RouteStopped):
            resources.route_path(world, start, target, 1, key_budget=keys)
    for target, length in lengths.items():
        assert length == len(resources.route_path(world, start, target, 1, key_budget=keys))

    world[boss].defeated = True
    assert resources.route_path_lengths(world, start, targets, 1, 1, None, key_budget=keys) == {
        **expected,
        beyond_boss: 2,
    }


def test_expedition_recovery_uses_only_held_supplies_and_earlier_retreat():
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42, preparation="expedition")
        player = run.player
        player.change_location(5, 10, 1)
        player.health.max = 100
        player.health.current = 30
        player.mana.max = 100
        player.mana.current = 0
        player.modify_inventory(items.HealthPotion(), 3)
        player.modify_inventory(items.ManaPotion(), 3)
        before_gold = player.gold
        run.field_recovery()
        assert player.health.current >= 80
        assert player.mana.current >= 50
        assert player.gold == before_gold
        assert len(run.events) == sum(
            -event["after"]["inventory"].get(event["label"], 0)
            + event["before"]["inventory"].get(event["label"], 0)
            for event in run.events
        )
        player.inventory.clear()
        player.health.current = 65
        assert run.need_retreat()
        assert not resources.CampaignRun(ROUTE, "ordinary", 42).expedition


def test_route_key_budget_detects_real_floor_four_shortfall():
    """A one-key route cannot spend the same key at two authored doors."""
    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        for pos in ((11, 18, 1), (3, 14, 2), (6, 17, 3)):
            door = run.world[pos]
            door.open = True
            door.locked = False
            door.blocked = None
        for tile in run.world.values():
            if isinstance(tile, map_tiles.BossRoom) and callable(tile.enemy):
                if tile.enemy().name in {"Minotaur", "Barghest", "Nightmare", "Wendigo"}:
                    tile.defeated = True
                    tile.enemy = None
        # Geometry-only diagnostic: the snapshot had one unspent Old Key.
        with pytest.raises(resources.RouteStopped, match="no modeled path"):
            resources.route_path(run.world, resources.ENTRANCE, (0, 2, 4), 4, key_budget=1)
        path = resources.route_path(
            run.world, resources.ENTRANCE, (0, 2, 4), 4, key_budget=2, risk_aware=True
        )
        unopened = [
            pos
            for pos in path
            if isinstance(run.world[pos], map_tiles.LockedDoor) and run.world[pos].locked
        ]
        assert unopened == [(7, 19, 3), (10, 0, 3)]


def test_funhouse_route_earns_tokens_and_uses_victory_exit():
    from src.core.progression import award_experience, cumulative_experience_for_level

    with readiness.seeded(42):
        run = resources.CampaignRun(
            ROUTE, "expanded", 42, preparation="review", pacing="patrols-cockatrice-jester"
        )
        # Isolated high-level fixture exercises the authored detour; no token,
        # defeated boss, or return position is injected.
        award_experience(run.player, cumulative_experience_for_level(80))
        run.player.gold = 100000
        run.player.modify_inventory(items.OldKey(), num=30)
        run.player.modify_inventory(items.Key(), num=30)
        run.game._random_combat = False
        run.floor = 4
        entry = next(
            pos
            for pos, tile in run.world.items()
            if pos[2] == 4 and isinstance(tile, map_tiles.FunhouseTeleporter)
        )
        run.accept("No Laughing Matter")
        run.player.change_location(*entry)
        run.build()
        readiness.prepare(run.player, run.route, [], {}, "Jester")
        run.player.town_heal()
        run.player.change_location(*entry)
        # Keep this a route/settlement test rather than a stochastic balance
        # gate. Combat itself still uses normal intents and settlement.
        run.player.combat.attack = 500
        run.player.stats.strength = 150
        run.player.stats.dex = 150
        run.player.health.current = run.player.health.max = 5000
        with resources.headless_settlement(run):
            run.funhouse()
            run.settle("No Laughing Matter")
        assert map_tiles.jester_token_count(run.player) == map_tiles.JESTER_TOKENS_REQUIRED
        assert (
            sum(
                tile.open
                for tile in run.world.values()
                if isinstance(tile, map_tiles.FunhouseMimicChest)
            )
            == map_tiles.JESTER_TOKENS_REQUIRED
        )
        assert run.completed == ["Jester"]
        assert resources.position(run.player) == entry
        assert not run.world[entry].active
        assert run.player.quest_dict["Side"]["No Laughing Matter"]["Turned In"]


def test_matched_replays_do_not_credit_or_restore_the_earned_run():
    from src.core.combat.encounter import CombatEncounter

    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42, preparation="review")
        player = run.player
        player.health.current = 1
        player.mana.current = 0
        room = next(tile for tile in run.world.values() if isinstance(tile, map_tiles.CavePath0))
        enemy = enemies.WarTurtle()
        room.enemy = enemy
        player.state = "fight"
        scenario = readiness.ReadinessScenario(
            player=player,
            encounter=CombatEncounter.singleton(enemy),
            using_legacy_enemy=False,
            include_flee=False,
            primary_enemy=enemy,
            paired_policy=False,
            room=room,
        )
        before = resources.snapshot(player)
        enemy_hp = enemy.health.current
        results = resources.diagnostic_replays(scenario, 42, tactics=True)
        assert len(results) == 5
        assert {(r["rested"], r["policy"]) for r in results} == {
            (True, "EncounterReviewPolicy"),
            (True, "StatusReviewPolicy"),
            (False, "StatusReviewPolicy"),
            (True, "ActionEconomyReviewPolicy"),
            (False, "ActionEconomyReviewPolicy"),
        }
        assert {(r["rested"], r["entry_hp"], r["entry_mp"]) for r in results} == {
            (False, 1, 0),
            (True, player.health.max, player.mana.max),
        }
        assert resources.snapshot(player) == before
        assert enemy.health.current == enemy_hp
        assert room.enemy is enemy
        assert not run.events


def test_owned_counterplay_gear_uses_only_legal_inventory():
    from copy import deepcopy
    from types import SimpleNamespace

    from src.core.progression import award_experience, cumulative_experience_for_level

    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        award_experience(run.player, cumulative_experience_for_level(65))
        run.build()
        player = run.player
        hammer = items.EarthHammer()
        spare = items.Sledgehammer()
        for item in (hammer, spare):
            player.modify_inventory(item)
        assert player.equip("Weapon", hammer)
        original = resources.snapshot(player)
        copied = deepcopy(player)
        scenario = SimpleNamespace(player=copied, primary_enemy=enemies.Xorn())
        # Elemental immunity no longer justifies replacing a stronger weapon
        # with any neutral alternative. Only a real score improvement does.
        assert resources.owned_counterplay_gear(scenario) == {}
        assert copied.equipment["Weapon"].name == hammer.name
        copied.inventory[spare.name][0].damage = 80
        assert resources.owned_counterplay_gear(scenario) == {"Weapon": spare.name}
        assert copied.equipment["Weapon"].name == spare.name
        assert spare.name not in copied.inventory
        assert hammer.name in copied.inventory
        assert resources.snapshot(player) == original
        assert resources.owned_counterplay_gear(scenario) == {}


def test_regional_gear_changes_before_travel_and_preserves_inventory():
    from src.core.progression import award_experience, cumulative_experience_for_level

    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42, preparation="prepared")
        player = run.player
        award_experience(player, cumulative_experience_for_level(65))
        run.build()
        hammer = items.EarthHammer()
        fallback = items.SpikeMaul()
        for item in (hammer, fallback):
            player.modify_inventory(item)
        assert player.equip("Weapon", hammer)
        before = resources.snapshot(player)
        run.completed.append("Nightmare")
        # Floor three does not supply the Earth immunity risk. No enemy is
        # generated, inspected, or passed to this preparation boundary.
        run.prepare_travel((1, 1, 3))
        assert resources.snapshot(player) == before
        player.state = "fight"
        run.prepare_travel((1, 1, 2))
        assert resources.snapshot(player) == before
        player.state = "normal"
        run.prepare_travel((1, 1, 2))
        assert player.equipment["Weapon"].name == fallback.name
        assert hammer.name in player.inventory
        assert fallback.name not in player.inventory
        assert player.gold == before["gold"]
        assert player.progression.total_xp == before["xp"]
        assert player.health.current == before["hp"]
        assert player.mana.current == before["mp"]
        assert resources.position(player) == tuple(before["position"])
        assert run.events[-1]["kind"] == "gear"
        assert run.events[-1]["destination"] == [1, 1, 2]
        run.prepare_travel((1, 2, 2))
        assert len(run.events) == 1
        run.preferred_gear = {"Weapon": hammer.name}
        run.prepare_named(enemies.Xorn())
        assert player.equipment["Weapon"].name == fallback.name
        run.prepare_named(enemies.Goblin())
        assert player.equipment["Weapon"].name == hammer.name
        assert fallback.name in player.inventory
        assert run.events[-1]["kind"] == "gear"
        assert run.events[-1]["label"].startswith("known encounter")


def test_counterplay_supplies_are_shop_legal_budgeted_and_not_duplicated():
    from src.core.progression import award_experience, cumulative_experience_for_level

    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42)
        player = run.player
        award_experience(player, cumulative_experience_for_level(65))
        run.build()
        player.to_town()
        player.gold = 20000
        rows = {row[0]: row[2] for row in campaign.counterplay_shop_rows(player)}
        before = resources.snapshot(player)
        bought = resources.stock_counterplay_supplies(player, "Jester")
        assert bought
        spent = sum(row["price"] for row in bought)
        assert 0 < spent <= before["gold"] // 5
        assert player.gold == before["gold"] - spent
        assert all(row["price"] == rows[row["item"]] for row in bought)
        assert all(row["item"] in player.inventory for row in bought)
        rebought = resources.stock_counterplay_supplies(player, "Jester")
        assert not ({row["item"] for row in bought} & {row["item"] for row in rebought})
        assert resources.snapshot(player)["xp"] == before["xp"]
        player.change_location(*resources.ENTRANCE)
        with pytest.raises(ValueError, match="town visit"):
            resources.stock_counterplay_supplies(player, "Jester")


def test_prepared_policy_is_opt_in_at_mid_campaign_boundary():
    from src.core.progression import award_experience, cumulative_experience_for_level
    from tools.analytics.readiness_policy import EncounterReviewPolicy, PreparedReviewPolicy

    with readiness.seeded(42):
        run = resources.CampaignRun(ROUTE, "ordinary", 42, preparation="prepared")
        assert run.battle_policy() is EncounterReviewPolicy
        award_experience(run.player, cumulative_experience_for_level(30))
        assert run.battle_policy() is EncounterReviewPolicy
        run.completed.append("Nightmare")
        assert run.battle_policy() is PreparedReviewPolicy
        for kind in ("named", "instance", "chest"):
            assert run.battle_policy(kind) is EncounterReviewPolicy
        for preparation in ("review", "equipment"):
            run.preparation = preparation
            assert run.battle_policy() is EncounterReviewPolicy
