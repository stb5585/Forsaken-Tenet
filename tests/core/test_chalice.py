"""Ability-family blessing does not change ordinary attacks or unrelated schools."""

from types import SimpleNamespace

import pytest

from src.core import abilities, chalice


@pytest.mark.parametrize(
    "family,ability,skill,typ,weapon,expected",
    [
        ("Fire", abilities.Firebolt, False, "Fire", False, 110),
        ("Fire", abilities.Firebolt, False, "Ice", False, 100),
        ("Fire", abilities.DoubleStrike, True, "Physical", True, 100),
        ("Physical", abilities.DoubleStrike, True, "Physical", True, 110),
        ("Physical", abilities.Firebolt, False, "Fire", False, 100),
        ("Divine", abilities.Smite, True, "Holy", False, 110),
        ("Arcane", abilities.MagicMissile, False, "Non-elemental", False, 110),
    ],
)
def test_chalice_context_scoped(family, ability, skill, typ, weapon, expected):
    actor = SimpleNamespace(
        quest_dict={
            "Side": {
                chalice.QUEST: {
                    "Turned In": True,
                    chalice.BLESSING_KEY: family,
                }
            }
        }
    )
    other = SimpleNamespace(quest_dict={})
    assert chalice.boosted_damage(actor, 100, typ, weapon=weapon) == 100
    with chalice.ability_context(actor, ability(), skill=skill):
        assert chalice.boosted_damage(actor, 100, typ, weapon=weapon) == expected
        assert chalice.boosted_damage(other, 100, typ, weapon=weapon) == 100
        assert chalice.boosted_damage(actor, 0, typ, weapon=weapon) == 0
        assert chalice.boosted_damage(actor, -100, typ, weapon=weapon) == -100
    assert chalice.boosted_damage(actor, 100, typ, weapon=weapon) == 100


def test_unsettled_or_unknown_blessing_does_not_activate():
    record = {"Turned In": False, chalice.BLESSING_KEY: "Fire"}
    actor = SimpleNamespace(quest_dict={"Side": {chalice.QUEST: record}})
    assert chalice.selected_family(actor) is None
    record.update({"Turned In": True, chalice.BLESSING_KEY: "unknown"})
    assert chalice.selected_family(actor) is None


def test_real_fireball_cast_uses_blessing_only_for_selected_school():
    from src.core.combat.battle_engine import BattleEngine
    from src.core.map_tiles import CavePath
    from tests.test_data_driven_abilities import TestDataDrivenSpellCast
    from tools.combat_readiness import seeded

    def cast(family, seed):
        with seeded(seed):
            actor, target = TestDataDrivenSpellCast._make_combatants()
            if family:
                actor.quest_dict["Side"][chalice.QUEST] = {
                    "Turned In": True,
                    chalice.BLESSING_KEY: family,
                }
            engine = BattleEngine(actor, target, CavePath(1, 1, 1))
            hp = target.health.current
            engine._cast_spell_with_context(abilities.Fireball(), actor, target)
            return hp - target.health.current

    # The same real cast draws are matched; unrelated blessing is identical.
    for seed in range(10):
        ordinary = cast(None, seed)
        if ordinary > 20:
            assert cast("Ice", seed) == ordinary
            assert cast("Fire", seed) > ordinary
            break
    else:
        pytest.fail("could not obtain a damaging matched Fireball cast")
