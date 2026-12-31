"""Progression projections must use the authored content and earned budgets."""

import json

import pytest

from src.core.progression import CLASS_CHILDREN, cumulative_experience_for_level
from tools import campaign_progression as progression


def test_class_route_catalog_covers_every_terminal_class():
    routes = progression.class_routes()
    assert len(routes) == 24
    assert {route[-1] for route in routes} == {
        name for name, children in CLASS_CHILDREN.items() if not children
    }


@pytest.mark.parametrize("route", progression.class_routes(), ids=lambda route: route[-1])
def test_promotion_thresholds_use_earned_points_and_real_gates(route):
    report = progression.threshold_probe(route, 1337)
    first, second = report["stages"]
    assert first["class"] == route[1]
    assert first["xp"] == cumulative_experience_for_level(30)
    assert second["xp"] == cumulative_experience_for_level(60)
    assert first["points"] >= 0 and second["points"] >= 0
    if route[-1] == "Wizard":
        # No successful casts are modeled in the baseline XP projection.
        assert second["class"] == "Sorcerer"
        assert any("affinity" in reason for reason in second["prerequisite_blockers"].values())
        focused = report["focused_affinity_probe"]
        assert focused["successful_cast_events"] > 0
        assert focused["state"]["class"] == "Wizard"
        assert focused["state"]["xp"] == second["xp"]
    else:
        assert second["class"] == route[-1]
        assert second["promotion_blocker"] is None


def test_named_projection_reconciles_authored_xp_and_gold_and_retains_rescue():
    route = ("Warrior", "Weapon Master", "Grandmaster of Arms")
    report = progression.project(route, "named", 1337)
    xp = 0
    gold = report["checkpoints"][0]["gold_before_spending"]
    quests = []
    for checkpoint in report["checkpoints"]:
        if "before" not in checkpoint:
            for reward in checkpoint.get("preceding_income", []):
                xp += reward["xp"]
                gold += reward["base_gold"]
                quests.append(reward["source"])
            assert checkpoint["xp"] == xp
            assert checkpoint["gold_before_spending"] == gold
            continue
        assert checkpoint["random_encounters"] == 0
        for reward in checkpoint["preceding_income"]:
            xp += reward["xp"]
            gold += reward["base_gold"]
            if "reward_options" in reward:
                quests.append(reward["source"])
        assert checkpoint["before"]["xp"] == xp
        for reward in checkpoint["assumed_victory_income"]:
            xp += reward["xp"]
            gold += reward["base_gold"]
            if "reward_options" in reward:
                quests.append(reward["source"])
        assert checkpoint["after"]["xp"] == xp
        assert checkpoint["after"]["gold_before_spending"] == gold
    assert len(quests) == len(set(quests))
    assert "A Bad Dream" in quests
    assert "Something to Cry About" in quests
    assert quests.index("Immovable Object") < quests.index("A Bad Dream")
    assert quests.index("A Bad Dream") < quests.index("Something to Cry About")
    assert quests.index("Something to Cry About") < quests.index("In the Day of Our Lord")
    assert quests[-1] == "The Holy Relics"
    assert report["checkpoints"][-1]["class"] == route[-1]
    assert len(report["checkpoints"][-1]["relics"]) == 6
    assert (
        report["checkpoints"][-1]["xp"] - report["checkpoints"][-2]["xp"]
        == progression.quest_catalog()["The Holy Relics"]["Experience"]
    )
    bosses = [entry for entry in report["checkpoints"] if "enemy" in entry]
    assert sum(entry["enemy"] == "Golem" for entry in bosses) == 4
    dragon = next(entry for entry in bosses if entry["enemy"] == "Red Dragon")
    assert "Polaris" in dragon["before"]["relics"]
    liora = next(entry for entry in bosses if entry["enemy"] == "Mad Waitress")
    assert liora["after"]["inventory"]["Great Health Potion"] == 5


def test_exploration_projection_is_seeded_and_probes_do_not_change_income(monkeypatch):
    route = ("Mage", "Spellblade", "Knight Enchanter")
    baseline = progression.project(route, "exploration", 42)
    assert baseline == progression.project(route, "exploration", 42)
    named = progression.project(route, "named", 42)
    assert baseline["checkpoints"][-1]["xp"] > named["checkpoints"][-1]["xp"]
    # Independent combat failures never become projected victory evidence.
    monkeypatch.setattr(progression, "battle_probe", lambda *args, **kwargs: {"won": False})
    probed = progression.project(route, "exploration", 42, combat=True)
    for checkpoint in probed["checkpoints"]:
        checkpoint.pop("combat_probe", None)
        checkpoint.pop("endgame_probes", None)
    assert baseline == probed


def test_combat_probe_cannot_spend_more_than_projected_gold():
    player = progression.new_player("Warrior")
    before = player.progression.to_dict()
    gold = player.gold
    probe = progression.battle_probe(
        player,
        ("Warrior", "Weapon Master", "Grandmaster of Arms"),
        progression.enemies.Minotaur,
        42,
    )
    assert (
        sum(entry["price"] for entry in probe["purchases"]) + probe["gold_after_purchases"] == gold
    )
    assert probe["gold_after_purchases"] >= 0
    assert player.gold == gold
    assert player.progression.to_dict() == before
    assert len(player.storage["Health Potion"]) == 5
    assert probe["equipment"]["Weapon"] != "Bare Hands"


def test_cli_writes_a_reproducible_report(tmp_path, monkeypatch):
    output = tmp_path / "report.json"
    monkeypatch.setattr(
        "sys.argv",
        [
            "campaign_progression",
            "--route",
            "Templar",
            "--profile",
            "named",
            "--seed",
            "42",
            "--output",
            str(output),
        ],
    )
    assert progression.main() == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["routes"][0]["route"] == ["Healer", "Cleric", "Templar"]
    assert report["seeds"] == [42]
    with pytest.raises(FileExistsError):
        progression.main()


def test_probe_policy_does_not_repeat_unavailable_helper(monkeypatch):
    from types import SimpleNamespace

    helper = object()
    fallback = object()
    spells = {"Conjure Animal": helper, "Firebolt": fallback}
    player = SimpleNamespace(spellbook={"Spells": spells})
    engine = SimpleNamespace(
        attacker=player, prepare_intent=lambda action, choice: (action, choice)
    )
    monkeypatch.setattr(
        progression,
        "select_default_action",
        lambda *_args, **_kwargs: ("Cast Spell", next(iter(player.spellbook["Spells"]))),
    )
    monkeypatch.setattr(
        progression.mage_mechanics,
        "conjuration_unavailable_reason",
        lambda _actor, ability, **_kwargs: "Already active" if ability is helper else "",
    )
    assert progression.probe_intent(engine, player) == ("Cast Spell", "Firebolt")
    assert player.spellbook["Spells"] is spells


def test_post_promotion_redistribution_preserves_early_reports_and_reward_budget():
    quests = progression.quest_catalog()
    assert quests["Uncertain Reports"]["Experience"] == 8500
    assert [quests[name]["Experience"] for name in progression.PATROL_REPORTS] == [
        750,
        19100,
        11000,
        31200,
    ]
    expected = {
        "Ignis Equus": 8200,
        "Lapidation": 10000,
        "The Power of Elysia Compels You!": 22000,
        "Immovable Object": 45000,
        "A Bad Dream": 13500,
        "Something to Cry About": 20000,
        "In the Day of Our Lord": 15000,
        "Dracarys": 60000,
        "Hotter Than Hades": 100000,
        "The Holy Relics": 165000,
        "The Wizard's Folly": 25000,
    }
    assert {name: quests[name]["Experience"] for name in expected} == expected
    # The early report package is untouched, while the post-30 budget is
    # deliberately reduced with the cheaper curve (not XP-neutral).
    assert sum(expected.values()) == 483700
    assert all(not quests[name]["Level Gated"] for name in expected)


def test_projection_publishes_only_completed_entries_on_failure(tmp_path, monkeypatch):
    output = tmp_path / "report.json"
    progress = tmp_path / "report.json.progress.jsonl"
    monkeypatch.setattr(
        "sys.argv",
        [
            "campaign_progression",
            "--route",
            "Templar",
            "--profile",
            "named",
            "--profile",
            "watchpost",
            "--seed",
            "42",
            "--output",
            str(output),
        ],
    )
    monkeypatch.setattr(progression, "threshold_probe", lambda route, seed: {"seed": seed})

    def project(route, profile, seed, **options):
        if profile == "watchpost":
            assert json.loads(output.read_text())["status"] == "running"
            assert len(progress.read_text().splitlines()) == 2
            raise ValueError("test projection failed")
        return {"profile": profile, "seed": seed}

    monkeypatch.setattr(progression, "project", project)
    with pytest.raises(ValueError, match="test projection failed"):
        progression.main()
    report = json.loads(output.read_text())
    assert report["status"] == "failed"
    assert report["routes"] == [{"profile": "named", "seed": 42}]
    assert report["threshold_probes"] == [{"seed": 42}]
