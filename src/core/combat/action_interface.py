"""UI-agnostic combat action, shortcut, and resource presentation helpers."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable

from ..contracts import (
    ActionAvailability,
    ActionAvailabilityCode,
    ActionReference,
    ActionReferenceKind,
    CombatResourcePresentation,
    EnvironmentalEffectPresentation,
    TimelineEntry,
)

SHORTCUT_SLOT_COUNT = 6
SYSTEM_COMMANDS = (
    "Attack",
    "Defend",
    "Items",
    "All Actions",
    "Flee",
)


def guardable_enemy_charge_active(enemy: Any) -> bool:
    """Whether an opponent is openly preparing an attack with a Defend response."""
    return any(
        (
            getattr(skill, "guardable_charge", False)
            or getattr(skill, "ability_id", None)
            in {
                "focused_disintegrate",
                "focused_photon_sphere",
                "petrifying_gaze",
                "wendigo_crushing_blow",
                "minotaur_rush",
                "cerberus_maul",
            }
        )
        and getattr(skill, "charging", False)
        for skill in getattr(enemy, "spellbook", {}).get("Skills", {}).values()
    )


@dataclass(frozen=True)
class CombatActionPresentation:
    """A selectable combat action with its current engine-derived availability."""

    action_id: str
    display_name: str
    engine_action: str
    choice: str | None
    availability: ActionAvailability
    description: str = ""
    reference: ActionReference | None = None
    icon_key: str = "unknown"

    @property
    def enabled(self) -> bool:
        """Return whether this presentation entry may be committed."""
        return self.availability.available

    @property
    def display_label(self) -> str:
        """Return text-complete menu content without relying on color alone."""
        if self.enabled or not self.availability.reason:
            return self.display_name
        return f"{self.display_name} — {self.availability.reason}"

    @property
    def shortcut_name(self) -> str:
        """Return the compact ability name without category or MP cost."""
        name = self.display_name.removeprefix("Spell: ").removeprefix("Skill: ")
        return re.sub(r" \(\d+ MP\)$", "", name)


@dataclass(frozen=True)
class ShortcutSlotPresentation:
    """One persisted shortcut slot and its current resolved action, if any."""

    index: int
    reference: ActionReference | None
    action: CombatActionPresentation | None

    @property
    def display_label(self) -> str:
        """Return an accessible one-based shortcut label."""
        prefix = f"{self.index + 1}. "
        if self.action is not None:
            return prefix + self.action.display_label
        if self.reference is not None:
            return prefix + "Unavailable assignment"
        return prefix + "Empty"


@dataclass(frozen=True)
class CombatInterfaceSnapshot:
    """Read-only core state consumed by combat presentation layers."""

    shortcuts: tuple[ShortcutSlotPresentation, ...]
    all_actions: tuple[CombatActionPresentation, ...]
    resources: tuple[CombatResourcePresentation, ...]
    timeline: tuple[TimelineEntry, ...]
    environmental_effects: tuple[EnvironmentalEffectPresentation, ...] = ()


def _slug(value: object) -> str:
    """Return a stable display-only key without serializing legacy class names."""
    parts = "".join(character.lower() if character.isalnum() else " " for character in str(value))
    return "_".join(part for part in parts.split() if part)


def _active_abilities(player: Any) -> Iterable[tuple[str, str, Any]]:
    """Yield learned combat-active spellbook abilities in acquisition order."""
    spellbook = getattr(player, "spellbook", {}) or {}
    for book, engine_action in (("Spells", "Cast Spell"), ("Skills", "Use Skill")):
        for name, ability in (spellbook.get(book, {}) or {}).items():
            if getattr(ability, "passive", False) or getattr(ability, "exploration_cast", False):
                continue
            yield engine_action, str(name), ability


def action_reference_for_ability(ability: Any) -> ActionReference | None:
    """Return the persisted slug reference for a learned active ability."""
    from ..abilities.catalog import ensure_catalog_ability_identity

    ensure_catalog_ability_identity(ability)
    ability_id = getattr(ability, "ability_id", None)
    if not isinstance(ability_id, str) or not ability_id:
        return None
    return ActionReference(ActionReferenceKind.ABILITY, ability_id)


def _ability_availability(
    player: Any,
    ability: Any,
    *,
    engine: Any | None = None,
    engine_action: str = "",
    choice: str | None = None,
) -> ActionAvailability:
    """Return presentation availability without duplicating target legality in UI."""
    name = str(getattr(ability, "name", "Ability"))
    if getattr(ability, "passive", False):
        return ActionAvailability(
            ActionAvailabilityCode.CLASS_RESTRICTED, f"{name} is passive and cannot be activated."
        )
    resource_type = str(getattr(ability, "resource_type", "") or "")
    bypasses_magic_block = resource_type in {"Resolve", "Oath Conviction"}
    cost = int(getattr(ability, "cost", 0) or 0)
    if getattr(player, "anti_magic_active", False) and cost > 0 and not bypasses_magic_block:
        return ActionAvailability(
            ActionAvailabilityCode.BLOCKED_BY_STATUS,
            f"MP Lock blocks {name}, which requires {cost} MP.",
        )
    silence = (getattr(player, "status_effects", {}) or {}).get("Silence")
    if getattr(silence, "active", False) and cost > 0 and not bypasses_magic_block:
        return ActionAvailability(
            ActionAvailabilityCode.BLOCKED_BY_STATUS,
            f"Silence blocks {name}, which requires {cost} MP.",
        )
    mana = getattr(player, "mana", None)
    if mana is not None and cost > int(getattr(mana, "current", 0) or 0):
        return ActionAvailability(
            ActionAvailabilityCode.INSUFFICIENT_MP,
            f"{name} requires {cost} MP; you have {int(getattr(mana, 'current', 0) or 0)} MP.",
        )
    if getattr(ability, "weapon", False):
        is_disarmed = getattr(player, "is_disarmed", None)
        if callable(is_disarmed) and is_disarmed():
            return ActionAvailability(
                ActionAvailabilityCode.WRONG_EQUIPMENT, f"{name} requires a usable weapon."
            )
    # Class modules depend on the item/ability facade during startup.
    from ..classes import mage_mechanics

    conjuration_reason = mage_mechanics.conjuration_unavailable_reason(
        player, ability, engine=engine
    )
    if conjuration_reason:
        return ActionAvailability(ActionAvailabilityCode.CLASS_RESTRICTED, conjuration_reason)
    is_available = getattr(ability, "is_available", None)
    if callable(is_available):
        try:
            currently_available = bool(is_available(player, getattr(engine, "defender", None)))
        except TypeError:
            currently_available = bool(is_available(player))
        if not currently_available:
            if resource_type:
                return ActionAvailability(
                    ActionAvailabilityCode.INSUFFICIENT_CLASS_RESOURCE,
                    f"{name} requires {resource_type}.",
                )
            return ActionAvailability(
                ActionAvailabilityCode.CLASS_RESTRICTED,
                str(
                    getattr(ability, "unavailable_reason", "")
                    or (
                        f"{ability.name}: {getattr(ability, 'description', 'Requirements are not met.')}"
                    )
                ),
            )
    target_scope = getattr(engine, "target_scope_for_action", None)
    encounter = getattr(engine, "encounter", None)
    if callable(target_scope) and encounter is not None:
        scope = target_scope(engine_action, choice)
        scope_name = str(getattr(scope, "value", scope))
        if scope_name == "single_opponent" and not getattr(encounter, "living_members", ()):
            return ActionAvailability(
                ActionAvailabilityCode.NO_LEGAL_TARGET, f"No legal target for {name}."
            )
    return ActionAvailability()


def learned_action_presentations(
    player: Any,
    *,
    engine: Any | None = None,
) -> tuple[CombatActionPresentation, ...]:
    """List every learned active combat action, including unavailable entries."""
    # Character imports combat contracts before the ability package is initialized.
    from ..abilities.descriptions import composed_description
    from ..abilities.presentation import ability_icon_key

    entries: list[CombatActionPresentation] = []
    for engine_action, name, ability in _active_abilities(player):
        reference = action_reference_for_ability(ability)
        action_id = (
            reference.action_id if reference else f"runtime.{_slug(engine_action)}.{_slug(name)}"
        )
        category = "Spell" if engine_action == "Cast Spell" else "Skill"
        book = "Spells" if engine_action == "Cast Spell" else "Skills"
        cost = int(getattr(ability, "cost", 0) or 0)
        cost_text = f" ({cost} MP)" if cost else ""
        entries.append(
            CombatActionPresentation(
                action_id=action_id,
                display_name=f"{category}: {name}{cost_text}",
                engine_action=engine_action,
                choice=name,
                availability=_ability_availability(
                    player,
                    ability,
                    engine=engine,
                    engine_action=engine_action,
                    choice=name,
                ),
                description=composed_description(player, ability, in_combat=engine is not None),
                reference=reference,
                icon_key=ability_icon_key(book, ability),
            )
        )
    return tuple(entries)


def normalize_shortcuts(player: Any) -> tuple[ActionReference | None, ...]:
    """Keep six persisted slots and auto-fill a new layout without overwriting edits."""
    raw = list(getattr(player, "action_bar_assignments", ()) or ())[:SHORTCUT_SLOT_COUNT]
    raw.extend([None] * (SHORTCUT_SLOT_COUNT - len(raw)))
    assignments: list[ActionReference | None] = [
        entry if isinstance(entry, ActionReference) else None for entry in raw
    ]
    if not bool(getattr(player, "action_bar_autofill_complete", False)):
        assigned = {entry for entry in assignments if entry is not None}
        candidates = [
            entry.reference
            for entry in learned_action_presentations(player)
            if entry.reference is not None and entry.reference not in assigned
        ]
        for index, assignment in enumerate(assignments):
            if assignment is None and candidates:
                assignments[index] = candidates.pop(0)
        player.action_bar_autofill_complete = True
    normalized = tuple(assignments)
    player.action_bar_assignments = normalized
    return normalized


def assign_shortcut(
    player: Any, slot_index: int, reference: ActionReference | None
) -> tuple[ActionReference | None, ...]:
    """Assign, clear, or rearrange one persisted shortcut without spending a turn."""
    if not 0 <= slot_index < SHORTCUT_SLOT_COUNT:
        raise IndexError("shortcut slot index must be between 0 and 5")
    assignments = list(normalize_shortcuts(player))
    assignments[slot_index] = reference
    player.action_bar_assignments = tuple(assignments)
    return player.action_bar_assignments


def shortcut_presentations(
    player: Any,
    *,
    engine: Any | None = None,
) -> tuple[ShortcutSlotPresentation, ...]:
    """Resolve six shortcut slots against the current learned-action catalog."""
    by_reference = {
        entry.reference: entry
        for entry in learned_action_presentations(player, engine=engine)
        if entry.reference is not None
    }

    def resolve(reference: ActionReference | None) -> CombatActionPresentation | None:
        if reference is None:
            return None
        if reference.kind is ActionReferenceKind.ABILITY:
            return by_reference.get(reference)
        inventory = getattr(player, "inventory", {}) or {}
        item_stack = inventory.get(reference.action_id, ())
        if not item_stack:
            return CombatActionPresentation(
                action_id=f"item.{_slug(reference.action_id)}",
                display_name=reference.action_id,
                engine_action="Use Item",
                choice=reference.action_id,
                availability=ActionAvailability(
                    ActionAvailabilityCode.MISSING_ITEM,
                    "Assigned item is unavailable.",
                ),
                reference=reference,
                icon_key="unknown",
            )
        return CombatActionPresentation(
            action_id=f"item.{_slug(reference.action_id)}",
            display_name=f"Item: {reference.action_id} ({len(item_stack)})",
            engine_action="Use Item",
            choice=reference.action_id,
            availability=ActionAvailability(),
            reference=reference,
            icon_key="unknown",
        )

    return tuple(
        ShortcutSlotPresentation(index, reference, resolve(reference))
        for index, reference in enumerate(normalize_shortcuts(player))
    )


def combat_resource_presentations(
    player: Any, target: Any | None = None
) -> tuple[CombatResourcePresentation, ...]:
    """Adapt class-kit resource providers into stable, text-complete HUD rows."""
    from ..classes import promotion_kits

    rows = promotion_kits.status_summary_rows(player, target)
    resources: list[CombatResourcePresentation] = []
    for priority, (label, state_text) in enumerate(rows):
        key = _slug(label)
        ready = any(token in state_text.lower() for token in ("ready", "full", "primed"))
        resources.append(
            CombatResourcePresentation(
                stable_key=f"class_resource.{key}",
                label=label,
                priority=priority,
                icon_key=f"resource.{key}",
                state_text=state_text,
                ready=ready,
            )
        )
    return tuple(resources)


def environmental_effect_presentations(player: Any) -> tuple[EnvironmentalEffectPresentation, ...]:
    """Return active world modifiers for every frontend without tile-type checks."""
    if not getattr(player, "anti_magic_active", False):
        return ()
    return (
        EnvironmentalEffectPresentation(
            stable_key="environment.anti_magic_field",
            label="MP Lock",
            detail="Abilities that require MP are blocked; MP-free skills remain usable.",
            icon_label="MP",
        ),
    )


def combat_interface_snapshot(engine: Any, player: Any) -> CombatInterfaceSnapshot:
    """Build the complete read-only combat interface state from engine-owned rules."""
    timeline_entries = getattr(engine, "timeline_entries", None)
    timeline = tuple(timeline_entries(6)) if callable(timeline_entries) else ()
    target = None
    focused_enemy = getattr(engine, "_focused_enemy", None)
    if callable(focused_enemy):
        target = focused_enemy()
    return CombatInterfaceSnapshot(
        shortcuts=shortcut_presentations(player, engine=engine),
        all_actions=learned_action_presentations(player, engine=engine),
        resources=combat_resource_presentations(player, target),
        timeline=timeline,
        environmental_effects=environmental_effect_presentations(player),
    )


def combat_item_is_usable(item: Any, *, support_only: bool = False) -> bool:
    """Return the shared combat item picker eligibility."""
    subtyp = getattr(item, "subtyp", "")
    if (
        subtyp in {"Health", "Mana", "Elixir", "Status"}
        or getattr(item, "name", "") == "Water Bladder"
    ):
        return True
    if support_only:
        return False
    if subtyp == "Scroll":
        return hasattr(item, "spell")
    return False


def combat_spell_is_selectable(name: str, spell: Any) -> bool:
    """Keep exploration-only and movement spells out of the combat picker."""
    return (
        not getattr(spell, "passive", False)
        and not getattr(spell, "exploration_cast", False)
        and (getattr(spell, "subtyp", None) != "Movement" or name == "Volitation")
        and name not in {"Teleport", "Set Teleport"}
    )


def inscribed_scroll_choices(actor: Any) -> tuple[str, ...]:
    """Inventory keys of stolen spell scrolls for either frontend."""
    from .. import items

    return tuple(
        name
        for name, stack in actor.inventory.items()
        if stack and isinstance(stack[0], items.InscribedSpellScroll)
    )


def spell_theft_choices(actor: Any) -> tuple[str, ...]:
    """Spells and scrolls accepted by the Steal As Well picker."""
    return (
        *(
            name
            for name, spell in actor.spellbook["Spells"].items()
            if spell.subtyp not in {"Support", "Movement"} and spell.cost <= actor.mana.current
        ),
        *inscribed_scroll_choices(actor),
    )


def living_summon_names(actor: Any) -> tuple[str, ...]:
    """Select only the owner's living roster members."""
    summons = getattr(actor, "summons", {}) or {}
    return tuple(
        name
        for name, summon in summons.items()
        if not callable(getattr(summon, "is_alive", None)) or summon.is_alive()
    )


def contract_terms(quote: dict[str, Any]) -> tuple[str, ...]:
    """Present the actual shared patron quote, including permanent costs."""
    costs = quote["costs"]
    lines = [
        f"{quote['patron']} demands {costs['gold']} gold.",
        f"Misbehavior risk: {int(quote['misbehavior_chance'] * 100)}%",
    ]
    if costs.get("item"):
        lines.append("Additional demand: one potion.")
    permanent = costs.get("permanent")
    if permanent:
        lines.append(f"Additional demand: permanent {permanent['amount']} {permanent['stat']}.")
    return tuple(lines)


def combat_skill_is_selectable(player_char, skill, target=None, *, is_resolve_skill=False):
    """Shared equipment, class-state and target requirements for skill choosers."""
    from ..classes import grandmaster, promotion_kits

    if getattr(skill, "passive", False):
        return False
    if not promotion_kits.combat_skill_visible(player_char, skill):
        return False

    if (
        getattr(player_char, "anti_magic_active", False)
        and int(getattr(skill, "cost", 0) or 0) > 0
        and not is_resolve_skill
        and getattr(skill, "resource_type", None) != "Oath Conviction"
    ):
        return False
    silence = getattr(player_char, "status_effects", {}).get("Silence")
    if (
        getattr(silence, "active", False)
        and not is_resolve_skill
        and getattr(skill, "resource_type", None) != "Oath Conviction"
        and int(getattr(skill, "cost", 0) or 0) > 0
    ):
        return False

    if getattr(skill, "name", None) == "Shield Slam":
        offhand = getattr(player_char, "equipment", {}).get("OffHand")
        return getattr(offhand, "subtyp", None) == "Shield"

    if getattr(skill, "name", None) == "Mortal Strike":
        weapon = getattr(player_char, "equipment", {}).get("Weapon")
        if int(getattr(weapon, "handed", 0) or 0) != 2:
            return False

    if is_resolve_skill:
        offhand = getattr(player_char, "equipment", {}).get("OffHand")
        if getattr(offhand, "subtyp", None) != "Shield":
            return False

    class_name = getattr(getattr(player_char, "cls", None), "name", "")
    if getattr(skill, "weapon", False) and player_char.is_disarmed() and "Monk" not in class_name:
        return False

    availability = getattr(skill, "is_available", None)
    if callable(availability) and not availability(player_char, target):
        return False

    art_name = getattr(skill, "name", None)
    if art_name in grandmaster.ART_WEAPON_TYPES:
        return grandmaster.matching_weapon_for_art_equipped(player_char, art_name)

    if art_name in {entry["name"] for entry in promotion_kits.RESOLVE_SURGES}:
        return promotion_kits.resolve_surge_available(player_char, art_name)

    if getattr(skill, "_requires_incapacitated", False):
        incapacitated = getattr(target, "incapacitated", None)
        if target is None or not callable(incapacitated) or not incapacitated():
            return False

    return True
