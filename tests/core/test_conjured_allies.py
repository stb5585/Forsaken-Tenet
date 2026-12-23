"""Conjured helpers remain distinct, targetable, and bounded by their duration."""

import random

import pytest

from src.core import abilities, enemies
from src.core.classes import mage_mechanics
from src.core.combat.battle_engine import BattleEngine
from src.core.combat.battle_engine.allies import CONJURED_ALLY_ID
from src.core.combat.battle_engine.models import ActionIntent
from src.core.combat.targeting import TargetScope
from src.core.save_system import PlayerDataSerializer
from tests.test_framework import TestGameState


class CombatTile:
    """Minimal ordinary encounter tile."""

    boss = False
    name = "Conjuration test"

    def available_actions(self, _player):
        return ["Attack", "Cast Spell", "Defend"]


def make_engine():
    player = TestGameState.create_player(class_name="Mage", race_name="Human", level=10)
    player.mana.max = player.mana.current = 500
    enemy = enemies.GiantCentipede()
    enemy.health.max = enemy.health.current = 5000
    engine = BattleEngine(player, enemy, CombatTile(), rng=random.Random(1337))
    return player, enemy, engine


def enemy_turn(engine, enemy):
    engine._actor_cycle = None
    engine.attacker = enemy
    engine.defender = engine.player


def test_enemy_can_target_helper_and_damage_and_death_do_not_kill_owner(monkeypatch):
    player, enemy, engine = make_engine()
    state = mage_mechanics.set_transient_companion(
        player, name=enemy.name, kind="animal", source="Conjure Animal", health=30
    )
    helper = engine.active_transient_companion()
    assert helper.name == "Allied Giant Centipede"
    helper.health.current = 21
    engine._settle_conjured_ally()
    assert state["health"] == 21
    enemy_turn(engine, enemy)
    before_hp = player.health.current

    def strike():
        engine.defender.health.current -= 25
        return f"{enemy.name} strikes {engine.defender.name} for 25 damage.\n"

    monkeypatch.setattr(engine, "_execute_attack", strike)
    result = engine.execute_intent(
        ActionIntent(action_id="system.attack", target_ids=(CONJURED_ALLY_ID,))
    )
    assert result.committed
    assert result.combat_results.target_ids == (CONJURED_ALLY_ID,)
    assert result.combat_results.results[0].target_id == CONJURED_ALLY_ID
    assert "Allied Giant Centipede" in result.message
    post = engine.post_turn()
    assert any("destroyed" in line for line in post.messages)
    assert player.health.current == before_hp
    assert player.transient_companion is None
    assert engine.allied_targets() == [player]


def test_enemy_target_selection_can_choose_either_living_ally(monkeypatch):
    player, _enemy, engine = make_engine()
    mage_mechanics.set_transient_companion(
        player, name="Rat", kind="animal", source="Conjure Animal"
    )
    helper = engine.active_transient_companion()
    choices = {engine._choose_allied_target() for _ in range(30)}
    assert choices == {player, helper}
    helper.health.current = 0
    assert engine._choose_allied_target() is player


def test_helper_replacement_and_save_restore_preserve_health():
    player, _enemy, engine = make_engine()
    mage_mechanics.set_transient_companion(
        player, name="Rat", kind="animal", source="Conjure Animal"
    )
    first = engine.active_transient_companion()
    first.health.current = 7
    engine._settle_conjured_ally()
    saved = PlayerDataSerializer.serialize(player)
    restored = PlayerDataSerializer.deserialize(saved)
    restored_engine = BattleEngine(restored, enemies.Goblin(), CombatTile())
    assert restored_engine.active_transient_companion().health.current == 7
    mage_mechanics.set_transient_companion(
        player, name="Wolf", kind="animal", source="Conjure Animal"
    )
    assert engine.active_transient_companion() is not first
    assert engine.active_transient_companion().name == "Allied Wolf"


@pytest.mark.parametrize("duration", (3, 6))
def test_blade_attacks_on_summoning_and_last_turn_then_expires(monkeypatch, duration):
    player, enemy, engine = make_engine()
    spell = abilities.ConjureBlade()
    player.spellbook["Spells"][spell.name] = spell
    monkeypatch.setattr(
        "src.core.abilities.mage.random.randint",
        lambda lo, hi: duration if (lo, hi) == (3, 6) else lo,
    )
    before_hp, before_mp = enemy.health.current, player.mana.current
    engine.attacker, engine.defender = player, enemy
    result = engine.execute_intent(engine.prepare_intent("Cast Spell", spell.name))
    assert result.committed
    assert player.transient_companion["turns_remaining"] == duration
    for remaining in range(duration - 1, -1, -1):
        engine.attacker = player
        engine.defender = enemy
        engine._turn_action_committed = True
        post = engine.post_turn()
        assert any("Allied Conjured Blade acts independently" in line for line in post.messages)
        if remaining:
            assert player.transient_companion["turns_remaining"] == remaining
        else:
            assert player.transient_companion is None
            assert any("fades away" in line for line in post.messages)
    assert enemy.health.current < before_hp
    assert player.mana.current == before_mp - spell.cost


def test_enemy_area_spell_hits_helper_and_owner_but_pays_once(monkeypatch):
    player, enemy, engine = make_engine()
    mage_mechanics.set_transient_companion(
        player, name="Rat", kind="animal", source="Conjure Animal", health=100
    )
    helper = engine.active_transient_companion()
    spell = abilities.Fireball()
    spell.target_scope = TargetScope.ALL_OPPONENTS
    enemy.spellbook["Spells"][spell.name] = spell
    enemy.mana.max = enemy.mana.current = 500
    enemy_turn(engine, enemy)
    before = (player.health.current, helper.health.current, enemy.mana.current)
    result = engine.execute_intent(engine.prepare_intent("Cast Spell", spell.name))
    assert result.committed
    assert set(result.combat_results.target_ids) == {"player", CONJURED_ALLY_ID}
    assert {portion.target_id for portion in result.combat_results.results} == {
        "player",
        CONJURED_ALLY_ID,
    }
    assert enemy.mana.current == before[2] - spell.cost


def test_web_ai_skips_active_prone_and_does_not_extend_duration():
    player, enemy, _engine = make_engine()
    enemy.spellbook["Skills"]["Web"] = abilities.Web()
    enemy.action_stack = [{"ability": "Web", "priority": 3}, {"ability": "Attack", "priority": 1}]
    player.physical_effects["Prone"].active = True
    player.physical_effects["Prone"].duration = 4
    for _ in range(10):
        assert enemy.options(player, ["Attack", "Use Skill"], CombatTile()) == ("Attack", None)
    before_mp = enemy.mana.current
    enemy.spellbook["Skills"]["Web"].use(enemy, player)
    assert player.physical_effects["Prone"].duration == 4
    assert enemy.mana.current <= before_mp


def test_web_intent_rejected_without_spending_mana_or_turn():
    player, enemy, engine = make_engine()
    enemy.spellbook["Skills"]["Web"] = abilities.Web()
    player.physical_effects["Prone"].active = True
    player.physical_effects["Prone"].duration = 4
    enemy_turn(engine, enemy)
    before_mp = enemy.mana.current
    result = engine.execute_intent(engine.prepare_intent("Use Skill", "Web"))
    assert not result.committed
    assert "already prone" in result.message
    assert enemy.mana.current == before_mp
    assert player.physical_effects["Prone"].duration == 4


def test_incapacitated_blade_ages_without_attacking(monkeypatch):
    player, enemy, engine = make_engine()
    mage_mechanics.set_transient_companion(
        player, name="Conjured Blade", kind="blade", source="Conjure Blade", turns=3
    )
    helper = engine.active_transient_companion()
    helper.physical_effects["Prone"].active = True
    helper.physical_effects["Prone"].duration = 1
    before = enemy.health.current
    engine.attacker, engine.defender = player, enemy
    engine._conjured_ally_turn()
    assert enemy.health.current == before
    assert player.transient_companion["turns_remaining"] == 2


def test_old_versioned_helper_state_initializes_health_and_keeps_step_timer():
    player, _enemy, engine = make_engine()
    player.transient_companion = {
        "name": "Rat",
        "kind": "animal",
        "source": "Conjure Animal",
        "steps_remaining": 21,
        "damage": 4,
    }
    helper = engine.active_transient_companion()
    assert helper.health.current == helper.health.max == player.level.level * 3
    assert player.transient_companion["steps_remaining"] == 21


def test_helper_attack_log_has_its_own_actor_id():
    player, enemy, engine = make_engine()
    mage_mechanics.set_transient_companion(
        player, name=enemy.name, kind="animal", source="Conjure Animal"
    )
    engine.attacker, engine.defender = player, enemy
    engine._conjured_ally_turn()
    event = engine.logger.events[-1]
    assert event["actor_id"] == CONJURED_ALLY_ID
    assert "Allied Giant Centipede" in event["outcome"]


def test_real_enemy_attack_can_resolve_against_helper():
    player, enemy, engine = make_engine()
    mage_mechanics.set_transient_companion(
        player, name="Rat", kind="animal", source="Conjure Animal", health=1000
    )
    helper = engine.active_transient_companion()
    enemy_turn(engine, enemy)
    before_hp = player.health.current
    result = engine.execute_intent(
        ActionIntent(action_id="system.attack", target_ids=(CONJURED_ALLY_ID,))
    )
    assert result.committed
    assert result.combat_results.results[0].target is helper
    assert player.health.current == before_hp


def learn_plural(player):
    ability = abilities.PluralConjuration()
    player.spellbook["Skills"][ability.name] = ability


def test_duplicate_conjure_is_disabled_and_rejected_without_cost_or_opportunity():
    from src.core.combat.action_interface import learned_action_presentations

    player, enemy, engine = make_engine()
    spell = abilities.ConjureBlade()
    player.spellbook["Spells"][spell.name] = spell
    engine.attacker, engine.defender = player, enemy
    assert engine.execute_intent(engine.prepare_intent("Cast Spell", spell.name)).committed
    before = player.mana.current
    state = player.transient_companion
    assert not spell.is_available(player)
    entry = next(
        item
        for item in learned_action_presentations(player, engine=engine)
        if item.choice == spell.name
    )
    assert not entry.enabled and "already active" in entry.availability.reason
    engine._turn_action_committed = False
    repeated = engine.execute_intent(engine.prepare_intent("Cast Spell", spell.name))
    assert not repeated.committed and "already active" in repeated.message
    assert not engine._turn_action_committed
    assert player.mana.current == before and player.transient_companion is state
    assert "already active" in spell.cast(player)
    assert player.mana.current == before


@pytest.mark.parametrize(
    "factory",
    [
        abilities.ConjureAnimal,
        abilities.ConjureHumanoid,
        abilities.ConjureMonster,
        abilities.ConjureSpirit,
        abilities.ConjureFiend,
        abilities.ConjureCelestial,
        abilities.ConjureDragon,
        abilities.EnlivenDead,
    ],
)
def test_each_helper_spell_rejects_direct_duplicate_without_mana_cost(factory):
    player, enemy, engine = make_engine()
    spell = factory()
    mage_mechanics.set_transient_companion(
        player, name="Existing", kind="animal", source=spell.name
    )
    before = player.mana.current
    assert not spell.is_available(player)
    result = (
        spell.cast_out(player) if callable(getattr(spell, "cast_out", None)) else spell.cast(player)
    )
    assert "already active" in result and player.mana.current == before


def test_plural_helpers_act_age_take_damage_and_expire_independently():
    player, enemy, engine = make_engine()
    learn_plural(player)
    blade = mage_mechanics.set_transient_companion(
        player, name="Blade", kind="blade", source="Conjure Blade", turns=1
    )
    wolf = mage_mechanics.set_transient_companion(
        player, name="Wolf", kind="animal", source="Conjure Animal"
    )
    helpers = engine.active_transient_companions()
    assert len(helpers) == 2 and len(engine.allied_targets()) == 3
    assert len({engine._actor_id_for(helper) for helper in helpers}) == 2
    helpers[1].health.current = 7
    engine._settle_conjured_ally()
    assert wolf["health"] == 7 and blade["health"] > 7
    before = enemy.health.current
    message = engine._conjured_ally_turn()
    assert message.count("acts independently") == 2 and enemy.health.current < before
    assert mage_mechanics.transient_companions(player) == [wolf]
    assert wolf["health"] == 7 and "fades away" in message
    mage_mechanics.tick_exploration(player, 49)
    assert wolf["steps_remaining"] == 1
    mage_mechanics.tick_exploration(player, 1)
    assert not mage_mechanics.transient_companions(player)


def test_at_capacity_only_oldest_helper_is_replaced_and_description_names_it():
    from src.core.abilities.descriptions import composed_description

    player, enemy, engine = make_engine()
    learn_plural(player)
    first = mage_mechanics.set_transient_companion(
        player, name="Blade", kind="blade", source="Conjure Blade", turns=4
    )
    second = mage_mechanics.set_transient_companion(
        player, name="Wolf", kind="animal", source="Conjure Animal"
    )
    engine.active_transient_companions()
    description = composed_description(player, abilities.ConjureHumanoid())
    assert "2/2" in description and "replaces Blade" in description
    third = mage_mechanics.set_transient_companion(
        player, name="Goblin", kind="humanoid", source="Conjure Humanoid"
    )
    assert mage_mechanics.transient_companions(player) == [second, third]
    assert all(
        helper.conjuration_state is not first for helper in engine.active_transient_companions()
    )
    assert third["combatant_id"] != first["combatant_id"]


def test_plural_save_reload_retains_both_helpers_and_separate_health_and_ids():
    player, enemy, engine = make_engine()
    learn_plural(player)
    for name in ("Blade", "Wolf"):
        mage_mechanics.set_transient_companion(
            player, name=name, kind="animal", source=f"Conjure {name}"
        )
    helpers = engine.active_transient_companions()
    helpers[0].health.current = 3
    helpers[1].health.current = 9
    engine._settle_conjured_ally()
    ids = [engine._actor_id_for(helper) for helper in helpers]
    restored = PlayerDataSerializer.deserialize(
        PlayerDataSerializer.serialize(player), skip_tiles=True
    )
    restored_engine = BattleEngine(restored, enemies.Goblin(), CombatTile())
    restored_helpers = restored_engine.active_transient_companions()
    assert [helper.health.current for helper in restored_helpers] == [3, 9]
    assert [restored_engine._actor_id_for(helper) for helper in restored_helpers] == ids
    assert mage_mechanics.transient_companion_capacity(restored) == 2


def test_multiple_helpers_are_individually_targetable_by_enemy_intents():
    player, enemy, engine = make_engine()
    learn_plural(player)
    for name in ("Wolf", "Goblin"):
        mage_mechanics.set_transient_companion(
            player, name=name, kind="animal", source=name, health=40
        )
    helpers = engine.active_transient_companions()
    enemy_turn(engine, enemy)
    for index, helper in enumerate(helpers):
        other_hp = helpers[1 - index].health.current
        before = helper.health.current
        engine._turn_action_committed = True
        result = engine.execute_intent(
            ActionIntent("Attack", target_ids=(engine._actor_id_for(helper),))
        )
        assert result.committed and helper.name in result.message
        assert helper.health.current <= before
        assert helpers[1 - index].health.current == other_hp


def test_battle_cleanup_removes_only_turn_limited_helpers():
    player, enemy, engine = make_engine()
    learn_plural(player)
    mage_mechanics.set_transient_companion(
        player, name="Blade", kind="blade", source="Conjure Blade", turns=4
    )
    wolf = mage_mechanics.set_transient_companion(
        player, name="Wolf", kind="animal", source="Conjure Animal"
    )
    enemy.health.current = 0
    engine.end_battle()
    assert mage_mechanics.transient_companions(player) == [wolf]


def test_area_cast_includes_both_helpers_and_defeat_removes_only_one():
    player, enemy, engine = make_engine()
    learn_plural(player)
    for name in ("Wolf", "Goblin"):
        mage_mechanics.set_transient_companion(
            player, name=name, kind="animal", source=name, health=500
        )
    helpers = engine.active_transient_companions()
    spell = abilities.Fireball()
    spell.target_scope = TargetScope.ALL_OPPONENTS
    enemy.spellbook["Spells"][spell.name] = spell
    enemy.mana.max = enemy.mana.current = 500
    enemy_turn(engine, enemy)
    result = engine.execute_intent(engine.prepare_intent("Cast Spell", spell.name))
    assert result.committed
    assert set(result.combat_results.target_ids) == {
        "player",
        *(engine._actor_id_for(helper) for helper in helpers),
    }
    assert len(result.combat_results.results) == 3
    assert enemy.mana.current == 500 - spell.cost
    helpers[0].health.current = 0
    assert "destroyed" in engine._settle_conjured_ally()
    assert engine.active_transient_companions() == [helpers[1]]
    assert player.transient_companion is helpers[1].conjuration_state
