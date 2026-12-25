"""Character status, healing, and effect-lifecycle behavior."""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.core.randomness import gameplay_random as random

from ..constants import (
    ELF_HEALING_RECEIVED_MULTIPLIER,
    HALF_ELF_HEALING_RECEIVED_MULTIPLIER,
    HUMAN_STATUS_RESIST_MULTIPLIER,
)
from .models import (
    POISON_HEALING_MULTIPLIER,
    STUN_LEVEL_DIFF_CAP,
    STUN_LEVEL_DIFF_MULT_MAX,
    STUN_LEVEL_DIFF_MULT_MIN,
    STUN_LEVEL_DIFF_SCALE,
    _combat_level,
    scaled_decay_function,
)

if TYPE_CHECKING:
    from .core import Character
    from .models import EffectMap


class CharacterStatusMixin:
    def enter_defensive_stance(
        self, duration: int = 1, reduction: float | None = None, source: str = "Defend"
    ) -> str:
        """
        Put the character into a defensive stance for a number of turns.

        Args:
            duration: Number of turns the stance lasts
            reduction: Optional damage reduction percentage (0.0 - 1.0)
            source: Source name for status event logging

        Returns:
            str: Message describing the stance
        """
        if reduction is None:
            reduction = self.defensive_stance_reduction

        self.status_effects["Defend"].active = True
        self.status_effects["Defend"].duration = max(
            self.status_effects["Defend"].duration, duration
        )
        self.status_effects["Defend"].extra = reduction
        self._emit_status_event(self, "Defend", applied=True, duration=duration, source=source)

        return f"{self.name} takes a defensive stance.\n"

    def get_defensive_reduction(self) -> float:
        """Return total defensive damage reduction from stances/modifiers."""
        reduction = 0.0
        if self.status_effects.get("Defend") and self.status_effects["Defend"].active:
            reduction += float(self.status_effects["Defend"].extra)
            if "Improved Defend" in self.spellbook.get("Skills", {}):
                reduction += 0.15
        if hasattr(self, "jump_defend_active") and self.jump_defend_active:
            reduction += 0.15
        return min(0.75, reduction)

    def incapacitated(self) -> bool:
        return any(
            [
                self.status_effects["Sleep"].active,
                self.status_effects.get("Polymorph") and self.status_effects["Polymorph"].active,
                self.physical_effects["Prone"].active,
                self.status_effects["Stun"].active,
            ]
        )

    def check_active(self) -> tuple[bool, str]:
        """
        Check if the character can act in combat this turn.

        Returns:
            tuple: (is_active: bool, message: str)
                  - (True, "") if character can act
                  - (False, reason) if character cannot act
        """
        distracted = int(getattr(self, "_distracted_turns", 0) or 0)
        if distracted > 0:
            self._distracted_turns = distracted - 1
            return False, f"{self.name} is distracted and cannot act."
        if self.status_effects["Sleep"].active:
            from ..classes import astromancer

            if not astromancer.silent_lucidity_active(self):
                return False, f"{self.name} is asleep and cannot act."
        polymorph = self.status_effects.get("Polymorph")
        if polymorph is not None and polymorph.active:
            return False, f"{self.name} is polymorphed and cannot act."
        if self.physical_effects["Prone"].active and not getattr(
            self, "_primal_trance_active", False
        ):
            return False, f"{self.name} is prone and cannot act."
        if self.status_effects["Stun"].active:
            return False, f"{self.name} is stunned and cannot act."
        fear = self.status_effects.get("Fear")
        if fear is not None and fear.active:
            if random.random() < 0.5:
                return False, f"{self.name} cowers in fear and cannot act."
            self._fear_flee_attempt = True
            return False, f"{self.name} tries to flee in fear."
        fractures = getattr(self, "fractures", {})
        if fractures.get("Skull") and random.random() < 0.25:
            return False, f"{self.name} is incapacitated by a fractured skull."
        if self.magic_effects["Ice Block"].active:
            return False, f"{self.name} is encased in ice and does nothing.\n"
        return True, ""

    def healing_received_multiplier(self) -> float:
        """Return multiplier applied to healing received (e.g., poison reduces healing)."""
        mult = 1.0
        if self.status_effects.get("Poison") and self.status_effects["Poison"].active:
            mult *= POISON_HEALING_MULTIPLIER
        # Racial traits (7 sins / 7 virtues)
        race_name = getattr(getattr(self, "race", None), "name", None)
        if race_name == "Elf":
            mult *= ELF_HEALING_RECEIVED_MULTIPLIER
        elif race_name == "Half Elf":
            mult *= HALF_ELF_HEALING_RECEIVED_MULTIPLIER
        from ..classes import lycan

        mult *= lycan.healing_multiplier(self)
        return mult

    # ── Economy helpers shared by presentation and headless tools ─────
    def shop_price_scale(self) -> float:
        """Return multiplicative scale applied to shop buy prices based on charisma (race-aware)."""
        cha = int(getattr(self.stats, "charisma", 0) or 0)
        try:
            if getattr(getattr(self, "race", None), "name", None) == "Gnome":
                from ..constants import GNOME_GOLD_CHARISMA_MULTIPLIER

                cha = int(cha * GNOME_GOLD_CHARISMA_MULTIPLIER)
        except Exception:
            pass
        return scaled_decay_function(cha // 2)

    def shop_sell_price_multiplier(self) -> float:
        """Return multiplicative scale applied to shop sell prices based on charisma (race-aware)."""
        cha = int(getattr(self.stats, "charisma", 0) or 0)
        try:
            if getattr(getattr(self, "race", None), "name", None) == "Gnome":
                from ..constants import GNOME_GOLD_CHARISMA_MULTIPLIER

                cha = int(cha * GNOME_GOLD_CHARISMA_MULTIPLIER)
        except Exception:
            pass
        return 1.0 + (0.025 * cha)

    def apply_stun(
        self,
        duration: int,
        *,
        source: str = "Unknown",
        applier: Character | None = None,
    ) -> bool:
        """
        Apply stun with basic stun-lock prevention.

        Uses ``status_effects["Stun"].extra`` as a short post-stun immunity
        counter (decremented in ``effects()`` each turn when not stunned).
        """
        stun = self.status_effects.get("Stun")
        if stun is None:
            return False
        if self.has_status_protection("Stun"):
            return False
        if stun.active:
            return False
        if stun.extra > 0:
            return False

        stun.active = True
        stun.duration = max(int(duration), stun.duration)
        stun.extra = 0

        (applier or self)._emit_status_event(
            self, "Stun", applied=True, duration=stun.duration, source=source
        )
        return True

    def has_status_protection(self, status_name: str) -> bool:
        """Return whether innate immunity or equipped item mods block a status."""
        normalized = str(status_name or "").strip()
        if not normalized:
            return False
        if normalized in getattr(self, "status_immunity", []):
            return True
        if "Status-All" in getattr(self, "status_immunity", []):
            return True
        from ..classes import promotion_kits

        if int(promotion_kits.combat_state(self).get("purge_immunity_turns", 0) or 0):
            return True
        if self.magic_effects.get("Tree of Life") and self.magic_effects["Tree of Life"].active:
            return True
        if (
            normalized == "Berserk"
            and self.status_effects.get("Peaceful")
            and self.status_effects["Peaceful"].active
        ):
            return True
        if normalized == "Fear" and int(getattr(self, "_courage_turns", 0) or 0) > 0:
            return True

        equipment = getattr(self, "equipment", {}) or {}
        for item in equipment.values():
            mod = str(getattr(item, "mod", "") or "")
            tokens = {
                token.strip()
                for token in mod.replace(",", " ").replace(";", " ").split()
                if token.strip()
            }
            if "Status-All" in tokens or f"Status-{normalized}" in tokens:
                return True
        return False

    def stun_contest_success(
        self,
        applier: Character | None,
        attacker_roll: int,
        defender_roll: int,
    ) -> bool:
        """
        Resolve a stun contest roll with level-difference bias.

        The caller computes rolls (STR vs CON, SPD vs CON, etc.). This helper
        biases the attacker's roll based on applier-vs-target level gap.
        """
        if applier is None:
            return attacker_roll > defender_roll

        diff = _combat_level(applier) - _combat_level(self)
        diff = max(-STUN_LEVEL_DIFF_CAP, min(STUN_LEVEL_DIFF_CAP, diff))
        mult = 1.0 + (diff * STUN_LEVEL_DIFF_SCALE)
        mult = max(STUN_LEVEL_DIFF_MULT_MIN, min(STUN_LEVEL_DIFF_MULT_MAX, mult))
        adj_attacker = int(attacker_roll * mult)
        # Racial status-resist tuning: Humans are slightly more susceptible to control.
        if getattr(getattr(self, "race", None), "name", None) == "Human":
            defender_roll = int(defender_roll * HUMAN_STATUS_RESIST_MULTIPLIER)
        return adj_attacker > defender_roll

    def effect_handler(self, effect: str) -> EffectMap:
        effect_dicts = [
            self.status_effects,
            self.physical_effects,
            self.stat_effects,
            self.magic_effects,
            self.class_effects,
        ]
        for effect_dict in effect_dicts:
            if effect in effect_dict:
                return effect_dict
        raise NotImplementedError(f"{effect} does not exist in character attributes.")

    def can_be_disarmed(self) -> bool:
        if "Disarm" in getattr(self, "status_immunity", []):
            return False
        class_name = getattr(getattr(self, "cls", None), "name", "")
        if "Monk" in class_name:
            return False
        weapon = self.equipment.get("Weapon") if isinstance(self.equipment, dict) else None
        if weapon is None:
            return False
        if getattr(weapon, "subtyp", None) in ["Natural", "Summon", "None"]:
            return False
        return bool(getattr(weapon, "disarm", True))

    def is_disarmed(self) -> bool:
        return bool(self.physical_effects["Disarm"].active and self.can_be_disarmed())

    def effects(self, end: bool = False) -> str | None:
        """Advance owner-turn effects or clear encounter-scoped state."""
        from . import status_lifecycle, status_turn

        self._last_bleed_tick_damage = 0
        self._fear_expired_this_turn = False
        # Encounter-only outcome of this specific tick; never recover from log text.
        self._pending_shield_explosion_damage = 0
        if end:
            status_lifecycle.end_combat(self)
            return None
        return status_turn.tick_effects(self, status_lifecycle)

    def special_effects(self, target: Character) -> str:
        special_str = ""
        return special_str

    def familiar_turn(self, target: Character) -> str:
        familiar_str = ""
        return familiar_str
