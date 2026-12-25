"""Opening hazards and control recovery, before periodic damage."""

from __future__ import annotations

from typing import Any

from src.core.randomness import gameplay_random as random

from .status_tick_contract import StatusTickHooks


def tick_stasis(character: Any) -> str | None:
    """Tick suspended time, returning a message when the remaining turn must be skipped."""
    stasis_turns = max(
        0,
        int(getattr(character, "_temporary_stasis_turns", 0) or 0),
    )
    if stasis_turns:
        character._temporary_stasis_turns = stasis_turns - 1
        if character._temporary_stasis_turns <= 0:
            delattr(character, "_temporary_stasis_turns")
            stun = character.status_effects.get("Stun")
            if stun is not None and stun.source == "Temporary Stasis":
                stun.active = False
                stun.duration = 0
                stun.source = ""
            return f"Time resumes around {character.name}.\n"
        return f"{character.name} remains suspended outside time.\n"
    return None


def tick_opening(character: Any, hooks: StatusTickHooks) -> tuple[str, bool]:
    """Advance pre-damage timers and return whether later ticks may run."""
    status_text = ""
    haunted_turns = max(0, int(getattr(character, "haunted_turns", 0) or 0))
    if haunted_turns:
        character.haunted_turns = haunted_turns - 1
        if random.randint(1, 20) > int(getattr(character.stats, "wisdom", 0) or 0):
            fear = character.status_effects["Fear"]
            fear.active = True
            fear.duration = max(1, int(fear.duration or 0))
            fear.source = "Sciophobia"
            status_text += f"The haunting fills {character.name} with fear.\n"
    status_text += hooks.tick_start_of_turn_hooks(character)
    temporary_health = getattr(character, "temporary_health", None)
    if isinstance(temporary_health, dict):
        temporary_health["turns"] = max(0, int(temporary_health.get("turns", 0) or 0) - 1)
        if temporary_health["turns"] <= 0:
            source = str(temporary_health.get("source") or "inflated health")
            status_text += f"{character.name}'s {source} dissolves.\n"
            character.temporary_health = None
    polymorph = character.status_effects.get("Polymorph")
    if polymorph is not None and polymorph.active:
        polymorph.duration -= 1
        if polymorph.duration <= 0:
            status_text += f"{character.name} returns to their true form.\n"
            hooks.clear_effect(character, "Polymorph")
    for expired in hooks.tick_technique_stacks(character):
        status_text += f"{character.name}'s {expired} technique fades.\n"
    if character.status_effects["Doom"].active:
        character.status_effects["Doom"].duration -= 1
        if not character.status_effects["Doom"].duration:
            status_text += f"The Doom countdown has expired and so has {character.name}!\n"
            character.health.current = 0
            return status_text, False
    status_text += hooks.tick_delayed_bolts(character)
    if not character.is_alive():
        return status_text, False
    toxin_death = int(getattr(character, "_toxin_death_turns", 0) or 0)
    if toxin_death > 0:
        character._toxin_death_turns = toxin_death - 1
        if character._toxin_death_turns <= 0:
            character.health.current = 0
            status_text += f"{character.name} succumbs to the toxin.\n"
            return status_text, False
    toxin_petrify = int(getattr(character, "_toxin_petrify_turns", 0) or 0)
    if toxin_petrify > 0:
        character._toxin_petrify_turns = toxin_petrify - 1
        if character._toxin_petrify_turns <= 0:
            stone = character.status_effects.get("Stone")
            if stone is not None:
                stone.active = True
            status_text += f"{character.name} is petrified by the toxin.\n"
    if character.magic_effects["Ice Block"].active:
        character.magic_effects["Ice Block"].duration -= 1
        gain_perc = 0.10 * (1 + (character.stats.intel / 30))
        # An authored encounter can bound its own recovery without changing
        # player Ice Block or the other enemies using the shared spell.
        gain_perc = min(gain_perc, getattr(character, "ice_block_recovery_cap", gain_perc))
        health_gain = min(
            character.health.max - character.health.current, int(character.health.max * gain_perc)
        )
        health_gain = int(health_gain * character.healing_received_multiplier())
        character.health.current += health_gain
        mana_gain = min(
            character.mana.max - character.mana.current, int(character.mana.max * gain_perc)
        )
        character.mana.current += mana_gain
        status_text += f"{character.name} regens {health_gain} health and {mana_gain} mana.\n"
        if health_gain > 0:
            character._emit_status_tick_event(
                character, "Ice Block", health_gain, "healing", source="Ice Block"
            )
        if not character.magic_effects["Ice Block"].duration:
            status_text += f"The ice block around {character.name} melts.\n"
            hooks.clear_effect(character, "Ice Block")
        else:
            return status_text, False
    return status_text, True


def tick_prone_recovery(character: Any, hooks: StatusTickHooks) -> str:
    """Advance shackles and ordinary Prone recovery in their established order."""
    status_text = ""
    shackles = getattr(character, "conjured_shackles", None)
    if isinstance(shackles, dict) and character.physical_effects["Prone"].active:
        shackles["turns"] = max(0, int(shackles.get("turns", 0) or 0) - 1)
        unbreakable = bool(shackles.get("unbreakable", False))
        strength_roll = (
            -1
            if unbreakable
            else random.randint(
                max(0, character.stats.strength // 2),
                max(1, character.stats.strength),
            )
        )
        if not unbreakable and strength_roll >= int(shackles.get("difficulty", 1) or 1):
            character.physical_effects["Prone"].active = False
            character.conjured_shackles = None
            status_text += f"{character.name} breaks free of the conjured shackles.\n"
        elif shackles["turns"] <= 0:
            character.physical_effects["Prone"].active = False
            character.conjured_shackles = None
            status_text += f"The shackles around {character.name} disappear.\n"
        else:
            status_text += (
                f"Reality itself keeps {character.name} shackled.\n"
                if unbreakable
                else f"{character.name} struggles against the conjured shackles.\n"
            )
    if (
        character.physical_effects["Prone"].active
        and not isinstance(getattr(character, "conjured_shackles", None), dict)
        and not getattr(character, "_primal_trance_active", False)
        and all(
            [
                not character.status_effects["Stun"].active,
                not character.status_effects["Sleep"].active,
            ]
        )
    ):
        character.physical_effects["Prone"].duration = max(
            0,
            character.physical_effects["Prone"].duration - hooks.prone_recovery_bonus(character),
        )
        if not random.randint(0, character.physical_effects["Prone"].duration) or random.randint(
            0, character.check_mod("luck", luck_factor=10)
        ):
            hooks.clear_effect(character, "Prone")
            status_text += f"{character.name} is no longer prone.\n"
        else:
            character.physical_effects["Prone"].duration -= 1
            status_text += f"{character.name} is still prone.\n"
    return status_text
