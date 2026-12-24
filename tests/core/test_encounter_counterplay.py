"""Encounter-local counterplay through real abilities, AI and combat turns."""

import random
from types import SimpleNamespace

import pytest

from src.core import abilities, enemies, items, map_tiles
from src.core.combat.action_interface import guardable_enemy_charge_active
from src.core.combat.action_queue import ActionPriority
from src.core.combat.battle_engine import BattleEngine
from src.core.combat.combat_result import CombatResult
from src.core.randomness import using_random_source
from tests.test_framework import TestGameState


@pytest.mark.parametrize(
    "factory,room_factory,name,guard_text",
    [
        (enemies.Domingo, map_tiles.DomingoBossRoom, "Focused Photon Sphere", "guard dampens"),
        (enemies.Cockatrice, map_tiles.CockatriceBossRoom, "Petrifying Gaze", "shields their eyes"),
        (enemies.Wendigo, map_tiles.WendigoBossRoom, "Wendigo Crushing Blow", "avoids the stun"),
        (enemies.Minotaur, map_tiles.MinotaurBossRoom, "Minotaur Rush", "avoids the stun"),
    ],
)
@pytest.mark.parametrize("seed", [42, 1337])
def test_charge_gives_player_defend_opportunity(factory, room_factory, name, guard_text, seed):
    player = TestGameState.create_player(class_name="Warrior", health=(2000, 2000))
    enemy = factory()
    player.state = "fight"
    # Exercise the scheduler even with a substantial enemy speed advantage.
    player.stats.dex = 5
    enemy.stats.dex = 40
    room = room_factory(10, 10, 3)
    room.enemy = enemy
    enemy.action_stack = [{"ability": name, "priority": ActionPriority.HIGH}]
    skill = enemy.spellbook["Skills"][name]
    enemy.resolve_contact = lambda *_args, **_kwargs: SimpleNamespace(
        hit=True, attribution=None, chance=1.0
    )
    engine = BattleEngine(player, enemy, room, rng=random.Random(seed))
    initial_mana = enemy.mana.current
    saw_charge = False
    defended = False
    with using_random_source(random.Random(seed)):
        engine.start_battle()
        for _ in range(20):
            pre = engine.pre_turn()
            assert pre.can_act
            was_charging = skill.charging
            hp_before = player.health.current
            forced = engine.get_forced_action()
            if forced:
                assert forced.intent is not None
                intent = forced.intent
            elif engine.is_player_turn():
                intent = engine.prepare_intent("Defend")
                defended |= saw_charge
            else:
                action, choice = engine.get_enemy_action()
                intent = engine.prepare_intent(action, choice)
            result = engine.execute_intent(intent)
            if not was_charging and skill.charging:
                saw_charge = True
                assert "Defend" in result.message
                assert player.health.current == hp_before
                assert guardable_enemy_charge_active(enemy)
            if was_charging and not skill.charging:
                assert saw_charge and defended
                assert guard_text in result.message
                assert not guardable_enemy_charge_active(enemy)
                assert enemy.mana.current == initial_mana - skill.cost
                assert not player.status_effects["Stun"].active
                break
            engine.companion_turn()
            engine.post_turn()
            engine.swap_turns()
        else:
            pytest.fail("Charged attack never released")


def test_photon_sphere_guard_halves_damage_without_mutating_learned_spell():
    damage = []
    for guarded in (False, True):
        player = TestGameState.create_player(class_name="Warrior", health=(2000, 2000))
        enemy = enemies.Domingo()
        enemy.resolve_contact = lambda *_args, **_kwargs: SimpleNamespace(
            hit=True, attribution=None
        )
        if guarded:
            player.enter_defensive_stance()
        attack = enemy.spellbook["Skills"]["Focused Photon Sphere"]
        with using_random_source(random.Random(42)):
            for _ in range(3):
                attack.use(enemy, player)
        assert len(attack.result.extra["damage_instances"]) == 4
        damage.append(attack.result.damage)
    assert 0 < damage[1] <= damage[0] / 2 + 4
    assert abilities.PhotonSphere().dmg_mod == 1.5
    assert abilities.PhotonSphere().missiles == 4


def test_gaze_preserves_stone_immunity_without_guard():
    player = TestGameState.create_player(class_name="Warrior")
    player.equipment["Pendant"] = items.GorgonPendant()
    enemy = enemies.Cockatrice()
    skill = enemy.spellbook["Skills"]["Petrifying Gaze"]
    before = player.health.current
    for _ in range(3):
        skill.use(enemy, player)
    assert player.health.current == before


@pytest.mark.parametrize("duration", [1, 2])
def test_interruption_and_retry_clear_encounter_limits(duration):
    player = TestGameState.create_player(class_name="Warrior")
    enemy = enemies.Domingo()
    room = map_tiles.DomingoBossRoom(10, 10, 4)
    room.enemy = enemy
    player.state = "fight"
    engine = BattleEngine(player, enemy, room)
    engine.start_battle()
    engine.attacker, engine.defender = enemy, player
    name = "Focused Photon Sphere"
    skill = enemy.spellbook["Skills"][name]
    enemy.action_stack = [{"ability": name, "priority": ActionPriority.HIGH}]
    assert enemy.options(player, [], room) == ("Use Skill", name)
    engine._execute_skill(name)
    assert skill.charging and name in enemy._used_single_use_abilities
    enemy.status_effects["Stun"].active = True
    enemy.status_effects["Stun"].duration = duration
    pre = engine.pre_turn()
    assert not pre.can_act and "interrupted" in pre.effects_text
    assert not skill.charging and engine.pending_actions == {}
    assert name in enemy._used_single_use_abilities
    enemy.effects(end=True)
    enemy.mana.current = enemy.mana.max
    assert not enemy._used_single_use_abilities
    assert enemy.options(player, [], room) == ("Use Skill", name)


@pytest.mark.parametrize(
    "class_name,skill_name,constructor",
    [
        ("Knight Enchanter", "Defensive Release", abilities.DefensiveRelease),
        ("Sentinel", "Hold the Line", abilities.HoldTheLine),
        ("Stalwart Defender", "Hold the Line", abilities.HoldTheLine),
    ],
)
def test_specialized_defend_retains_response(class_name, skill_name, constructor):
    player = TestGameState.create_player(class_name=class_name)
    enemy = enemies.Domingo()
    room = map_tiles.DomingoBossRoom(10, 10, 4)
    player.spellbook["Skills"][skill_name] = constructor()
    player.equipment["OffHand"] = items.NoOffHand()
    player.state = "fight"
    engine = BattleEngine(player, enemy, room)
    engine.start_battle()
    engine.attacker, engine.defender = player, enemy
    enemy.spellbook["Skills"]["Focused Photon Sphere"].start_charge(enemy, player)
    engine._execute_defend()
    assert player.status_effects["Defend"].active


def test_screech_silence_and_regen_are_encounter_local(monkeypatch):
    player = TestGameState.create_player(class_name="Mage")
    enemy = enemies.Cockatrice()
    monkeypatch.setattr(random, "randint", lambda lo, hi: hi if lo == 0 else lo)
    enemy.stats.intel = 100
    ability = enemy.spellbook["Skills"]["Piercing Screech"]
    effect = ability._effects[0]
    result = CombatResult(action=ability.name, actor=enemy, target=player)
    effect.apply(enemy, player, result)
    assert player.status_effects["Silence"].duration == 2
    assert abilities.Screech()._effects[0].silence_duration == -1
    wendigo = enemies.Wendigo()
    regen = wendigo.spellbook["Spells"]["Regen"]
    assert (regen.heal, regen.turns) == (0.1, 2)
    assert (abilities.Regen().heal, abilities.Regen().turns) == (0.2, 3)
    assert "Berserk" not in wendigo.spellbook["Spells"]
    assert wendigo.equipment["Weapon"].damage == 18
    assert items.Bite2().damage == 30


@pytest.mark.parametrize(
    "factory,room_factory,name",
    [
        (enemies.Wendigo, map_tiles.WendigoBossRoom, "Wendigo Crushing Blow"),
        (enemies.Minotaur, map_tiles.MinotaurBossRoom, "Minotaur Rush"),
        (enemies.Cockatrice, map_tiles.CockatriceBossRoom, "Petrifying Gaze"),
        (enemies.Domingo, map_tiles.DomingoBossRoom, "Focused Photon Sphere"),
    ],
)
def test_opening_selected_once_when_available(factory, room_factory, name):
    player = TestGameState.create_player(class_name="Warrior")
    enemy = factory()
    room = room_factory(10, 10, 3)
    assert enemy.options(player, [], room) == ("Use Skill", name)
    assert enemy.options(player, [], room) != ("Use Skill", name)
    enemy.effects(end=True)
    assert enemy.options(player, [], room) == ("Use Skill", name)


def test_wizard_can_research_photon_sphere_even_if_focus_is_interrupted():
    from src.core.classes.wizard import PHOTON_SPHERE_QUEST

    player = TestGameState.create_player(class_name="Wizard")
    enemy = enemies.Domingo()
    focus = enemy.spellbook["Skills"]["Focused Photon Sphere"]
    text = focus.use(enemy, player)
    assert "Quest started" in text
    focus.cancel_charge(enemy)
    assert PHOTON_SPHERE_QUEST in player.quest_dict["Side"]


def test_nightmare_phase_cycle_uses_real_pre_turn_and_pauses_when_stunned():
    player = TestGameState.create_player(class_name="Warrior", health=(2000, 2000))
    player.state = "fight"
    enemy = enemies.Nightmare()
    room = map_tiles.NightmareBossRoom(10, 10, 2)
    room.enemy = enemy
    engine = BattleEngine(player, enemy, room, rng=random.Random(42))
    engine.start_battle()
    engine.attacker, engine.defender = enemy, player
    assert enemy.flying and enemy.resistance["Physical"] == 0.5
    assert engine.pre_turn().can_act
    warning = engine.pre_turn()
    assert warning.can_act and "preparing to land" in warning.effects_text
    enemy.status_effects["Stun"].active = True
    enemy.status_effects["Stun"].duration = 1
    assert not engine.pre_turn().can_act
    assert enemy.flying
    before = (player.health.current, enemy.health.current, enemy.mana.current)
    land = engine.pre_turn()
    assert not land.can_act and "lands" in land.inactive_reason
    assert before == (player.health.current, enemy.health.current, enemy.mana.current)
    assert not enemy.flying
    assert enemy.resistance["Physical"] == 0.25
    assert {row["ability"] for row in enemy.action_stack}.isdisjoint({"Sleep", "Nightmare Fuel"})
    assert engine.pre_turn().can_act
    assert engine.pre_turn().can_act
    warning = engine.pre_turn()
    assert warning.can_act and "preparing to take flight" in warning.effects_text
    lift = engine.pre_turn()
    assert not lift.can_act and "takes flight" in lift.inactive_reason
    assert enemy.flying and enemy.resistance["Physical"] == 0.5
    assert {row["ability"] for row in enemy.action_stack} >= {"Sleep", "Nightmare Fuel"}
    assert "Stomp" not in {row["ability"] for row in enemy.action_stack}
    assert enemy.resistance["Fire"] == 1
    assert enemy.resistance["Ice"] == -0.25
    # A retreat/re-entry starts a new cycle, without changing reward or HP.
    enemy.effects(end=True)
    assert enemy.flight_phase == "airborne" and enemy._flight_turns == 0
    assert enemy.health.max == 432 and enemy.experience == 2000


def test_nightmare_landing_enables_grounded_spell():
    player = TestGameState.create_player(class_name="Mage")
    player.mana.current = player.mana.max = 200
    enemy = enemies.Nightmare()
    player.resolve_contact = lambda *_args, **_kwargs: SimpleNamespace(hit=True, attribution=None)
    spell = abilities.Tremor()
    airborne = spell.cast(player, enemy)
    assert airborne.extra["no_effect_reason"] == "flying"
    for _ in range(3):
        enemy.prepare_encounter_turn()
    with using_random_source(random.Random(42)):
        grounded = spell.cast(player, enemy)
    assert grounded.extra.get("no_effect_reason") != "flying"
    assert grounded.damage > 0


def test_pseudodragon_gold_toss_is_single_use_and_resets():
    player = TestGameState.create_player(class_name="Warrior")
    enemy = enemies.Pseudodragon()
    enemy.action_stack = [{"ability": "Gold Toss", "priority": ActionPriority.HIGH}]
    room = map_tiles.PseudodragonBossRoom(10, 10, 2)
    assert enemy.options(player, ["Attack"], room) == ("Use Skill", "Gold Toss")
    # The fallback must also respect the same once-per-encounter history.
    assert enemy.options(player, ["Attack"], room) != ("Use Skill", "Gold Toss")
    enemy.effects(end=True)
    assert enemy.options(player, ["Attack"], room) == ("Use Skill", "Gold Toss")


def test_iron_golem_vent_cycle_preserves_construct_and_spends_transitions():
    player = TestGameState.create_player(class_name="Warrior", health=(2000, 2000))
    player.state = "fight"
    golem = enemies.IronGolem()
    room = map_tiles.IronGolemBossRoom(0, 2, 4)
    room.enemy = golem
    engine = BattleEngine(player, golem, room, rng=random.Random(42))
    engine.start_battle()
    engine.attacker, engine.defender = golem, player
    assert golem.armor_phase == "sealed"
    assert golem.equipment["OffHand"].mod == 0.2
    assert engine.pre_turn().can_act
    warning = engine.pre_turn()
    assert warning.can_act and "about to open" in warning.effects_text
    golem.status_effects["Stun"].active = True
    golem.status_effects["Stun"].duration = 1
    assert not engine.pre_turn().can_act
    assert golem.armor_phase == "sealed"
    hp = (golem.health.current, player.health.current)
    vent = engine.pre_turn()
    assert not vent.can_act and "force field collapses" in vent.inactive_reason
    assert (golem.health.current, player.health.current) == hp
    assert golem.armor_phase == "venting"
    assert golem.resistance["Physical"] == 0
    assert golem.combat.defense == 42 and golem.combat.magic_def == 46
    assert golem.equipment["OffHand"].subtyp == "None"
    assert golem.equipment["Weapon"].damage == 40
    assert {"Crush", "Triple Strike"}.isdisjoint(row["ability"] for row in golem.action_stack)
    assert all(engine.pre_turn().can_act for _ in range(3))
    assert not engine.pre_turn().can_act
    assert golem.armor_phase == "sealed"
    assert golem.resistance["Physical"] == 0.5
    assert golem.equipment["Weapon"].damage == 70
    assert golem.equipment["OffHand"].mod == 0.2
    assert golem.resistance["Fire"] == 1 and golem.resistance["Water"] == -0.5
    assert golem.health.max == 1250 and golem.experience == 12000


def test_iron_golem_repair_is_one_bounded_enemy_opportunity_not_player_reaction():
    golem = enemies.IronGolem()
    target = TestGameState.create_player(class_name="Warrior")
    golem.health.current = 100
    for _ in range(4):
        assert not golem.special_effects(target)
    assert golem.health.current == 100
    assert not golem.prepare_encounter_turn(target)[0]
    assert golem.turtle and golem.armor_phase == "repair"
    assert golem.health.current == 100
    assert not golem.prepare_encounter_turn(target)[0]
    assert golem.health.current == 287
    assert golem.armor_phase == "venting" and not golem.turtle
    golem.health.current = 100
    for _ in range(12):
        golem.prepare_encounter_turn(target)
    assert golem.health.current == 100 and golem.turtled
    golem.effects(end=True)
    assert golem.armor_phase == "sealed" and not golem.turtled and not golem.turtle
    assert golem.health.current == 100
    assert golem.resistance["Physical"] == 0.5
    assert items.Laser2().damage == 70 and enemies.Golem().resistance["Physical"] == 0.5
