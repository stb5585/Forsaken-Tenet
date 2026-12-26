"""Tamed companion identity and resource persistence across real roster transitions."""

from types import SimpleNamespace

from src.core import companions, enemies
from src.core.classes import ability_mechanics
from src.core.save_system import PlayerDataSerializer
from tests.test_framework import TestGameState


def tame(player, enemy):
    enemy.health.current = 1
    return ability_mechanics.attempt_tame(player, enemy, rng=SimpleNamespace(random=lambda: 0.0))


def test_injured_and_downed_roster_survives_save_and_switch_until_town():
    player = TestGameState.create_player(class_name="Beast Master", level=70)
    player.change_location(5, 10, 1)
    tame(player, enemies.BattleToad())
    ability_mechanics.rename_tamed_companion(player, "Moss")
    first = player.familiar
    first.health.current = 0
    first.mana.current = 0
    hp_max, mp_max = first.health.max, first.mana.max
    player.tamed_companion["pending_command"] = "Companion Strike"
    first_state = ability_mechanics.snapshot_tamed_companion(player)
    assert first_state["pending_command"] is None

    tame(player, enemies.GiantHornet())
    player.familiar.health.current = 1
    player.familiar.mana.current = 0
    second_max = player.familiar.health.max
    ability_mechanics.activate_tamed_companion(player, 0)
    assert not ability_mechanics.has_living_tamed_companion(player)
    assert player.familiar.health.max == hp_max
    assert player.familiar.mana.max == mp_max
    ability_mechanics.rename_tamed_companion(player, "Moss II")
    player.ensure_tamed_companion()
    assert player.familiar.health.current == 0
    assert (
        ability_mechanics.tamed_companion_special_turn(player, enemies.GiantRat(), hit=True) == ""
    )

    saved = PlayerDataSerializer.serialize(player)
    restored = PlayerDataSerializer.deserialize(saved)
    assert ability_mechanics.snapshot_tamed_companion(restored) == saved["tamed_companion"]
    assert restored.familiar.name.startswith("Moss II")
    assert restored.familiar.health.current == 0
    ability_mechanics.activate_tamed_companion(restored, 1)
    assert restored.familiar.health.current == 1
    assert restored.familiar.health.max == second_max
    ability_mechanics.activate_tamed_companion(restored, 0)
    assert restored.familiar.health.current == 0
    assert restored.familiar.mana.current == 0

    # Calling the generic heal outside town cannot recover a tamed animal.
    assert not restored.in_town()
    restored.town_heal()
    assert restored.familiar.health.current == 0
    old_bond = restored.tamed_companion["bond"]
    # A second real tame of a held species is a bond event, not replacement.
    tame(restored, enemies.BattleToad())
    assert restored.tamed_companion["bond"] > old_bond
    assert restored.familiar.health.current == 0
    assert restored.familiar.name.startswith("Moss II")

    restored.to_town()
    restored.town_heal()
    assert restored.familiar.health.current == restored.familiar.health.max
    assert restored.familiar.mana.current == restored.familiar.mana.max
    assert restored.tamed_companion["bond"] > old_bond
    ability_mechanics.activate_tamed_companion(restored, 1)
    assert restored.familiar.health.current == restored.familiar.health.max
    assert restored.familiar.mana.current == restored.familiar.mana.max


def test_save_snapshot_is_non_mutating_and_legacy_absent_resources_are_full():
    player = TestGameState.create_player(class_name="Ranger", level=30)
    tame(player, enemies.GiantRat())
    player.familiar.health.current = 1
    state = player.tamed_companion
    state["pending_command"] = "Companion Strike"
    saved = PlayerDataSerializer.serialize(player)
    assert player.tamed_companion is state
    assert state["pending_command"] == "Companion Strike"
    assert saved["tamed_companion"]["pending_command"] is None
    assert saved["tamed_companion"]["resources"]["health"]["current"] == 1
    saved["tamed_companion"].pop("resources")
    saved["tamed_companion"]["companions"][0].pop("resources")
    restored = PlayerDataSerializer.deserialize(saved)
    assert restored.familiar.health.current == restored.familiar.health.max


def test_town_rest_and_save_keep_unrelated_warlock_familiar():
    player = TestGameState.create_player(class_name="Warlock", level=30)
    player.familiar = companions.Fairy()
    familiar = player.familiar
    player.to_town()
    player.town_heal()
    assert player.familiar is familiar
    restored = PlayerDataSerializer.deserialize(PlayerDataSerializer.serialize(player))
    assert isinstance(restored.familiar, companions.Fairy)


def test_releasing_selected_animal_cannot_revive_another_held_animal():
    player = TestGameState.create_player(class_name="Ranger", level=30)
    tame(player, enemies.BattleToad())
    player.familiar.health.current = 0
    tame(player, enemies.GiantHornet())
    message = ability_mechanics.release_tamed_companion(player)
    assert "returns to the wild" in message
    assert player.tamed_companion["enemy_class"] == "BattleToad"
    assert player.familiar.health.current == 0
    assert not ability_mechanics.has_living_tamed_companion(player)


def test_real_save_slot_round_trip_retains_downed_animal_and_identity(tmp_path, monkeypatch):
    from src.core.save_system import SaveManager

    monkeypatch.setattr(SaveManager, "SAVE_DIR", str(tmp_path / "saves"))
    monkeypatch.setattr(SaveManager, "TMP_DIR", str(tmp_path / "tmp"))
    monkeypatch.setattr(SaveManager, "last_load_result", SaveManager.last_load_result)
    player = TestGameState.create_player(class_name="Beast Master", level=70)
    player.change_location(5, 10, 1)
    tame(player, enemies.BattleToad())
    ability_mechanics.rename_tamed_companion(player, "Lily")
    player.familiar.health.current = 0
    player.familiar.mana.current = 2
    expected = ability_mechanics.snapshot_tamed_companion(player, clear_pending=True)

    assert SaveManager.save_player(player, "companion.save")
    loaded = SaveManager.load_player("companion.save")
    assert loaded is not None
    assert not loaded.in_town()
    assert loaded.familiar.health.current == 0
    assert loaded.familiar.mana.current == 2
    assert ability_mechanics.snapshot_tamed_companion(loaded, clear_pending=True) == expected
    loaded.to_town()
    loaded.town_heal()
    assert loaded.familiar.health.current == loaded.familiar.health.max
    assert loaded.familiar.name.startswith("Lily")
