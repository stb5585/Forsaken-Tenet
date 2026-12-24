#!/usr/bin/env python3
"""Focused combat-result contract coverage."""

from __future__ import annotations

from src.core.combat.combat_result import CombatResult, CombatResultGroup
from tests.test_framework import TestGameState


def test_combat_result_to_dict_uses_character_names():
    actor = TestGameState.create_player(name="Hero", class_name="Warrior", race_name="Human")
    target = TestGameState.create_player(name="Target", class_name="Warrior", race_name="Human")
    result = CombatResult(action="Attack", actor=actor, target=target, damage=7, message="Hit.")

    payload = result.to_dict()

    assert payload["actor"] == "Hero"
    assert payload["target"] == "Target"
    assert payload["damage"] == 7
    assert payload["message"] == "Hit."


def test_combat_result_to_dict_snapshots_mutable_fields():
    result = CombatResult(action="Cast Spell")
    result.effects_applied["Status"].append("Poison")
    result.extra["rolls"] = [4]

    payload = result.to_dict()
    payload["effects_applied"]["Status"].append("Sleep")
    payload["extra"]["rolls"].append(8)

    assert result.effects_applied["Status"] == ["Poison"]
    assert result.extra["rolls"] == [4]


def test_combat_result_defaults_are_independent():
    first = CombatResult(action="Attack")
    second = CombatResult(action="Attack")

    first.effects_applied["Physical"].append("Prone")
    first.extra["note"] = "first"

    assert second.effects_applied["Physical"] == []
    assert "note" not in second.extra


def test_combat_result_group_to_dict_preserves_order():
    group = CombatResultGroup()
    group.add(CombatResult(action="Attack", damage=3))
    group.add(CombatResult(action="Heal", healing=5))

    payload = group.to_dict()

    assert [entry["action"] for entry in payload] == ["Attack", "Heal"]
    assert payload[0]["damage"] == 3
    assert payload[1]["healing"] == 5


def test_result_snapshot_preserves_combatants_and_copies_nested_payloads():
    class UncopyableWorld:
        def __deepcopy__(self, memo):
            raise AssertionError("Combat snapshots must not copy the world")

    actor = TestGameState.create_player(name="Hero", class_name="Warrior", race_name="Human")
    target = TestGameState.create_player(name="Target", class_name="Warrior", race_name="Human")
    actor.snapshot_test_world = UncopyableWorld()
    target.snapshot_test_world = UncopyableWorld()
    result = CombatResult(
        action="Attack",
        actor=actor,
        target=target,
        actor_id="player",
        target_id="enemy-a",
        hit=True,
        damage=7,
        message="Target takes damage.",
    )
    nested = {"rolls": [4]}
    result.effects_applied["Status"].append(nested)
    result.extra["details"] = nested

    snapshot = result.snapshot()

    assert snapshot is not result
    assert snapshot.actor is actor
    assert snapshot.target is target
    assert snapshot.actor_id == "player"
    assert snapshot.target_id == "enemy-a"
    assert snapshot.hit is True
    assert snapshot.damage == 7
    assert snapshot.effects_applied["Status"][0] is snapshot.extra["details"]
    snapshot.extra["details"]["rolls"].append(8)
    assert nested["rolls"] == [4]
    nested["rolls"].append(9)
    assert snapshot.extra["details"]["rolls"] == [4, 8]

    snapshot.redact_target_identity()
    assert snapshot.target is None
    assert snapshot.target_id == "enemy-a"
    assert result.target is target
    assert result.message == "Target takes damage."
    assert "identity_redacted" not in result.extra


def test_result_snapshot_handles_missing_and_shared_combatants():
    empty = CombatResult(action="Wait")
    assert empty.snapshot() == empty
    actor = TestGameState.create_player(name="Hero", class_name="Warrior", race_name="Human")
    result = CombatResult(action="Heal", actor=actor, target=actor)
    snapshot = result.snapshot()
    assert snapshot.actor is snapshot.target is actor
