"""Shared special-dungeon interaction coordination.

Existing tile and quest services own authored gates and persistence. Frontends
present notices and confirm travel; these operations do not import either UI.
"""

from dataclasses import dataclass

from src.core import items, map_tiles, quest_progress
from src.core.constants import BASEMENT_BREACH


@dataclass(frozen=True)
class DungeonNotice:
    """Text to present, plus any location-quest progress from the same operation."""

    title: str
    text: str
    progress: str = ""


def passage_requires_confirmation(tile):
    """Only the outward basement breach requires explicit consent."""
    return (
        isinstance(tile, map_tiles.BasementPassage) and (tile.x, tile.y, tile.z) == BASEMENT_BREACH
    )


def traverse_passage(player, tile, *, confirmed=False):
    """Use the actual paired endpoint, never infer a destination from floor ID."""
    if not isinstance(tile, map_tiles.InstancePassage):
        return False
    if passage_requires_confirmation(tile) and not confirmed:
        return False
    return tile.traverse(player)


def is_record_interaction(tile):
    """Identify explicit local record/environment interactions."""
    return isinstance(
        tile,
        (
            map_tiles.InstanceRecordTile,
            map_tiles.FoundryReleaseTile,
            map_tiles.PatrolRecordTile,
            map_tiles.GrottoChannelTile,
        ),
    )


def inspect_record(player, tile):
    """Read or operate a local record using its existing prerequisites."""
    if isinstance(tile, map_tiles.PatrolRecordTile):
        return DungeonNotice("Patrol Record", tile.record_text())
    if isinstance(tile, map_tiles.InstanceRecordTile):
        text = tile.inspect_record(player)
        title = tile.dialogue_title
    elif isinstance(tile, map_tiles.FoundryReleaseTile):
        text = tile.release(player)
        title = "Silent Foundry"
    elif isinstance(tile, map_tiles.GrottoChannelTile):
        text = tile.restore(player)
        title = "Rootbound Grotto"
    else:
        return DungeonNotice("", "")
    progress = quest_progress.record_location(player, (tile.x, tile.y, tile.z)) if text else ""
    return DungeonNotice(title, text, progress)


def is_arrival_notice(tile):
    """Identify the callback subset with no synchronous frontend dependency."""
    return isinstance(
        tile,
        (
            map_tiles.PatrolRecordTile,
            map_tiles.InstanceRecordTile,
            map_tiles.GrottoPoolTile,
            map_tiles.GrottoChannelTile,
            map_tiles.FoundryReleaseTile,
            map_tiles.StrangeDraftTile,
            map_tiles.FirePathSpecial,
        ),
    )


def arrival_notice(game, tile):
    """Auto-read the authored notices, without reading explicit-only records."""
    text = tile.special_text(game)
    text = str(text).strip() if text else ""
    progress = ""
    if text and isinstance(tile, (map_tiles.PatrolEvidenceTile, map_tiles.InstanceRecordTile)):
        progress = quest_progress.record_location(game.player_char, (tile.x, tile.y, tile.z))
    return DungeonNotice(getattr(tile, "dialogue_title", "Dungeon"), text, progress)


def resolve_escape(player, tile):
    """Clear a random encounter or return to the approach of a live local guard."""
    tile.enemy = None
    if isinstance(tile, map_tiles.InstanceGuardBossRoom):
        tile.retreat(player)
        return True
    return False


def warp_authorized(player):
    """A warp point requires the existing town authorization."""
    return bool(getattr(player, "warp_point", False))


def use_warp_point(player, tile, *, confirmed=False):
    """Resolve the shared authorization and consent, leaving presentation to UI."""
    if not warp_authorized(player):
        return False
    if not confirmed:
        tile.warped = False
        return False
    player.to_town()
    return True


def collect_relic(player, tile, *, triangulus_answer=None):
    """Set the local claim flag only after the canonical relic service succeeds."""
    if getattr(tile, "read", False):
        return quest_progress.RelicCollectionResult(False)
    result = quest_progress.collect_relic(
        player, player.location_z, triangulus_answer=triangulus_answer
    )
    if result.collected:
        tile.read = True
    return result


def claim_unobtainium(player, tile):
    """Collect the authored vault ore once, preserving the visited flag contract."""
    if getattr(tile, "visited", False):
        return False
    player.modify_inventory(items.Unobtainium(), rare=True, quest=True)
    tile.visited = True
    return True
