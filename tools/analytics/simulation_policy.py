"""Conservative automatic player policy for balance simulations."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.core.combat.battle_engine import BattleEngine
    from src.core.player import Player


def _is_combat_offense(ab) -> bool:
    """
    Best-effort classifier for "worth spending a turn on" actions.

    The base game has many non-damaging combat-legal abilities
    (buffs, utility, resource conversion). For analytics we want a
    policy that doesn't soft-lock on e.g. Mana Tap spam.
    """
    if ab is None or getattr(ab, "passive", False):
        return False
    if getattr(ab, "combat", True) is False:
        return False
    nm = str(getattr(ab, "name", "") or "")
    if nm in {"Inspect", "Reveal", "Teleport", "Sanctuary"}:
        return False
    typ = str(getattr(ab, "typ", "") or "")
    sub = str(getattr(ab, "subtyp", "") or "")
    if typ == "Movement" or sub in {"Truth", "Movement"}:
        return False
    # Treat explicit heals/support as non-offensive for selection.
    if sub in {"Heal", "Support"}:
        return False

    # Weapon-based skills are almost always offensively useful.
    if bool(getattr(ab, "weapon", False)):
        return True

    # Data-driven abilities expose effect objects; classify those.
    effects = getattr(ab, "_effects", None)
    if effects:
        non_offense = {
            "ResourceConvertEffect",
            "HealEffect",
            "RegenEffect",
            "ShieldEffect",
            "AttackBuffEffect",
            "DefenseBuffEffect",
            "MagicBuffEffect",
            "SpeedBuffEffect",
            "MultiStatBuffEffect",
            "ResistanceEffect",
            "DynamicStatBuffEffect",
            "CleanseEffect",
            "DispelEffect",
            "FullDispelEffect",
            "MagicEffectApplyEffect",
            "MagicEffectToggleEffect",
            "PowerUpActivateEffect",
            "SetFlagEffect",
            "InspectEffect",
            "RevealEffect",
            "TotemEffect",
            "TransformEffect",
            "ResurrectionEffect",
            "ConsumeItemEffect",
            "DestroyMetalEffect",
        }
        for eff in effects:
            if type(eff).__name__ not in non_offense:
                return True
        return False

    return True


def _is_damage_ability(ab) -> bool:
    """Return True if the ability is likely to affect enemy HP."""
    if ab is None:
        return False
    if bool(getattr(ab, "weapon", False)):
        return True
    effects = getattr(ab, "_effects", None)
    if not effects:
        return False
    for eff in effects:
        nm = type(eff).__name__
        # Explicit non-damaging utility effects.
        if nm in {"StealEffect", "MugEffect", "InspectEffect", "RevealEffect"}:
            continue
        # Common damage indicators.
        if (
            "Damage" in nm
            or "Drain" in nm
            or "Lifesteal" in nm
            or "Kill" in nm
            or nm
            in {
                "GoldTossEffect",
                "SlotMachineEffect",
                "LickEffect",
                "GoblinPunchEffect",
                "CrushEffect",
                "DisintegrateEffect",
                "DevourEffect",
                "StompEffect",
                "BreathDamageEffect",
            }
            or any(k in nm for k in ("Punch", "Crush", "Lick", "Toss", "Breath", "Devour", "Stomp"))
        ):
            return True
    return False


def _best_item(inv, subtyp: str) -> str | None:
    best_key = None
    best_score = -1.0
    for key, lst in inv.items():
        if not lst:
            continue
        itm = lst[0]
        if getattr(itm, "subtyp", None) != subtyp:
            continue
        # Prefer larger % potions when available.
        score = float(getattr(itm, "percent", 0.0) or 0.0)
        if score > best_score:
            best_score = score
            best_key = key
    return best_key


def _skill_score(name: str, ab, defender) -> float:
    # Avoid analytics degeneracy: these are valuable in the real game,
    # but in the simulator they waste turns or end fights early.
    if name in {"Steal", "Mug", "Inspect", "Reveal", "Smoke Screen"}:
        return -1e9
    # Don't spam Disarm into natural weapons / already-disarmed targets.
    if name == "Disarm":
        try:
            if (
                getattr(defender, "physical_effects", {}).get("Disarm")
                and defender.physical_effects["Disarm"].active
            ):
                return -1e9
            if hasattr(defender, "can_be_disarmed") and not defender.can_be_disarmed():
                return -1e9
        except (AttributeError, KeyError, TypeError):
            return -1e9
    score = 0.0
    if _is_damage_ability(ab):
        score += 100.0
    if bool(getattr(ab, "weapon", False)):
        score += 50.0
    # Prefer status/control over pure utility when it's the best available.
    if name in {"Pocket Sand", "Sleeping Powder", "Disarm"}:
        score += 10.0
    if name == "Conduit Command":
        score += 25.0
    return score


def select_default_action(
    engine: BattleEngine,
    *,
    char1: Player,
    paired_policy: bool,
    turns: int,
    max_turns: int,
) -> tuple[str, str | None]:
    """Choose a player-side action using the existing simulator heuristics."""
    attacker = engine.attacker
    defender = engine.defender
    if attacker is None or defender is None:
        return "Attack", None

    # Meta-actions (summons/totems) first: these are major class-defining levers.
    if (
        attacker == char1
        and "Summon" in engine.available_actions
        and getattr(char1, "summons", None)
        and not getattr(engine, "summon_active", False)
    ):
        choice = next(iter(char1.summons.keys()))
        return "Summon", choice
    if (
        attacker == char1
        and "Totem" in engine.available_actions
        and not (attacker.magic_effects.get("Totem") and attacker.magic_effects["Totem"].active)
    ):
        return "Totem", "Earth"

    # Heal when low (self-targeting heal spells are handled by engine)
    try:
        hp_pct = attacker.health.current / max(1, attacker.health.max)
    except (AttributeError, TypeError, ZeroDivisionError):
        hp_pct = 1.0
    try:
        mp_pct = attacker.mana.current / max(1, attacker.mana.max)
    except (AttributeError, TypeError, ZeroDivisionError):
        mp_pct = 1.0

    # Use items under pressure (keeps simulator closer to real PvE play).
    # This is intentionally conservative: only fire when resources are critical.
    try:
        inv = getattr(attacker, "inventory", {}) or {}

        if (
            (not paired_policy or turns <= max(1, int(max_turns * 0.6)))
            and "Use Item" in engine.available_actions
            and inv
        ):
            # If both HP/MP are critical and we have an elixir, prefer it.
            if hp_pct <= 0.25 and mp_pct <= 0.20:
                el = _best_item(inv, "Elixir")
                if el:
                    return "Use Item", el
            if hp_pct <= 0.25:
                hp = _best_item(inv, "Health")
                if hp:
                    return "Use Item", hp
            # Mana potions: only if we are resource-starved and could plausibly cast something.
            if mp_pct <= 0.15 and (
                not attacker.status_effects.get("Silence")
                or not attacker.status_effects["Silence"].active
            ):
                mp = _best_item(inv, "Mana")
                if mp:
                    return "Use Item", mp
    except (AttributeError, KeyError, TypeError):
        pass

    if (not paired_policy or turns < int(max_turns * 0.6) or max_turns == 1) and (
        hp_pct < 0.35
        and "Spells" in attacker.spellbook
        and not attacker.status_effects["Silence"].active
    ):
        for nm, sp in attacker.spellbook["Spells"].items():
            if getattr(sp, "subtyp", "") in ["Heal", "Support"]:
                if getattr(attacker, "mana", None) and attacker.mana.current >= getattr(
                    sp, "cost", 0
                ):
                    return "Cast Spell", nm

    # Note: "Smoke Screen" is primarily an escape tool (it triggers flee logic in BattleEngine),
    # so the simulator intentionally does not use it as a defensive/accuracy-denial opener.

    # Offensive spell if affordable
    if "Spells" in attacker.spellbook and not attacker.status_effects["Silence"].active:
        for nm, sp in attacker.spellbook["Spells"].items():
            if _is_combat_offense(sp) and _is_damage_ability(sp):
                if attacker.mana.current >= getattr(sp, "cost", 0):
                    return "Cast Spell", nm
        if not paired_policy:
            for nm, sp in attacker.spellbook["Spells"].items():
                if _is_combat_offense(sp):
                    if attacker.mana.current >= getattr(sp, "cost", 0):
                        return "Cast Spell", nm
    # Offensive skill if affordable
    if "Skills" in attacker.spellbook:

        best = None
        best_score = -1e9
        for nm, sk in attacker.spellbook["Skills"].items():
            if not _is_combat_offense(sk):
                continue
            if paired_policy and bool(getattr(sk, "weapon", False)):
                is_disarmed = getattr(attacker, "is_disarmed", None)
                if callable(is_disarmed) and is_disarmed():
                    continue
            if attacker.mana.current < getattr(sk, "cost", 0):
                continue
            sc = _skill_score(nm, sk, defender)
            if sc > best_score:
                best_score = sc
                best = nm
        if best is not None and (best_score > 0 or (not paired_policy and best_score > -1e8)):
            return "Use Skill", best

    return "Attack", None
