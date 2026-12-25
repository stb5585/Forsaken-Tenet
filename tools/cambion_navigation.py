"""Known-map Cambion navigation; actual tile transitions determine every move."""

from collections import deque

from src.core import map_tiles
from tools.campaign_resources import RouteStopped


def neighbors(world, pos):
    x, y, z = pos
    return [
        candidate
        for candidate in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z))
        if candidate in world and world[candidate].enter
    ]


def next_step(world, start, target):
    """Find a route that enters target, not merely lands on it via a portal.

    Rotators are modeled as possible edges; callers replan from the actual
    seeded landing and never choose the random result. Unpaired exit portals
    and the undefeated Merzhin room are excluded as intermediate waypoints.
    """
    queue = deque([(start, None)])
    seen = {start}
    while queue:
        pos, first = queue.popleft()
        for entered in neighbors(world, pos):
            tile = world[entered]
            move = first or entered
            if entered == target:
                return move
            if isinstance(tile, map_tiles.BossRoom) and not tile.defeated:
                continue
            if isinstance(tile, map_tiles.Portal):
                if entered not in map_tiles.CAMBION_PORTAL_MAP:
                    continue
                landings = [map_tiles.CAMBION_PORTAL_MAP[entered]]
            elif isinstance(tile, map_tiles.Rotator):
                landings = [
                    candidate for candidate in neighbors(world, entered) if candidate != pos
                ]
                landings = landings or [pos]
            else:
                landings = [entered]
            for landing in landings:
                if landing not in seen:
                    seen.add(landing)
                    queue.append((landing, move))
    raise RouteStopped(f"Cambion waypoint unreachable: {target} from {start}")
