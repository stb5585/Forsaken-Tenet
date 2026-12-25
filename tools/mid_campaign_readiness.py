"""Matched Funhouse rested and linked earned-resource diagnostics.

A pre-change checkout can run the linked study independently. The rested
control uses ordinary Mimic mechanics, exactly the former token-chest profile.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

from src.core import enemies, map_tiles
from src.core.progression import award_experience, cumulative_experience_for_level
from tools import campaign_progression as campaign
from tools import campaign_resources as resources
from tools import combat_readiness as readiness
from tools.analytics.readiness_policy import EncounterReviewPolicy

ROUTES = {"Ninja", "Templar", "Wizard", "Beast Master", "Grandmaster of Arms"}
LINKED_CASES = (
    ("expanded", "patrols"),
    ("expanded", "patrols-cockatrice"),
    ("expanded-instances", "patrols-cockatrice"),
    ("expanded-instances", "patrols-cockatrice-jester"),
    ("instances", "patrols-cockatrice-jester"),
)


def mimic_probe(case):
    """Same staged build, shops, room, seed and review policy for both variants."""
    route, level, seed, funhouse = case
    with readiness.seeded(seed):
        player = campaign.new_player(route[0])
        player.gold += 5000
        for milestone in (10, 20, 25, 30, *range(35, level, 5), level):
            award_experience(
                player,
                cumulative_experience_for_level(milestone) - player.progression.total_xp,
            )
            campaign.advance_build(player, route)
            campaign.spend_spare_combat_points(
                player, route, preferred=("Ice Lance", "Smite", "Piercing Strike", "Cripple")
            )
        setup = readiness.prepare(player, route, [], {}, "Mimic")
        pos = min(
            pos
            for pos, tile in player.world_dict.items()
            if isinstance(tile, map_tiles.FunhouseMimicChest)
        )
        result = readiness.battle(
            player,
            partial(enemies.Mimic, 4, player_level=level, funhouse=funhouse),
            "Mimic",
            seed,
            True,
            policy_factory=EncounterReviewPolicy,
            room_position=pos,
        )
    return {
        "route": route[-1],
        "class": player.cls.name,
        "level": level,
        "seed": seed,
        "variant": "token" if funhouse else "former",
        "gear": json.dumps(
            {slot: item.name for slot, item in player.equipment.items()}, sort_keys=True
        ),
        "purchase_cost": sum(row["price"] for row in setup["purchases"]),
        "hp_max": player.health.max,
        "mp_max": player.mana.max,
        "won": result["won"],
        "turns": result["turns"],
        "hp_left": result["hp_left"],
        "mp_left": result["mp_left"],
        "enemy_hp": result["enemy_hp_left"],
        "enemy_hp_max": result["enemy_hp_max"],
        "timeout": result["timeout"],
        "invalid": result["invalid_intents"],
        "consumables": result["consumables_used"],
        "actions": json.dumps(
            Counter(action.split("=", 1)[1] for action in result["last_actions"]), sort_keys=True
        ),
        "statuses": json.dumps(result["statuses"], sort_keys=True),
    }


def linked_probe(case):
    """Keep route outcomes separate from copied-battle diagnostics."""
    row = resources.measure(*case, diagnose=True)
    print(case[0][-1], case[1], case[2], case[-1], row["failure"] or "completed", flush=True)
    return row


def linked_cases():
    return [
        (route, profile, seed, "weak-first", "review", pacing)
        for route in campaign.class_routes()
        if route[-1] in ROUTES
        for seed in (1337, 42)
        for profile, pacing in LINKED_CASES
        if profile != "instances" or route[-1] in {"Ninja", "Grandmaster of Arms"}
    ]


# Representative duplicate-free failures identified by the matched study.
TACTICAL_CASES = {
    ("Grandmaster of Arms", "expanded", 42, "patrols-cockatrice"),
    ("Grandmaster of Arms", "expanded", 1337, "patrols"),
    ("Templar", "expanded", 1337, "patrols"),
    ("Templar", "expanded-instances", 1337, "patrols-cockatrice"),
    ("Templar", "expanded-instances", 42, "patrols-cockatrice"),
    ("Wizard", "expanded-instances", 1337, "patrols-cockatrice"),
    ("Wizard", "expanded-instances", 42, "patrols-cockatrice"),
    ("Beast Master", "expanded-instances", 1337, "patrols-cockatrice-jester"),
    ("Templar", "expanded-instances", 42, "patrols-cockatrice-jester"),
}


GEAR_CASES = {
    ("Grandmaster of Arms", "expanded", 42, "patrols-cockatrice"),
    ("Beast Master", "expanded-instances", 1337, "patrols-cockatrice-jester"),
    ("Templar", "expanded-instances", 42, "patrols-cockatrice-jester"),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--linked", action="store_true")
    parser.add_argument(
        "--tactical-subset", action="store_true", help="Repeat selected linked blocker cases"
    )
    parser.add_argument(
        "--gear-subset",
        action="store_true",
        help="Repeat the three owned-equipment sensitivity cases",
    )
    args = parser.parse_args()
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        if args.linked or args.tactical_subset or args.gear_subset:
            cases = linked_cases()
            if args.tactical_subset or args.gear_subset:
                selected = GEAR_CASES if args.gear_subset else TACTICAL_CASES
                cases = [
                    case for case in cases if (case[0][-1], case[1], case[2], case[-1]) in selected
                ]
            rows = list(pool.map(linked_probe, cases))
            (out / "routes.json").write_text(json.dumps(rows) + "\n", encoding="utf-8")
            resources.write_csv(out / "summary.csv", (resources.summarize(row) for row in rows))
        else:
            cases = [
                (route, level, seed, funhouse)
                for route in campaign.class_routes()
                for level in (45, 52)
                for seed in (42, 1337)
                for funhouse in (False, True)
            ]
            rows = list(pool.map(mimic_probe, cases))
            resources.write_csv(out / "rested.csv", rows)
            for level in (45, 52):
                for variant in ("former", "token"):
                    subset = [
                        row for row in rows if row["level"] == level and row["variant"] == variant
                    ]
                    print(level, variant, sum(row["won"] for row in subset), "/", len(subset))


if __name__ == "__main__":
    main()
