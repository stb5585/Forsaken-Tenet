"""Matched intended-tier counterfactuals, never modifying the runtime catalog."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from src.core import enemies
from src.core.progression import award_experience, cumulative_experience_for_level
from tools import campaign_progression as campaign
from tools import combat_readiness as readiness
from tools.analytics.readiness_policy import EncounterReviewPolicy, ReadinessPolicy
from tools.development_resources import effective_workers, suite_cli
from tools.opening_floor_readiness import INTENDED_CASES

VARIANTS = {
    "Minotaur": ("historical-policy", "review"),
    "Barghest": ("old-form-ai", "review", "endurance"),
    "Pseudodragon": ("review", "single-toss", "single-toss-claw"),
    "Nightmare": (
        "review",
        "bounded-control",
        "bounded-pressure",
        "staged-build",
        "staged-pressure",
        "staged-grounded",
        "phases",
        "staged-phases",
    ),
}


def configure(enemy, variant):
    """Apply hypothetical, encounter-local changes to one isolated combatant."""
    if enemy.name == "Pseudodragon" and variant == "review":
        enemy.single_use_abilities.discard("Gold Toss")
    if enemy.name == "Nightmare" and variant not in ("phases", "staged-phases"):
        enemy.use_flight_phases = False
    if enemy.name == "Barghest" and variant in ("old-form-ai", "review"):
        enemy.health.max = enemy.health.current = 153
    if variant == "old-form-ai":
        enemy.use_form_action_stack = False
    elif variant == "endurance":
        enemy.health.max = enemy.health.current = 285
    elif variant in ("single-toss", "single-toss-claw"):
        enemy.single_use_abilities.add("Gold Toss")
        if variant == "single-toss-claw":
            enemy.equipment["OffHand"].damage = 14
    elif variant in ("bounded-control", "bounded-pressure"):
        enemy.single_use_abilities.update({"Sleep", "Nightmare Fuel"})
        if variant == "bounded-pressure":
            enemy.combat.attack = 42
            enemy.equipment["OffHand"].damage = 13
    elif variant == "staged-pressure":
        enemy.combat.attack = 42
        enemy.equipment["OffHand"].damage = 13
    elif variant == "staged-grounded":
        # Permanently grounded is an upper-bound sensitivity control, NOT a
        # proposed phase implementation or a change to the actual encounter.
        enemy.flying = False


def measure(case):
    route, level, gold, name, seed, variant = case
    with readiness.seeded(seed):
        player = campaign.new_player(route[0])
        player.gold += gold
        if variant.startswith("staged-"):
            # Model acquisition before promotion, rather than jumping from
            # level one directly into a promoted tree. No extra XP/points.
            for milestone in (10, 20, 25, level):
                award_experience(
                    player,
                    cumulative_experience_for_level(milestone) - player.progression.total_xp,
                )
                campaign.advance_build(player, route)
                campaign.spend_spare_combat_points(
                    player, route, preferred=("Ice Lance", "Smite", "Piercing Strike", "Cripple")
                )
        else:
            award_experience(player, cumulative_experience_for_level(level))
            campaign.advance_build(player, route)
        readiness.prepare(player, route, [], {}, name)
        row = readiness.battle(
            player,
            getattr(enemies, name),
            name,
            seed,
            True,
            policy_factory=(
                ReadinessPolicy if variant == "historical-policy" else EncounterReviewPolicy
            ),
            configure_enemy=lambda enemy: configure(enemy, variant),
        )
    actions = [action.split("=", 1) for action in row.pop("last_actions")]
    return {
        "enemy": name,
        "route": route[-1],
        "class_name": player.cls.name,
        "seed": seed,
        "variant": variant,
        "level": level,
        "additional_gold": gold,
        "hp_max": player.health.max,
        "won": row["won"],
        "turns": row["turns"],
        "hp_left": row["hp_left"],
        "enemy_hp_left": row["enemy_hp_left"],
        "enemy_hp_max": row["enemy_hp_max"],
        "timeout": row["timeout"],
        "invalid_intents": row["invalid_intents"],
        "consumables": row["consumables_used"],
        "player_actions_tail": json.dumps(
            Counter(intent for actor, intent in actions if actor == "player"), sort_keys=True
        ),
        "enemy_actions_tail": json.dumps(
            Counter(intent for actor, intent in actions if actor != "player"), sort_keys=True
        ),
        "statuses": json.dumps(row["statuses"], sort_keys=True),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--route", action="append")
    parser.add_argument(
        "--variant", action="append", choices=sorted({v for vs in VARIANTS.values() for v in vs})
    )
    args = parser.parse_args()
    cases = [
        (route, level, gold, name, seed, variant)
        for level, gold, names in INTENDED_CASES
        for name in names
        for route in campaign.class_routes()
        if not args.route or route[-1] in args.route
        for seed in (42, 1337)
        for variant in VARIANTS[name]
        if not args.variant or variant in args.variant
    ]
    with ProcessPoolExecutor(max_workers=effective_workers(args.workers, len(cases))) as executor:
        rows = list(executor.map(measure, cases))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for name, variants in VARIANTS.items():
        for variant in variants:
            group = [r for r in rows if r["enemy"] == name and r["variant"] == variant]
            if group:
                print(f"{name} {variant}: {sum(r['won'] for r in group)}/{len(group)} wins")


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
