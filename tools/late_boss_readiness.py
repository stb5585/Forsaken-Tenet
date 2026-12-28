"""Matched late-boss verification on staged rested builds and earned routes."""

from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

from src.core import enemies, map_tiles
from src.core.progression import award_experience, cumulative_experience_for_level
from tools import campaign_progression as campaign
from tools import combat_readiness as readiness
from tools.analytics.readiness_policy import EncounterReviewPolicy, PreparedReviewPolicy
from tools.campaign_endgame import measure
from tools.development_pool import ordered_map
from tools.development_resources import effective_workers, suite_cli
from tools.mid_campaign_readiness import ROUTES, linked_cases

# Predeclared representative itineraries: previous wins, failures, the four
# Golem-key recovery pairs, and a Wizard upstream control.
LATE_CASES = {
    ("Ninja", "expanded", 1337, "patrols"),
    ("Ninja", "expanded-instances", 1337, "patrols-cockatrice"),
    ("Ninja", "expanded-instances", 42, "patrols-cockatrice"),
    ("Templar", "expanded", 42, "patrols"),
    ("Templar", "expanded-instances", 1337, "patrols-cockatrice-jester"),
    ("Beast Master", "expanded-instances", 1337, "patrols-cockatrice-jester"),
    ("Beast Master", "expanded-instances", 42, "patrols-cockatrice-jester"),
    ("Grandmaster of Arms", "expanded", 1337, "patrols"),
    ("Grandmaster of Arms", "expanded", 42, "patrols"),
    ("Grandmaster of Arms", "expanded-instances", 1337, "patrols-cockatrice"),
    ("Wizard", "expanded-instances", 1337, "patrols-cockatrice"),
}
# Eight Liminal arrivals in the checked-in PR 153 22-route receipt.
FINALE_CASE_INDICES = (3, 7, 9, 10, 18, 19, 20, 21)

BENCHMARKS = (
    ("Red Dragon", 60, enemies.RedDragon, map_tiles.RedDragonBossRoom),
    ("Cerberus", 70, enemies.Cerberus, map_tiles.CerberusBossRoom),
)


GUARDIAN_BENCHMARKS = (
    (
        "Triangulus Echo",
        80,
        partial(enemies.GuardianTrialEcho, "Triangulus", "Name"),
        map_tiles.TriangulusGate,
    ),
    (
        "Infinitas Echo",
        80,
        partial(enemies.GuardianTrialEcho, "Infinitas", "Endure"),
        map_tiles.InfinitasGate,
    ),
)


def rested(case):
    route, seed, target, level, factory, room_factory = case
    with readiness.seeded(seed):
        player = campaign.new_player(route[0])
        player.gold += 5000
        for milestone in (10, 20, 25, 30, *range(35, level, 5), level):
            award_experience(
                player, cumulative_experience_for_level(milestone) - player.progression.total_xp
            )
            campaign.advance_build(player, route)
            campaign.spend_spare_combat_points(
                player, route, preferred=("Ice Lance", "Smite", "Piercing Strike", "Cripple")
            )
        setup = readiness.prepare(player, route, [], {}, target)
        pos = next(pos for pos, tile in player.world_dict.items() if isinstance(tile, room_factory))
    rows = []
    for policy in (EncounterReviewPolicy, PreparedReviewPolicy):
        result = readiness.battle(
            player, factory, target, seed, True, policy_factory=policy, room_position=pos
        )
        rows.append(
            {
                "route": "/".join(route),
                "class": player.cls.name,
                "seed": seed,
                "target": target,
                "level": level,
                "policy": policy.__name__,
                "purchase_cost": sum(p["price"] for p in setup["purchases"]),
                "gear": json.dumps(
                    {k: v.name for k, v in player.equipment.items()}, sort_keys=True
                ),
                "won": result["won"] and not result["timeout"],
                "timeout": result["timeout"],
                "invalid": result["invalid_intents"],
                "turns": result["turns"],
                "hp_left": result["hp_left"],
                "mp_left": result["mp_left"],
                "enemy_hp_left": result["enemy_hp_left"],
                "actions": json.dumps(result["last_actions"]),
            }
        )
    return rows


def cases():
    return [
        case
        for preparation in ("review", "prepared")
        for case in linked_cases(preparation)
        if (case[0][-1], case[1], case[2], case[-1]) in LATE_CASES
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--mode", choices=("rested", "guardian-rested", "linked"), required=True)
    parser.add_argument(
        "--finale-subset",
        action="store_true",
        help="Replay the eight prior Liminal arrivals, preserving original receipt IDs",
    )
    args = parser.parse_args()
    if args.finale_subset and args.mode != "linked":
        parser.error("--finale-subset requires linked mode")
    args.output_dir.mkdir(parents=True, exist_ok=False)
    workers = effective_workers(args.workers, args.workers)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        if args.mode in ("rested", "guardian-rested"):
            probes = [
                (route, seed, *benchmark)
                for route in campaign.class_routes()
                if route[-1] in ROUTES
                for seed in (1337, 42)
                for benchmark in (
                    GUARDIAN_BENCHMARKS if args.mode == "guardian-rested" else BENCHMARKS
                )
            ]
            with (args.output_dir / "rested.csv").open("w", newline="") as stream:
                writer = None
                for rows in ordered_map(pool, rested, probes, workers=workers):
                    if writer is None:
                        writer = csv.DictWriter(
                            stream, fieldnames=list(rows[0]), lineterminator="\n"
                        )
                        writer.writeheader()
                    writer.writerows(rows)
                    stream.flush()
                    print(rows[0]["route"], rows[0]["target"], rows[0]["seed"], flush=True)
        else:
            selected = list(enumerate(cases()))
            if args.finale_subset:
                selected = [(i, case) for i, case in selected if i in FINALE_CASE_INDICES]
            for (index, _), row in zip(
                selected,
                ordered_map(pool, measure, (case for _, case in selected), workers=workers),
            ):
                (args.output_dir / f"route-{index:03d}.json").write_text(
                    json.dumps(row, indent=2, default=str)
                )
                print(row["route"], row["seed"], row["preparation"], row["failure"], flush=True)


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
