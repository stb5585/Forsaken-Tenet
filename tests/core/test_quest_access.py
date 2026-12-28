"""Access rules follow routes and retained story evidence, rather than level."""

from types import SimpleNamespace

import pytest

from src.core import (
    abilities,
    enemies,
    items,
    main_story,
    opening_story,
    quest_access,
    quest_progress,
)
from src.core.data.data_loader import get_quests
from src.core.enemies.catalog import RANDOM_ENEMY_SPECS
from src.core.identity import ITEM_TYPES
from src.core.map_tiles import CavePath1, CavePath2, StairsDown
from src.core.save_system import PlayerDataSerializer
from tests.test_framework import TestGameState


def _player():
    player = TestGameState.create_player(level=1)
    player.location_z = 0
    player.world_dict = {}
    return player


def _opening(player):
    quest_progress.ensure_uncertain_reports_quest(player)
    opening_story.record_ledger_review(player.ensure_main_story_state())


def _visited(player, tile):
    tile.visited = True
    player.world_dict[(tile.x, tile.y, tile.z)] = tile


@pytest.mark.parametrize("method", ["old_key", "master_key", "lockpick", "opened"])
def test_cry_havoc_unlocks_with_each_door_method_and_survives_its_loss(method):
    player = _player()
    _opening(player)
    assert not quest_progress.can_offer_authored_quest(player, "Cry Havoc!")
    if method == "old_key":
        player.modify_inventory(items.OldKey())
    elif method == "master_key":
        player.modify_inventory(items.MasterKey(), rare=True)
    elif method == "lockpick":
        player.spellbook["Skills"]["Master Lockpick"] = abilities.MasterLockpick()
        player.modify_inventory(items.LockpickKit())
    else:
        player.world_dict[quest_access.BARGHEST_DOOR] = SimpleNamespace(open=True)
    assert quest_progress.can_offer_authored_quest(player, "Cry Havoc!")
    player.inventory.clear()
    player.special_inventory.clear()
    player.spellbook["Skills"].clear()
    player.world_dict.clear()
    assert quest_progress.can_offer_authored_quest(player, "Cry Havoc!")


@pytest.mark.parametrize("charges", [None, 0])
def test_missing_or_exhausted_kit_is_not_access(charges):
    player = _player()
    _opening(player)
    player.spellbook["Skills"]["Master Lockpick"] = abilities.MasterLockpick()
    if charges is not None:
        kit = items.LockpickKit()
        kit.charges = charges
        player.inventory[kit.name] = [kit]
    assert not items.has_lockpick_kit(player)
    assert not quest_progress.can_offer_authored_quest(player, "Cry Havoc!")
    assert not quest_access.can_unlock_ordinary_door(player)
    assert not items.use_lockpick_kit(player)[0]


def test_key_is_recorded_before_consumption_without_eligibility_query():
    player = _player()
    key = items.OldKey()
    player.modify_inventory(key)
    player.modify_inventory(key, subtract=True)
    _opening(player)
    assert quest_progress.can_offer_authored_quest(player, "Cry Havoc!")


def test_minotaur_opens_payback_but_key_reward_opens_cry_havoc():
    player = _player()
    _opening(player)
    assert not quest_progress.can_offer_authored_quest(player, "Payback")
    player.kill_dict = {"Boss": {"Minotaur": 1}}
    assert quest_progress.can_offer_authored_quest(player, "Payback")
    assert not quest_progress.can_offer_authored_quest(player, "Cry Havoc!")
    player.modify_inventory(items.OldKey(), num=2)
    assert quest_progress.can_offer_authored_quest(player, "Cry Havoc!")


@pytest.mark.parametrize("floor,quest", [(2, "Lapidation"), (3, "Immovable Object")])
def test_descent_proves_access_before_entering_next_floor_but_visibility_does_not(floor, quest):
    player = _player()
    tile = StairsDown(1, 1, floor)
    tile.near = True
    player.world_dict[(1, 1, floor)] = tile
    assert not quest_progress.can_offer_authored_quest(player, quest)
    tile.visited = True
    assert quest_progress.can_offer_authored_quest(player, quest)


@pytest.mark.parametrize(
    "quest,band_floor,kind",
    [
        ("Rookie Mistake", 1, CavePath1),
        ("Eight Is Enough", 1, CavePath1),
        ("I'm Molting!", 2, CavePath1),
        ("Metalingus", 2, CavePath1),
        ("The Iron Ledger", 3, CavePath2),
        ("Knock Back a Couple Brewskis", 3, CavePath2),
        ("The Shocker", 3, CavePath2),
        ("Earth, Wind, and Fire...and Water and...", 4, CavePath2),
        ("The Unquiet Thesis", 5, CavePath2),
    ],
)
def test_actual_encounter_regions_unlock_their_quests(quest, band_floor, kind):
    player = _player()
    player.level.level = 10
    assert not quest_progress.can_offer_authored_quest(player, quest)
    _visited(player, kind(1, 1, band_floor))
    assert quest_progress.can_offer_authored_quest(player, quest)


@pytest.mark.parametrize(
    "quest,item", [("Naivete", items.SpringWater), ("This Thing's Nuclear", items.PowerCore)]
)
def test_acquired_objective_proves_access_without_destination_evidence(quest, item):
    player = _player()
    player.level.level = 5
    assert not quest_progress.can_offer_authored_quest(player, quest)
    obj = item()
    player.modify_inventory(obj)
    player.modify_inventory(obj, subtract=True)
    assert quest_progress.can_offer_authored_quest(player, quest)


def test_funhouse_requires_current_tools_when_approaching_but_entry_is_durable():
    player = _player()
    player.modify_inventory(items.OldKey())
    player.inventory.clear()
    player.location_z = 4
    assert not quest_progress.can_offer_authored_quest(player, "No Laughing Matter")
    player.modify_inventory(items.OldKey())
    assert quest_progress.can_offer_authored_quest(player, "No Laughing Matter")
    entered = _player()
    entered.location_z = 7
    assert quest_progress.can_offer_authored_quest(entered, "No Laughing Matter")


def test_nimue_must_be_revealed_and_her_chain_stays_ordered():
    player = _player()
    player.location_z = 3
    assert not quest_progress.can_offer_authored_quest(player, "Oedipal Complex")
    player.world_dict[(4, 9, 3)] = SimpleNamespace(nimue=True)
    assert quest_progress.can_offer_authored_quest(player, "Oedipal Complex")
    assert not quest_progress.can_offer_authored_quest(player, "The Holy Grail of Quests")
    player.quest_dict["Side"]["Oedipal Complex"] = {"Turned In": True}
    assert quest_progress.can_offer_authored_quest(player, "The Holy Grail of Quests")
    assert not quest_progress.can_offer_authored_quest(player, "The Wizard's Folly")
    player.quest_dict["Side"]["The Holy Grail of Quests"] = {"Turned In": True}
    assert quest_progress.can_offer_authored_quest(player, "The Wizard's Folly")


def test_ability_and_region_required_together_then_offer_stays_unlocked():
    player = _player()
    _visited(player, CavePath2(1, 1, 5))
    assert not quest_progress.can_offer_authored_quest(player, "Pandora's Box")
    player.spellbook["Spells"]["Ultima"] = abilities.PhotonSphere()
    assert quest_progress.can_offer_authored_quest(player, "Pandora's Box")
    player.spellbook["Spells"].clear()
    assert quest_progress.can_offer_authored_quest(player, "Pandora's Box")


@pytest.mark.parametrize("evidence", ["reward", "stored_key", "relic", "opened_door"])
def test_existing_save_evidence_backfills_access(evidence):
    player = _player()
    if evidence == "reward":
        player.quest_dict["Progression"]["The Butcher"] = {"Turned In": True}
    elif evidence == "stored_key":
        player.storage["Old Key"] = [items.OldKey()]
    elif evidence == "relic":
        player.special_inventory["Triangulus"] = [items.Relic1()]
    else:
        player.world_dict[quest_access.BARGHEST_DOOR] = SimpleNamespace(open=True)
    _opening(player)
    assert quest_progress.can_offer_authored_quest(player, "Cry Havoc!")


def test_access_and_heard_leads_survive_player_serialization():
    player = _player()
    player.modify_inventory(items.OldKey())
    player.inventory.clear()
    lead = quest_access.next_town_lead(player, "Sergeant")
    saved = PlayerDataSerializer.serialize(player)
    restored = PlayerDataSerializer.deserialize(saved, skip_tiles=True)
    assert quest_access.has_access(restored, "barghest_route")
    assert restored.main_story["quest_leads_heard"] == player.main_story["quest_leads_heard"]
    assert lead
    assert quest_access.next_town_lead(restored, "Sergeant") != lead


def test_invalid_new_story_fields_normalize_without_losing_other_story_progress():
    state = main_story.normalize_state(
        {
            "quest_access_milestones": [],
            "quest_leads_heard": {"x": True, "y": "yes"},
            "joffrey_found": True,
        }
    )
    assert state["quest_access_milestones"] == {}
    assert state["quest_leads_heard"] == {"x": True}
    assert state["joffrey_found"]


def test_town_leads_skip_ineligible_and_accepted_quests_and_prefer_unheard():
    player = _player()
    lead = quest_access.next_town_lead(player, "Barkeep")
    assert lead and "Barghest" not in lead and "Hooded Figure" not in lead
    assert quest_access.next_town_lead(player, "Barkeep") != lead
    player.quest_dict["Side"]["Where's the Beef?"] = {"Completed": False}
    for _ in range(50):
        line = quest_access.next_town_lead(player, "Sergeant")
        if line is None:
            break
        assert "Liora" not in line
    assert quest_access.next_town_lead(player, "Unknown") is None


def test_reviewed_material_sources_match_actual_catalog_drops():
    for material, sources in quest_access.MATERIAL_ENEMIES.items():
        actual = set()
        for specs in RANDOM_ENEMY_SPECS.values():
            for name, factory in specs:
                enemy = getattr(enemies, factory)()
                if any(
                    obj is ITEM_TYPES.resolve(material)
                    for stack in enemy.inventory.values()
                    for obj in stack
                ):
                    actual.add(name)
        assert sources == actual


def _definitions():
    return [
        (giver, name, definition)
        for giver, categories in get_quests().items()
        for category in quest_progress.AUTHORED_QUEST_CATEGORIES
        for quests in categories.get(category, {}).values()
        for name, definition in quests.items()
    ]


@pytest.mark.parametrize(
    "giver,name,definition",
    _definitions(),
    ids=lambda value: value if isinstance(value, str) else None,
)
def test_every_authored_quest_can_be_offered_with_story_access_and_open_services(
    giver, name, definition
):
    player = _player()
    player.quest_dict["Side"]["Rat Trap"] = {"Turned In": True}
    if minimum_level := definition.get("Minimum Level"):
        from src.core.progression import award_experience, cumulative_experience_for_level

        award_experience(player, cumulative_experience_for_level(minimum_level))
    player.modify_inventory(items.ChestLock(), rare=True)
    if giver in {"Griswold", "Mara Vale", "Jeweler", "Seraphine Voss"}:
        player.level.level = 10
    player.location_z = 6
    _opening(player)
    player.quest_dict["Main"][quest_progress.UNCERTAIN_REPORTS]["Turned In"] = True
    player.quest_dict["Main"]["A Bad Dream"] = {"Completed": True}
    player.quest_dict["Side"]["Oedipal Complex"] = {"Turned In": True}
    player.quest_dict["Side"]["The Holy Grail of Quests"] = {"Turned In": True}
    player.main_story.update(joffrey_departed=True, joffrey_found=True)
    for relic in quest_progress.RELIC_NAMES:
        player.special_inventory[relic] = [object()]
    player.spellbook["Spells"]["Ultima"] = abilities.PhotonSphere()
    player.inventory["Old Key"] = [items.OldKey()]
    player.world_dict[(4, 9, 3)] = SimpleNamespace(nimue=True)
    _visited(player, CavePath1(1, 1, 1))
    _visited(player, CavePath1(1, 1, 2))
    _visited(player, CavePath1(1, 1, 3))
    assert definition["Level Gated"] is False
    assert "Requires Dungeon Floor" not in definition
    assert definition["Requires Access"]
    assert definition["Town Lead"]
    if name == quest_progress.LIORA_QUEST:
        player.main_story["liora_reply"] = "map"
        player.quest_dict["Main"]["A Bad Dream"]["Turned In"] = True
    if giver == "Waitress" and name == "Where's the Beef?":
        player.main_story["joffrey_found"] = False
    assert quest_progress.can_offer_authored_quest(player, name, definition), (giver, name)


@pytest.mark.parametrize(
    "name",
    [
        "Cry Havoc!",
        "Payback",
        "Lapidation",
        "Immovable Object",
        "No Laughing Matter",
        "Oedipal Complex",
        "Pandora's Box",
    ],
)
def test_high_level_cannot_bypass_missing_access_but_accepted_contracts_survive(name):
    player = _player()
    player.level.level = 100
    assert not quest_progress.can_offer_authored_quest(player, name)
    player.quest_dict["Main"][name] = {"Completed": False}
    assert quest_progress.can_offer_authored_quest(player, name)


def test_final_lockpick_charge_records_access_before_breaking():
    player = _player()
    player.modify_inventory(items.LockpickKit(charges=1))
    # Learning the passive after buying tools must also count, even if no town
    # quest query happens before picking an unrelated door.
    player.spellbook["Skills"]["Master Lockpick"] = abilities.MasterLockpick()
    assert items.use_lockpick_kit(player, master=True, roll=1.0)[0]
    assert not items.has_lockpick_kit(player)
    _opening(player)
    assert quest_progress.can_offer_authored_quest(player, "Cry Havoc!")


def test_initial_collection_sources_need_no_unrelated_descent():
    player = _player()
    assert quest_progress.can_offer_authored_quest(player, "Put A Feather In It")
    assert not quest_progress.can_offer_authored_quest(player, "Loose Ends")
    player.level.level = 10
    player.modify_inventory(items.Key(), num=5)
    assert not quest_progress.can_offer_authored_quest(player, "Loose Ends")
    player.modify_inventory(items.ChestLock(), rare=True)
    assert quest_progress.can_offer_authored_quest(player, "Loose Ends")


def test_deeper_exploration_backfills_the_outer_route_and_uses_stable_item_ids():
    player = _player()
    player.location_z = 3
    assert quest_progress.can_offer_authored_quest(player, "Rookie Mistake")
    player.modify_inventory(items.SnakeSkin())
    assert player.main_story["quest_access_milestones"]["material:snake_skin"]
    assert "material:SnakeSkin" not in player.main_story["quest_access_milestones"]


@pytest.mark.parametrize(
    "level,available", [(1, False), (4, False), (5, False), (9, False), (10, True)]
)
def test_honest_introduction_requires_both_service_openings(level, available):
    player = _player()
    player.level.level = level
    player.location_z = 1
    assert quest_progress.can_offer_authored_quest(player, "An Honest Introduction") is available
    # Old premature availability caches must not bypass the corrected rules.
    player.main_story["quest_access_milestones"]["offer:Mara Vale:An Honest Introduction"] = True
    assert quest_progress.can_offer_authored_quest(player, "An Honest Introduction") is available


def test_introduction_checks_griswold_as_well_as_mara(monkeypatch):
    from src.core import town_services

    player = _player()
    player.level.level = 10
    monkeypatch.setattr(town_services, "BLACKSMITH_MIN_LEVEL", 12)
    assert not quest_progress.can_offer_authored_quest(player, "An Honest Introduction")
    player.level.level = 12
    assert quest_progress.can_offer_authored_quest(player, "An Honest Introduction")


def test_butcher_waits_for_leaving_intro_area_and_retains_prior_kill_credit():
    player = _player()
    player.level.level = 100
    player.location_z = 1
    player.main_story["quest_access_milestones"]["offer:Barkeep:The Butcher"] = True
    assert not quest_progress.can_offer_authored_quest(player, "The Butcher")
    player.level.level = 1
    _visited(player, CavePath1(1, 1, 1))
    assert quest_progress.can_offer_authored_quest(player, "The Butcher")
    returning = _player()
    returning.kill_dict = {"Boss": {"Minotaur": 1}}
    assert quest_progress.can_offer_authored_quest(returning, "The Butcher")


def test_early_town_leads_do_not_point_at_closed_counters_or_the_butcher():
    player = _player()
    for _ in range(20):
        lead = quest_access.next_town_lead(player, "Sergeant")
        if lead is None:
            break
        assert all(word not in lead for word in ("Griswold", "Mara Vale", "Minotaur"))


def test_accepted_introduction_remains_accessible_on_existing_saves():
    player = _player()
    player.quest_dict["Side"]["An Honest Introduction"] = {"Completed": False}
    assert quest_progress.can_offer_authored_quest(player, "An Honest Introduction")


def test_referrals_share_the_ordinary_hint_pool_and_only_displayed_leads_are_heard(monkeypatch):
    player = _player()
    ordinary = ["An ordinary remark.", "An active quest hint."]
    pools = []

    def ordinary_first(choices):
        pools.append(list(choices))
        return choices[0]

    monkeypatch.setattr(quest_access.random, "choice", ordinary_first)
    assert quest_access.choose_conversation_hint(player, "Sergeant", ordinary) == ordinary[0]
    assert player.main_story["quest_leads_heard"] == {}
    assert len(pools[0]) == 3
    lead = pools[0][-1]
    assert isinstance(lead, quest_access.TownLead)
    monkeypatch.setattr(quest_access.random, "choice", lambda choices: choices[-1])
    assert quest_access.choose_conversation_hint(player, "Sergeant", ordinary) == lead.text
    assert player.main_story["quest_leads_heard"] == {lead.key: True}


def test_heard_leads_stop_repeating_and_do_not_block_ordinary_conversation():
    player = _player()
    heard = []
    for _ in range(100):
        lead = quest_access.next_town_lead(player, "Sergeant")
        if lead is None:
            break
        heard.append(lead)
    assert heard and len(heard) == len(set(heard))
    assert quest_access.next_town_lead(player, "Sergeant") is None
    assert (
        quest_access.choose_conversation_hint(player, "Sergeant", ["The old remark."])
        == "The old remark."
    )
    # A newly opened counter can supply new leads after the earlier pool ends.
    player.level.level = 3
    assert quest_access.next_town_lead(player, "Sergeant")


@pytest.mark.parametrize("speaker", sorted(quest_access.TAVERN_GIVERS))
def test_tavern_speakers_do_not_refer_to_people_in_the_same_tavern(speaker):
    player = _player()
    player.level.level = 10
    player.location_z = 6
    for _ in range(100):
        if quest_access.next_town_lead(player, speaker) is None:
            break
    heard = player.main_story["quest_leads_heard"]
    assert heard
    assert all(key.split(":", 1)[0] not in quest_access.TAVERN_GIVERS for key in heard)


@pytest.mark.parametrize(
    "name,giver,level,available",
    [
        ("A Candle for the Descent", "Seraphine Voss", 2, False),
        ("A Candle for the Descent", "Seraphine Voss", 3, True),
        ("Earth, Wind, and Fire...and Water and...", "Jeweler", 9, False),
        ("Earth, Wind, and Fire...and Water and...", "Jeweler", 10, True),
    ],
)
def test_remaining_shop_openings_block_offers_even_with_a_cached_lead(
    name, giver, level, available
):
    player = _player()
    player.level.level = level
    player.location_z = 6
    player.main_story["quest_access_milestones"][f"offer:{giver}:{name}"] = True
    assert quest_progress.can_offer_authored_quest(player, name) is available
    if not available:
        for _ in range(100):
            if quest_access.next_town_lead(player, "Sergeant") is None:
                break
        assert not any(
            key.startswith(f"{giver}:") for key in player.main_story["quest_leads_heard"]
        )


def test_tavin_has_no_wedding_provisions_contract():
    assert all(
        "Where's the Beef?" not in quests
        for levels in get_quests()["Busboy"].values()
        for quests in levels.values()
    )


@pytest.mark.parametrize("milestone", ["joffrey_found", "liora_reply", "search_turned_in"])
def test_late_food_changes_require_an_existing_wedding_quest(milestone):
    player = _player()
    assert quest_progress.can_offer_authored_quest(player, "Where's the Beef?")
    if milestone == "search_turned_in":
        player.quest_dict["Main"]["A Bad Dream"] = {"Turned In": True}
    else:
        player.main_story[milestone] = "map" if milestone == "liora_reply" else True
    assert not quest_progress.can_offer_authored_quest(player, "Where's the Beef?")
    active = {"Who": "Waitress", "Turned In": False, "Collected": 7, "Total": 12}
    player.quest_dict["Side"]["Where's the Beef?"] = active
    assert quest_progress.can_offer_authored_quest(player, "Where's the Beef?")
    assert player.quest_dict["Side"]["Where's the Beef?"] == active


def test_opening_danger_pool_unlocks_outer_paths_but_not_later_materials():
    player = _player()
    player.level.level = 10
    _visited(player, CavePath2(1, 1, 1))
    assert quest_progress.can_offer_authored_quest(player, "Rookie Mistake")
    assert quest_progress.can_offer_authored_quest(player, "Eight Is Enough")
    assert not quest_progress.can_offer_authored_quest(player, "I'm Molting!")
    assert not quest_progress.can_offer_authored_quest(player, "Metalingus")
    _visited(player, CavePath1(1, 1, 2))
    assert quest_progress.can_offer_authored_quest(player, "I'm Molting!")
    assert quest_progress.can_offer_authored_quest(player, "Metalingus")


@pytest.mark.parametrize(
    "quest,early_floor",
    [
        ("The Iron Ledger", 2),
        ("Knock Back a Couple Brewskis", 2),
        ("The Shocker", 2),
        ("Earth, Wind, and Fire...and Water and...", 3),
        ("The Unquiet Thesis", 4),
    ],
)
def test_harder_corridor_does_not_unlock_next_floor_materials(quest, early_floor):
    player = _player()
    player.level.level = 20
    _visited(player, CavePath2(1, 1, early_floor))
    assert not quest_progress.can_offer_authored_quest(player, quest)
    _visited(player, CavePath2(1, 1, early_floor + 1))
    assert quest_progress.can_offer_authored_quest(player, quest)
