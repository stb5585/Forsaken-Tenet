"""Regression for exact pre-decomposition simulator output and façade semantics."""

import hashlib
import random
import subprocess
import sys
from itertools import count
from pathlib import Path
from random import Random
from unittest.mock import patch
from uuid import UUID

from src.core import items
from src.core.analytics import BalanceReport, CombatSimulator
from src.core.enemies import Goblin, Minotaur, build_curated_encounter
from src.core.randomness import using_random_source
from tests.test_framework import TestGameState


def build_player(cls="Warrior", health=(150, 150)):
    return TestGameState.create_player(
        name="Audit Hero",
        class_name=cls,
        race_name="Human",
        level=10,
        health=health,
        mana=(100, 100),
    )


def _capture():
    sim = CombatSimulator()
    random.seed(617)
    ids = count(1)
    with (
        using_random_source(Random(617)),
        patch("src.core.combat.encounter.uuid4", side_effect=lambda: UUID(int=next(ids))),
    ):
        a = sim.simulate_battle(build_player(), Goblin(), seed=1337)
        b = sim.simulate_battle(
            build_player(health=(500, 500)),
            encounter=build_curated_encounter("carrion_crawl"),
            seed=42,
            max_turns=100,
        )
        c = sim.simulate_battle(build_player(), Minotaur(), seed=7, max_turns=2)
        d = sim.simulate_battle(build_player(), Goblin(), seed=11, max_turns=0)
        p = build_player(health=(100, 30))
        potion = items.HealthPotion()
        p.inventory[potion.name] = [potion]
        e = sim.simulate_battle(
            p,
            Goblin(),
            seed=1337,
            max_turns=1,
            char1_policy=lambda engine: engine.prepare_intent("Use Item", potion.name),
        )
        f = sim.run_simulations(build_player, Goblin, iterations=2, seed=913)
        g = sim.run_simulations(
            build_player(health=(500, 500)),
            encounter=build_curated_encounter("carrion_crawl"),
            iterations=2,
            seed=19,
        )
    rep = BalanceReport(9, [a, b, c, d, e, *f.results, *g.results])
    return {
        "report": rep.export_payload(),
        "summary": rep.summary_payload(),
        "text": rep.generate_summary(),
        "batch_results": len(sim.results),
    }


def test_seeded_simulation_matches_pr125_reference():
    """Stable UUIDs and both random sources make the full payload comparable."""
    # Balance runs use a fresh process: the runtime has shared class and
    # configuration state that other tests intentionally mutate.
    payload = subprocess.check_output(
        [
            sys.executable,
            "-c",
            "import json; from tests.core.test_simulation_decomposition import _capture; "
            "print(json.dumps(_capture(), sort_keys=True, separators=(',', ':')))",
        ],
        cwd=Path(__file__).resolve().parents[2],
        text=True,
    ).strip()
    assert hashlib.sha256(payload.encode()).hexdigest() == (
        "8265df884412ad80dc677ee16abe3febda5c3807a8d098c3725841a3d9b2f4d9"
    )


def test_public_facade_reexports_identical_stats_and_report_types():
    from src.core.analytics import CombatStats, TimelineTurnDiagnostic, combat_simulator
    from src.core.analytics.balance_report import BalanceReport as Report
    from src.core.analytics.simulation_models import CombatStats as Stats
    from src.core.analytics.simulation_models import TimelineTurnDiagnostic as Diagnostic

    assert CombatStats is Stats is combat_simulator.CombatStats
    assert TimelineTurnDiagnostic is Diagnostic is combat_simulator.TimelineTurnDiagnostic
    assert BalanceReport is Report is combat_simulator.BalanceReport
    assert combat_simulator.SIMULATION_METRICS_VERSION == 2


def test_scenario_preserves_initial_policy_mode_when_roster_changes():
    from src.core.analytics.simulation_scenario import SimulationScenario
    from src.core.combat import CombatEncounter

    player = build_player()
    first = Goblin()
    scenario = SimulationScenario.create(player, first, None, include_flee=False)
    pair = CombatEncounter.from_enemies([first, Minotaur()])
    scenario.encounter.members[:] = pair.members
    assert scenario.primary_enemy is first
    assert scenario.paired_policy is False
