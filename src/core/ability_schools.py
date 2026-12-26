"""Shared ability-school classification without combat dependencies."""

from typing import Any

ELEMENTAL_SCHOOLS = ("Fire", "Ice", "Electric", "Wind", "Water", "Earth")


def school_from_ability(ability: Any) -> str | None:
    """Resolve elemental and Arcane schools without changing resistance types."""
    for candidate in (
        getattr(ability, "subtyp", None),
        getattr(ability, "school", None),
        getattr(ability, "damage_type", None),
    ):
        if str(candidate) in ELEMENTAL_SCHOOLS:
            return str(candidate)
        if str(candidate) == "Arcane":
            return "Arcane"
    if getattr(ability, "name", "") in {
        "Magic Missile",
        "Magic Missile II",
        "Magic Missile III",
        "Mana Rupture",
        "Gravitational Pull",
        "Polymorph",
        "Mana Shield",
        "Imbue Weapon",
    }:
        return "Arcane"
    return None
