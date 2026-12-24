"""Project conservative early campaign XP floors from authored settlements.

This is an assumed-success ledger, not a travel or combat simulation. No
random encounters, optional locations, starting XP grants, or unearned boss
rewards fund a pre-encounter checkpoint.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from src.core import enemies
from src.core.progression import cumulative_experience_for_level
from tools import campaign_progression as campaign
from tools import combat_readiness as readiness

BENCHMARKS = (
    ("Minotaur", 10),
    ("Barghest", 20),
    ("Pseudodragon", 25),
    ("Nightmare", 30),
)
PROFILES = ("ordinary", "alternate-key", "pseudodragon")
SEEDS = (42, 1337)


def project(route, profile, seed, *, reports=True):
    """Measure pre-fight XP, gold and remaining gap for one assumed reward order."""
    if profile not in PROFILES:
        raise ValueError(f"Unknown early budget profile: {profile}")
    with readiness.seeded(seed):
        player = campaign.new_player(route[0])
        quests = campaign.quest_catalog()
        rows = []
        sources = []

        def checkpoint(enemy, level, *, attempted=True):
            build = campaign.advance_build(player, route)
            xp = player.progression.total_xp
            rows.append(
                {
                    "route": route[-1],
                    "profile": profile,
                    "patrol_reports": reports,
                    "seed": seed,
                    "enemy": enemy,
                    "attempted_in_model": attempted,
                    "target_level": level,
                    "target_xp": cumulative_experience_for_level(level),
                    "level": player.progression.level,
                    "xp": xp,
                    "gap": max(0, cumulative_experience_for_level(level) - xp),
                    "gold": player.gold,
                    "class": player.cls.name,
                    "promotion_blocker": build["promotion_blocker"],
                    "prior_income": ";".join(sources),
                }
            )

        def victory(factory, *contracts):
            sources.append(campaign.credit_enemy(player, factory)["source"])
            for contract in contracts:
                sources.append(campaign.credit_quest(player, contract, quests)["source"])

        def report(index):
            if reports:
                sources.append(
                    campaign.credit_quest(player, campaign.PATROL_REPORTS[index], quests)["source"]
                )

        report(0)
        checkpoint("Minotaur", 10, attempted=profile != "alternate-key")
        if profile != "alternate-key":
            victory(enemies.Minotaur, "The Butcher")
        report(1)
        checkpoint("Barghest", 20)
        victory(enemies.Barghest, "Cry Havoc!", "Uncertain Reports")
        report(2)
        checkpoint("Pseudodragon", 25, attempted=profile == "pseudodragon")
        if profile == "pseudodragon":
            victory(enemies.Pseudodragon, "Payback")
        report(3)
        checkpoint("Nightmare", 30)
        return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--without-reports", action="store_true")
    args = parser.parse_args()
    rows = [
        row
        for route in campaign.class_routes()
        for profile in PROFILES
        for seed in SEEDS
        for row in project(route, profile, seed, reports=not args.without_reports)
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for profile in PROFILES:
        for enemy, level in BENCHMARKS:
            group = [row for row in rows if row["profile"] == profile and row["enemy"] == enemy]
            xp = [row["xp"] for row in group]
            gap = [row["gap"] for row in group]
            print(f"{profile}: {enemy} L{level}: XP {min(xp)}–{max(xp)}, gap {min(gap)}–{max(gap)}")


if __name__ == "__main__":
    main()
