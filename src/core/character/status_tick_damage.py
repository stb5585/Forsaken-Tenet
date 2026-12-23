"""Periodic damage, persistent afflictions and Hallowed Ground."""

from __future__ import annotations

from typing import Any

from src.core.randomness import gameplay_random as random

from .status_tick_contract import StatusTickHooks


def tick_poison(character: Any, hooks: StatusTickHooks) -> str:
    """Resolve poison damage, resistance and expiry."""
    status_text = ""
    if character.status_effects["Poison"].active:
        character.status_effects["Poison"].duration -= 1
        poison_damage = max(1, int(character.status_effects["Poison"].extra * 1.50))
        resist_div = max(0, character.stats.con // 15)
        if not random.randint(0, resist_div):
            character.health.current -= poison_damage
            status_text += (
                f"The poison damages {character.name} for {poison_damage} health points.\n"
            )
            character._emit_status_tick_event(
                character, "Poison", poison_damage, "damage", source="Poison"
            )
        else:
            status_text += f"{character.name} resisted the poison.\n"
        if not character.status_effects["Poison"].duration:
            hooks.clear_effect(character, "Poison")
            status_text += f"The poison has left {character.name}.\n"
    return status_text


def tick_dot(character: Any, hooks: StatusTickHooks) -> str:
    """Resolve magical damage, corruption propagation and expiry."""
    status_text = ""
    if character.magic_effects["DOT"].active:
        character.magic_effects["DOT"].duration -= 1
        dot_damage = int(character.magic_effects["DOT"].extra or 0)
        dot_source = character.magic_effects["DOT"].source
        if dot_source.lower().startswith("corruption"):
            payload = getattr(character, "_corruption_payload", {})
            caster = payload.get("caster") if isinstance(payload, dict) else None
            if "Festering Anguish" in getattr(caster, "spellbook", {}).get("Skills", {}):
                dot_damage = max(1, int(dot_damage * 1.25))
                character.magic_effects["DOT"].extra = dot_damage
        is_burn = dot_source.lower() in {
            "burn",
            "fire",
            "volcano",
            "fireball",
            "firestorm",
            "hellfire",
        }
        if dot_damage <= 0:
            # Defensive guard: DOT should always have positive damage,
            # but some effect paths may leave .extra unset/zero.
            hooks.clear_effect(character, "DOT")
            character.magic_effects["DOT"].duration = 0
        else:
            if not random.randint(0, character.check_mod("magic def") // dot_damage):
                character.health.current -= dot_damage
                if is_burn:
                    status_text += f"{character.name} burns for {dot_damage} health points.\n"
                else:
                    status_text += (
                        f"The magic damages {character.name} for {dot_damage} health points.\n"
                    )
                character._emit_status_tick_event(
                    character,
                    "DOT",
                    dot_damage,
                    "damage",
                    source="Burn" if is_burn else "DOT",
                )
            else:
                if is_burn:
                    status_text += f"{character.name} resisted the flames.\n"
                else:
                    status_text += f"{character.name} resisted the magic.\n"
            if dot_source.lower().startswith("corruption"):
                status_text += hooks.spread_corruption(character)
            if not character.magic_effects["DOT"].duration:
                hooks.clear_effect(character, "DOT")
                if is_burn:
                    status_text += f"The flames around {character.name} burn out.\n"
                else:
                    status_text += f"The magic affecting {character.name} has worn off.\n"
    return status_text


def tick_afflictions(character: Any, hooks: StatusTickHooks) -> str:
    """Advance persistent afflictions and fracture damage."""
    status_text = ""
    status_text += hooks.tick_persistent_afflictions(character)
    fractures = getattr(character, "fractures", {})
    if fractures.get("Ribs") or fractures.get("Exoskeleton"):
        fracture_damage = max(1, int(character.health.max * 0.05))
        character.health.current = max(0, character.health.current - fracture_damage)
        status_text += f"{character.name}'s fracture deals {fracture_damage} damage.\n"
    return status_text


def tick_hallowed_ground(character: Any, hooks: StatusTickHooks) -> str:
    """Resolve the existing damage or healing payload."""
    status_text = ""
    hallowed_ground = character.magic_effects.get("Hallowed Ground")
    if hallowed_ground is not None and hallowed_ground.active:
        hallowed_ground.duration -= 1
        payload = hallowed_ground.extra if isinstance(hallowed_ground.extra, dict) else {}
        if payload.get("mode") == "damage":
            damage = max(1, int(payload.get("amount", 0) or 0))
            character.health.current -= damage
            status_text += f"Sacred light damages {character.name} for {damage} " "holy damage.\n"
            character._emit_status_tick_event(
                character,
                "Hallowed Ground",
                damage,
                "damage",
                source="Hallowed Ground",
            )
        elif payload.get("mode") == "healing":
            healing = max(1, int(payload.get("amount", 0) or 0))
            healing = int(healing * character.healing_received_multiplier())
            healing = max(
                0,
                min(healing, character.health.max - character.health.current),
            )
            character.health.current += healing
            status_text += f"Hallowed Ground heals {character.name} for {healing} " "hit points.\n"
            if healing > 0:
                character._emit_status_tick_event(
                    character,
                    "Hallowed Ground",
                    healing,
                    "healing",
                    source="Hallowed Ground",
                )
        if hallowed_ground.duration <= 0:
            status_text += "The sacred light fades from the ground.\n"
            hooks.clear_effect(character, "Hallowed Ground")
    return status_text


def tick_bleed(character: Any, hooks: StatusTickHooks) -> str:
    """Resolve bleed, resistance and the last-tick damage marker."""
    status_text = ""
    if character.physical_effects["Bleed"].active:
        character.physical_effects["Bleed"].duration -= 1
        bleed_damage = max(1, int(character.physical_effects["Bleed"].extra * 0.75))
        bleed_damage = max(
            1,
            int(bleed_damage * hooks.pain_tolerance_bleed_multiplier(character)),
        )
        if not random.randint(0, character.stats.con // 10):
            character.health.current -= bleed_damage
            character._last_bleed_tick_damage = bleed_damage
            status_text += f"{character.name} bleeds for {bleed_damage} health points.\n"
            character._emit_status_tick_event(
                character, "Bleed", bleed_damage, "damage", source="Bleed"
            )
        else:
            status_text += f"{character.name} resisted the bleed.\n"
        if not character.physical_effects["Bleed"].duration:
            hooks.clear_effect(character, "Bleed")
            status_text += f"{character.name}'s wounds have healed and is no longer bleeding.\n"
    return status_text
