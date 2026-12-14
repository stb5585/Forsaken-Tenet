"""Public military titles, separate from dialogue and portrait identity keys."""

MILITARY_DISPLAY_NAMES = {
    "Caedmon": "Sergeant Varr",
    "Caedmon Varr": "Sergeant Varr",
    "Sergeant": "Sergeant Varr",
    "Edrin": "Scout Shaw",
    "Edrin Shaw": "Scout Shaw",
    # The story establishes Joffrey's role, but does not give him a surname.
    "Joffrey": "Scout Joffrey",
}


def npc_display_name(name: str) -> str:
    """Use a military title by default while preserving internal NPC keys."""
    return MILITARY_DISPLAY_NAMES.get(name, name)
