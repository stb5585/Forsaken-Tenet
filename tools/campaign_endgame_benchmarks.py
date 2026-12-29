"""Independent fixed-budget rested probes; never counted as linked route success."""

from __future__ import annotations

import argparse
import csv
import json
import random
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from pathlib import Path

from src.core import enemies, main_story, map_tiles
from src.core.classes import wizard
from src.core.combat.encounter import CombatEncounter
from src.core.progression import award_experience, cumulative_experience_for_level
from tools import campaign_progression as campaign
from tools import campaign_resources as resources
from tools import combat_readiness as readiness
from tools.analytics.readiness_policy import EncounterReviewPolicy, PreparedReviewPolicy
from tools.analytics.simulation_runner import run_battle
from tools.campaign_endgame import FinaleScenario
from tools.development_pool import ordered_map
from tools.development_resources import effective_workers, suite_cli
from tools.mid_campaign_readiness import ROUTES

BENCHMARKS = (("Merzhin", 60), ("Vesperion", 80))
FINALE_BENCHMARKS = (("Infinitas Echo", 80), ("Reflection Psychopomp", 80), ("Vesperion", 80))


def measure(case, *, diagnostics=False):
    route, seed, target, level, *policies = case
    policy = policies[0] if policies else EncounterReviewPolicy
    trained = len(policies) > 1 and policies[1]
    merzhin_control = len(policies) > 2 and policies[2]
    training_casts = 0
    with readiness.seeded(seed):
        player = campaign.new_player(route[0])
        player.gold += 5000
        for milestone in (10, 20, 25, 30, *range(35, level, 5), level):
            award_experience(
                player, cumulative_experience_for_level(milestone) - player.progression.total_xp
            )
            campaign.advance_build(player, route)
            if (
                trained
                and route[-1] == "Wizard"
                and player.cls.name == "Sorcerer"
                and not training_casts
            ):
                # Independent staged training fixture: model the real completed-cast
                # progression hook without pretending these were earned fights.
                spell = player.spellbook["Spells"]["Firebolt"]
                while wizard.ensure_affinity(player)["Fire"] < wizard.SORCERER_UNLOCK_THRESHOLD:
                    wizard.process_cast(player, spell)
                    training_casts += 1
                campaign.advance_build(player, route)
            campaign.spend_spare_combat_points(
                player, route, preferred=("Ice Lance", "Smite", "Piercing Strike", "Cripple")
            )
        setup = readiness.prepare(player, route, [], {}, target)
        player.health.current = player.health.max
        player.mana.current = player.mana.max
        player.state = "fight"
        gear = {slot: item.name for slot, item in player.equipment.items()}
        if target == "Vesperion":
            # Independent ordinary true-final fixture: no empowered variant,
            # no earned claims, and all six authored Guardian counters enabled.
            story = player.ensure_main_story_state()
            for guardian in main_story.GUARDIAN_TRIALS:
                main_story.record_guardian_trial_completion(
                    story, guardian, main_story.guardian_trial_choices(guardian)[0]
                )
            story["true_final_unlocked"] = True
            tile = next(
                tile for tile in player.world_dict.values() if isinstance(tile, map_tiles.FinalRoom)
            )
            player.change_location(tile.x, tile.y - 2, tile.z)
            enemy = enemies.Vesperion()
            scenario = FinaleScenario(
                player=player,
                encounter=CombatEncounter.singleton(enemy),
                primary_enemy=enemy,
                using_legacy_enemy=False,
                include_flee=False,
                paired_policy=False,
                room=tile,
                mode="true-final",
            )
        elif target in ("Infinitas Echo", "Reflection Psychopomp"):
            guardian = target == "Infinitas Echo"
            tile_type = map_tiles.InfinitasGate if guardian else map_tiles.LiminalReflection
            tile = next(tile for tile in player.world_dict.values() if isinstance(tile, tile_type))
            player.change_location(tile.x, tile.y, tile.z)
            enemy = (
                enemies.GuardianTrialEcho("Infinitas", "Endure")
                if guardian
                else enemies.ReflectionPsychopomp()
            )
            if not guardian:
                enemy.mirror_player(player)
            scenario = FinaleScenario(
                player=player,
                encounter=CombatEncounter.singleton(enemy),
                primary_enemy=enemy,
                using_legacy_enemy=False,
                include_flee=False,
                paired_policy=False,
                room=tile,
                mode="guardian" if guardian else "reflection",
            )
        else:
            # Assume the authored terminal was solved in this isolated probe;
            # the earned-access route never disables the lock by assertion.
            map_tiles.enter_realm_of_cambion(player)
            map_tiles.disable_cambion_anti_magic(player)
            tile = next(
                tile
                for tile in player.world_dict.values()
                if isinstance(tile, map_tiles.MerzhinBossRoom)
            )
            player.change_location(tile.x, tile.y, tile.z)
            enemy = enemies.Merzhin()
            if merzhin_control:
                enemy.single_use_abilities = {"Focused Disintegrate"}
            tile.enemy = enemy
            tile.enter_combat(player)
            scenario = readiness.ReadinessScenario(
                player=player,
                encounter=CombatEncounter.singleton(enemy),
                primary_enemy=enemy,
                using_legacy_enemy=False,
                include_flee=False,
                paired_policy=False,
                room=tile,
            )
        diagnostic_input = deepcopy(scenario) if diagnostics else None
        result = run_battle(
            scenario,
            200,
            rng=random.Random(seed),
            char1_policy=policy(),
            char2_policy=None,
        )
        return {
            "route": "/".join(route),
            "class": player.cls.name,
            **({"training_cast_events": training_casts} if trained else {}),
            "seed": seed,
            "target": target,
            "level": level,
            "fixture": {
                "Merzhin": "MP Lock disabled",
                "Vesperion": "six Guardian clues, ordinary true final",
                "Infinitas Echo": "isolated Endure trial",
                "Reflection Psychopomp": "mirrored staged build",
            }[target],
            "policy": policy.__name__,
            "initial_extra_gold": 5000,
            "purchase_cost": sum(p["price"] for p in setup["purchases"]),
            "gear": json.dumps(gear, sort_keys=True),
            "won": result.winner == player.name and not result.max_turns_reached,
            "timeout": result.max_turns_reached,
            "invalid": result.invalid_intents,
            "turns": result.turns,
            "hp_left": result.player_hp_remaining,
            "mp_left": result.player_mana_remaining,
            "enemy_hp_left": sum(result.enemy_hp_remaining.values()),
            **(
                {
                    "diagnostic_replays": resources.diagnostic_replays(
                        diagnostic_input, seed, policies=(policy,)
                    )
                }
                if diagnostic_input is not None
                else {}
            ),
            "actions": json.dumps(list(result.action_sequence)),
            "statuses": json.dumps(result.status_effects_applied, sort_keys=True),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--finale", action="store_true", help="Matched level-80 finale probes")
    parser.add_argument("--merzhin", action="store_true", help="Matched level-60 Merzhin probes")
    parser.add_argument(
        "--merzhin-control",
        action="store_true",
        help="Use the pre-cadence single-use configuration in the staged fixture only",
    )
    parser.add_argument(
        "--trained-wizard",
        action="store_true",
        help="Only Wizard path; explicit focused-affinity fixture",
    )
    args = parser.parse_args()
    if args.merzhin_control and not args.merzhin:
        parser.error("--merzhin-control requires --merzhin")
    if args.finale and args.merzhin:
        parser.error("finale and merzhin are separate benchmark cohorts")
    targets = (
        (("Merzhin", 60),) if args.merzhin else FINALE_BENCHMARKS if args.finale else BENCHMARKS
    )
    cases = [
        (
            route,
            seed,
            target,
            level,
            policy,
            args.trained_wizard or args.merzhin,
            args.merzhin_control,
        )
        for route in campaign.class_routes()
        if route[-1] in ({"Wizard"} if args.trained_wizard else ROUTES)
        for seed in (1337, 42)
        for target, level in targets
        for policy in (
            (EncounterReviewPolicy, PreparedReviewPolicy)
            if args.finale or args.merzhin
            else (EncounterReviewPolicy,)
        )
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    workers = effective_workers(args.workers, len(cases))
    with (
        ProcessPoolExecutor(max_workers=workers) as pool,
        args.output.open("x", newline="") as stream,
    ):
        writer = None
        for row in ordered_map(pool, measure, cases, workers=workers):
            if writer is None:
                writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            stream.flush()
            print(row["route"], row["target"], row["seed"], row["won"], flush=True)


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
