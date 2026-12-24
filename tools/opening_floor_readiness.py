"""Rested opening-floor combat diagnostics, separate from linked campaign runs.

The fixture assigns explicit XP and additional gold, then uses the real
character builder, ability tree, shops and battle engine. It is not proof
that a fresh character can earn that budget or reach a boss continuously.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from src.core import enemies
from src.core.progression import award_experience, cumulative_experience_for_level
from tools import campaign_progression as campaign
from tools import combat_readiness as readiness
from tools.analytics.combat_simulator import CombatSimulator
from tools.analytics.readiness_policy import ReadinessPolicy

# Level, additional (not earned) gold, and independent opponents.
CASES = (
    (1, 0, ("Scarecrow",)),
    (3, 300, ("Scarecrow", "BattleToad", "TwistedDwarf", "Minotaur")),
    (5, 600, ("BattleToad", "TwistedDwarf", "Minotaur")),
    (6, 1200, ("Minotaur", "Barghest")),
    (8, 1500, ("Barghest",)),
)


# Owner-readiness benchmarks. Explicitly assigned budgets, not campaign income.
INTENDED_CASES = (
    (10, 600, ("Minotaur",)),
    (20, 1500, ("Barghest",)),
    (25, 3000, ("Pseudodragon",)),
    (30, 3000, ("Nightmare",)),
)
CSV_FIELDS = (
    "route",
    "level",
    "seed",
    "enemy",
    "additional_gold",
    "won",
    "hp_left",
    "hp_max",
    "enemy_hp_left",
    "turns",
    "timeout",
    "invalid_intents",
)


def measure(route, level, additional_gold, name, seed, *, empowered=False):
    with readiness.seeded(seed):
        player = campaign.new_player(route[0])
        player.gold += additional_gold
        award_experience(player, cumulative_experience_for_level(level))
        campaign.advance_build(player, route)
        readiness.prepare(player, route, [], {}, name)
        player.health.current = player.health.max
        player.mana.current = player.mana.max
        factory = getattr(enemies, name)
        if name in ("Minotaur", "Barghest", "Nightmare"):
            row = readiness.battle(player, factory, name, seed, True)
        else:
            enemy = factory()
            if empowered:
                enemy.empower_danger()
            result = CombatSimulator().simulate_battle(
                player, enemy, seed=seed, char1_policy=ReadinessPolicy()
            )
            row = {
                "won": result.winner == player.name,
                "hp_left": result.player_hp_remaining,
                "enemy_hp_left": sum(result.enemy_hp_remaining.values()),
                "enemy_hp_max": enemy.health.max,
                "damage_taken": result.total_damage_taken,
                "last_actions": list(result.action_sequence),
                "turns": result.turns,
                "timeout": result.max_turns_reached,
                "invalid_intents": result.invalid_intents,
                "consumables_used": result.consumables_used,
            }
    return dict(
        row,
        route=route[-1],
        level=level,
        seed=seed,
        enemy=name,
        hp_max=player.health.max,
        gold=player.gold,
        additional_gold=additional_gold,
        empowered=empowered,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", choices=("opening", "intended"), default="opening")
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    intended = args.profile == "intended"
    rows = [
        measure(route, level, additional_gold, name, seed)
        for route in campaign.class_routes()
        if intended or route[-1] in readiness.ROUTES
        for level, additional_gold, names in (INTENDED_CASES if intended else CASES)
        for seed in (42, 1337)
        for name in names
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    if args.csv:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=CSV_FIELDS, extrasaction="ignore", lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)
    for level, name in sorted({(row["level"], row["enemy"]) for row in rows}):
        group = [row for row in rows if row["level"] == level and row["enemy"] == name]
        print(f"Level {level}: {name}: {sum(row['won'] for row in group)}/{len(group)} wins")


if __name__ == "__main__":
    main()
