"""Conservative benchmark budget excludes rewards not yet earned."""

from tools import campaign_progression as campaign
from tools import early_campaign_budget as budget

ROUTE = ("Warrior", "Weapon Master", "Grandmaster of Arms")


def test_optional_and_alternate_key_paths_do_not_invent_income():
    ordinary = budget.project(ROUTE, "ordinary", 42)
    alternate = budget.project(ROUTE, "alternate-key", 42)
    optional = budget.project(ROUTE, "pseudodragon", 42)
    assert ordinary[0]["xp"] == 1000
    assert ordinary[0]["gap"] == 1100
    assert ordinary[1]["xp"] >= ordinary[1]["target_xp"]
    assert "Minotaur" not in alternate[1]["prior_income"]
    assert alternate[1]["xp"] == 19850
    assert ordinary[2]["xp"] == optional[2]["xp"]
    assert ordinary[2]["xp"] >= ordinary[2]["target_xp"]
    assert alternate[2]["xp"] >= alternate[2]["target_xp"]
    assert ordinary[3]["xp"] >= ordinary[3]["target_xp"]
    assert alternate[3]["xp"] >= alternate[3]["target_xp"]
    assert ordinary[3]["class"] == ROUTE[1]
    assert alternate[3]["class"] == ROUTE[1]
    assert optional[3]["xp"] > ordinary[3]["xp"]
    assert "Pseudodragon" not in ordinary[3]["prior_income"]
    assert "Nightmare" not in optional[3]["prior_income"]
    assert "The Holy Relics" not in optional[3]["prior_income"]
    no_reports = budget.project(ROUTE, "ordinary", 42, reports=False)
    assert no_reports[3]["gap"] > 0


def test_every_first_promotion_route_has_benchmark_rows():
    assert len(campaign.class_routes()) == 24
    assert [
        (row["enemy"], row["target_level"]) for row in budget.project(ROUTE, "ordinary", 1337)
    ] == list(budget.BENCHMARKS)
