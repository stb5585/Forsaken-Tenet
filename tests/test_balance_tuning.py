#!/usr/bin/env python3
"""Targeted regression tests for Focus Area 4.3 balance tuning tweaks."""

import random


def test_pair_modifier_ranking_uses_score_when_no_configuration_passes():
    from tools.search_curated_pair_tuning import _rank_modifier_results

    near_one = {
        "passes": False,
        "score": 0.4,
        "health_multiplier": 1.0,
        "offense_multiplier": 1.0,
    }
    lower_score = {
        "passes": False,
        "score": 0.1,
        "health_multiplier": 0.8,
        "offense_multiplier": 1.2,
    }

    ranked = _rank_modifier_results([near_one, lower_score])

    assert ranked[0] is lower_score


def test_pair_modifier_ranking_prefers_nearest_passing_configuration():
    from tools.search_curated_pair_tuning import _rank_modifier_results

    farther_pass = {
        "passes": True,
        "score": 0.0,
        "health_multiplier": 0.8,
        "offense_multiplier": 1.2,
    }
    nearer_pass = {
        "passes": True,
        "score": 0.0,
        "health_multiplier": 0.9,
        "offense_multiplier": 1.1,
    }
    failing = {
        "passes": False,
        "score": 0.01,
        "health_multiplier": 1.0,
        "offense_multiplier": 1.0,
    }

    ranked = _rank_modifier_results(
        [farther_pass, failing, nearer_pass],
    )

    assert ranked[:2] == [nearer_pass, farther_pass]


def test_pair_tuning_builds_promoted_class_benchmarks():
    from tools.search_curated_pair_tuning import _make_player

    player = _make_player("Weapon Master", 45)

    assert player.cls.name == "Weapon Master"
    assert player.level.level == 45
    assert any(player.spellbook.values())


def test_crit_chance_is_capped():
    from src.core.constants import MAX_CRIT_CHANCE
    from tests.test_framework import TestGameState

    player = TestGameState.create_player(
        class_name="Warrior",
        level=50,
        mana=(200, 200),
        health=(500, 500),
        stats={"dex": 80, "charisma": 80, "strength": 30, "intel": 30, "wisdom": 30, "con": 30},
    )

    # Force an extreme weapon crit contribution.
    player.equipment["Weapon"].crit = 1.0

    assert player.critical_chance("Weapon") <= MAX_CRIT_CHANCE


def test_laser2_applies_temporary_combat_stat_debuff(monkeypatch):
    from src.core import items
    from src.core.combat.combat_result import CombatResult, CombatResultGroup
    from tests.test_framework import TestGameState

    actor = TestGameState.create_player(class_name="Warrior", level=30)
    target = TestGameState.create_player(class_name="Warrior", level=30)
    target.stats.charisma = 0  # ensure t_chance doesn't push threshold > 1.0

    res = CombatResult(action="Weapon", actor=actor, target=target, hit=True, crit=2, damage=10)
    grp = CombatResultGroup()
    grp.add(res)

    # Force proc and deterministic debuff choice.
    monkeypatch.setattr(random, "random", lambda: 0.9999)
    monkeypatch.setattr(random, "choice", lambda seq: "Attack")

    items.Laser2().special_effect(grp)

    eff = target.stat_effects["Attack"]
    assert eff.active is True
    assert eff.extra < 0
    assert eff.duration > 0


def test_mimic_scales_with_player_level():
    from src.core.enemies import Mimic

    m = Mimic(z=1, player_level=50)
    # Player-level scaling is tiered; at level 50 we expect tier 5 (1 @ 1-10, ... 5 @ 41-50).
    assert m.level.pro_level >= 5
    assert m.action_stack[0]["ability"] == "Attack"


def test_clannfear_has_more_threatening_action_stack():
    from src.core.combat.action_queue import ActionPriority
    from src.core.enemies import Clannfear

    c = Clannfear()
    names = [e["ability"] for e in c.action_stack]
    assert "Double Strike" in names
    assert "Charge" in names
    charge = [e for e in c.action_stack if e["ability"] == "Charge"][0]
    assert charge["priority"] == ActionPriority.HIGH


def test_suite_racial_eligibility_matches_runtime_promotion_gate():
    from types import SimpleNamespace

    from src.core.classes.registry import classes_dict
    from src.core.progression.service import _race_allows
    from src.core.races import races_dict
    from tools.run_balance_suite import _promotion_lineage, _race_allows_class

    for race_type in races_dict.values():
        race = race_type()
        for base, base_data in classes_dict.items():
            base_allowed = not race.cls_res["Base"] or base in race.cls_res["Base"]
            assert _race_allows_class(race, base) == base_allowed
            player = SimpleNamespace(race=race, cls=base_data["class"]())
            for first, first_data in base_data["pro"].items():
                first_allowed = base_allowed and _race_allows(player, first)
                assert _race_allows_class(race, first) == first_allowed
                promoted = SimpleNamespace(race=race, cls=first_data["class"]())
                for second in first_data["pro"]:
                    assert _promotion_lineage(second) == [base, first, second]
                    assert _race_allows_class(race, second) == (
                        first_allowed and _race_allows(promoted, second)
                    )
        assert not _race_allows_class(race, "Unknown Class")
