"""Canonical identities for authored quests."""

from __future__ import annotations

from ..data.content_store import load_json_data
from ..identity import canonical_slug
from ..quest_names import ELEMENTAL_ULTIMATE_QUEST, PHOTON_SPHERE_QUEST


def _authored_quest_names() -> set[str]:
    # These authored investigations begin when a Wizard witnesses a cast,
    # not through the static town quest-giver catalog.
    names: set[str] = {PHOTON_SPHERE_QUEST, ELEMENTAL_ULTIMATE_QUEST}
    document = load_json_data("quests.json")
    for giver_data in document.values():
        if not isinstance(giver_data, dict):
            continue
        for category in ("Main", "Progression", "Side"):
            levels = giver_data.get(category, {})
            if not isinstance(levels, dict):
                continue
            for quests in levels.values():
                if isinstance(quests, dict):
                    names.update(str(name) for name in quests)
    return names


_AUTHORED_QUEST_NAMES = _authored_quest_names()
QUEST_NAMES_BY_ID = {canonical_slug(name): name for name in _AUTHORED_QUEST_NAMES}
QUEST_IDS_BY_NAME = {name: quest_id for quest_id, name in QUEST_NAMES_BY_ID.items()}

if len(QUEST_NAMES_BY_ID) != len(_AUTHORED_QUEST_NAMES):
    raise ValueError("authored quest names do not have unique canonical IDs")
