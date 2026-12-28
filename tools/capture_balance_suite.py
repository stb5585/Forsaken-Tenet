"""Capture seeded singleton balance evidence from a selected source checkout.

See docs/BALANCE_TOOLING.md for measurement limits and comparison commands.
"""

import argparse
import contextlib
import json
import os
import random
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from unittest.mock import patch


def load_checkout_simulator(root: Path):
    """Import the selected checkout's simulator, including pre-relocation trees."""
    if (root / "tools" / "analytics" / "combat_simulator.py").is_file():
        from tools.analytics import combat_simulator
    elif (root / "src" / "core" / "analytics" / "combat_simulator.py").is_file():
        from src.core.analytics import combat_simulator
    else:
        raise FileNotFoundError(f"No combat simulator in checkout: {root}")
    # Namespace packages can span multiple sys.path entries. Never silently use
    # the invoking checkout's implementation when measuring another revision.
    if not Path(combat_simulator.__file__).resolve().is_relative_to(root.resolve()):
        raise RuntimeError(f"Simulator was not imported from selected checkout: {root}")
    return combat_simulator


def main():
    """Run the selected checkout suite and write compact per-seed JSONL evidence."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument("--output", required=True)
    parser.add_argument("--tier", choices=("base", "first", "second", "all"), required=True)
    parser.add_argument("--race", default="Human")
    parser.add_argument("--runtime-race-rules", action="store_true")
    parser.add_argument("--level", type=int, required=True)
    parser.add_argument("--iters", type=int, default=30)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--classes", nargs="+")
    parser.add_argument("--enemy-classes", nargs="+")
    parser.add_argument(
        "--gear", choices=("class_default", "tiered", "auto_best"), default="tiered"
    )
    parser.add_argument("--meta-loadouts", choices=("on", "off"), default="on")
    parser.add_argument("--progression", choices=("on", "off"), default="on")
    args = parser.parse_args()
    if min(args.level, args.iters) < 1:
        parser.error("--level and --iters must be positive")
    if os.environ.get("PYTHONHASHSEED") != "0":
        parser.error("set PYTHONHASHSEED=0 before starting Python for reproducible runs")
    root = Path(args.root).resolve()
    output = Path(args.output).resolve()
    if output.suffix != ".jsonl":
        parser.error("--output must have a .jsonl suffix")
    if output.exists() or output.with_suffix(".txt").exists():
        parser.error("output already exists; choose a new path")
    output.parent.mkdir(parents=True, exist_ok=True)
    os.chdir(root)
    sys.path.insert(0, str(root))

    from src.core import enemies
    from src.core.combat.battle_engine import BattleEngine
    from src.core.events.event_bus import EventType, get_event_bus
    from tools import run_balance_suite as suite

    for name in args.enemy_classes or []:
        enemy_class = getattr(enemies, name, None)
        if not isinstance(enemy_class, type) or not issubclass(enemy_class, enemies.Enemy):
            parser.error(f"unknown enemy class: {name}")

    combat_simulator = load_checkout_simulator(root)
    BalanceReport = combat_simulator.BalanceReport
    CombatSimulator = combat_simulator.CombatSimulator
    metrics_version = getattr(combat_simulator, "SIMULATION_METRICS_VERSION", 1)
    native_race_rules = getattr(suite, "RUNTIME_RACE_RULES", False)
    patch_race_rules = args.runtime_race_rules and not native_race_rules
    if patch_race_rules:
        legacy_race_check = suite._race_allows_class

        def runtime_race_check(race, class_name):
            # Runtime only gates the first promotion by race. The stock suite still
            # checks obsolete second-promotion lists (which omit these classes).
            lineage = suite._promotion_lineage(class_name)
            if len(lineage) >= 2:
                return legacy_race_check(race, lineage[1])
            return legacy_race_check(race, class_name)

    original_run = CombatSimulator.run_simulations
    original_simulate = CombatSimulator.simulate_battle
    original_start = BattleEngine.start_battle
    rows = []
    started = time.monotonic()
    damage_counter = None

    def observed_start(engine):
        result = original_start(engine)
        counter = damage_counter

        def on_damage(event):
            if event.target is engine.player:
                if event.type == EventType.DAMAGE_DEALT:
                    counter[0] += max(0, event.data.get("damage", 0))
                elif event.data.get("kind") == "damage":
                    counter[0] += max(0, event.data.get("amount", 0))

        get_event_bus().subscribe(EventType.DAMAGE_DEALT, on_damage)
        get_event_bus().subscribe(EventType.STATUS_TICK, on_damage)
        return result

    def observed_simulate(simulator, *positional, **keywords):
        nonlocal damage_counter
        damage_counter = [0]
        result = original_simulate(simulator, *positional, **keywords)
        result.recorded_player_damage = damage_counter[0]
        return result

    def incoming_damage(result):
        return result.total_damage_taken if metrics_version >= 2 else result.recorded_player_damage

    def measure(simulator, player_factory, enemy_factory, iterations, seed):
        index = 0
        class_name = None

        def seeded_player():
            nonlocal index, class_name
            # Legacy composed effects still use stdlib random directly. Give those
            # draws a reproducible per-battle stream alongside the core RNG stream.
            random.seed(seed + index)
            index += 1
            player = player_factory()
            class_name = player.name
            return player

        results = []
        completed_seeds = []
        errors = []
        for battle_index in range(iterations):
            battle_seed = seed + battle_index
            try:
                one = original_run(
                    simulator, seeded_player, enemy_factory, iterations=1, seed=battle_seed
                )
            except RuntimeError as error:
                if str(error) != "Actor cycle has no valid actors.":
                    raise
                errors.append({"seed": battle_seed, "error": str(error)})
                continue
            results.extend(one.results)
            completed_seeds.append(battle_seed)
        report = BalanceReport(total_battles=len(results), results=results)
        # Persist only compact diagnostics; the stock simulator otherwise retains
        # every full action/timeline trace across the whole suite.
        enemy_name = (
            results[0].roster[0] if results and results[0].roster else enemy_factory.__name__
        )
        wins = [r for r in results if r.winner == class_name]
        enemy_actions = Counter(
            action.partition("=")[2]
            for r in results
            for action in r.action_sequence
            if ":enemy:" in action.partition("=")[0]
        )
        row = {
            "class_name": class_name,
            "enemy_name": enemy_name,
            "enemy_factory": enemy_factory.__name__,
            "tier": args.tier,
            "level": args.level,
            "seed": seed,
            "race": args.race,
            "runtime_race_rules": native_race_rules or args.runtime_race_rules,
            "simulation_metrics_version": metrics_version,
            "gear": args.gear,
            "meta_loadouts": args.meta_loadouts,
            "progression": args.progression,
            "attempted_battles": iterations,
            "errors": errors,
            "battles": len(results),
            "wins": len(wins),
            "draws": sum(r.winner == "draw" for r in results),
            "avg_turns": statistics.mean(r.turns for r in results) if results else None,
            "avg_damage_taken": (
                statistics.mean(incoming_damage(r) for r in results) if results else None
            ),
            "avg_player_hp_pct": (
                statistics.mean(
                    100 * r.player_hp_remaining / max(1, r.player_hp_max) for r in results
                )
                if results
                else None
            ),
            "winning_hp_median_pct": (
                statistics.median(
                    100 * r.player_hp_remaining / max(1, r.player_hp_max) for r in wins
                )
                if wins
                else None
            ),
            "avg_consumables": (
                statistics.mean(r.consumables_used for r in results) if results else None
            ),
            "invalid_intents": sum(r.invalid_intents for r in results),
            "max_turns_reached": sum(r.max_turns_reached for r in results),
            "enemy_actions": dict(enemy_actions),
            "results": [
                {
                    "seed": battle_seed,
                    "winner": r.winner,
                    "turns": r.turns,
                    "hp_pct": 100 * r.player_hp_remaining / max(1, r.player_hp_max),
                    "damage_taken": incoming_damage(r),
                    "consumables": r.consumables_used,
                    "invalid_intents": r.invalid_intents,
                    "max_turns": r.max_turns_reached,
                }
                for battle_seed, r in zip(completed_seeds, results)
            ],
        }
        rows.append(row)
        with output.open("a") as handle:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
        simulator.results.clear()
        print(
            f"{class_name} vs {enemy_name}: {len(wins)}/{len(results)} wins, "
            f'{row["avg_turns"]} turns, {len(errors)} errors [{time.monotonic()-started:.1f}s]',
            file=sys.stderr,
            flush=True,
        )
        return report

    def capture(
        simulator, player_factory, enemy_factory=None, iterations=30, *, encounter=None, seed=None
    ):
        if encounter is not None:
            raise ValueError("This experiment measures singleton ordinary encounters")
        if args.enemy_classes is not None:
            # Reuse the stock suite's exact class/progression/equipment builder once
            # per class; substitute the missing singleton opponents at the first row.
            if enemy_factory is not enemies.Goblin:
                return BalanceReport(total_battles=0, results=[])
            report = None
            for name in args.enemy_classes:
                if name == "Mimic":

                    def opponent():
                        return enemies.Mimic(z=2, player_level=args.level)

                    opponent.__name__ = "Mimic"
                else:
                    opponent = getattr(enemies, name)
                report = measure(simulator, player_factory, opponent, iterations, seed)
            return report
        return measure(simulator, player_factory, enemy_factory, iterations, seed)

    random.seed(args.seed)
    output.write_text("")
    sys.argv = [
        "run_balance_suite.py",
        "--tier",
        args.tier,
        "--level",
        str(args.level),
        "--iters",
        str(args.iters),
        "--seed",
        str(args.seed),
        "--race",
        args.race,
    ]
    sys.argv += [
        "--gear",
        args.gear,
        "--meta-loadouts",
        args.meta_loadouts,
        "--progression",
        args.progression,
    ]
    if args.classes:
        sys.argv += ["--classes", *args.classes]
    with contextlib.ExitStack() as stack:
        stack.enter_context(patch.object(CombatSimulator, "run_simulations", capture))
        # Only pre-fix checkouts need the damage-observation adapter.
        if metrics_version < 2:
            stack.enter_context(patch.object(CombatSimulator, "simulate_battle", observed_simulate))
            stack.enter_context(patch.object(BattleEngine, "start_battle", observed_start))
        if patch_race_rules:
            stack.enter_context(patch.object(suite, "_race_allows_class", runtime_race_check))
        text_output = stack.enter_context(output.with_suffix(".txt").open("w"))
        stack.enter_context(contextlib.redirect_stdout(text_output))
        suite.main()
    print(
        f'COMPLETE: {len(rows)} matchups, {sum(r["battles"] for r in rows)} battles, '
        f"{time.monotonic()-started:.1f}s",
        file=sys.stderr,
        flush=True,
    )


if __name__ == "__main__":
    if not __package__:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from tools.development_resources import suite_cli

    raise SystemExit(suite_cli(main))
