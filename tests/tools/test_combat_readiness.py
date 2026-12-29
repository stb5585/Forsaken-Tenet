"""Regression coverage for the authored, budget-constrained readiness study."""

import copy
import random
from types import SimpleNamespace

import pytest

from src.core import abilities, enemies, items, quest_progress
from src.core.combat.combat_result import CombatResult
from src.core.effects.common import InstantKillEffect
from src.core.progression import award_experience, cumulative_experience_for_level
from tools import campaign_progression as campaign
from tools import combat_readiness as readiness
from tools.analytics.simulation_metrics import SimulationMetrics
from tools.analytics.simulation_outcome import build_battle_stats
from tools.analytics.simulation_scenario import SimulationScenario


def test_reward_ledger_uses_only_completed_prior_settlements():
    a = {"source": "Payback", "reward_options": ["Elixir"]}
    b = {"source": "Naivete", "reward_options": ["Elixir"]}
    c = {"source": "Water Finds a Way", "reward_options": ["GreatHealthPotion"]}
    prior = [{"preceding_income": [a], "assumed_victory_income": [a, b]}]
    checkpoint = {"preceding_income": [b], "assumed_victory_income": [c]}
    assert readiness.earned_quests(prior, checkpoint) == ["Payback", "Naivete"]


def test_preparation_spends_earned_resources_and_no_duplicate_reward():
    route = next(r for r in campaign.class_routes() if r[-1] == "Wizard")
    player = campaign.new_player("Mage")
    award_experience(player, cumulative_experience_for_level(26))
    campaign.advance_build(player, route)
    player.gold = 25000
    before_xp, before_gold = player.progression.total_xp, player.gold
    names = ["Naivete", "Naivete", "Water Finds a Way", "The Spring's Reflection"]
    with readiness.seeded(42):
        setup = readiness.prepare(player, route, names, campaign.quest_catalog(), "Wendigo")
    rewards = {r["quest"]: r["count"] for r in setup["rewards"]}
    assert rewards == {"Naivete": 3, "Water Finds a Way": 2, "The Spring's Reflection": 2}
    assert len(player.inventory["Elixir"]) == 3
    assert len(player.inventory["Great Health Potion"]) >= 2
    assert player.progression.total_xp == before_xp
    assert player.gold == before_gold - sum(p["price"] for p in setup["purchases"])
    assert player.gold >= 0
    assert player.progression.unspent_attribute_points == 0
    assert all(player.can_equip_item(item, slot) for slot, item in player.equipment.items())


def test_observer_does_not_change_projection():
    route = next(r for r in campaign.class_routes() if r[-1] == "Wizard")
    seen = []

    def observer(player, checkpoint, prior, factory, seed):
        if checkpoint["enemy"] == "Wendigo":
            seen.append(readiness.earned_quests(prior, checkpoint))
            with readiness.seeded(seed):
                readiness.prepare(
                    copy.deepcopy(player), route, seen[-1], campaign.quest_catalog(), "Wendigo"
                )

    assert campaign.project(route, "spring-grotto", 42) == campaign.project(
        route, "spring-grotto", 42, checkpoint_observer=observer
    )
    assert "Water Finds a Way" in seen[0]


def test_seed_context_restores_standard_library_random():
    state = random.getstate()
    with readiness.seeded(1337):
        first = random.random()
    assert random.getstate() == state
    with readiness.seeded(1337):
        assert random.random() == first


@pytest.mark.parametrize(
    "spell, pendant",
    [(abilities.Petrify, items.GorgonPendant), (abilities.Desoul, items.DharmaPendant)],
)
def test_instant_kill_respects_authored_protection(spell, pendant):
    player = campaign.new_player("Warrior")
    actor = enemies.Domingo()
    player.equipment["Pendant"] = pendant()
    ability = spell()
    health = player.health.current
    result = CombatResult(action=ability.name, actor=actor, target=player)
    effect = next(e for e in ability._effects if isinstance(e, InstantKillEffect))
    effect.apply(actor, player, result)
    assert player.health.current == health
    assert result.extra["status_immune"] == ("Stone" if ability.name == "Petrify" else "Death")


def test_actual_cairn_exposes_actions_and_authored_threshold():
    player = campaign.new_player("Warrior")
    room = readiness.authored_room(player, enemies.MadWaitress, "Mad Waitress")
    assert (room.x, room.y, room.z) == quest_progress.JOFFREY_BODY_POSITION
    assert room.available_actions(player) == []
    player.state = "fight"
    assert "Attack" in room.available_actions(player)
    enemy = enemies.MadWaitress()
    enemy.health.current = 50
    assert not quest_progress.resolve_liora_form(enemy)
    enemy.health.current = 49
    assert quest_progress.resolve_liora_form(enemy)
    assert enemy.health.current == 0
    assert "Widow's Wail" in enemy.spellbook["Skills"]


def test_battle_stats_capture_terminal_hp_before_defeat_reset():
    player = campaign.new_player("Warrior")
    enemy = enemies.Goblin()
    scenario = SimulationScenario.create(player, enemy, None, include_flee=False)
    player.health.current = 0
    player.mana.current = 7
    enemy.health.current = 3
    enemy_id = scenario.encounter.primary_member.combatant_id
    engine = scenario.create_engine(random.Random(42))

    def settle():
        enemy.health.current = enemy.health.max
        player.health.current = player.health.max
        player.mana.current = player.mana.max
        return SimpleNamespace(member_settlements=())

    engine.end_battle = settle
    result = build_battle_stats(
        scenario, engine, SimulationMetrics(player, scenario.encounter), 10, 200
    )
    assert result.enemy_hp_remaining == {enemy_id: 3}
    assert result.player_hp_remaining == 0
    assert result.player_mana_remaining == 7


def test_tactical_damage_score_rejects_turn_undead_against_living_targets():
    from tools.analytics.readiness_policy import _damage_score

    player = campaign.new_player("Healer")
    assert _damage_score(player, enemies.Wendigo(), abilities.TurnUndead(), "Cast Spell") == 0


def test_tactical_damage_score_respects_backstab_target_prerequisite():
    from tools.analytics.readiness_policy import _damage_score

    player = campaign.new_player("Footpad")
    enemy = enemies.Wendigo()
    assert _damage_score(player, enemy, abilities.Backstab(), "Use Skill") == 0
    enemy.status_effects["Stun"].active = True
    assert _damage_score(player, enemy, abilities.Backstab(), "Use Skill") > 0


def test_purchase_replay_keeps_bought_gear_and_counts_repeated_supplies():
    def row(mode, gold, purchases):
        return {
            "route": ["Mage", "Sorcerer", "Wizard"],
            "seed": 42,
            "profile": "spring-grotto",
            "mode": mode,
            "gold_before": gold,
            "setup": {"purchases": purchases},
        }

    gear = {"item": "Dirk", "price": 500, "slot": "Weapon"}
    hp = {"item": "Health Potion", "price": 10}
    rows = [
        row("prepared-tactical", 600, [gear, hp]),
        row("prepared-default", 600, [gear, hp]),
        row(
            "prepared-tactical",
            650,
            [gear, hp, hp, {"item": "Dirk", "price": 500, "slot": "OffHand"}],
        ),
    ]
    readiness.annotate_purchase_replay(rows)
    assert [r["purchase_replay_cost"] for r in rows] == [510, 510, 1030]
    assert [r["purchase_replay_balance"] for r in rows] == [90, 90, -380]


def test_expedition_policy_picks_up_disarmed_weapon_and_refills_martial_mana():
    from tools.analytics.readiness_policy import ExpeditionPolicy, benefits_from_mana

    player = campaign.new_player("Warrior")
    player.equipment["Weapon"] = items.Broadaxe()
    player.spellbook["Skills"]["Charge"] = abilities.Charge()
    player.modify_inventory(items.ManaPotion())
    player.health.current = player.health.max
    player.mana.current = 0
    player.physical_effects["Disarm"].active = True
    engine = SimpleNamespace(
        player=player,
        attacker=player,
        defender=enemies.Minotaur(),
        available_actions=["Attack", "Use Item", "Pickup Weapon", "Defend"],
        prepare_intent=lambda *args: args,
    )
    assert benefits_from_mana(player)
    assert ExpeditionPolicy()(engine) == ("Pickup Weapon",)
    player.physical_effects["Disarm"].active = False
    assert ExpeditionPolicy()(engine) == ("Use Item", "Mana Potion")


def test_encounter_review_rejects_immune_weapon_arm_and_airborne_grounded_spell():
    from tools.analytics.readiness_policy import EncounterReviewPolicy

    policy = EncounterReviewPolicy()
    footpad = campaign.new_player("Footpad")
    assert policy.damage_score(footpad, enemies.Minotaur(), abilities.Cripple(), "Use Skill") == 0
    assert policy.damage_score(footpad, enemies.Minotaur(), abilities.Maim(), "Use Skill") == 0
    assert policy.damage_score(footpad, enemies.Goblin(), abilities.Cripple(), "Use Skill") > 0

    mage = campaign.new_player("Mage")
    nightmare = enemies.Nightmare()
    assert policy.damage_score(mage, nightmare, abilities.Tremor(), "Cast Spell") == 0
    assert policy.damage_score(mage, nightmare, abilities.Firebolt(), "Cast Spell") == 0
    assert policy.damage_score(mage, nightmare, abilities.IceLance(), "Cast Spell") > 0
    nightmare.flying = False
    assert policy.damage_score(mage, nightmare, abilities.Tremor(), "Cast Spell") > 0


def test_status_review_policy_only_uses_owned_cures():
    from tools.analytics.readiness_policy import StatusReviewPolicy

    player = campaign.new_player("Warrior")
    player.modify_inventory(items.PhoenixDown())
    engine = SimpleNamespace(
        attacker=player,
        player=player,
        defender=enemies.Mimic(4, player_level=45, funhouse=True),
        available_actions=["Attack", "Use Item", "Defend"],
        prepare_intent=lambda *args: args,
    )
    policy = StatusReviewPolicy()
    player.status_effects["Doom"].active = True
    assert policy(engine) == ("Use Item", "Phoenix Down")
    player.status_effects["Doom"].active = False
    assert policy(engine) == ("Attack",)
    assert len(player.inventory["Phoenix Down"]) == 1


def test_action_economy_review_penalizes_charging_and_reflected_spells():
    from tools.analytics.readiness_policy import ActionEconomyReviewPolicy, EncounterReviewPolicy

    actor = campaign.new_player("Warrior")
    enemy = enemies.WarTurtle()
    baseline = EncounterReviewPolicy()
    tactics = ActionEconomyReviewPolicy()
    charge = abilities.Charge()
    assert tactics.damage_score(actor, enemy, charge, "Use Skill") == pytest.approx(
        baseline.damage_score(actor, enemy, charge, "Use Skill") / 2
    )
    enemy.magic_effects["Reflect"].active = True
    spell = abilities.Fireball()
    assert baseline.damage_score(actor, enemy, spell, "Cast Spell") > 0
    assert tactics.damage_score(actor, enemy, spell, "Cast Spell") == 0


def test_prepared_review_scores_elemental_immunity_and_absorption():
    from tools.analytics.readiness_policy import EncounterReviewPolicy, PreparedReviewPolicy

    player = campaign.new_player("Warrior")
    player.equipment["Weapon"] = items.EarthHammer()
    policy = PreparedReviewPolicy()
    for enemy in (enemies.Xorn(), enemies.EarthMyrmidon()):
        expected = player.check_mod("weapon") * 0.75 * (1 - enemy.resistance.get("Physical", 0))
        assert EncounterReviewPolicy().attack_score(player, enemy) == pytest.approx(expected)
        assert policy.attack_score(player, enemy) == pytest.approx(expected)
        assert policy.damage_score(player, enemy, abilities.DoubleStrike(), "Use Skill") > 0
        enemy.resistance["Physical"] = 1
        assert policy.attack_score(player, enemy) == 0
        assert policy.damage_score(player, enemy, abilities.DoubleStrike(), "Use Skill") == 0
    neutral = enemies.Goblin()
    assert policy.attack_score(player, neutral) > 0
    player.equipment["Weapon"] = items.Sledgehammer()
    assert policy.attack_score(player, enemies.Xorn()) > 0


def test_prepared_review_uses_owned_dispel_scroll_only_for_active_shield():
    from tools.analytics.readiness_policy import PreparedReviewPolicy

    player = campaign.new_player("Warrior")
    enemy = enemies.WarTurtle()
    player.modify_inventory(items.DispelScroll())
    player.health.current = player.health.max
    engine = SimpleNamespace(
        attacker=player,
        player=player,
        defender=enemy,
        available_actions=["Attack", "Use Item", "Defend"],
        prepare_intent=lambda *args: args,
    )
    enemy.magic_effects["Reflect"].active = True
    assert PreparedReviewPolicy()(engine) == ("Use Item", "Dispel Scroll")
    # Selection is non-mutating; the engine owns consumption.
    assert player.inventory["Dispel Scroll"]
    enemy.magic_effects["Reflect"].active = False
    assert PreparedReviewPolicy()(engine) == ("Attack",)
    enemy.magic_effects["Reflect"].active = True
    player.modify_inventory(player.inventory["Dispel Scroll"][0], subtract=True)
    assert PreparedReviewPolicy()(engine) == ("Attack",)


def test_ordinary_resting_probe_uses_same_setup_for_both_policies():
    from tools import mid_campaign_readiness

    route = next(r for r in campaign.class_routes() if r[-1] == "Wizard")
    rows = mid_campaign_readiness.ordinary_probe((route, 55, 42, "Lich", enemies.Lich))
    assert {row["policy"] for row in rows} == {
        "EncounterReviewPolicy",
        "PreparedReviewPolicy",
    }
    for key in (
        "route",
        "class",
        "enemy",
        "level",
        "seed",
        "gear",
        "purchase_cost",
        "hp_max",
        "mp_max",
    ):
        assert rows[0][key] == rows[1][key]
    assert not any(row["invalid"] for row in rows)


def test_mixed_region_town_preparation_retains_legal_neutral_weapon():
    route = next(r for r in campaign.class_routes() if r[-1] == "Grandmaster of Arms")
    with readiness.seeded(42):
        player = campaign.new_player(route[0])
        award_experience(player, cumulative_experience_for_level(65))
        campaign.advance_build(player, route)
        for item in (items.EarthHammer(), items.SpikeMaul()):
            player.modify_inventory(item)
        assert player.equip("Weapon", player.inventory["Earth Hammer"][0])
        player.gold = 0
        control = copy.deepcopy(player)
        readiness.prepare(control, route, [], {}, "Domingo")
        prepared = readiness.prepare(player, route, [], {}, "Domingo", mixed_region=True)
        assert control.equipment["Weapon"].name == "Earth Hammer"
        assert player.equipment["Weapon"].name == "Spike Maul"
        assert player.inventory["Earth Hammer"]
        assert player.gold == 0
        assert not prepared["purchases"]


def test_beholder_response_probe_preserves_setup_and_legal_actions():
    from tools import mid_campaign_readiness

    route = next(r for r in campaign.class_routes() if r[-1] == "Wizard")
    rows = mid_campaign_readiness.ordinary_probe(
        (route, 55, 42, "Beholder", enemies.Beholder),
        policies=(
            mid_campaign_readiness.EncounterReviewPolicy,
            mid_campaign_readiness.AttackThroughRayPolicy,
        ),
    )
    assert {row["policy"] for row in rows} == {
        "EncounterReviewPolicy",
        "AttackThroughRayPolicy",
    }
    for key in ("route", "enemy", "level", "seed", "gear", "purchase_cost", "hp_max", "mp_max"):
        assert rows[0][key] == rows[1][key]
    assert not any(row["invalid"] for row in rows)


def test_nightmare_readiness_accounts_for_ranger_dual_wield_and_sorcerer_control():
    from tools.analytics.readiness_policy import EncounterReviewPolicy, NightmareReadinessPolicy

    baseline = EncounterReviewPolicy()
    policy = NightmareReadinessPolicy()
    enemy = enemies.Nightmare()
    ranger = campaign.new_player("Pathfinder")
    route = next(r for r in campaign.class_routes() if r[-1] == "Beast Master")
    award_experience(ranger, cumulative_experience_for_level(30))
    campaign.advance_build(ranger, route)
    assert ranger.cls.name == "Ranger"
    ranger.equipment["Weapon"] = items.Baselard()
    ranger.equipment["OffHand"] = items.Baselard()
    assert policy.attack_score(ranger, enemy) == pytest.approx(
        baseline.attack_score(ranger, enemy) + ranger.check_mod("offhand") * 0.5
    )
    assert policy.damage_preference(ranger) == 1.0
    assert baseline.damage_preference(ranger) == 0.85
    ranger.equipment["OffHand"] = items.NoOffHand()
    assert policy.attack_score(ranger, enemy) == baseline.attack_score(ranger, enemy)
    assert policy.damage_preference(ranger) == baseline.damage_preference(ranger)

    sorcerer = campaign.new_player("Mage")
    route = next(r for r in campaign.class_routes() if r[-1] == "Wizard")
    award_experience(sorcerer, cumulative_experience_for_level(30))
    campaign.advance_build(sorcerer, route)
    assert sorcerer.cls.name == "Sorcerer"
    shock = abilities.Shock()
    assert policy.damage_score(sorcerer, enemy, shock, "Cast Spell") == pytest.approx(
        baseline.damage_score(sorcerer, enemy, shock, "Cast Spell") * 1.65
    )
    enemy.status_effects["Stun"].active = True
    enemy.status_effects["Stun"].duration = 1
    assert policy.damage_score(sorcerer, enemy, shock, "Cast Spell") == baseline.damage_score(
        sorcerer, enemy, shock, "Cast Spell"
    )
    assert policy.health_supply_threshold(sorcerer) == 0.40
    assert baseline.health_supply_threshold(sorcerer) == 0.57
    assert policy.damage_score(sorcerer, enemy, abilities.Firebolt(), "Cast Spell") == 0


def test_continuity_affinity_policy_prefers_legal_fire_training_not_immune_target():
    from tools.analytics.readiness_policy import ContinuityReviewPolicy, PreparedReviewPolicy

    route = next(r for r in campaign.class_routes() if r[-1] == "Wizard")
    player = campaign.new_player("Mage")
    award_experience(player, cumulative_experience_for_level(30))
    campaign.advance_build(player, route)
    assert player.cls.name == "Sorcerer"
    baseline = PreparedReviewPolicy()
    candidate = ContinuityReviewPolicy()
    spell = abilities.Firebolt()
    enemy = enemies.Goblin()
    assert candidate.damage_score(player, enemy, spell, "Cast Spell") == pytest.approx(
        baseline.damage_score(player, enemy, spell, "Cast Spell") * 1.6
    )
    assert candidate.damage_score(player, enemies.Nightmare(), spell, "Cast Spell") == 0
    assert player.wizard_affinity["Fire"] == 0


def test_nightmare_return_reserve_is_owned_and_not_spent_in_combat():
    from tools.analytics.readiness_policy import NightmareReadinessPolicy, NightmareReturnPolicy

    player = campaign.new_player("Mage")
    player.inventory.clear()
    player.modify_inventory(items.HealthPotion())
    assert NightmareReadinessPolicy().health_supply(player) == "Health Potion"
    assert NightmareReturnPolicy().health_supply(player) is None
    assert len(player.inventory["Health Potion"]) == 1
    player.modify_inventory(items.HealthPotion())
    assert NightmareReturnPolicy().health_supply(player) == "Health Potion"
    player.modify_inventory(items.GreatHealthPotion())
    assert NightmareReturnPolicy().health_supply(player) == "Great Health Potion"


def test_cerberus_readiness_counts_offhand_and_only_uses_multi_strike_in_recovery():
    from tools.analytics.readiness_policy import CerberusReadinessPolicy, PreparedReviewPolicy

    player = campaign.new_player("Footpad")
    route = next(r for r in campaign.class_routes() if r[-1] == "Ninja")
    award_experience(player, cumulative_experience_for_level(70))
    campaign.advance_build(player, route)
    player.equipment["Weapon"] = items.Baselard()
    player.equipment["OffHand"] = items.Baselard()
    player.mana.current = player.mana.max
    enemy = enemies.Cerberus()
    base = PreparedReviewPolicy()
    candidate = CerberusReadinessPolicy()
    strike = abilities.TripleStrike()
    assert candidate.attack_score(player, enemy) == pytest.approx(
        base.attack_score(player, enemy) + player.check_mod("offhand") * 0.5
    )
    assert candidate.damage_score(player, enemy, strike, "Use Skill") == base.damage_score(
        player, enemy, strike, "Use Skill"
    )
    enemy._set_maul_phase("recovering")
    assert candidate.damage_score(player, enemy, strike, "Use Skill") == pytest.approx(
        base.damage_score(player, enemy, strike, "Use Skill") * 3
    )
    player.equipment["OffHand"] = items.NoOffHand()
    assert candidate.attack_score(player, enemy) == base.attack_score(player, enemy)


def test_cerberus_wizard_uses_legal_ice_block_or_defend_during_charge(monkeypatch):
    from tools.analytics import readiness_policy

    player = campaign.new_player("Mage")
    player.cls.name = "Wizard"
    player.health.current = player.health.max // 2
    enemy = enemies.Cerberus()
    enemy.spellbook["Skills"]["Three-Headed Maul"].charging = True
    engine = SimpleNamespace(
        player=player,
        attacker=player,
        defender=enemy,
        available_actions=["Attack", "Cast Spell", "Defend"],
        prepare_intent=lambda *args: args,
    )
    policy = readiness_policy.CerberusReadinessPolicy()
    entry = SimpleNamespace(choice="Ice Block", enabled=True, engine_action="Cast Spell")
    monkeypatch.setattr(readiness_policy, "learned_action_presentations", lambda *a, **kw: [entry])
    before = (player.health.current, player.mana.current)
    assert policy(engine) == ("Cast Spell", "Ice Block")
    assert (player.health.current, player.mana.current) == before
    assert policy(engine) == ("Defend",)
    entry.enabled = False
    assert readiness_policy.CerberusReadinessPolicy()(engine) == ("Defend",)


def test_cerberus_beast_master_uses_attunement_only_when_exposed_and_not_active(monkeypatch):
    from tools.analytics import readiness_policy

    player = campaign.new_player("Pathfinder")
    player.cls.name = "Beast Master"
    player.spellbook["Skills"]["Natural Attunement"] = abilities.NaturalAttunement()
    enemy = enemies.Cerberus()
    player.health.current = player.health.max
    engine = SimpleNamespace(
        player=player,
        attacker=player,
        defender=enemy,
        available_actions=["Attack", "Use Skill", "Defend"],
        prepare_intent=lambda *args: args,
        target_scope_for_action=lambda *args: None,
    )
    entry = SimpleNamespace(choice="Natural Attunement", enabled=True, engine_action="Use Skill")
    monkeypatch.setattr(readiness_policy, "learned_action_presentations", lambda *a, **kw: [entry])
    policy = readiness_policy.CerberusReadinessPolicy()
    assert policy(engine) == ("Use Skill", "Natural Attunement")
    player.stat_effects["Defense"].active = True
    assert policy(engine) == ("Attack",)
    player.stat_effects["Defense"].active = False
    enemy._set_maul_phase("recovering")
    assert readiness_policy.CerberusReadinessPolicy()(engine) == ("Attack",)
    enemy._set_maul_phase("guarding")
    enemy.spellbook["Skills"]["Three-Headed Maul"].charging = True
    assert readiness_policy.CerberusReadinessPolicy()(engine) == ("Defend",)


def test_earned_taming_is_bounded_and_does_not_grant_companion_at_selection():
    from tools.analytics.readiness_policy import EarnedTamingReviewPolicy

    p = campaign.new_player("Pathfinder")
    p.cls.name = "Ranger"
    p.spellbook["Skills"]["Tame"] = abilities.Tame()
    p.health.current = p.health.max
    enemy = enemies.Direbear()
    engine = SimpleNamespace(
        player=p,
        attacker=p,
        defender=enemy,
        available_actions=["Attack", "Tame"],
        prepare_intent=lambda *args: args,
    )
    policy = EarnedTamingReviewPolicy()
    assert policy(engine) == ("Tame",)
    assert policy(engine) == ("Tame",)
    assert policy(engine) == ("Attack",)
    assert p.familiar is None
    assert not getattr(enemy, "tamed_by_player", False)


def test_progression_mitigation_and_smite_rider_use_live_ratings():
    from tools.analytics.readiness_policy import ProgressionReviewPolicy

    player = campaign.new_player("Healer")
    player.equipment["Weapon"] = items.Baselard()
    enemy = enemies.Warforged()
    policy = ProgressionReviewPolicy()
    assert policy.attack_score(player, enemy) < player.check_mod("weapon")
    ability = abilities.Smite()
    player.mana.current = max(20, ability.cost)
    enemy.resistance["Holy"] = 0
    score = policy.damage_score(player, enemy, ability, "Cast Spell")
    enemy.resistance["Holy"] = 1
    assert policy.damage_score(player, enemy, ability, "Cast Spell") < score
    enemy.resistance["Physical"] = 1
    assert policy.damage_score(player, enemy, ability, "Cast Spell") == 0


def test_progression_policy_preserves_status_priority_and_uses_owned_supply(monkeypatch):
    from tools.analytics import readiness_policy

    player = campaign.new_player("Healer")
    player.cls.name = "Cleric"
    player.health.current = player.health.max // 2
    player.modify_inventory(items.GreatHealthPotion())
    enemy = enemies.Warforged()
    engine = SimpleNamespace(
        player=player,
        attacker=player,
        defender=enemy,
        available_actions=["Attack", "Cast Spell", "Use Item"],
        prepare_intent=lambda *args: args,
    )
    monkeypatch.setattr(readiness_policy, "learned_action_presentations", lambda *a, **kw: [])
    before = player.health.current
    assert readiness_policy.ProgressionReviewPolicy()(engine) == (
        "Use Item",
        "Great Health Potion",
    )
    assert player.health.current == before
    player.status_effects["Doom"].active = True
    player.status_effects["Doom"].duration = 1
    player.modify_inventory(items.PhoenixDown())
    assert readiness_policy.ProgressionReviewPolicy()(engine) == ("Use Item", "Phoenix Down")


def test_shield_role_uses_legal_affordable_gear_without_granting_items():
    route = next(r for r in campaign.class_routes() if r[-1] == "Templar")
    with readiness.seeded(42):
        player = campaign.new_player("Healer")
        award_experience(player, cumulative_experience_for_level(45))
        campaign.advance_build(player, route)
        assert player.cls.name == "Cleric"
        player.main_story["hexagonum_report_seen"] = True
        player.gold = 25000
        before = player.gold
        result = readiness.prepare(player, route, [], {}, "Iron Golem", prefer_shield=True)
        assert player.equipment["OffHand"].subtyp == "Shield"
        assert player.equipment["Weapon"].handed == 1
        assert before - player.gold == sum(p["price"] for p in result["purchases"])
        assert player.gold >= 0


def test_focused_policy_uses_holy_offense_instead_of_minor_poison_loop(monkeypatch):
    from src.core.combat.targeting import TargetScope
    from tools.analytics import readiness_policy

    player = campaign.new_player("Healer")
    player.cls.name = "Templar"
    player.equipment["Weapon"] = items.WarHammer()
    player.spellbook["Spells"]["Smite"] = abilities.Smite()
    player.mana.current = max(player.mana.current, abilities.Smite().cost)
    player.status_effects["Poison"].active = True
    player.status_effects["Poison"].duration = 2
    player.status_effects["Poison"].extra = 1
    player.modify_inventory(items.Antidote())
    enemy = enemies.ShadowSerpent()
    engine = SimpleNamespace(
        player=player,
        attacker=player,
        defender=enemy,
        available_actions=["Attack", "Cast Spell", "Use Item"],
        target_scope_for_action=lambda *_: TargetScope.SINGLE_OPPONENT,
        prepare_intent=lambda *args: args,
    )
    monkeypatch.setattr(
        readiness_policy,
        "learned_action_presentations",
        lambda *a, **kw: [
            SimpleNamespace(choice="Smite", enabled=True, engine_action="Cast Spell")
        ],
    )
    assert readiness_policy.FocusedCounterplayPolicy()(engine) == ("Cast Spell", "Smite")
    assert player.inventory["Antidote"]
    player.status_effects["Doom"].active = True
    player.modify_inventory(items.PhoenixDown())
    assert readiness_policy.FocusedCounterplayPolicy()(engine) == ("Use Item", "Phoenix Down")
