"""Compare structured combat logging and copied diagnostics in isolated fixtures."""

from __future__ import annotations

import argparse
import gc
import json
import os
import random
import tracemalloc
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools.profile_gameplay_memory import process_memory


def long_fight(turns: int, seed: int, log_events: bool) -> dict:
    """Run actual engine turns with durable combatants and measure one battle's log."""
    from src.core.combat.battle_logger import BattleLogger
    from src.core.enemies import GiantRat
    from src.core.randomness import using_random_source
    from tests.test_framework import TestGameState
    from tools.analytics.simulation_runner import run_battle
    from tools.analytics.simulation_scenario import SimulationScenario

    class MeasuredScenario(SimulationScenario):
        def create_engine(self, rng):
            engine = super().create_engine(rng)
            observed_loggers.append(engine.logger)
            return engine

    def attack(engine):
        return engine.prepare_intent("Attack")

    observed_loggers = []
    random.seed(seed)
    with using_random_source(random.Random(seed)):
        player = TestGameState.create_player()
        player.health.max = player.health.current = 1_000_000
        enemy = GiantRat()
        enemy.health.max = enemy.health.current = 1_000_000
        scenario = MeasuredScenario.create(player, enemy, None, include_flee=False)
    gc.collect()
    tracemalloc.start()
    try:
        log_event = BattleLogger.log_event if log_events else lambda *args, **kwargs: None
        with patch.object(BattleLogger, "log_event", log_event):
            result = run_battle(
                scenario, turns, rng=random.Random(seed), char1_policy=attack, char2_policy=attack
            )
        logger = observed_loggers[0]
        gc.collect()
        retained, peak = tracemalloc.get_traced_memory()
        report = {
            "turns": result.turns,
            "timeout": result.max_turns_reached,
            "actions": len(result.action_sequence),
            "invalid_intents": result.invalid_intents,
            "player_hp": result.player_hp_remaining,
            "enemy_hp": sum(result.enemy_hp_remaining.values()),
            "events": len(logger.events),
            "python_retained_bytes": retained,
            "python_peak_bytes": peak,
            **process_memory(),
        }
        if log_events:
            with TemporaryDirectory(prefix="tenet-battle-log-profile-") as directory:
                tracemalloc.reset_peak()
                before = tracemalloc.get_traced_memory()[0]
                file = logger.export_json_file(Path(directory) / "battle.json")
                report["export_bytes"] = file.stat().st_size
                report["export_python_peak_increment_bytes"] = (
                    tracemalloc.get_traced_memory()[1] - before
                )
        return report
    finally:
        tracemalloc.stop()


def replay_diagnostics(enabled: bool, seed: int) -> dict:
    """Measure the staged finale probe with or without original copied replay logic."""
    from tools.campaign_endgame_benchmarks import measure

    report = measure((("Mage", "Sorcerer", "Wizard"), seed, "Vesperion", 80), diagnostics=enabled)
    return {
        key: report[key] for key in ("target", "level", "turns", "won", "invalid", "hp_left")
    } | {"copied_replays": len(report.get("diagnostic_replays", ())), **process_memory()}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workload", choices=("long-fight", "copied-diagnostics"), required=True)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--turns", type=int, default=200)
    parser.add_argument("--omit-events", action="store_true")
    parser.add_argument("--diagnostics", action="store_true")
    args = parser.parse_args(argv)
    if not 1 <= args.turns <= 1000:
        parser.error("--turns must be between 1 and 1000")
    with TemporaryDirectory(prefix="tenet-combat-profile-") as data:
        with patch.dict(
            os.environ,
            SDL_VIDEODRIVER="dummy",
            SDL_AUDIODRIVER="dummy",
            FORSAKEN_TENET_DATA_DIR=data,
            PYGAME_HIDE_SUPPORT_PROMPT="1",
        ):
            if args.workload == "long-fight":
                result = long_fight(args.turns, args.seed, not args.omit_events)
            else:
                result = replay_diagnostics(args.diagnostics, args.seed)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
