"""Bound the floor-three investigation to real prior rewards and legal probes."""

from tools import campaign_progression as campaign
from tools import floor_three_readiness as review

ROUTE = next(route for route in campaign.class_routes() if route[-1] == "Ninja")


def test_named_budget_does_not_fund_its_own_encounter():
    ordinary = {row["enemy"]: row for row in review.budget(ROUTE, "ordinary", 42)}
    optional = {row["enemy"]: row for row in review.budget(ROUTE, "optional", 42)}
    assert ordinary["Wendigo"]["xp"] == 78475
    assert ordinary["Wendigo"]["gap"] == 97213
    assert ordinary["Iron Golem"]["gap"] == 259445
    assert not ordinary["Cockatrice"]["included"]
    assert not ordinary["Jester"]["included"]
    assert optional["Cockatrice"]["included"]
    assert "Cockatrice" not in optional["Cockatrice"]["income_since_nightmare"]
    assert "Lapidation" in optional["Wendigo"]["income_since_nightmare"]
    assert "No Laughing Matter" not in optional["Jester"]["income_since_nightmare"]
    assert "No Laughing Matter" in optional["Iron Golem"]["income_since_nightmare"]
    assert optional["Iron Golem"]["gap"] == 201445
    assert "Immovable Object" not in optional["Iron Golem"]["income_since_nightmare"]


def test_cockatrice_regression_has_no_spurious_owner_tick_damage_intent():
    route = next(route for route in campaign.class_routes() if route[-1] == "Master Monk")
    result = review.probe((route, "Cockatrice", 35, 1337, review.SHOP_ALLOWANCE, "baseline"))
    assert result["level"] == 35
    assert result["class"] == "Monk"
    assert result["won"]
    assert result["invalid"] == 0
    assert result["gold_after_purchase"] >= 0


def test_compressed_curves_preserve_first_promotion_and_do_not_mutate_runtime():
    from src.core.progression import cumulative_experience_for_level

    for curve in review.CURVES:
        for level in range(1, 31):
            assert review.curve_xp(level, curve) == cumulative_experience_for_level(level)
    assert review.curve_xp(50, "staged") == 169213
    assert review.curve_xp(60, "staged") == 261590
    assert review.curve_xp(80, "staged") == 913105
    assert cumulative_experience_for_level(50) == 350520
    for curve in review.CURVES:
        assert review.implied_level(review.curve_xp(60, curve), curve) == 60
    rows = review.curve_comparison(ROUTE, 42)
    merzhin = next(row for row in rows if row["enemy"] == "Merzhin" and row["curve"] == "staged")
    assert merzhin["named_xp"] == 239075
    assert merzhin["gap"] == 22515
    assert all(row["profile"] == "optional" for row in rows if row["enemy"] == "Merzhin")
