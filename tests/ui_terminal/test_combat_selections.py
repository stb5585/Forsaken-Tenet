"""Exercise specialized terminal selections against the real core battle/progression APIs."""

import pytest

from src.core import companions, enemies, items, map_tiles
from src.core.classes import astromancer, bard, demonologist, promotion_kits
from src.core.combat.battle_engine import STOLEN_SCROLL_CHOICE_PREFIX, BattleEngine
from src.core.progression import (
    TREE_NODES,
    NodeState,
    available_nodes,
    ensure_progression,
    prerequisite_groups,
)
from src.ui_terminal.combat import _select_intent, actions_for, execute_selection
from src.ui_terminal.session import TerminalApplication
from tests.contact_helpers import fixed_contact
from tests.test_framework import TestGameState
from tests.ui_terminal.test_session import ScriptedMenu


class ChoiceMenu(ScriptedMenu):
    """Provide a nickname and collect prompt titles as well as choices."""

    def __init__(self, *choices, nickname=None):
        super().__init__(*choices)
        self.nickname = nickname

    def text(self, title, **kwargs):
        return self.nickname


def player_for(class_name, *, level=60, spells=(), skills=()):
    player = TestGameState.create_player(
        class_name=class_name,
        race_name="Human",
        level=level,
        health=(500, 500),
        mana=(500, 500),
        stats={key: 30 for key in ("strength", "intel", "wisdom", "con", "charisma", "dex")},
        spells=list(spells),
        skills=list(skills),
    )
    player.state = "normal"
    return player


def engine_for(player):
    tile = map_tiles.CavePath0(1, 1, 1)
    tile.enemy = enemies.Goblin()
    player.state = "fight"
    engine = BattleEngine(player, tile.enemy, tile)
    engine.attacker = player
    engine.defender = tile.enemy
    engine.available_actions = engine._available_actions()
    return engine


def select(engine, *choices):
    return _select_intent(engine, ScriptedMenu(*choices), [])


def test_weapon_swap_cancel_is_free_and_commit_uses_real_equipment():
    player = player_for("Grandmaster of Arms", skills=("Weapon Swap",))
    player.equipment["Weapon"] = items.Bastard()
    replacement = items.Mace()
    player.inventory[replacement.name] = [replacement]
    engine = engine_for(player)
    skill = player.spellbook["Skills"]["Weapon Swap"]

    cancelled = select(engine, "Skill: Weapon Swap", None, "Attack")
    assert cancelled.intent.engine_action == "Attack"
    assert skill.selected_weapon is None
    assert player.equipment["Weapon"].name == "Bastard Sword"

    chosen = select(engine, "Skill: Weapon Swap", "Mace")
    assert skill.selected_weapon is None
    assert chosen.weapon is replacement
    result = execute_selection(engine, chosen)
    assert result.committed
    assert player.equipment["Weapon"] is replacement
    assert skill.selected_weapon is None
    assert "Bastard Sword" in player.inventory


def test_contract_terms_refusal_and_acceptance(monkeypatch):
    player = player_for("Demonologist", skills=("Call Contract",))
    player.gold = 5000
    player.kill_dict = {"Fiend": {"Imp": 1}}
    player.refresh_demonologist_contracts()
    assert demonologist.bind_patron(player, "Imp")
    engine = engine_for(player)
    amount = player.gold
    menu = ScriptedMenu("Skill: Call Contract", "Harm", "Refuse", "Attack")
    selected = _select_intent(engine, menu, [])
    assert selected.intent.engine_action == "Attack"
    assert player.gold == amount
    assert any("Misbehavior risk" in message for _, message in menu.messages)
    quote = demonologist.quote_contract(player, engine.defender, "Harm")
    selected = select(engine, "Skill: Call Contract", "Harm", "Accept")
    assert player.gold == amount and selected.contract == "Harm"
    monkeypatch.setattr("src.core.classes.demonologist.random.random", lambda: 1.0)
    result = execute_selection(engine, selected)
    assert result.committed
    assert player.gold == amount - quote["costs"]["gold"]
    assert player.spellbook["Skills"]["Call Contract"].pending_intent is None


def test_runic_boost_and_repertoire_use_core_resource_spends(monkeypatch):
    player = player_for("Astromancer", spells=("Firebolt",))
    player.resolve_contact = fixed_contact()
    astromancer.add_rune(player, "Ember", 1)
    monkeypatch.setattr("src.core.classes.astromancer.random.random", lambda: 1.0)
    engine = engine_for(player)
    selected = select(engine, "Runic Boost", "Firebolt")
    assert player.astromancer_state["runes"]["Ember"] == 1
    result = execute_selection(engine, selected)
    assert "spends one Ember rune" in result.message
    assert player.astromancer_state["runes"]["Ember"] == 0

    bard_player = player_for("Troubadour")
    bard_player.equipment["OffHand"] = items.Lute()
    promotion_kits.ensure_state(bard_player)["bard_repertoire"]["Battle Hymn"]["known"] = True
    engine = engine_for(bard_player)
    selected = select(engine, "Repertoire", "Battle Hymn")
    assert execute_selection(engine, selected).committed
    assert bard.ensure_song_state(bard_player)["active"] == "Battle Hymn"
    assert (
        bard_player.mana.current == bard_player.mana.max - bard.REPERTOIRE_MP_COSTS["Battle Hymn"]
    )


def test_stolen_scroll_and_steal_as_well_choices():
    player = player_for("Arcane Trickster", spells=("Firebolt",), skills=("Steal As Well",))
    scroll = items.InscribedSpellScroll("MagicMissile", charges=1)
    player.modify_inventory(scroll)
    engine = engine_for(player)
    # The marker skill is not a second, nonfunctional generic action.
    assert not any(a.label.startswith("Skill: Steal As Well") for a in actions_for(engine))
    choice = select(engine, "Steal As Well", "Firebolt")
    assert choice.intent.engine_action == "Steal As Well"
    assert choice.intent.choice == "Firebolt"
    selected = select(engine, "Scroll: " + scroll.name)
    assert selected.intent.choice == STOLEN_SCROLL_CHOICE_PREFIX + scroll.name
    result = execute_selection(engine, selected)
    assert result.committed
    assert scroll.name in result.message or "scroll" in result.message.lower()
    assert scroll not in player.inventory.get(scroll.name, [])


def test_calling_cancel_then_bind_and_owner_support():
    player = player_for("Thaumaturgist", spells=("Conjure Humanoid",))
    engine = engine_for(player)
    cancel = select(engine, "Spell: Conjure Humanoid", "Patagon", "Cancel", "Attack")
    assert cancel.intent.engine_action == "Attack"
    assert not player.xenid_choices or "Humanoid" not in player.xenid_choices
    selected = select(engine, "Spell: Conjure Humanoid", "Patagon", "Bind")
    assert companions.chosen_xenid(player, "Humanoid") == "Patagon"
    result = execute_selection(engine, selected)
    assert result.committed and engine.summon_active
    assert engine.summon is player.summons["Patagon"]
    # Wounded owner uses support item, not the active summon inventory.
    player.health.current -= 50
    potion = items.HealthPotion()
    player.modify_inventory(potion)
    support = select(engine, "Support", "Item: Health Potion")
    assert support.support
    assert execute_selection(engine, support).committed
    assert potion not in player.inventory.get(potion.name, [])
    assert engine.attacker is engine.summon
    recall = select(engine, "Support", "Recall")
    assert execute_selection(engine, recall).summon_recalled
    assert not engine.summon_active


def prepare_promotion(class_name, node_id):
    player = player_for(class_name, level=30)
    state = ensure_progression(player)
    state.unspent_points = 10

    def own(node):
        for group in prerequisite_groups(node):
            parent = group[0]
            own(TREE_NODES[parent])
            state.purchased_node_ids.add(parent)

    own(TREE_NODES[node_id])
    return player


@pytest.mark.parametrize(
    "base,node_id,choices,cls_name",
    [
        (
            "Warrior",
            "warrior.promotion.paladin",
            ("Promote: Paladin", "Promote", "Protection", "Swear"),
            "Paladin",
        ),
        (
            "Mage",
            "mage.promotion.warlock",
            ("Promote: Warlock", "Promote", "Fairy", "Bind"),
            "Warlock",
        ),
    ],
)
def test_promotion_choice_cancel_and_commit(base, node_id, choices, cls_name):
    player = prepare_promotion(base, node_id)
    status = next(s for s in available_nodes(player) if s.node.id == node_id)
    assert status.state == NodeState.AVAILABLE, status
    points = player.progression.unspent_points
    menu = ChoiceMenu(*choices[:-1], "Cancel", nickname="Glimmer")
    app = TerminalApplication(menu)
    app.player_char = player
    app.progression()
    assert player.cls.name == base
    assert player.progression.unspent_points == points
    assert node_id not in player.progression.purchased_node_ids
    app.menu = ChoiceMenu(*choices, nickname="Glimmer")
    app.progression()
    assert player.cls.name == cls_name
    assert player.player_level() == 30
    assert player.progression.unspent_points == points - TREE_NODES[node_id].cost
    if cls_name == "Warlock":
        assert isinstance(player.familiar, companions.Fairy)
        assert player.familiar.name == "Glimmer"
    else:
        assert "Interpose" in player.spellbook["Skills"]


def test_progression_permanent_xenid_choice_is_transactional():
    player = player_for("Thaumaturgist", level=100)
    state = ensure_progression(player)
    state.unspent_points = 10
    state.completed_trees.update({"Mage", "Conjurer"})
    state.purchased_node_ids.update(
        {"mage.mana.conjuration-reserve", "mage.ability.conjure-animal"}
    )
    node = TREE_NODES["thaumaturgist.talent.bind-animal"]
    app = TerminalApplication(ChoiceMenu(node.name, "Caladrius", "Cancel"))
    app.player_char = player
    app.progression()
    assert node.id not in state.purchased_node_ids
    assert not player.summons
    app.menu = ChoiceMenu(node.name, "Caladrius", "Bind")
    app.progression()
    assert node.id in state.purchased_node_ids
    assert companions.chosen_xenid(player, "Animal") == "Caladrius"
    assert set(player.summons) == {"Caladrius"}


def test_paired_target_choices_keep_stable_ids_and_allow_cancel():
    from src.core.combat.encounter import CombatEncounter

    player = player_for("Warrior")
    player.state = "fight"
    first = enemies.Goblin()
    second = enemies.Goblin()
    tile = map_tiles.CavePath0(1, 1, 1)
    tile.enemy = first
    encounter = CombatEncounter.from_enemies([first, second], encounter_id="terminal-pair")
    engine = BattleEngine(player, tile=tile, encounter=encounter)
    engine.attacker = player
    engine.defender = first
    engine.available_actions = engine._available_actions()
    names = [member.display_label for member in encounter.living_members]
    selected = select(engine, "Attack", None, "Focus opponent", names[1], "Attack", names[1])
    assert selected.intent.target_ids == (encounter.members[1].combatant_id,)
    assert engine.focus_target_id == encounter.members[1].combatant_id


def test_beast_companion_command_uses_actual_pending_order():
    from src.core.classes import ability_mechanics

    player = player_for("Beast Master", skills=("Guard Partner",))
    companion = companions.TamedCompanion(enemies.Direwolf())
    player.familiar = companion
    player.tamed_companion = {"active": True, "name": companion.name, "bond": 75}
    engine = engine_for(player)
    selected = select(engine, "Companion", "Guard Partner")
    assert ability_mechanics.pending_companion_command(player) is None
    result = execute_selection(engine, selected)
    assert result.committed
    assert ability_mechanics.pending_companion_command(player) == "Guard Partner"


def test_slot_machine_uses_core_card_roll(monkeypatch):
    from src.core.effects.special import SlotMachineEffect

    player = player_for("Bard", skills=("Slot Machine",))
    engine = engine_for(player)
    monkeypatch.setattr(
        SlotMachineEffect, "deal_card_spin", classmethod(lambda cls, rng: "AS,5H,9D")
    )
    result = execute_selection(engine, select(engine, "Skill: Slot Machine"))
    assert result.committed
    assert "Cards: AS,5H,9D" in result.message
