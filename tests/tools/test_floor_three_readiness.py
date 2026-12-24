"""Bound the floor-three investigation to real prior rewards and legal probes."""

from tools import campaign_progression as campaign
from tools import floor_three_readiness as review

ROUTE = next(route for route in campaign.class_routes() if route[-1] == "Ninja")


def test_named_budget_does_not_fund_its_own_encounter():
    ordinary = {row["enemy"]: row for row in review.budget(ROUTE, "ordinary", 42)}
    optional = {row["enemy"]: row for row in review.budget(ROUTE, "optional", 42)}
    assert ordinary["Wendigo"]["xp"] == 82475
    assert ordinary["Wendigo"]["gap"] == 25548
    assert ordinary["Iron Golem"]["gap"] == 58138
    assert not ordinary["Cockatrice"]["included"]
    assert not ordinary["Jester"]["included"]
    assert optional["Cockatrice"]["included"]
    assert "Cockatrice" not in optional["Cockatrice"]["income_since_nightmare"]
    assert "Lapidation" in optional["Wendigo"]["income_since_nightmare"]
    assert "No Laughing Matter" not in optional["Jester"]["income_since_nightmare"]
    assert "No Laughing Matter" in optional["Iron Golem"]["income_since_nightmare"]
    assert optional["Iron Golem"]["gap"] == 0
    assert "Immovable Object" not in optional["Iron Golem"]["income_since_nightmare"]


def test_cockatrice_regression_has_no_spurious_owner_tick_damage_intent():
    route = next(route for route in campaign.class_routes() if route[-1] == "Master Monk")
    result = review.probe((route, "Cockatrice", 35, 1337, review.SHOP_ALLOWANCE, "baseline"))
    assert result["level"] == 35
    assert result["class"] == "Monk"
    assert result["won"]
    assert result["invalid"] == 0
    assert result["gold_after_purchase"] >= 0


def test_comparison_curves_preserve_first_promotion_and_match_live_staged_curve():
    from src.core.progression import cumulative_experience_for_level

    for curve in review.CURVES:
        for level in range(1, 31):
            assert review.curve_xp(level, curve) == cumulative_experience_for_level(level)
    assert review.curve_xp(50, "staged") == 169213
    assert review.curve_xp(60, "staged") == 261590
    assert review.curve_xp(80, "staged") == 913105
    assert review.curve_xp(50, "pre-revision") == 350520
    for level in range(1, 101):
        assert review.curve_xp(level, "staged") == cumulative_experience_for_level(level)
    for curve in review.CURVES:
        assert review.implied_level(review.curve_xp(60, curve), curve) == 60
    rows = review.curve_comparison(ROUTE, 42)
    merzhin = next(row for row in rows if row["enemy"] == "Merzhin" and row["curve"] == "staged")
    assert merzhin["named_xp"] == 316075
    assert merzhin["gap"] == 0
    assert all(row["profile"] == "optional" for row in rows if row["enemy"] == "Merzhin")


def test_live_pacing_preserves_optional_value_and_does_not_require_merzhin():
    rows = review.pacing_projection(ROUTE, 42)

    def included(profile, order):
        return {
            row["enemy"]: row
            for row in rows
            if row["profile"] == profile and row["merzhin_order"] == order and row["included"]
        }

    ordinary = included("ordinary", "skip")
    optional = included("optional", "skip")
    full = included("optional", "before-domingo")
    later = included("optional", "after-red-dragon")
    assert optional["Cockatrice"]["level"] == 36
    assert optional["Wendigo"]["level"] == 40
    assert optional["Jester"]["level"] == 45
    assert optional["Iron Golem"]["level"] == 50
    assert optional["Domingo"]["level"] == 62
    assert optional["Red Dragon"]["level"] == 65
    assert optional["Cerberus"]["level"] == 70
    assert optional["Vesperion (reference)"]["level"] == 80
    assert full["Merzhin"]["named_xp"] == optional["Domingo"]["named_xp"]
    assert full["Domingo"]["named_xp"] > optional["Domingo"]["named_xp"]
    assert later["Domingo"]["named_xp"] == optional["Domingo"]["named_xp"]
    assert later["Vesperion (reference)"]["named_xp"] == full["Vesperion (reference)"]["named_xp"]
    assert ordinary["Wendigo"]["gap"] == 25548
    assert ordinary["Iron Golem"]["gap"] == 58138
    assert ordinary["Domingo"]["gap"] == 57515
    assert ordinary["Vesperion (reference)"]["level"] == 77
    assert full["Vesperion (reference)"]["level"] == 82


def test_funhouse_entrance_is_before_iron_golem_geometrically():
    from src.core import map_tiles
    from tools import campaign_resources

    player = campaign.new_player("Warrior")
    world = player.world_dict
    # Floor-four descent is adjacent to the optional teleporter. The four
    # token fights/force field and actual key budget still require real replay.
    assert isinstance(world[(11, 0, 4)], map_tiles.FunhouseTeleporter)
    assert campaign_resources.route_path(world, (10, 0, 4), (11, 0, 4), 4, key_budget=0) == [
        (11, 0, 4)
    ]
    assert not world[(0, 2, 4)].defeated
