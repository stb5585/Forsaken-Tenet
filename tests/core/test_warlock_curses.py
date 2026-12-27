"""Regression coverage for persistent Warlock curses and familiar growth."""

from src.core import abilities, enemies, items
from src.core import persistent_afflictions as afflictions
from src.core.companions import Fairy
from tests.test_framework import TestGameState


def _player(class_name="Warlock"):
    return TestGameState.create_player(class_name=class_name, race_name="Human")


def test_curses_persist_through_combat_cleanup_and_expel_together():
    player = _player()
    abilities.CurseUmbra().cast(player, player)
    abilities.CurseFrailty().cast(player, player)

    player.effects(end=True)

    assert afflictions.has_curse(player, "Umbra")
    assert player.check_mod("resist", typ="Shadow") < 0
    assert abilities.ExpelCurse().cast(player, player).startswith("The curses")
    assert not afflictions.has_curse(player, "Umbra")
    assert not afflictions.has_curse(player, "Frailty")


def test_water_bladders_hold_ten_sips_and_delay_polydipsia():
    player = _player()
    player.health.current = player.health.max // 2
    afflictions.apply_curse(player, "Polydipsia")
    bladder = items.WaterBladder()

    message = bladder.use(player)

    assert "recovers" in message
    assert bladder.charges == 9
    assert "holds" in afflictions.polydipsia_tick(player)
    assert afflictions.ensure_curses(player)["Polydipsia"]["turns"] == 0


def test_fairy_third_growth_gains_expel_curse():
    fairy = Fairy()
    fairy.level.pro_level = 2

    message = fairy.level_up()

    assert "Expel Curse" in message
    assert "Expel Curse" in fairy.spellbook["Spells"]


def test_necromancer_uses_polydipsia_without_mana_shield():
    enemy = enemies.Necromancer()

    assert "Curse of Polydipsia" in enemy.spellbook["Spells"]
    assert "Inflate Health" not in enemy.spellbook["Spells"]
    assert "Mana Shield" not in enemy.spellbook["Skills"]


def test_polydipsia_incapacitation_cannot_refresh_stun_or_bypass_recovery():
    from types import SimpleNamespace

    from tests.test_framework import TestGameState

    player = TestGameState.create_player()
    afflictions.apply_curse(player, "Polydipsia")
    afflictions.ensure_curses(player)["Polydipsia"]["turns"] = 30
    assert player.apply_stun(2, source="Earlier stun") is True
    afflictions.polydipsia_tick(player, rng=SimpleNamespace(random=lambda: 1.0))
    assert player.status_effects["Stun"].duration == 2
    player.status_effects["Stun"].active = False
    player.status_effects["Stun"].extra = 1
    message = afflictions.polydipsia_tick(player, rng=SimpleNamespace(random=lambda: 1.0))
    assert player.status_effects["Stun"].active is False
    assert "struggles" in message


def test_polydipsia_exploration_clock_save_load_and_church_cure():
    import json

    from src.core.save_system.player import PlayerDataSerializer
    from src.core.town_services import cure_church_curses

    player = _player()
    player.change_location(1, 1, 1)
    afflictions.apply_curse(player, "Polydipsia")
    player.record_step(9)
    player = PlayerDataSerializer.deserialize(
        json.loads(json.dumps(PlayerDataSerializer.serialize(player))), skip_tiles=True
    )
    entry = afflictions.ensure_curses(player)["Polydipsia"]
    assert entry["exploration_steps"] == 9
    player.record_step(1)
    assert entry["turns"] == 1 and entry["exploration_steps"] == 0
    player.record_step(8)
    assert "requires" in cure_church_curses(player)
    assert afflictions.has_curse(player, "Polydipsia")
    player.to_town()
    player.town_heal()
    assert afflictions.has_curse(player, "Polydipsia")
    gold = player.gold
    assert "expelled" in cure_church_curses(player)
    assert player.gold == gold
    afflictions.apply_curse(player, "Polydipsia")
    player.record_step(2)
    assert afflictions.ensure_curses(player)["Polydipsia"]["turns"] == 0


def test_polydipsia_legacy_clock_and_water_hold_roundtrip():
    import json

    from src.core.save_system.player import PlayerDataSerializer

    player = _player()
    player.persistent_curses = {"Polydipsia": {"active": True, "turns": 20}}
    bladder = items.WaterBladder()
    bladder.use(player)
    player.record_step(9)
    player = PlayerDataSerializer.deserialize(
        json.loads(json.dumps(PlayerDataSerializer.serialize(player))), skip_tiles=True
    )
    player.record_step(1)
    entry = afflictions.ensure_curses(player)["Polydipsia"]
    assert entry["turns"] == 20
    assert "held_turns" not in entry
    player.record_step(10)
    assert entry["turns"] == 21
    entry["turns"] = 40
    player.record_step(10)
    assert not player.is_alive()
