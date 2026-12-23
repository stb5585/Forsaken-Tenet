"""Canonical campaign-state fixtures for tests that start at the finale."""

from src.core import quest_progress


def reach_final_threshold(player):
    """Seed completed pre-finale milestones; do not simulate combat or quest rewards."""
    player.main_story.update(
        opening_ledger_seen=True,
        first_descent_story_seen=True,
        joffrey_route_review_seen=True,
        hooded_figure_triangulus_response_seen=True,
        route_order="Escort",
        quadrata_report_seen=True,
        hexagonum_report_seen=True,
        joffrey_departed=True,
        joffrey_found=True,
        liora_reply="burial",
        liora_letter_read=True,
        luna_report_seen=True,
        polaris_advice="inspect",
        infinitas_return="rest",
        closing_tavern_seen=True,
    )
    for quest in (
        quest_progress.UNCERTAIN_REPORTS,
        "A Bad Dream",
        quest_progress.HOLY_RELICS,
        quest_progress.LIORA_QUEST,
    ):
        player.quest_dict["Main"][quest] = {"Completed": True, "Turned In": True}
    if not hasattr(player, "special_inventory"):
        player.special_inventory = {}
    for name in quest_progress.RELIC_NAMES:
        player.special_inventory[name] = []
