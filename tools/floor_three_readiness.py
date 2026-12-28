"""Investigate the intended floor-three/four tiers without changing runtime balance.

The named-reward budget assumes successful settlements; the rested probes
assign a fixed shopping allowance and legal staged builds. Neither represents
a continuous earned-resource run. Compare against the linked route evidence.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from src.core import enemies
from src.core.constants import CONSERVATORY_GUARDS, FOUNDRY_GUARDS
from src.core.progression import (
    MAX_PLAYER_LEVEL,
    XP_CURVE_COEFFICIENT,
    award_experience,
    cumulative_experience_for_level,
)
from tools import campaign_progression as campaign
from tools import combat_readiness as readiness
from tools import early_campaign_budget as early
from tools.analytics.readiness_policy import EncounterReviewPolicy
from tools.development_resources import effective_workers, suite_cli

BENCHMARKS = (
    ("Cockatrice", 35, enemies.Cockatrice),
    ("Wendigo", 40, enemies.Wendigo),
    ("Jester", 45, enemies.Jester),
    ("Iron Golem", 50, enemies.IronGolem),
)
# Reference observations from PR 142, not proposed lower targets.
OBSERVED_LEVELS = {"Wendigo": 32, "Iron Golem": 34}
PROFILES = ("ordinary", "optional")
SEEDS = (42, 1337)
SHOP_ALLOWANCE = 5000
VARIANTS = {"Jester": "single-toss", "Iron Golem": "no-turtle"}
CURVES = ("pre-revision", "half-post30", "35pct-post30", "staged", "live")
OPTIONAL_QUESTS = (
    "The Spring's Reflection",
    "A Breath Between Stones",
    "Naivete",
    "Water Finds a Way",
)


def budget(route, profile, seed, *, expansion=False, skip_jester=False):
    """Continue the early assumed-success ledger with only distinct prior rewards."""
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile {profile}")
    early_row = early.project(route, "ordinary", seed)[-1]
    with readiness.seeded(seed):
        player = campaign.new_player(route[0])
        award_experience(player, early_row["xp"])
        player.gold = early_row["gold"]
        campaign.advance_build(player, route)
        catalog = campaign.quest_catalog()
        rows = []
        income = []

        def victory(factory, contract):
            income.append(campaign.credit_enemy(player, factory)["source"])
            income.append(campaign.credit_quest(player, contract, catalog)["source"])

        def checkpoint(name, level, *, included):
            campaign.advance_build(player, route)
            xp = player.progression.total_xp
            rows.append(
                {
                    "route": route[-1],
                    "profile": (
                        f"{profile}-expanded" + ("-no-jester" if skip_jester else "")
                        if expansion
                        else profile
                    ),
                    "seed": seed,
                    "enemy": name,
                    "included": included,
                    "target_level": level,
                    "target_xp": cumulative_experience_for_level(level),
                    "level": player.progression.level,
                    "xp": xp,
                    "gap": max(0, cumulative_experience_for_level(level) - xp),
                    "gold_before_spending": player.gold,
                    "income_since_nightmare": ";".join(income),
                }
            )

        victory(enemies.Nightmare, "Ignis Equus")
        if profile == "optional":
            for quest in OPTIONAL_QUESTS:
                income.append(campaign.credit_quest(player, quest, catalog)["source"])
        if expansion:
            for pos in CONSERVATORY_GUARDS:
                income.append(campaign.credit_enemy(player, player.world_dict[pos].enemy)["source"])
            income.append(
                campaign.credit_quest(player, campaign.CONSERVATORY_QUEST, catalog)["source"]
            )
        checkpoint("Cockatrice", 35, included=profile == "optional")
        if profile == "optional":
            victory(enemies.Cockatrice, "Lapidation")
        checkpoint("Wendigo", 40, included=True)
        victory(enemies.Wendigo, "The Power of Elysia Compels You!")
        if expansion:
            for pos in FOUNDRY_GUARDS:
                income.append(campaign.credit_enemy(player, player.world_dict[pos].enemy)["source"])
            income.append(campaign.credit_quest(player, campaign.FOUNDRY_QUEST, catalog)["source"])
        checkpoint("Jester", 45, included=profile == "optional" and not skip_jester)
        if profile == "optional" and not skip_jester:
            victory(enemies.Jester, "No Laughing Matter")
        checkpoint("Iron Golem", 50, included=True)
        return rows


def curve_xp(level, curve):
    """Compare marginal XP after level 30 without modifying the runtime curve."""
    if curve not in CURVES:
        raise ValueError(f"Unknown curve {curve}")
    if curve == "live":
        return cumulative_experience_for_level(level)
    total = 0
    for prior_level in range(1, level):
        factor = 1.0
        if prior_level >= 30:
            if curve == "half-post30":
                factor = 0.5
            elif curve == "35pct-post30":
                factor = 0.35
            elif curve == "staged":
                factor = 0.35 if prior_level < 60 else 0.75 if prior_level < 80 else 1.0
        # Historical analytical baseline, not a runtime compatibility path.
        base = round(25 + XP_CURVE_COEFFICIENT * ((prior_level - 1) ** 2))
        total += max(1, round(base * factor))
    return total


def implied_level(xp, curve):
    """Respect the existing level cap in every hypothetical curve."""
    return max(level for level in range(1, MAX_PLAYER_LEVEL + 1) if curve_xp(level, curve) <= xp)


def late_reward_projection(early_rows, profile, *, merzhin_order="before-domingo"):
    """Illustrative named-only late ledger, not a proof of late route access.

    The optional case assumes Incubus and the floor-six Chalice are obtained
    after Iron Golem, then Merzhin defeated before Domingo. No random combat
    income is credited. The normal case skips all three optional quests.
    Optional sensitivity can defer Merzhin until after Red Dragon or omit
    his settlement entirely, without removing the Incubus/Chalice rewards.
    """
    if merzhin_order not in ("before-domingo", "after-red-dragon", "skip"):
        raise ValueError(f"Unknown Merzhin order: {merzhin_order}")
    catalog = campaign.quest_catalog()
    xp = early_rows[-1]["xp"]
    points = [(row["enemy"], row["target_level"], row["xp"], row["included"]) for row in early_rows]

    def victory(factory, quest=None):
        nonlocal xp
        xp += factory().experience
        if quest:
            xp += catalog[quest]["Experience"]

    victory(enemies.IronGolem, "Immovable Object")
    xp += catalog["A Bad Dream"]["Experience"]
    victory(enemies.MadWaitress, "Something to Cry About")
    if profile == "optional":
        victory(enemies.Incubus, "Oedipal Complex")
        xp += catalog["The Holy Grail of Quests"]["Experience"]
        if merzhin_order == "before-domingo":
            points.append(("Merzhin", 60, xp, True))
            victory(enemies.Merzhin, "The Wizard's Folly")
    points.append(("Domingo", 60, xp, True))
    victory(enemies.Domingo, "In the Day of Our Lord")
    for _ in range(4):
        victory(enemies.Golem)
    points.append(("Red Dragon", 60, xp, True))
    victory(enemies.RedDragon, "Dracarys")
    if profile == "optional" and merzhin_order == "after-red-dragon":
        points.append(("Merzhin", 60, xp, True))
        victory(enemies.Merzhin, "The Wizard's Folly")
    points.append(("Cerberus", 70, xp, True))
    victory(enemies.Cerberus, "Hotter Than Hades")
    xp += catalog["The Holy Relics"]["Experience"]
    points.append(("Vesperion (reference)", 80, xp, True))
    # The higher optional target is an owner proposal, not an authored unlock
    # or a new reward source. It has the same pre-final XP for comparison.
    points.append(("Empowered final (proposed)", 90, xp, False))
    points.append(("Empowered final (proposed)", 95, xp, False))
    return points


def curve_comparison(route, seed):
    """Show each curve's target XP and gap against identical named rewards."""
    rows = []
    with readiness.seeded(seed):
        for profile in PROFILES:
            points = late_reward_projection(budget(route, profile, seed), profile)
            for name, level, earned, included in points:
                for curve in CURVES:
                    target = curve_xp(level, curve)
                    rows.append(
                        {
                            "profile": profile,
                            "enemy": name,
                            "target_level": level,
                            "included": included,
                            "curve": curve,
                            "target_xp": target,
                            "named_xp": earned,
                            "implied_level": implied_level(earned, curve),
                            "gap": max(0, target - earned),
                            "surplus": max(0, earned - target),
                        }
                    )
    return rows


def pacing_projection(route, seed):
    """Compare live named XP on ordinary and three optional itineraries."""
    rows = []
    with readiness.seeded(seed):
        for profile in PROFILES:
            early_rows = budget(route, profile, seed)
            orders = (
                ("skip",)
                if profile == "ordinary"
                else ("skip", "before-domingo", "after-red-dragon")
            )
            for order in orders:
                for name, target, earned, included in late_reward_projection(
                    early_rows, profile, merzhin_order=order
                ):
                    threshold = cumulative_experience_for_level(target)
                    rows.append(
                        {
                            "route": route[-1],
                            "seed": seed,
                            "profile": profile,
                            "merzhin_order": order,
                            "enemy": name,
                            "included": included,
                            "target_level": target,
                            "target_xp": threshold,
                            "named_xp": earned,
                            "level": implied_level(earned, "live"),
                            "gap": max(0, threshold - earned),
                            "surplus": max(0, earned - threshold),
                        }
                    )
    return rows


def configure(enemy, variant):
    """Apply encounter-local sensitivity controls, never catalog changes."""
    if variant == "single-toss":
        enemy.encounter_single_use_abilities.add("Gold Toss")
    elif variant == "no-turtle":
        enemy.turtled = True


def probe(case):
    """Measure a target or observed-level fight at identical assigned gold."""
    route, name, level, seed, allowance, variant = case
    factory = next(factory for boss, _, factory in BENCHMARKS if boss == name)
    with readiness.seeded(seed):
        player = campaign.new_player(route[0])
        player.gold += allowance
        for milestone in (10, 20, 25, 30, *range(35, level, 5), level):
            award_experience(
                player,
                cumulative_experience_for_level(milestone) - player.progression.total_xp,
            )
            campaign.advance_build(player, route)
            campaign.spend_spare_combat_points(
                player, route, preferred=("Ice Lance", "Smite", "Piercing Strike", "Cripple")
            )
        setup = readiness.prepare(player, route, [], {}, name)
        result = readiness.battle(
            player,
            factory,
            name,
            seed,
            True,
            policy_factory=EncounterReviewPolicy,
            configure_enemy=lambda enemy: configure(enemy, variant),
        )
    # Retain aggregate action and status evidence without encounter UUIDs.
    counts = Counter(action.split("=", 1)[1] for action in result["last_actions"])
    return {
        "route": route[-1],
        "enemy": name,
        "level": level,
        "seed": seed,
        "class": player.cls.name,
        "additional_gold": allowance,
        "variant": variant,
        "gold_after_purchase": player.gold,
        "gear": json.dumps(
            {slot: item.name for slot, item in player.equipment.items()}, sort_keys=True
        ),
        "hp_max": player.health.max,
        "won": result["won"],
        "turns": result["turns"],
        "hp_left": result["hp_left"],
        "enemy_hp_left": result["enemy_hp_left"],
        "enemy_hp_max": result["enemy_hp_max"],
        "timeout": result["timeout"],
        "invalid": result["invalid_intents"],
        "consumables": result["consumables_used"],
        "purchase_cost": sum(item["price"] for item in setup["purchases"]),
        "actions": json.dumps(counts, sort_keys=True),
        "statuses": json.dumps(result["statuses"], sort_keys=True),
    }


def write_rows(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--route", action="append")
    parser.add_argument("--budget-only", action="store_true")
    parser.add_argument("--enemy", action="append", choices=[name for name, _, _ in BENCHMARKS])
    parser.add_argument("--allowance", type=int, action="append")
    parser.add_argument("--counterfactuals", action="store_true")
    args = parser.parse_args()
    routes = [
        route for route in campaign.class_routes() if not args.route or route[-1] in args.route
    ]
    rows = [
        row
        for route in routes
        for profile in PROFILES
        for seed in SEEDS
        for row in budget(route, profile, seed)
    ]
    write_rows(args.output_dir / "budget.csv", rows)
    write_rows(
        args.output_dir / "expansion.csv",
        [
            row
            for route in routes
            for seed in SEEDS
            for profile, skip in (("ordinary", False), ("optional", True), ("optional", False))
            for row in budget(route, profile, seed, expansion=True, skip_jester=skip)
        ],
    )
    write_rows(args.output_dir / "curve.csv", curve_comparison(routes[0], SEEDS[0]))
    if args.budget_only:
        write_rows(
            args.output_dir / "pacing.csv",
            [row for route in routes for seed in SEEDS for row in pacing_projection(route, seed)],
        )
        return
    cases = [
        (route, name, level, seed, allowance, variant)
        for route in routes
        for name, target, _ in BENCHMARKS
        if not args.enemy or name in args.enemy
        for level in sorted({target, OBSERVED_LEVELS.get(name, target)})
        for seed in SEEDS
        for allowance in args.allowance or [SHOP_ALLOWANCE]
        for variant in (
            ("baseline", VARIANTS[name])
            if args.counterfactuals and name in VARIANTS and level == target
            else ("baseline",)
        )
    ]
    with ProcessPoolExecutor(max_workers=effective_workers(args.workers, len(cases))) as executor:
        trials = list(executor.map(probe, cases))
    write_rows(args.output_dir / "rested.csv", trials)
    for name, target, _ in BENCHMARKS:
        for level in sorted({target, OBSERVED_LEVELS.get(name, target)}):
            for allowance in args.allowance or [SHOP_ALLOWANCE]:
                for variant in ("baseline", VARIANTS.get(name)):
                    subset = [
                        row
                        for row in trials
                        if row["enemy"] == name
                        and row["level"] == level
                        and row["additional_gold"] == allowance
                        and row["variant"] == variant
                    ]
                    if subset:
                        print(
                            f"{name} L{level} {allowance}g {variant}: "
                            f"{sum(row['won'] for row in subset)}/{len(subset)} wins"
                        )


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
