"""Run one simulated battle through the real engine and collect metrics."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .simulation_metrics import SimulationMetrics
from .simulation_models import CombatStats, TimelineTurnDiagnostic
from .simulation_outcome import build_battle_stats
from .simulation_policy import select_default_action
from .simulation_scenario import SimulationScenario

if TYPE_CHECKING:
    from collections.abc import Callable

    from src.core.combat import ActionIntent
    from src.core.combat.battle_engine import BattleEngine
    from src.core.randomness import RandomSource


def _select_intent(
    engine: BattleEngine,
    scenario: SimulationScenario,
    turns: int,
    max_turns: int,
    char1_policy: Callable[[BattleEngine], ActionIntent] | None,
    char2_policy: Callable[[BattleEngine], ActionIntent] | None,
) -> tuple[ActionIntent | None, bool, str]:
    """Resolve a forced turn, custom policy, or engine/default action."""
    from src.core.combat import ActionIntent

    forced = engine.get_forced_action()
    if forced:
        if forced.cancelled:
            return None, True, forced.cancel_message
        assert forced.intent is not None
        return forced.intent, True, ""
    if engine.is_player_turn():
        if char1_policy is None:
            action, choice = select_default_action(
                engine,
                char1=scenario.player,
                paired_policy=scenario.paired_policy,
                turns=turns,
                max_turns=max_turns,
            )
            return engine.prepare_intent(action, choice), False, ""
        intent = char1_policy(engine)
        if not isinstance(intent, ActionIntent):
            raise TypeError("char1_policy must return ActionIntent")
        return intent, False, ""
    # Default enemy behavior remains the real AI.
    if char2_policy is not None:
        intent = char2_policy(engine)
        if not isinstance(intent, ActionIntent):
            raise TypeError("char2_policy must return ActionIntent")
        return intent, False, ""
    action, choice = engine.get_enemy_action()
    return engine.prepare_intent(action, choice), False, ""


def run_battle(
    scenario: SimulationScenario,
    max_turns: int,
    *,
    rng: RandomSource,
    char1_policy: Callable[[BattleEngine], ActionIntent] | None,
    char2_policy: Callable[[BattleEngine], ActionIntent] | None,
) -> CombatStats:
    """Run a validated scenario, releasing the analytics observer on all exits."""
    from src.core.events.event_bus import get_event_bus, reset_event_bus

    # Retain the established per-simulation global event-bus reset.
    reset_event_bus()
    event_bus = get_event_bus()
    metrics = SimulationMetrics(scenario.player, scenario.encounter)
    try:
        metrics.subscribe(event_bus)
        engine = scenario.create_engine(rng)
        engine.start_battle()
        turns = 0
        while engine.battle_continues() and turns < max_turns:
            turns += 1
            actor_id = str(getattr(engine, "current_actor_id", None) or "unknown")
            ready_at = float(getattr(engine, "current_readiness", 0.0) or 0.0)
            metrics.record_opportunity(actor_id, ready_at)
            round_number = int(getattr(engine, "round_number", 0) or 0)
            actor_turn_id = int(getattr(engine, "total_started_actor_turns", turns) or turns)
            pre = engine.pre_turn()
            action_label: str | None = None
            action_committed: bool | None = None
            forced_action = False
            if pre.can_act and scenario.before_action(engine):
                hp_before = metrics.health_snapshot()
                intent, forced_action, cancellation = _select_intent(
                    engine, scenario, turns, max_turns, char1_policy, char2_policy
                )
                if intent is None:
                    # The production combat manager displays the engine's
                    # cancelled forced action and forfeits the opportunity.
                    # Submitting a new "Cancelled" intent is correctly
                    # rejected by the engine and prevents the actor cycle
                    # from advancing.
                    action_label = f"{actor_id}=Cancelled"
                    metrics.action_sequence.append(action_label)
                    metrics.record_analytics_text(cancellation)
                else:
                    action_label = metrics.begin_action(actor_id, intent)
                    action_result = engine.execute_intent(intent)
                    action_committed = metrics.complete_action(
                        action_result, action_label, hp_before
                    )
            metrics.record_timeline(
                TimelineTurnDiagnostic(
                    actor_id=actor_id,
                    ready_at=ready_at,
                    round_number=round_number,
                    actor_turn_id=actor_turn_id,
                    can_act=bool(pre.can_act),
                    action=action_label,
                    committed=action_committed,
                    forced=forced_action,
                )
            )
            if scenario.resolve_scripted_threshold(engine):
                break
            companion_text = engine.companion_turn()
            metrics.record_analytics_text(companion_text)
            post = engine.post_turn()
            for message in getattr(post, "messages", []) or []:
                metrics.record_analytics_text(message)
            if scenario.resolve_scripted_post_turn(engine):
                break
            engine.swap_turns()
        return build_battle_stats(scenario, engine, metrics, turns, max_turns)
    finally:
        metrics.unsubscribe(event_bus)
