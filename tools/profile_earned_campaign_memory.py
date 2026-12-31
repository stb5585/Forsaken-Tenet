"""Profile a longer earned campaign with bounded, legal opening exploration."""

from __future__ import annotations

import argparse
import os
import resource
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from tools.development_pool import atomic_json
from tools.development_resources import suite_cli
from tools.profile_gameplay_memory import process_memory


def explore_before_patrol(run, name, next_enemy):
    """Search unvisited floor-one tiles and stop when the actual offer opens."""
    from src.core import map_tiles, quest_progress

    definition = run.quest_types[name][1]
    for tile_type in (map_tiles.CavePath0, map_tiles.CavePath1, map_tiles.CavePath2):
        # Limit each terrain tier to six batches of four new targets. Normal
        # route travel, combat, retreat limits and shop spending still apply.
        for _ in range(6):
            if quest_progress.can_offer_authored_quest(run.player, name, definition):
                return
            before = run.travel_steps
            run.explore(1, tile_type, 4)
            if run.travel_steps == before:
                break
            run.town(next_enemy)


def profile_case(index: int, diagnostics: bool) -> dict:
    """Measure one prospective diverse case using the existing combat policies."""
    from tools import campaign_diversity as diversity
    from tools import campaign_resources as resources

    cases = {case.index: case for case in diversity.diverse_cases()}
    if index not in cases:
        raise ValueError(f"Unknown diverse case index: {index}")
    original_patrol = resources.CampaignRun.patrol_report
    original_log = resources.CampaignRun.log
    original_path = resources.route_path
    original_path_lengths = resources.route_path_lengths
    original_diagnostics = resources.diagnostic_replays
    event_types = Counter()
    samples = []
    patrol = {}
    path_calls = diagnostic_calls = replay_count = 0
    path_seconds = diagnostic_seconds = 0.0

    def patrol_report(run, name, next_enemy):
        if name == resources.campaign.PATROL_REPORTS[1]:
            patrol.update(level_before=run.player.player_level(), travel_before=run.travel_steps)
            explore_before_patrol(run, name, next_enemy)
            patrol.update(level_after=run.player.player_level(), travel_after=run.travel_steps)
        return original_patrol(run, name, next_enemy)

    def log(run, kind, label, before, **details):
        original_log(run, kind, label, before, **details)
        event_types[kind] += 1
        if kind == "milestone" or len(run.events) % 256 == 0:
            samples.append(
                {
                    "label": label,
                    "kind": kind,
                    "travel": run.travel_steps,
                    "events": len(run.events),
                    **process_memory(),
                }
            )

    def timed_path(search):
        def measure(*args, **kwargs):
            nonlocal path_calls, path_seconds
            started = perf_counter()
            try:
                return search(*args, **kwargs)
            finally:
                path_calls += 1
                path_seconds += perf_counter() - started

        return measure

    def diagnostic_replays(*args, **kwargs):
        nonlocal diagnostic_calls, diagnostic_seconds, replay_count
        diagnostic_calls += 1
        started = perf_counter()
        try:
            rows = original_diagnostics(*args, **kwargs)
            replay_count += len(rows)
            return rows
        finally:
            diagnostic_seconds += perf_counter() - started

    started = perf_counter()
    with (
        patch.object(resources.CampaignRun, "patrol_report", patrol_report),
        patch.object(resources.CampaignRun, "log", log),
        patch.object(resources, "route_path", timed_path(original_path)),
        patch.object(resources, "route_path_lengths", timed_path(original_path_lengths)),
        patch.object(resources, "diagnostic_replays", diagnostic_replays),
    ):
        route = diversity.run_case(
            cases[index], candidate=False, counterplay=True, pacing=True, diagnose=diagnostics
        )
    return {
        "case": index,
        "diagnostics": diagnostics,
        "elapsed_seconds": round(perf_counter() - started, 3),
        "process_peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "terminal_memory_kib": process_memory(),
        "patrol_exploration": patrol,
        "event_types": dict(event_types),
        "path_calls": path_calls,
        "path_seconds": round(path_seconds, 3),
        "diagnostic_calls": diagnostic_calls,
        "diagnostic_seconds": round(diagnostic_seconds, 3),
        "copied_replays": replay_count,
        "stage_samples": samples,
        "route": route,
    }


def main(argv=None):
    """Write one capped-ready case receipt without using the normal save directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case-index", type=int, required=True)
    parser.add_argument("--diagnostics", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    with args.output.open("x", encoding="utf-8") as stream:
        stream.write('{"status":"running"}\n')
    with TemporaryDirectory(prefix="tenet-earned-campaign-") as data:
        with patch.dict(
            os.environ,
            FORSAKEN_TENET_DATA_DIR=data,
            SDL_VIDEODRIVER="dummy",
            SDL_AUDIODRIVER="dummy",
        ):
            report = profile_case(args.case_index, args.diagnostics)
    atomic_json(args.output, report)
    return int(report["route"]["invalid_intents"] != 0)


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
