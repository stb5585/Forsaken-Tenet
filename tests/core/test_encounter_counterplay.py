"""Encounter-local counterplay through real abilities, AI and combat turns."""

import random
from types import SimpleNamespace

import pytest

from src.core import abilities, companions, enemies, items, map_tiles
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
        (enemies.Basilisk, map_tiles.CavePath, "Petrifying Gaze", "shields their eyes"),
        (enemies.Wendigo, map_tiles.WendigoBossRoom, "Wendigo Crushing Blow", "avoids the stun"),
        (enemies.Minotaur, map_tiles.MinotaurBossRoom, "Minotaur Rush", "avoids the stun"),
        (enemies.RedDragon, map_tiles.RedDragonBossRoom, "Dragon Breath (Fire)", "guard dampens"),
        (enemies.Cerberus, map_tiles.CerberusBossRoom, "Three-Headed Maul", "avoids the stun"),
        (
            enemies.Beholder,
            map_tiles.CavePath,
            "Focused Disintegrate",
            "guard prevents disintegration",
        ),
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


@pytest.mark.parametrize(
    "guarded,death_resistance,expected_hp",
    [(False, 0, 0), (False, 1, 650), (True, 0, 825), (True, 1, 825)],
)
@pytest.mark.parametrize("enemy_type", [enemies.Beholder, enemies.Merzhin])
def test_focused_disintegrate_guard_and_death_resistance(
    guarded, death_resistance, expected_hp, monkeypatch, enemy_type
):
    player = TestGameState.create_player(class_name="Warrior", health=(1000, 1000))
    enemy = enemy_type()
    enemy.stats.charisma = 100
    player.stats.con = 10
    monkeypatch.setattr(
        player, "check_mod", lambda category, **kw: death_resistance if category == "resist" else 0
    )
    monkeypatch.setattr(random, "randint", lambda lo, hi: hi)
    if guarded:
        player.enter_defensive_stance()
    skill = enemy.spellbook["Skills"]["Focused Disintegrate"]
    mp = enemy.mana.current
    assert "Defend or interrupt" in skill.use(enemy, player)
    assert player.health.current == 1000
    skill.use(enemy, player)
    assert player.health.current == 1000
    skill.use(enemy, player)
    assert player.health.current == expected_hp
    assert skill.result.hit
    assert skill.result.damage == 1000 - expected_hp
    assert enemy.mana.current == mp - 65
    assert not skill.charging

    # Other users of the immediate, ordinary spell have no guard response.
    player.health.current = player.health.max
    player.enter_defensive_stance()
    if death_resistance == 0:
        abilities.Disintegrate().cast(enemy, player, special=True)
        assert player.health.current == 0


@pytest.mark.parametrize("protection", ["Ice Block", "Tunnel"])
def test_focused_disintegrate_respects_existing_protection(protection):
    player = TestGameState.create_player(class_name="Warrior", health=(1000, 1000))
    enemy = enemies.Beholder()
    skill = enemy.spellbook["Skills"]["Focused Disintegrate"]
    skill.use(enemy, player)
    skill.use(enemy, player)
    if protection == "Tunnel":
        player.tunnel = True
    else:
        player.magic_effects["Ice Block"].active = True
    assert "no effect" in skill.use(enemy, player)
    assert player.health.current == 1000
    assert not skill.charging


@pytest.mark.parametrize("enemy_type", [enemies.Beholder, enemies.Merzhin])
def test_disintegration_interruption_spends_its_single_attempt(enemy_type):
    player = TestGameState.create_player(class_name="Warrior")
    enemy = enemy_type()
    room = map_tiles.CavePath(10, 10, 5)
    room.enemy = enemy
    player.state = "fight"
    engine = BattleEngine(player, enemy, room)
    engine.start_battle()
    engine.attacker, engine.defender = enemy, player
    name = "Focused Disintegrate"
    enemy.action_stack = [{"ability": name, "priority": ActionPriority.HIGH}]
    skill = enemy.spellbook["Skills"][name]
    mana = enemy.mana.current
    assert enemy.options(player, [], room) == ("Use Skill", name)
    engine._execute_skill(name)
    assert guardable_enemy_charge_active(enemy)
    enemy.status_effects["Stun"].active = True
    enemy.status_effects["Stun"].duration = 1
    pre = engine.pre_turn()
    assert not pre.can_act and "interrupted" in pre.effects_text
    assert not skill.charging and engine.pending_actions == {}
    assert enemy.mana.current == mana - 65
    enemy.mana.current = enemy.mana.max
    assert enemy.options(player, [], room) != ("Use Skill", name)
    assert "Disintegrate" not in enemy.spellbook["Spells"]
    enemy.effects(end=True)
    assert enemy.options(player, [], room) == ("Use Skill", name)


def test_disruption_interrupts_the_ray_through_the_engine(monkeypatch):
    player = TestGameState.create_player(class_name="Footpad")
    player.spellbook["Skills"]["Disruption"] = abilities.Disruption()
    enemy = enemies.Beholder()
    room = map_tiles.CavePath(10, 10, 5)
    room.enemy = enemy
    player.state = "fight"
    engine = BattleEngine(player, enemy, room)
    engine.start_battle()
    engine.attacker, engine.defender = enemy, player
    name = "Focused Disintegrate"
    enemy.action_stack = [{"ability": name, "priority": ActionPriority.HIGH}]
    assert enemy.options(player, [], room) == ("Use Skill", name)
    engine._execute_skill(name)
    assert engine.pending_actions
    engine.attacker, engine.defender = player, enemy

    def hit(target, **_kwargs):
        target.health.current -= 10
        return "Disruption hits.\n", True, 1

    monkeypatch.setattr(player, "weapon_damage", hit)
    mana = player.mana.current
    message = engine._execute_skill("Disruption")
    assert "interrupted" in message
    assert engine._last_combat_result.hit
    assert engine._last_combat_result.damage == 10
    assert player.mana.current == mana - 10
    assert engine.pending_actions == {}
    assert not guardable_enemy_charge_active(enemy)
    assert name in enemy._used_single_use_abilities


def test_context_aware_upsurge_keeps_its_combat_result():
    player = TestGameState.create_player(class_name="Warrior")
    player.spellbook["Skills"]["Upsurge"] = abilities.Upsurge()
    enemy = enemies.Goblin()
    room = map_tiles.CavePath(10, 10, 5)
    room.enemy = enemy
    player.state = "fight"
    engine = BattleEngine(player, enemy, room)
    engine.start_battle()
    engine.attacker, engine.defender = player, player
    mana = player.mana.current
    message = engine._execute_skill("Upsurge")
    assert "temporary health" in message
    assert player.mana.current == mana - 8
    assert player.temporary_health["amount"] == int(player.health.max * 0.15)
    assert engine._last_combat_result.action == "Upsurge"


@pytest.mark.parametrize("factory", [enemies.BrainGorger, enemies.Beholder, enemies.Lich])
def test_floor_five_terrify_is_bounded_without_changing_shared_spell(factory, monkeypatch):
    enemy = factory()
    player = TestGameState.create_player(class_name="Warrior")
    player.stats.wisdom = 1
    enemy.stats.charisma = 100
    monkeypatch.setattr(random, "randint", lambda lo, hi: hi)
    spell = enemy.spellbook["Spells"]["Terrify"]
    result = CombatResult(spell.name, enemy, player)
    result.extra["last_crit"] = 4
    spell._effects[0].apply(enemy, player, result)
    fear = player.status_effects["Fear"]
    assert fear.active and fear.duration == 2
    fear.duration = 1
    spell._effects[0].apply(enemy, player, result)
    assert fear.duration == 1
    player.effects()
    assert not fear.active
    player.status_immunity.append("Fear")
    spell._effects[0].apply(enemy, player, result)
    assert not fear.active
    assert "Terrify" in enemy.single_use_abilities
    original = abilities.Terrify()._effects[0].effect
    assert original.duration == 1 and original.use_crit_bonus


def test_brain_gorger_mana_shield_cannot_reactivate_after_dispel(monkeypatch):
    player = TestGameState.create_player(class_name="Mage")
    player.stats.intel = 100
    enemy = enemies.BrainGorger()
    room = map_tiles.CavePath(10, 10, 5)
    enemy.action_stack = [{"ability": "Mana Shield", "priority": ActionPriority.HIGH}]
    assert enemy.options(player, [], room) == ("Use Skill", "Mana Shield")
    mana = enemy.mana.current
    enemy.spellbook["Skills"]["Mana Shield"].use(enemy, player)
    assert enemy.magic_effects["Mana Shield"].active
    assert enemy.magic_effects["Mana Shield"].duration == 25
    assert enemy.mana.current == mana - 4
    monkeypatch.setattr(random, "randint", lambda lo, hi: hi)
    abilities.Dispel().cast(player, enemy, special=True)
    assert not enemy.magic_effects["Mana Shield"].active
    assert enemy.options(player, [], room) != ("Use Skill", "Mana Shield")
    enemy.effects(end=True)
    assert enemy.options(player, [], room) == ("Use Skill", "Mana Shield")


def test_lich_ice_block_recovery_is_bounded_and_preserves_other_users():
    lich = enemies.Lich()
    player = TestGameState.create_player(class_name="Mage")
    lich.health.current = 1
    lich.mana.current = 40
    spell = lich.spellbook["Spells"]["Ice Block"]
    spell.cast(lich, lich)
    mana = lich.mana.current
    assert lich.encounter_phase_label == "Reforming (2)"
    lich.effects()
    assert lich.encounter_phase_label == "Reforming (1)"
    assert lich.health.current == 1 + int(lich.health.max * 0.15)
    assert lich.mana.current == mana + int(lich.mana.max * 0.15)
    lich.effects()
    assert lich.encounter_phase_label is None
    assert lich.health.current == 1 + 2 * int(lich.health.max * 0.15)
    assert lich.mana.current == mana + 2 * int(lich.mana.max * 0.15)
    assert "Ice Block" in lich.single_use_abilities

    player.stats.intel = 30
    player.health.current = 1
    player.mana.current = player.mana.max
    abilities.IceBlock().cast(player, player, special=True)
    assert player.magic_effects["Ice Block"].duration == 3
    player.effects()
    assert player.health.current == 1 + int(player.health.max * 0.20)


def test_lich_reserves_ice_block_and_desoul_for_desperation():
    lich = enemies.Lich()
    player = TestGameState.create_player(class_name="Warrior")
    room = map_tiles.CavePath(10, 10, 5)
    with using_random_source(random.Random(42)):
        for _ in range(30):
            assert lich.options(player, [], room)[1] not in {"Ice Block", "Desoul"}
    entries = {row["ability"]: row for row in lich.action_stack}
    lich.health.current = lich.health.max // 5
    for name in ("Ice Block", "Desoul"):
        row = entries[name]
        assert (
            lich._resolve_priority_condition(row["priority_if"], row["priority"], player, room)
            != ActionPriority.SKIP
        )
    assert {"Ice Block", "Desoul"}.issubset(lich.single_use_abilities)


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
        (enemies.Basilisk, map_tiles.CavePath, "Petrifying Gaze"),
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
    assert getattr(enemy, "encounter_phase_label", None) is None
    assert engine.pre_turn().can_act
    warning = engine.pre_turn()
    assert warning.can_act and not warning.effects_text
    enemy.status_effects["Stun"].active = True
    enemy.status_effects["Stun"].duration = 1
    assert not engine.pre_turn().can_act
    assert enemy.flying
    before = (player.health.current, enemy.health.current, enemy.mana.current)
    land = engine.pre_turn()
    assert not land.can_act and not land.inactive_reason
    assert before == (player.health.current, enemy.health.current, enemy.mana.current)
    assert not enemy.flying
    assert getattr(enemy, "encounter_phase_label", None) is None
    assert enemy.resistance["Physical"] == 0.25
    assert {row["ability"] for row in enemy.action_stack}.isdisjoint({"Sleep", "Nightmare Fuel"})
    assert engine.pre_turn().can_act
    assert engine.pre_turn().can_act
    warning = engine.pre_turn()
    assert warning.can_act and not warning.effects_text
    lift = engine.pre_turn()
    assert not lift.can_act and not lift.inactive_reason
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


@pytest.mark.parametrize(
    "factory,room_factory,charge,phase_attr,initial,exposed,warning",
    [
        (
            enemies.RedDragon,
            map_tiles.RedDragonBossRoom,
            "Dragon Breath (Fire)",
            "flight_phase",
            "airborne",
            "grounded",
            None,
        ),
        (
            enemies.Cerberus,
            map_tiles.CerberusBossRoom,
            "Three-Headed Maul",
            "maul_phase",
            "guarding",
            "recovering",
            "hide cools",
        ),
    ],
)
def test_late_boss_interruption_opens_finite_vulnerability_window(
    factory, room_factory, charge, phase_attr, initial, exposed, warning
):
    player = TestGameState.create_player(class_name="Warrior", health=(2000, 2000))
    player.state = "fight"
    enemy = factory()
    room = room_factory(10, 10, 5)
    room.enemy = enemy
    engine = BattleEngine(player, enemy, room, rng=random.Random(42))
    engine.start_battle()
    engine.attacker, engine.defender = enemy, player
    old_defense, old_mdef = enemy.combat.defense, enemy.combat.magic_def
    with using_random_source(random.Random(42)):
        assert engine.pre_turn().can_act
        assert enemy.options(player, [], room) == ("Use Skill", charge)
        engine._execute_skill(charge)
        assert guardable_enemy_charge_active(enemy)
        assert "charging" in enemy.encounter_phase_label.lower()
        enemy.status_effects["Stun"].active = True
        enemy.status_effects["Stun"].duration = 1
        stopped = engine.pre_turn()
        assert not stopped.can_act and "interrupted" in stopped.effects_text
        assert not guardable_enemy_charge_active(enemy)
        assert getattr(enemy, phase_attr) == initial
        assert charge in enemy._used_single_use_abilities
        transition = engine.pre_turn()
        assert not transition.can_act
        if warning is None:
            assert not transition.inactive_reason and enemy.encounter_phase_label is None
        else:
            assert warning in transition.inactive_reason
        assert getattr(enemy, phase_attr) == exposed
        assert enemy.resistance["Physical"] == 0
        assert enemy.combat.defense < old_defense
        assert enemy.combat.magic_def < old_mdef
        if isinstance(enemy, enemies.RedDragon):
            assert not enemy.flying
            assert enemy.resistance["Ice"] < 0 and enemy.resistance["Water"] < 0
        else:
            assert not enemy.equipment["Armor"].special
            assert enemy.resistance["Ice"] < 0
        assert charge not in {entry["ability"] for entry in enemy.action_stack}
        # A finite recovery window has five active actions; skipping a stunned
        # opportunity cannot consume one of them.
        enemy.status_effects["Stun"].active = True
        enemy.status_effects["Stun"].duration = 1
        assert not engine.pre_turn().can_act
        assert enemy._phase_turns == 0
        for _ in range(5):
            assert engine.pre_turn().can_act
        transition = engine.pre_turn()
        assert not transition.can_act
        if isinstance(enemy, enemies.RedDragon):
            assert not transition.inactive_reason and enemy.encounter_phase_label is None
        assert getattr(enemy, phase_attr) == initial
        assert charge not in enemy._used_single_use_abilities
        assert enemy.combat.defense == old_defense
        assert enemy.combat.magic_def == old_mdef
        enemy._used_single_use_abilities.add("Regen")
        enemy.effects(end=True)
        assert not enemy._used_single_use_abilities
        assert getattr(enemy, phase_attr) == initial


def test_late_boss_sustain_and_equipment_changes_are_instance_local():
    dragon = enemies.RedDragon()
    transformed = enemies.RedDragon2()
    cerberus = enemies.Cerberus()
    assert dragon.spellbook["Spells"]["Regen"].heal == 0.06
    assert cerberus.spellbook["Spells"]["Regen"].heal == 0.05
    assert (
        dragon.spellbook["Spells"]["Regen"].turns
        == cerberus.spellbook["Spells"]["Regen"].turns
        == 2
    )
    assert "Regen" in dragon.spellbook["Skills"]["Doublecast"]._effects[0].exclude_spells
    assert "Regen" not in abilities.Doublecast()._effects[0].exclude_spells
    assert "Regen" in dragon.single_use_abilities
    assert {"Regen", "Shell", "Trip"} <= cerberus.single_use_abilities
    assert cerberus.spellbook["Skills"]["Trip"]._duration == 1
    assert cerberus.spellbook["Skills"]["Trip"]._duration_stat is None
    assert abilities.Trip()._duration_stat == "strength"
    assert abilities.Regen2().heal == 0.3 and abilities.Regen3().heal == 0.4
    assert not dragon.equipment["Weapon"].special
    assert items.DragonTail2().special
    assert items.CerberusHide().fire_damage == 50 and items.CerberusHide().special
    assert dragon.spellbook["Skills"]["Dragon Breath (Fire)"]._effects[0].guardable
    assert not abilities.DragonBreathFire()._effects[0].guardable
    assert not transformed.use_boss_phases
    assert transformed.flying and transformed.health.max == 1952
    assert transformed.encounter_phase_label is None
    assert transformed.spellbook["Spells"]["Regen"].heal == 0.3
    assert not transformed.spellbook["Skills"]["Dragon Breath (Fire)"]._effects[0].guardable


def test_red_dragon_breath_guard_reduces_damage(monkeypatch):
    monkeypatch.setattr(random, "uniform", lambda lo, hi: 1.0)
    damage = []
    for guarded in (False, True):
        player = TestGameState.create_player(class_name="Warrior", health=(2000, 2000))
        dragon = enemies.RedDragon()
        if guarded:
            player.enter_defensive_stance()
        skill = dragon.spellbook["Skills"]["Dragon Breath (Fire)"]
        before = player.health.current
        for _ in range(3):
            skill.use(dragon, player)
        damage.append(before - player.health.current)
    assert 0 < damage[1] <= damage[0] / 2 + 1


def test_triangulus_identity_transition_uses_real_active_enemy_opportunities():
    player = TestGameState.create_player(class_name="Warrior", health=(2000, 2000))
    player.state = "fight"
    echo = enemies.GuardianTrialEcho("Triangulus")
    room = map_tiles.TriangulusGate(6, 1, 9)
    engine = BattleEngine(player, echo, room, rng=random.Random(42))
    engine.start_battle()
    engine.attacker, engine.defender = echo, player
    assert engine.pre_turn().can_act
    assert engine.pre_turn().can_act
    transition = engine.pre_turn()
    assert not transition.can_act and "fractures" in transition.inactive_reason
    echo.status_effects["Stun"].active = True
    echo.status_effects["Stun"].duration = 1
    assert not engine.pre_turn().can_act
    assert echo._identity_turns == 0
    for _ in range(5):
        assert engine.pre_turn().can_act
    assert not engine.pre_turn().can_act
    assert echo.identity_phase == "fixed"


@pytest.mark.parametrize(
    "factory,room_factory,active_turns,counter,label",
    [
        (
            lambda: enemies.GuardianTrialEcho("Infinitas"),
            map_tiles.InfinitasGate,
            3,
            "_endurance_turns",
            "Broken loop",
        ),
        (
            enemies.ReflectionPsychopomp,
            map_tiles.LiminalReflection,
            2,
            "_reflection_turns",
            "Unwritten self",
        ),
        (enemies.Vesperion, map_tiles.FinalRoom, 2, "_pattern_turns", "Mercy — exposed"),
    ],
)
def test_finale_windows_advance_only_on_active_enemy_opportunities(
    factory, room_factory, active_turns, counter, label
):
    player = TestGameState.create_player(class_name="Warrior", health=(2500, 2500))
    player.main_story["true_final_unlocked"] = True
    player.state = "fight"
    enemy = factory()
    engine = BattleEngine(player, enemy, room_factory(6, 1, 9), rng=random.Random(42))
    engine.start_battle()
    engine.attacker, engine.defender = enemy, player
    for _ in range(active_turns):
        assert engine.pre_turn().can_act
    assert not engine.pre_turn().can_act
    assert label in enemy.encounter_phase_label
    enemy.status_effects["Stun"].active = True
    enemy.status_effects["Stun"].duration = 1
    assert not engine.pre_turn().can_act
    assert getattr(enemy, counter) == 0


def test_true_final_room_keeps_existing_flee_and_adds_standard_defend():
    player = TestGameState.create_player(class_name="Warrior")
    player.state = "fight"
    room = map_tiles.FinalRoom(15, 11, 6)
    assert "Flee" in room.available_actions(player)
    assert "Defend" not in room.available_actions(player)
    player.main_story["true_final_unlocked"] = True
    assert {"Attack", "Defend", "Use Item", "Flee"} <= set(room.available_actions(player))


@pytest.mark.parametrize(
    "name,action",
    [
        ("Boost", "Cast Spell"),
        ("Mirror Image", "Cast Spell"),
        ("Mana Shield", "Use Skill"),
        ("Photon Sphere", "Cast Spell"),
    ],
)
def test_merzhin_expensive_defenses_and_burst_are_once_per_encounter(name, action):
    player = TestGameState.create_player(class_name="Warrior")
    enemy = enemies.Merzhin()
    room = map_tiles.CavePath(10, 10, 5)
    enemy.action_stack = [{"ability": name, "priority": ActionPriority.HIGH}]
    assert enemy.options(player, [], room) == (action, name)
    enemy.mana.current = enemy.mana.max
    assert enemy.options(player, [], room) != (action, name)
    enemy.effects(end=True)
    assert enemy.options(player, [], room) == (action, name)


def test_merzhin_retains_repeatable_offense():
    player = TestGameState.create_player(class_name="Warrior")
    enemy = enemies.Merzhin()
    room = map_tiles.CavePath(10, 10, 5)
    for name in ("Magic Missile", "Ruin"):
        enemy.action_stack = [{"ability": name, "priority": ActionPriority.HIGH}]
        for _ in range(2):
            assert enemy.options(player, [], room) == ("Cast Spell", name)


def test_basilisk_gaze_is_encounter_local_and_preserves_stone_protection():
    enemy = enemies.Basilisk()
    assert "Petrify" not in enemy.spellbook["Spells"]
    assert enemy.single_use_abilities == {"Petrifying Gaze"}
    assert enemy.spellbook["Skills"]["Petrifying Gaze"].cost == 50
    assert abilities.PetrifyingGaze().cost == 20
    assert abilities.Petrify().cost == 50
    player = TestGameState.create_player(class_name="Warrior")
    player.equipment["Pendant"] = items.GorgonPendant()
    hp = player.health.current
    for _ in range(3):
        enemy.spellbook["Skills"]["Petrifying Gaze"].use(enemy, player)
    assert player.health.current == hp


def test_archvile_armor_cycle_and_tamed_companion_safety(monkeypatch):
    from src.core.classes import ability_mechanics

    player = TestGameState.create_player(class_name="Beast Master")
    player.familiar = companions.TamedCompanion(enemies.BattleToad())
    enemy = enemies.Archvile()
    monkeypatch.setattr(ability_mechanics, "tamed_companion_should_auto_act", lambda *_: True)
    hp = player.familiar.health.current
    assert "retaliates" in enemy.encounter_phase_label
    assert "holds back" in player.familiar_turn(enemy)
    assert player.familiar.health.current == hp

    # Armor still really hurts an attacker while charged.
    player.familiar._apply_equipment_effects(enemy, "Weapon", 10, 1)
    assert player.familiar.health.current < hp
    for _ in range(2):
        assert enemy.prepare_encounter_turn() == (True, "")
    assert "fades" in enemy.prepare_encounter_turn()[1]
    assert not enemy.companion_auto_attack_hazard
    assert "melee opening" in enemy.encounter_phase_label
    hp = player.familiar.health.current
    assert "attacks" in player.familiar_turn(enemy)
    assert player.familiar.health.current == hp
    for _ in range(3):
        assert enemy.prepare_encounter_turn() == (True, "")
    assert "reforms" in enemy.prepare_encounter_turn()[1]
    assert enemy.companion_auto_attack_hazard
    for _ in range(3):
        enemy.prepare_encounter_turn()
    assert not enemy.shadow_armor_active
    enemy.effects(end=True)
    assert enemy.shadow_armor_active
    assert isinstance(enemy.equipment["Armor"], items.DemonArmor2)
    assert enemy.prepare_encounter_turn() == (True, "")


def test_tamed_companion_respects_existing_cerberus_hide_window(monkeypatch):
    from src.core.classes import ability_mechanics

    player = TestGameState.create_player(class_name="Beast Master")
    player.familiar = companions.TamedCompanion(enemies.BattleToad())
    enemy = enemies.Cerberus()
    monkeypatch.setattr(ability_mechanics, "tamed_companion_should_auto_act", lambda *_: True)
    hp = player.familiar.health.current
    assert "holds back" in player.familiar_turn(enemy)
    assert player.familiar.health.current == hp
    player.familiar._apply_equipment_effects(enemy, "Weapon", 10, 1)
    assert player.familiar.health.current < hp
    hp = player.familiar.health.current
    enemy._set_maul_phase("recovering")
    player.familiar._apply_equipment_effects(enemy, "Weapon", 10, 1)
    assert player.familiar.health.current == hp
    assert "attacks" in player.familiar_turn(enemy)
    assert player.familiar.health.current == hp
    enemy._set_maul_phase("guarding")
    assert "holds back" in player.familiar_turn(enemy)


def test_warforged_emergency_repair_is_finite_and_preserves_armor_window():
    player = TestGameState.create_player(class_name="Warrior")
    enemy = enemies.Warforged()
    normal = enemy.check_mod("armor")
    enemy.health.current = 1
    assert "emergency repairs" in enemy.special_effects(player)
    assert enemy.health.current == 1 + int(enemy.health.max * 0.25)
    assert enemy.encounter_phase_label == "Repairing (1)"
    assert enemy.turtle and enemy.check_mod("armor") > normal
    # A weak hero can keep damaging the construct but cannot trigger an
    # indefinite 25%-per-turn heal while it holds its armoured stance.
    enemy.health.current = 1
    assert "reserve is exhausted" in enemy.special_effects(player)
    assert enemy.health.current == 1 + int(enemy.health.max * 0.25)
    assert not enemy.turtle and enemy.encounter_phase_label is None
    assert enemy.check_mod("armor") == normal
    enemy.health.current = 1
    for _ in range(10):
        assert not enemy.special_effects(player)
        assert enemy.health.current == 1
    fresh = enemies.Warforged()
    fresh.health.current = 0
    assert fresh.special_effects(player) == ""
    assert fresh.repair_pulses == 2 and fresh.health.current == 0


def test_warforged_silence_is_finite_and_single_use_without_global_change():
    construct = enemies.Warforged()
    assert construct.spellbook["Spells"]["Silence"]._effects[0].effect.duration == 3
    assert "Silence" in construct.single_use_abilities
    assert abilities.Silence()._effects[0].effect.duration == -1


def test_antlion_double_strike_burst_is_once_per_encounter():
    player = TestGameState.create_player(class_name="Warrior")
    enemy = enemies.Antlion()
    room = map_tiles.CavePath(10, 10, 3)
    assert enemy.single_use_abilities == {"Double Strike"}
    assert set(enemy.spellbook["Skills"]) == {"Double Strike", "Tunnel", "Surface"}
    enemy.action_stack = [{"ability": "Double Strike", "priority": ActionPriority.HIGH}]
    assert enemy.options(player, ["Attack"], room) == ("Use Skill", "Double Strike")
    assert enemy.options(player, ["Attack"], room) != ("Use Skill", "Double Strike")
    enemy.effects(end=True)
    assert enemy.options(player, ["Attack"], room) == ("Use Skill", "Double Strike")
