"""Public façade for seeded combat simulation and balance reporting."""

from __future__ import annotations

import random as stdlib_random
from typing import TYPE_CHECKING

from src.core.randomness import RandomSource, using_random_source

from .balance_report import BalanceReport as BalanceReport
from .simulation_models import CombatStats as CombatStats
from .simulation_models import TimelineTurnDiagnostic as TimelineTurnDiagnostic
from .simulation_outcome import _combat_level as _combat_level
from .simulation_runner import run_battle
from .simulation_scenario import SimulationScenario, fresh_battle_input

if TYPE_CHECKING:
    from collections.abc import Callable

    from src.core.character import Character
    from src.core.player import Player

# Capture adapters use this to distinguish corrected metrics from historical checkouts.
SIMULATION_METRICS_VERSION = 2


class CombatSimulator:
    """
    Simulates combat encounters for balance testing.

    This is a simplified simulator that doesn't require the full game infrastructure.
    """

    def __init__(self):
        self.results: list[CombatStats] = []

    def simulate_battle(
        self,
        char1: Player,
        char2: Character | None = None,
        max_turns: int = 200,
        *,
        encounter=None,
        seed: int | None = None,
        rng: RandomSource | None = None,
        char1_policy: Callable | None = None,
        char2_policy: Callable | None = None,
        include_flee: bool = False,
    ) -> CombatStats:
        """Simulate a battle with an isolated deterministic random source."""
        if seed is not None and rng is not None:
            raise ValueError("seed and rng are mutually exclusive")
        source = rng or stdlib_random.Random(seed)
        with using_random_source(source):
            return self._simulate_battle(
                char1,
                char2,
                max_turns,
                encounter=encounter,
                rng=source,
                char1_policy=char1_policy,
                char2_policy=char2_policy,
                include_flee=include_flee,
            )

    def _simulate_battle(
        self,
        char1: Player,
        char2: Character | None = None,
        max_turns: int = 200,
        *,
        encounter=None,
        rng: RandomSource,
        char1_policy: Callable | None = None,
        char2_policy: Callable | None = None,
        include_flee: bool = False,
    ) -> CombatStats:
        """
        Simulate a single battle using the real BattleEngine.

        Args:
            char1: Player-side combatant (BattleEngine expects a Player)
            char2: Legacy singleton enemy-side combatant.
            encounter: Optional runtime hostile roster.
            max_turns: Maximum turns before declaring a draw
            rng: Context-local random source used for every gameplay draw.
            char1_policy: Optional policy(engine) -> ActionIntent.
            char2_policy: Optional policy(engine) -> ActionIntent.
            include_flee: If True, allow Flee to be selected by policies

        Returns:
            Combat statistics from the battle
        """

        scenario = SimulationScenario.create(char1, char2, encounter, include_flee=include_flee)
        return run_battle(
            scenario,
            max_turns,
            rng=rng,
            char1_policy=char1_policy,
            char2_policy=char2_policy,
        )

    def run_simulations(
        self,
        char1: Player | Callable[[], Player],
        char2: Character | Callable[[], Character] | None = None,
        iterations: int = 1000,
        *,
        encounter=None,
        seed: int | None = None,
    ) -> BalanceReport:
        """
        Run multiple simulations between two characters.

        Args:
            char1: First combatant
            char2: Legacy singleton combatant or factory.
            encounter: Encounter instance or zero-argument factory.
            iterations: Number of battles to simulate

        Returns:
            Balance report with aggregated statistics
        """
        results = []
        if (char2 is None) == (encounter is None):
            raise ValueError("Supply exactly one of char2 or encounter.")

        base_seed = seed if seed is not None else None
        for i in range(iterations):
            sim_seed = None if base_seed is None else (base_seed + i)
            source = stdlib_random.Random(sim_seed)
            with using_random_source(source):
                c1 = fresh_battle_input(char1)

                if char2 is not None:
                    c2 = fresh_battle_input(char2)
                    runtime_encounter = None
                else:
                    c2 = None
                    runtime_encounter = fresh_battle_input(encounter)

                if c2 is not None:
                    result = self.simulate_battle(c1, c2, rng=source)
                else:
                    result = self.simulate_battle(c1, encounter=runtime_encounter, rng=source)
            results.append(result)

        self.results.extend(results)

        return BalanceReport(total_battles=iterations, results=results)


def remaining_improvement_tuning_report() -> dict[str, object]:
    """Return the bounded simulation targets for deferred roadmap tuning."""
    return {
        "footpad": {
            "status": "measure_before_tuning",
            "levels": [1, 5, 10],
            "matchups": ["Warrior", "Rogue", "Mage", "Cleric"],
            "metrics": ["win_rate", "average_turns", "damage_taken", "close_fight_rate"],
        },
        "ordinary_drops": {
            "status": "measure_before_tuning",
            "luck_profiles": ["low", "average", "high"],
            "iterations_per_profile": 500,
            "excluded_drop_sources": ["quest", "special", "boss"],
            "metrics": ["drop_rate", "items_per_kill", "gold_value_per_kill"],
        },
        "multi_strike_accuracy": {
            "status": "measure_before_tuning",
            "strike_counts": [2, 3, 4],
            "metrics": ["hits_per_use", "damage_per_use", "miss_streak_rate"],
            "candidate_change": "per_strike_accuracy_falloff",
        },
        "enfeeble": {
            "status": "measure_before_tuning",
            "metrics": ["land_rate", "debuff_amount", "duration", "enemy_damage_delta"],
        },
        "poison_consistency": {
            "status": "measure_before_tuning",
            "sources": ["Poison Dart", "Poison Breath", "Poison Strike", "Hex"],
            "metrics": [
                "application_rate",
                "duration",
                "tick_damage",
                "resist_outcome",
                "immunity_outcome",
            ],
        },
    }


def quick_balance_test(class_name: str, level: int = 10) -> BalanceReport:
    """
    Quick helper function to test a class against all other classes.

    Args:
        class_name: Name of the class to test
        level: Level to test at

    Returns:
        Balance report
    """
    # Character factory wiring for full class-vs-class simulations is still
    # future work; return a real empty report so callers can handle the helper
    # consistently while that broader feature is deferred.
    return BalanceReport(total_battles=0, results=[])
