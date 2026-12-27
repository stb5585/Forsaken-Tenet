"""Finalize the existing battle outcome and assemble a statistics record."""

from __future__ import annotations

from collections import Counter
from typing import TYPE_CHECKING

from .simulation_models import CombatStats

if TYPE_CHECKING:
    from src.core.combat.battle_engine import BattleEngine

    from .simulation_metrics import SimulationMetrics
    from .simulation_scenario import SimulationScenario


def _combat_level(ch: object) -> int:
    try:
        lvl = getattr(ch, "level", 1)
    except (AttributeError, RuntimeError, TypeError):
        return 1
    try:
        nested_level = getattr(lvl, "level")
    except AttributeError:
        nested_level = None
    except (RuntimeError, TypeError):
        return 1
    else:
        try:
            return int(nested_level)
        except (TypeError, ValueError):
            return 1
    try:
        return int(lvl)
    except (TypeError, ValueError):
        return 1


def build_battle_stats(
    scenario: SimulationScenario,
    engine: BattleEngine,
    metrics: SimulationMetrics,
    turns: int,
    max_turns: int,
) -> CombatStats:
    """Settle terminal battles and capture final analytics without tuning rules."""
    char1 = scenario.player
    encounter = scenario.encounter
    primary_enemy = scenario.primary_enemy
    # Capture winner/loser and HP before optional settlement, as in the original simulator.
    living_enemies = [member.enemy for member in encounter.living_members]
    roster_name = " / ".join(member.display_label for member in encounter.members)
    transition = scenario.is_non_victory_transition()
    if transition:
        winner = loser = "transition"
        winner_obj = char1
        loser_obj = primary_enemy
    elif turns >= max_turns and char1.is_alive() and living_enemies:
        winner = "draw"
        loser = "draw"
        winner_obj = char1
        loser_obj = primary_enemy
    elif not char1.is_alive() and not living_enemies:
        winner = "draw"
        loser = "draw"
        winner_obj = char1
        loser_obj = primary_enemy
    elif char1.is_alive():
        winner = char1.name
        loser = roster_name
        winner_obj = char1
        loser_obj = primary_enemy
    else:
        winner = roster_name
        loser = char1.name
        winner_obj = primary_enemy
        loser_obj = char1

    winner_class = (
        winner_obj.cls.name if hasattr(winner_obj, "cls") and winner_obj.cls else "Unknown"
    )
    loser_class = loser_obj.cls.name if hasattr(loser_obj, "cls") and loser_obj.cls else "Unknown"
    winner_hp = max(0, winner_obj.health.current)
    winner_max = winner_obj.health.max
    # Defeat settlement restores the hostile and clears player resources.
    # Record the combat boundary before any of these post-battle mutations.
    enemy_hp = {
        member.combatant_id: max(0, int(member.enemy.health.current))
        for member in encounter.members
    }
    player_hp = max(0, int(char1.health.current))
    player_mana = max(0, int(char1.mana.current))
    player_max = max(1, int(char1.health.max))
    outcome = None
    if transition or turns < max_turns or not char1.is_alive() or not living_enemies:
        outcome = scenario.settle_battle(engine)
    settlements = tuple(getattr(outcome, "member_settlements", ()) or ())

    return CombatStats(
        winner=winner,
        loser=loser,
        winner_class=winner_class,
        loser_class=loser_class,
        winner_level=_combat_level(winner_obj),
        loser_level=_combat_level(loser_obj),
        turns=turns,
        winner_hp_remaining=winner_hp,
        winner_hp_max=winner_max,
        total_damage_dealt=sum(metrics.damage_by_actor.values()),
        total_damage_taken=metrics.total_damage_taken,
        abilities_used=dict(metrics.abilities_used),
        status_effects_applied=dict(metrics.status_applied),
        class_kit_events=dict(metrics.class_kit_events),
        action_economy_events=dict(metrics.action_economy_events),
        critical_hits=metrics.crits,
        misses=metrics.misses,
        rounds=int(getattr(engine, "round_number", 0) or 0),
        actor_turns=int(getattr(engine, "total_started_actor_turns", turns) or turns),
        roster=tuple(member.display_label for member in encounter.members),
        enemy_hp_remaining=enemy_hp,
        player_mana_remaining=player_mana,
        player_hp_remaining=player_hp,
        player_hp_max=player_max,
        resolutions=tuple(
            member.resolution.value if member.resolution else None for member in encounter.members
        ),
        consumables_used=metrics.consumables_used,
        damage_by_combatant=dict(metrics.damage_by_combatant),
        reward_experience=int(getattr(outcome, "total_experience", 0) or 0),
        reward_gold=sum(int(getattr(settlement, "gold", 0) or 0) for settlement in settlements),
        action_sequence=tuple(metrics.action_sequence[-80:]),
        repeated_non_progress_actions=metrics.repeated_non_progress_actions,
        max_non_progress_streak=metrics.max_non_progress_streak,
        invalid_intents=metrics.invalid_intents,
        max_turns_reached=(
            not transition and turns >= max_turns and char1.is_alive() and bool(living_enemies)
        ),
        timeline_trace=tuple(metrics.timeline_trace[-80:]),
        final_readiness={
            actor_id: float(ready_at)
            for actor_id, ready_at in sorted(
                getattr(getattr(engine, "_actor_cycle", None), "readiness", {}).items()
            )
        },
        readiness_is_monotonic=metrics.readiness_is_monotonic,
        max_consecutive_actor_turns=metrics.max_consecutive_actor_turns,
        action_counts=dict(Counter(metrics.action_sequence)),
        damage_by_source=dict(metrics.damage_by_actor),
        healing_by_side=dict(metrics.healing_by_side),
        blocked_damage_by_side=dict(metrics.blocked_damage_by_side),
        status_events=dict(metrics.status_events),
    )
