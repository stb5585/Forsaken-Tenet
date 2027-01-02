"""Real player/controller tests for the terminal town and character workspace."""

import pytest

from src.core import character_management, enemies, items, persistent_afflictions, town_services
from src.core.classes import ability_mechanics, archdruid
from src.core.constants import BASEMENT_QUEST, BASEMENT_STAIRS
from src.core.player.creation import create_player_character
from src.ui_terminal import character, town
from src.ui_terminal.session import TerminalApplication, position
from tests.test_framework import TestGameState
from tests.ui_terminal.test_session import ScriptedMenu


@pytest.fixture
def warrior():
    return create_player_character("Human", "Warrior")


def test_shop_buy_and_sell_cancel_then_commit(warrior):
    price = town_services.buy_price(warrior, items.HealthPotion())
    gold = warrior.gold
    menu = ScriptedMenu(
        "Health Potions",
        "Health Potion",
        None,
        "Health Potions",
        "Health Potion",
        "Increase by 1",
        "Confirm 2",
        None,
    )
    town.buy(warrior, menu, "Alchemist")
    assert warrior.gold == gold - 2 * price
    first, second = warrior.inventory["Health Potion"]
    assert first is not second
    sell_price = town_services.sell_price(warrior, first)
    menu = ScriptedMenu(
        "Health Potion", "Confirm 1", "Cancel", "Health Potion", "Confirm 1", "Sell", None
    )
    town.sell(warrior, menu)
    assert warrior.gold == gold - 2 * price + sell_price
    assert warrior.inventory["Health Potion"] == [second]


def test_stock_tiers_and_transaction_limits(warrior):
    def names():
        return {
            row[0]
            for rows in town_services.alchemist_groups(warrior).values()
            for row in town_services.buy_rows(warrior, rows)
        }

    assert "Great Health Potion" not in names()
    warrior.quest_dict.setdefault("Main", {})["The Holy Relics"] = {"Triangulus Recovered": True}
    assert "Great Health Potion" in names()
    assert "Super Health Potion" not in names()
    warrior.quest_dict["Main"]["The Holy Relics"]["Turned In"] = True
    assert "Super Health Potion" in names()
    item = items.HealthPotion()
    warrior.gold = 1000000
    warrior.modify_inventory(item, num=98)
    price = town_services.buy_price(warrior, item)
    gold = warrior.gold
    assert not town_services.purchase_item(warrior, item, 2, price)[0]
    assert len(warrior.inventory[item.name]) == 98 and warrior.gold == gold
    assert not town_services.sell_item(warrior, item, 99, 1)[0]
    assert warrior.gold == gold
    assert town_services.purchase_item(warrior, item, 1, price)[0]
    assert town_services.purchase_limit(warrior, item, price) == 0
    assert not any(
        row[0] == "Old Key"
        for catalog in town_services.guild_groups().values()
        for row in town_services.buy_rows(warrior, catalog)
    )
    assert "Armor: Light" in town_services.public_shop_groups(warrior, "Blacksmith")
    assert "Helmet: Light" in town_services.public_shop_groups(warrior, "Blacksmith")


def test_bulk_storage_preserves_charged_instance_identity_and_cap(warrior):
    first, second = items.WaterBladder(), items.WaterBladder()
    first.charges, second.charges = 3, 7
    warrior.modify_inventory(first)
    warrior.modify_inventory(second)
    assert town_services.transfer_storage(warrior, first.name, 2)[0]
    assert warrior.storage[first.name][-2:] == [first, second]
    assert town_services.transfer_storage(warrior, first.name, 2, retrieve=True)[0]
    assert warrior.inventory[first.name] == [first, second]
    assert [entry.charges for entry in warrior.inventory[first.name]] == [3, 7]
    warrior.modify_inventory(items.HealthPotion(), num=98)
    assert town_services.storage_limit(warrior, "Health Potion", retrieve=True) == 1
    assert not town_services.transfer_storage(warrior, "Health Potion", 2, retrieve=True)[0]
    assert len(warrior.storage["Health Potion"]) == 5
    assert len(warrior.inventory["Health Potion"]) == 98


def test_barracks_milestone_claim_is_once_per_authored_report(warrior):
    warrior.quest_dict.setdefault("Side", {})["Rookie Mistake"] = {
        "Completed": True,
        "Turned In": False,
    }
    town.barracks(warrior, ScriptedMenu(None))
    assert len(warrior.storage["Health Potion"]) == 5
    warrior.quest_dict["Side"]["Rookie Mistake"]["Turned In"] = True
    town.barracks(warrior, ScriptedMenu(None))
    town.barracks(warrior, ScriptedMenu(None))
    assert len(warrior.storage["Health Potion"]) == 7
    assert len(warrior.storage["Mana Potion"]) == 3
    assert warrior.quest_dict["Milestone Storage Rewards"]["Rookie Mistake"]


def test_inventory_use_discard_and_unequip(warrior):
    warrior.change_location(5, 10, 1)
    warrior.health.current = 1
    potion = items.HealthPotion()
    warrior.modify_inventory(potion)
    character.inventory(
        warrior, ScriptedMenu("Health Potion", "Use", "Cancel", "Health Potion", "Use", "Use", None)
    )
    assert warrior.health.current > 1 and potion.name not in warrior.inventory
    weapon = warrior.equipment["Weapon"]
    character.equipment(
        warrior, ScriptedMenu("Weapon", "Unequip", "Cancel", "Weapon", "Unequip", "Unequip", None)
    )
    assert warrior.equipment["Weapon"].subtyp == "None" and warrior.inventory[weapon.name] == [
        weapon
    ]
    character.inventory(
        warrior,
        ScriptedMenu(
            weapon.name,
            "Discard",
            "Confirm 1",
            "Cancel",
            weapon.name,
            "Discard",
            "Confirm 1",
            "Discard",
            None,
        ),
    )
    assert weapon.name not in warrior.inventory


def test_equipment_change_rejects_full_replacement_stack(warrior):
    original = warrior.equipment["Weapon"]
    warrior.modify_inventory(original, num=99)
    replacement = items.Jian()
    warrior.modify_inventory(replacement)
    assert not warrior.equip("Weapon", replacement)
    assert warrior.equipment["Weapon"] is original
    assert warrior.inventory[replacement.name] == [replacement]
    assert not character_management.remove_equipped_item(warrior, "Weapon")[0]


def test_town_arrival_heals_and_dungeon_cannot_open_services(warrior):
    warrior.health.current = 1
    warrior.mana.current = 0
    app = TerminalApplication(
        ScriptedMenu("Town services", "Enter dungeon (practice descent)", "End playtest")
    )
    app.player_char = warrior
    app.play()
    assert warrior.health.current == warrior.health.max
    assert warrior.mana.current == warrior.mana.max
    assert position(warrior) == (5, 10, 1)
    assert not warrior.main_story["dungeon_entry_story_seen"]
    warrior.health.current = 1
    app.menu = ScriptedMenu()
    app.town_services()
    assert warrior.health.current == 1
    assert "return to town" in app.menu.messages[-1][1]


def test_church_vow_and_crypt_existing_rules():
    player = TestGameState.create_player(class_name="Paladin", level=30)
    player.to_town()
    menu = ScriptedMenu(
        "Swear Paladin Vow", "Protection", "Cancel", "Swear Paladin Vow", "Protection", "Swear"
    )
    town.church(player, menu)
    assert "Interpose" in player.spellbook["Skills"]
    player = TestGameState.create_player(class_name="Demonologist", level=60)
    player.to_town()
    player.kill_dict = {"Fiend": {"Imp": 1, "Succubus": 1}}
    player.refresh_demonologist_contracts()
    unlocked = player.demonologist_contracts["unlocked_contracts"]
    assert len(unlocked) >= 2
    patron = unlocked[-1]
    town.crypt(
        player, ScriptedMenu("Bind Patron", patron, "Cancel", "Bind Patron", patron, "Bind", None)
    )
    assert player.demonologist_contracts["active_patron"] == patron


def test_church_cure_only_in_town(warrior):
    persistent_afflictions.apply_curse(warrior, "Polydipsia")
    warrior.change_location(5, 10, 1)
    town.church(warrior, ScriptedMenu())
    assert persistent_afflictions.has_curse(warrior, "Polydipsia")
    warrior.to_town()
    town.church(warrior, ScriptedMenu("Cure Curses", "Cancel", "Cure Curses", "Cure"))
    assert not persistent_afflictions.has_curse(warrior, "Polydipsia")


def test_tavern_basement_is_gated_by_actual_quest(warrior):
    app = TerminalApplication(ScriptedMenu(None))
    app.player_char = warrior
    app.town_services()
    assert warrior.in_town()
    warrior.quest_dict.setdefault("Side", {})[BASEMENT_QUEST] = {"Completed": False}
    app.menu = ScriptedMenu("Tavern basement", "Cancel", "Tavern basement", "Enter")
    app.town_services()
    assert position(warrior) == BASEMENT_STAIRS


def test_companion_roster_switch_cannot_revive_until_town():
    from tests.core.test_tamed_companion_persistence import tame

    player = TestGameState.create_player(class_name="Beast Master", level=70)
    player.change_location(5, 10, 1)
    tame(player, enemies.BattleToad())
    player.familiar.health.current = 0
    tame(player, enemies.GiantHornet())
    player.familiar.health.current = 1
    menu = ScriptedMenu(
        "Battle Toad",
        "Inspect",
        "Battle Toad",
        "Activate",
        "Battle Toad",
        "Release",
        "Cancel",
        None,
    )
    character.companion_roster(player, menu)
    assert "HP 0/" in menu.messages[0][1]
    assert player.familiar.health.current == 0
    assert len(player.tamed_companion["companions"]) == 2
    character.companion_roster(player, ScriptedMenu("Giant Hornet", "Activate", None))
    assert player.familiar.health.current == 1
    player.to_town()
    app = TerminalApplication(ScriptedMenu("End playtest"))
    app.player_char = player
    app.play()
    character.companion_roster(player, ScriptedMenu("Battle Toad", "Activate", None))
    assert player.familiar.health.current == player.familiar.health.max


def test_jump_configuration_and_ammunition_use():
    player = TestGameState.create_player(class_name="Dragoon", level=60)
    from src.core.abilities import Jump

    jump = player.spellbook["Skills"]["Jump"] = Jump()
    jump.unlock_modification("Recover")
    character.jump_modifications(player, ScriptedMenu("Recover", None))
    assert jump.modifications["Recover"]
    character.jump_modifications(player, ScriptedMenu("Recover", None))
    assert not jump.modifications["Recover"]
    player.gold = 10000
    player.to_town()
    bolts = items.WoodenBolts()
    assert town_services.purchase_item(player, bolts, 2, town_services.buy_price(player, bolts))[0]
    first, second = player.inventory[bolts.name]
    first.charges = 3
    assert second.charges == 10
    character.inventory(player, ScriptedMenu(bolts.name, "Use", "Use", None))
    assert player.selected_crossbow_bolts == bolts.name
    assert first.charges == 3


def test_equip_selected_copy_removes_that_exact_instance(warrior):
    warrior.gold = 100000
    weapon = items.Jian()
    price = town_services.buy_price(warrior, weapon)
    assert town_services.purchase_item(warrior, weapon, 2, price)[0]
    first, second = warrior.inventory[weapon.name]
    assert warrior.equip("Weapon", second)
    assert warrior.equipment["Weapon"] is second
    assert warrior.inventory[weapon.name] == [first]
    assert warrior.inventory[weapon.name][0] is first

    old_rapier = items.Rapier()
    warrior.modify_inventory(old_rapier)
    existing_rapiers = list(warrior.inventory[old_rapier.name])
    town.buy(
        warrior,
        ScriptedMenu(
            "1-Handed Sword", "Rapier", "Confirm 1", "Equip now", "Rapier -> Weapon", "Equip", None
        ),
        "Blacksmith",
    )
    assert warrior.equipment["Weapon"].name == old_rapier.name
    assert all(warrior.equipment["Weapon"] is not entry for entry in existing_rapiers)
    assert [id(entry) for entry in warrior.inventory[old_rapier.name]] == [
        id(entry) for entry in existing_rapiers
    ]


def test_unequip_shield_does_not_displace_compatible_two_handed_weapon():
    player = TestGameState.create_player(class_name="Lancer", level=30)
    weapon, shield = items.Partisan(), items.Buckler()
    player.equipment["Weapon"], player.equipment["OffHand"] = weapon, shield
    assert character_management.remove_equipped_item(player, "OffHand")[0]
    assert player.equipment["Weapon"] is weapon
    assert player.inventory[shield.name][0] is shield
    assert player.encumbered == (player.current_weight() > player.max_weight())


def test_crafting_and_grove_preserve_real_material_gates(warrior):
    warrior.modify_inventory(items.Unobtainium(), rare=True)
    choice, factory = items.ultimate_weapon_options_for(warrior)[0]
    weapon = factory()
    town.shop_visit(
        warrior, ScriptedMenu("Craft ultimate weapon", choice, "Cancel", None), "Blacksmith"
    )
    assert "Unobtainium" in warrior.special_inventory
    warrior.modify_inventory(weapon, num=99)
    assert not town_services.craft_ultimate_weapon(warrior, choice)[0]
    assert "Unobtainium" in warrior.special_inventory
    warrior.modify_inventory(weapon, subtract=True)
    town.shop_visit(
        warrior, ScriptedMenu("Craft ultimate weapon", choice, "Craft", None), "Blacksmith"
    )
    assert "Unobtainium" not in warrior.special_inventory
    assert len(warrior.inventory[weapon.name]) == 99

    player = TestGameState.create_player(class_name="Lancer", level=40)
    player.to_town()
    player.ensure_dragoon_dragon_quest()["draconite_claimed"] = True
    player.modify_inventory(items.Draconite(), rare=True)
    town.shop_visit(
        player,
        ScriptedMenu("Craft Draconite Pendant", "Cancel", "Craft Draconite Pendant", "Craft", None),
        "Jeweler",
    )
    assert "Draconite" not in player.special_inventory
    assert "Draconite Pendant" in player.special_inventory

    player = TestGameState.create_player(class_name="Archdruid", level=60)
    player.to_town()
    town.grove(player, ScriptedMenu())  # hidden until earned
    for affinity in archdruid.AFFINITIES:
        archdruid.adjust_attunement(player, affinity, archdruid.ENTRY_THRESHOLD)
    town.grove(player, ScriptedMenu("Stone", "Perform", None))
    assert not player.archdruid_attunement["aspects"]["Stone"]
    player.modify_inventory(items.HeartstoneShard(), rare=True)
    town.grove(player, ScriptedMenu("Stone", "Cancel", "Stone", "Perform", None))
    assert player.archdruid_attunement["aspects"]["Stone"]
    assert "Heartstone Shard" not in player.special_inventory
