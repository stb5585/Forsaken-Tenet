"""One permanent, quest-earned ability-family blessing from Nimue."""

from contextlib import contextmanager
from contextvars import ContextVar

from .ability_schools import school_from_ability

QUEST = "The Holy Grail of Quests"
REWARD = "Chalice Blessing"
LEGACY_REWARD = "AbilityUpgrade"
BLESSING_KEY = "Chalice Blessing"
ELEMENTS = ("Fire", "Ice", "Electric", "Water", "Earth", "Wind")
FAMILIES = ("Physical", "Divine", "Arcane", *ELEMENTS)
_active_ability = ContextVar("chalice_active_ability", default=None)


def selected_family(actor):
    """Read the existing serialized quest record; no independent save field."""
    quest = (getattr(actor, "quest_dict", None) or {}).get("Side", {}).get(QUEST, {})
    family = quest.get(BLESSING_KEY)
    return family if quest.get("Turned In") and family in FAMILIES else None


@contextmanager
def ability_context(actor, ability, *, skill=False):
    """Scope the bonus to an explicit ability, including nested casts."""
    if selected_family(actor) is None:
        yield
        return
    token = _active_ability.set((actor, ability, skill))
    try:
        yield
    finally:
        _active_ability.reset(token)


def boosted_damage(actor, damage, damage_type, *, weapon=False):
    """Increase qualifying outgoing direct damage before normal mitigation.

    Basic attacks, passive effects outside an ability, items, and companions
    never inherit the blessing. Physical weapon skills remain physical even
    when their weapon has an element. Healing and negative damage are excluded.
    """
    active = _active_ability.get()
    if damage <= 0 or active is None or active[0] is not actor:
        return damage
    _, ability, skill = active
    if ability is None:
        return damage
    family = selected_family(actor)
    if family == "Physical":
        matches = skill and (weapon or damage_type == "Physical")
    elif weapon:
        matches = False
    elif family == "Divine":
        matches = damage_type == "Holy"
    elif family == "Arcane":
        matches = (
            damage_type in {"Arcane", "Non-elemental", "Physical"}
            and school_from_ability(ability) == "Arcane"
        )
    else:
        matches = family == damage_type
    return damage * 11 // 10 if matches else damage
