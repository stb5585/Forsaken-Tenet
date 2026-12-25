from pathlib import Path

from src.core import abilities, enemies
from src.core.data.data_loader import get_special_events
from tests.test_framework import TestGameState


def _make_player():
    return TestGameState.create_player(
        name="ChoiceBearer",
        class_name="Warrior",
        race_name="Human",
        level=40,
        health=(1000, 1000),
        mana=(500, 500),
        stats={"strength": 45, "intel": 35, "wisdom": 35, "con": 40, "charisma": 30, "dex": 30},
    )


def test_balor_does_not_use_choose_fate():
    balor = enemies.Balor()

    assert "Choose Fate" not in balor.spellbook["Skills"]
    assert all(entry["ability"] != "Choose Fate" for entry in balor.action_stack)


def test_vesperion_owns_distinct_choose_fate_and_relic_counters():
    vesperion = enemies.Vesperion()

    assert vesperion.enemy_typ == "Celestial"
    assert "Choose Fate" in vesperion.spellbook["Skills"]
    assert isinstance(vesperion.spellbook["Skills"]["Choose Fate"], abilities.Skill)
    assert vesperion.spellbook["Skills"]["Choose Fate"]._class_name == "VesperionChooseFate"
    assert vesperion.relic_counter_for("Triangulus") == "identity overwrite"
    assert vesperion.relic_counter_for("Infinitas") == "endurance loops"


def test_vesperion_choose_fate_phase_one_damage_choice():
    vesperion = enemies.Vesperion()
    player = _make_player()
    captured = {}

    before = player.health.current
    message = vesperion.spellbook["Skills"]["Choose Fate"].use(
        vesperion,
        player,
        selection_callback=lambda prompt, options: captured.update(prompt=prompt, options=options)
        or 0,
    )

    assert vesperion.vesperion_phase() == 1
    assert captured["options"] == ["Bear the Wound", "Spend the Breath", "Accept Stillness"]
    assert "Vesperion offers a terrible choice: Bear the Wound." in message
    assert player.health.current < before


def test_vesperion_choose_fate_damage_relic_counter_mitigates_wound():
    vesperion = enemies.Vesperion()
    uncountered = _make_player()
    countered = _make_player()
    countered.main_story["guardian_trials_completed"]["Hexagonum"] = True

    vesperion.spellbook["Skills"]["Choose Fate"].use(
        vesperion,
        uncountered,
        selection_callback=lambda _prompt, _options: 0,
    )
    message = vesperion.spellbook["Skills"]["Choose Fate"].use(
        vesperion,
        countered,
        selection_callback=lambda _prompt, _options: 0,
    )

    uncountered_damage = uncountered.health.max - uncountered.health.current
    countered_damage = countered.health.max - countered.health.current
    assert countered_damage < uncountered_damage
    assert "Hexagonum answers the Evening Star" in message


def test_vesperion_choose_fate_phase_two_resource_choice():
    vesperion = enemies.Vesperion()
    vesperion.health.current = int(vesperion.health.max * 0.5)
    player = _make_player()
    captured = {}

    before = player.mana.current
    message = vesperion.spellbook["Skills"]["Choose Fate"].use(
        vesperion,
        player,
        selection_callback=lambda prompt, options: captured.update(prompt=prompt, options=options)
        or 1,
    )

    assert vesperion.vesperion_phase() == 2
    assert captured["options"] == ["Carry the Hurt", "Lose the Voice", "Yield the Moment"]
    assert "Vesperion offers a terrible choice: Lose the Voice." in message
    assert player.mana.current < before


def test_vesperion_choose_fate_phase_three_control_choice():
    vesperion = enemies.Vesperion()
    vesperion.health.current = int(vesperion.health.max * 0.2)
    player = _make_player()
    captured = {}

    message = vesperion.spellbook["Skills"]["Choose Fate"].use(
        vesperion,
        player,
        selection_callback=lambda prompt, options: captured.update(prompt=prompt, options=options)
        or 2,
    )

    assert vesperion.vesperion_phase() == 3
    assert captured["options"] == ["Suffer and Stand", "Empty the Self", "Be Written Over"]
    assert "Vesperion offers a terrible choice: Be Written Over." in message
    assert player.status_effects["Silence"].active is True
    assert player.status_effects["Silence"].duration == 3


def test_vesperion_choose_fate_identity_counter_cancels_overwrite():
    vesperion = enemies.Vesperion()
    vesperion.health.current = int(vesperion.health.max * 0.2)
    player = _make_player()
    player.main_story["guardian_trials_completed"]["Triangulus"] = True

    message = vesperion.spellbook["Skills"]["Choose Fate"].use(
        vesperion,
        player,
        selection_callback=lambda _prompt, _options: 2,
    )

    assert "Triangulus answers the Evening Star" in message
    assert player.status_effects["Silence"].active is False


def test_vesperion_phase_pressure_uses_all_guardian_counter_pairs():
    vesperion = enemies.Vesperion()
    player = _make_player()

    phase_one = vesperion.apply_phase_pressure(player)

    assert "Vesperion lowers the Evening Star" in phase_one
    assert "Twilight attrition burns ChoiceBearer for 80 HP." in phase_one
    assert "Mercy without freedom drains 40 MP." in phase_one
    assert player.health.current == 920
    assert player.mana.current == 460
    assert vesperion.apply_phase_pressure(player) == ""

    player.main_story["guardian_trials_completed"]["Quadrata"] = True
    vesperion.health.current = int(vesperion.health.max * 0.5)
    phase_two = vesperion.apply_phase_pressure(player)

    assert "Vesperion enters the second pattern" in phase_two
    assert (
        "Quadrata breaks the forced order before law becomes a lock, preserving the right to consent."
        in phase_two
    )
    assert player.status_effects["Silence"].active is False
    assert player.status_effects["Blind"].active is True

    player.main_story["guardian_trials_completed"]["Triangulus"] = True
    player.main_story["guardian_trials_completed"]["Infinitas"] = True
    player.status_effects["Blind"].active = False
    vesperion.health.current = int(vesperion.health.max * 0.2)
    hp_before = player.health.current
    phase_three = vesperion.apply_phase_pressure(player)

    assert "Vesperion enters the final pattern" in phase_three
    assert (
        "Triangulus holds the chosen self against the overwrite; Voluntas keeps the name yours."
        in phase_three
    )
    assert (
        "Infinitas turns the endless loop into another step freely chosen, not an eternity imposed."
        in phase_three
    )
    assert player.status_effects["Silence"].active is False
    assert player.health.current == hp_before


def test_reflection_psychopomp_is_liminal_no_reward_enemy():
    reflection = enemies.ReflectionPsychopomp()
    player = _make_player()

    reflection.mirror_player(player)

    assert reflection.enemy_typ == "Liminal"
    assert reflection.reflection_psychopomp is True
    assert reflection.experience == 0
    assert reflection.health.max >= 600
    assert "Ruin" in reflection.spellbook["Spells"]


def test_reflection_psychopomp_records_mirrored_path_profile():
    martial = _make_player()
    martial.name = "BladePath"
    martial.cls.name = "Grandmaster of Arms"
    martial.combat.attack = 160
    martial.combat.magic = 10
    reflection = enemies.ReflectionPsychopomp()

    reflection.mirror_player(martial)

    assert reflection.mirrored_path == {
        "class": "Grandmaster of Arms",
        "profile": "martial",
        "level": 40,
    }
    assert reflection.resistance["Physical"] == 0.4
    assert reflection.action_stack[0]["ability"] == "Attack"
    assert reflection.action_stack[0]["priority"] == enemies.ActionPriority.HIGH

    mystic = _make_player()
    mystic.cls.name = "Wizard"
    mystic.combat.attack = 10
    mystic.combat.magic = 180
    mystic_reflection = enemies.ReflectionPsychopomp()

    mystic_reflection.mirror_player(mystic)

    assert mystic_reflection.mirrored_path["profile"] == "mystic"
    assert [entry["ability"] for entry in mystic_reflection.action_stack[:2]] == ["Holy II", "Ruin"]


def test_guardian_trial_echo_is_liminal_no_reward_enemy():
    echo = enemies.GuardianTrialEcho("Triangulus", profile="Memory")

    assert echo.name == "Triangulus Echo"
    assert echo.enemy_typ == "Liminal"
    assert echo.guardian_trial_echo is True
    assert echo.liminal_trial_guardian == "Triangulus"
    assert echo.liminal_trial_profile == "Memory"
    assert echo.experience == 0
    assert echo.gold == 0
    assert echo.action_stack[0]["priority"] == enemies.ActionPriority.HIGH


def test_legacy_devil_compatibility_audit_keeps_old_surface_available():
    devil = enemies.Devil()
    events = get_special_events()

    assert devil.name == "The Devil"
    assert "Choose Fate" in devil.spellbook["Skills"]
    assert "Devil" in events
    assert events["Devil"]["Text"]
    assert Path("src/core/data/abilities/choose_fate.yaml").exists()
    assert enemies.Vesperion().name == "Vesperion"


def test_triangulus_echo_retains_bounded_identity_windows():
    echo = enemies.GuardianTrialEcho("Triangulus", profile="Memory")
    assert echo.level.pro_level == 7
    assert echo.single_use_abilities == {"Ruin"}
    assert echo.encounter_phase_label == "Fixed identity"
    assert echo.resistance["Physical"] == 0.25
    for _ in range(2):
        assert echo.prepare_encounter_turn()[0]
    active, message = echo.prepare_encounter_turn()
    assert not active and "fractures" in message
    assert echo.encounter_phase_label == "Fractured identity — exposed"
    assert echo.combat.defense == echo.combat.magic_def == 35
    assert echo.resistance["Physical"] == echo.resistance["Holy"] == -0.15
    assert echo.resistance["Poison"] == 1.0
    for _ in range(5):
        assert echo.prepare_encounter_turn()[0]
    assert not echo.prepare_encounter_turn()[0]
    assert echo.encounter_phase_label == "Fixed identity"
    assert echo.combat.defense == echo.combat.magic_def == 68
    assert echo.resistance["Physical"] == 0.25
    for _ in range(3):
        echo.prepare_encounter_turn()
    echo.effects(end=True)
    assert echo.encounter_phase_label == "Fixed identity"
    assert echo._identity_turns == 0


def test_infinitas_endurance_loop_breaks_and_resets_without_free_healing():
    echo = enemies.GuardianTrialEcho("Infinitas", profile="Rest")
    assert echo.level.pro_level == 7
    assert echo.health.max == 1100
    assert echo.encounter_phase_label == "Enduring loop"
    assert echo.single_use_abilities == {"Ruin"}
    echo.health.current = 400
    for _ in range(3):
        assert echo.prepare_encounter_turn()[0]
    active, text = echo.prepare_encounter_turn()
    assert not active and "loop breaks" in text
    assert echo.encounter_phase_label == "Broken loop — exposed"
    assert echo.combat.defense == echo.combat.magic_def == 37
    assert echo.resistance["Holy"] == echo.resistance["Physical"] == -0.15
    assert echo.resistance["Poison"] == 1
    for _ in range(5):
        assert echo.prepare_encounter_turn()[0]
    assert not echo.prepare_encounter_turn()[0]
    assert echo.health.current == 400
    assert echo.resistance["Holy"] == 0.25
    echo.effects(end=True)
    assert echo._endurance_turns == 0


def test_reflection_window_keeps_mirrored_profile_and_bounded_ratings():
    player = _make_player()
    player.combat.attack = 1000
    player.combat.magic = 10
    player.combat.defense = player.combat.magic_def = 500
    reflection = enemies.ReflectionPsychopomp()
    reflection.mirror_player(player)
    assert reflection.mirrored_path["profile"] == "martial"
    assert reflection.combat.attack == reflection.combat.defense == 95
    assert reflection.level.pro_level == 7
    assert reflection.single_use_abilities == {"Ruin", "Silence"}
    assert reflection.health.max == 850
    for _ in range(2):
        assert reflection.prepare_encounter_turn()[0]
    active, message = reflection.prepare_encounter_turn()
    assert not active and "unwritten self" in message
    assert reflection.combat.defense == reflection.combat.magic_def == 40
    assert reflection.resistance["Physical"] == -0.15
    assert reflection.resistance["Poison"] == 1
    for _ in range(5):
        assert reflection.prepare_encounter_turn()[0]
    assert not reflection.prepare_encounter_turn()[0]
    assert reflection.resistance["Physical"] == 0.4
    reflection.effects(end=True)
    assert reflection.mirrored_path["profile"] == "martial"
    assert reflection._reflection_turns == 0


def test_true_final_pattern_bounds_fate_per_phase_and_false_final_is_unchanged():
    from src.core import map_tiles

    player = _make_player()
    room = map_tiles.FinalRoom(15, 11, 6)
    false_final = enemies.Vesperion(true_final=False)
    assert false_final.level.pro_level == 99
    assert false_final.combat.defense == 165 and false_final.combat.magic_def == 170
    assert false_final.encounter_phase_label is None
    assert not false_final.single_use_abilities
    assert false_final.prepare_encounter_turn(player) == (True, "")
    enemy = enemies.Vesperion()
    assert enemy.health.max == false_final.health.max
    assert enemy.mana.max == false_final.mana.max
    assert enemy.level.pro_level == 9
    assert enemy.single_use_abilities == {"Choose Fate", "Silence", "Ruin", "Oblivion", "Regen"}
    assert enemy.prepare_encounter_turn(player)[0]
    assert enemy._choose_action_by_priority(player, room) == ("Use Skill", "Choose Fate")
    assert enemy.prepare_encounter_turn(player)[0]
    assert enemy._choose_action_by_priority(player, room)[1] != "Choose Fate"
    active, message = enemy.prepare_encounter_turn(player)
    assert not active and "defenses are exposed" in message
    assert enemy.combat.defense == 42 and enemy.combat.magic_def == 24
    assert (enemy.stats.wisdom, enemy.stats.charisma) == (36, 39)
    assert enemy.resistance["Holy"] == -0.10
    assert enemy.resistance["Poison"] == 1
    for _ in range(5):
        assert enemy.prepare_encounter_turn(player)[0]
    assert not enemy.prepare_encounter_turn(player)[0]
    assert enemy.resistance["Holy"] == 0.75
    assert (enemy.stats.wisdom, enemy.stats.charisma) == (72, 78)
    for fraction in (0.5, 0.2):
        enemy.health.current = int(enemy.health.max * fraction)
        assert enemy.prepare_encounter_turn(player)[0]
        assert enemy._choose_action_by_priority(player, room) == ("Use Skill", "Choose Fate")
        assert enemy._choose_action_by_priority(player, room)[1] != "Choose Fate"
    # Healing back into a visited band cannot refresh Fate, even when a
    # control effect prevented the newest band's opening from being used.
    enemy._used_single_use_abilities.discard("Choose Fate")
    enemy.health.current = int(enemy.health.max * 0.5)
    enemy.prepare_encounter_turn(player)
    assert enemy._choose_action_by_priority(player, room)[1] != "Choose Fate"
    enemy.effects(end=True)
    assert not enemy._used_single_use_abilities
    assert enemy._fate_phases_opened == {1}


def test_finale_silence_uses_finite_local_duration_without_changing_shared_spell():
    from src.core.combat.combat_result import CombatResult

    for enemy in (enemies.ReflectionPsychopomp(), enemies.Vesperion()):
        player = _make_player()
        player.stats.wisdom = 1
        player.stats.con = 1
        enemy.stats.intel = 100
        effect = enemy.spellbook["Spells"]["Silence"]._effects[0].effect
        result = CombatResult(action="Silence", actor=enemy, target=player)
        effect.apply(enemy, player, result)
        assert player.status_effects["Silence"].active
        assert player.status_effects["Silence"].duration == 3
        for _ in range(3):
            player.effects()
        assert not player.status_effects["Silence"].active
    assert abilities.Silence()._effects[0].effect.duration == -1
    assert (
        enemies.Vesperion(true_final=False)
        .spellbook["Spells"]["Silence"]
        ._effects[0]
        .effect.duration
        == -1
    )
