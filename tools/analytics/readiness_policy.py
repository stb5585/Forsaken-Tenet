"""Opt-in tactical policy for authored campaign readiness probes.

Scores visible learned actions, not hidden future RNG or modified enemy AI.
The default simulator policy and game coefficients are deliberately unchanged.
"""

from __future__ import annotations

from src.core import items
from src.core.combat.action_interface import (
    guardable_enemy_charge_active,
    learned_action_presentations,
)
from src.core.combat.targeting import TargetScope
from src.core.constants import weapon_resistance_factor


def _weapon_factor(actor, enemy, slot="Weapon"):
    element = getattr(actor.equipment[slot], "element", None)
    return weapon_resistance_factor(
        enemy.resistance.get("Physical", 0),
        enemy.resistance.get(element, 0) if element else None,
    )


def _active(actor, mapping, name):
    return bool(getattr(getattr(actor, mapping, {}).get(name), "active", False))


def _best_supply(actor, kind):
    choices = [
        (name, stack[0])
        for name, stack in actor.inventory.items()
        if stack and isinstance(stack[0], kind)
    ]
    return max(choices, key=lambda row: (row[1].percent, row[0]), default=(None, None))[0]


def _damage_score(actor, enemy, ability, action):
    raw = getattr(ability, "_raw_data", {}) or {}
    taxonomy = raw.get("taxonomy", {})
    # Use authored damage metadata, with an explicit bounded fallback for
    # the few named weapon skills without a damage_mod.
    if taxonomy.get("primary_intent") != "damage" and not getattr(ability, "weapon", False):
        return 0.0
    name = ability.name
    # The menu filters these target prerequisites separately from generic
    # learned-action availability. Avoid spending a turn on a known no-op.
    if getattr(ability, "_requires_incapacitated", False) and not enemy.incapacitated():
        return 0.0
    if getattr(ability, "weapon", False) and actor.is_disarmed():
        return 0.0
    if name.startswith("Turn Undead") and enemy.enemy_typ != "Undead":
        return 0.0
    if name in {"Steal", "Mug", "Smoke Screen", "Gold Toss"}:
        return 0.0
    multiplier = float(raw.get("damage_mod", 1.0))
    if name == "Double Strike":
        multiplier = 1.8
    if action == "Cast Spell":
        # Elemental resistance is observable by inspection; prefer a weakness
        # and avoid immunity. Ratings are only relative scores, not damage predictions.
        element = getattr(ability, "subtyp", "")
        if element in ("Heal", "Support", "Movement"):
            return 0.0
        resistance = enemy.resistance.get(element, 0)
        if resistance >= 1:
            return 0.0
        score = actor.check_mod("magic", typ=element) * multiplier * (1 - resistance)
    elif getattr(ability, "weapon", False) or name in {"Shield Slam", "Kidney Punch"}:
        if name == "Shield Slam" and actor.equipment["OffHand"].subtyp != "Shield":
            return 0.0
        if name == "Kidney Punch" and actor.equipment["OffHand"].typ != "Weapon":
            return 0.0
        score = actor.check_mod("weapon") * multiplier
        if raw.get("ignore_armor") or name == "Piercing Strike":
            score += enemy.check_mod("armor") * 0.65
        if name in {"Cripple", "Kidney Punch", "Shield Slam"} and not _active(
            enemy, "status_effects", "Stun"
        ):
            score += 18
    else:
        return 0.0
    return score / (1 + float(getattr(ability, "cost", 0)) / max(20, actor.mana.current))


class ReadinessPolicy:
    """Choose tactical, affordable actions with a bounded support cadence."""

    def __init__(self):
        self.last_support = {}
        self.turn = 0

    def damage_score(self, actor, enemy, ability, action):
        return _damage_score(actor, enemy, ability, action)

    def attack_score(self, actor, enemy):
        return actor.check_mod("weapon")

    def health_supply(self, actor):
        return _best_supply(actor, items.HealthPotion)

    def health_supply_threshold(self, actor):
        return 0.57

    def damage_preference(self, actor):
        return 0.85

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        self.turn += 1
        actions = engine.available_actions
        if actor is not engine.player:
            return engine.prepare_intent("Attack")
        learned = {
            entry.choice: entry
            for entry in learned_action_presentations(actor, engine=engine)
            if entry.enabled and entry.engine_action in actions
        }

        def intent(name):
            entry = learned[name]
            return engine.prepare_intent(entry.engine_action, name)

        def support(name, mapping, status, *, cooldown=3):
            if (
                name in learned
                and not _active(actor, mapping, status)
                and self.turn - self.last_support.get(name, -10) >= cooldown
            ):
                self.last_support[name] = self.turn
                return intent(name)
            return None

        if "Defend" in actions and guardable_enemy_charge_active(enemy):
            return engine.prepare_intent("Defend")

        hp = actor.health.current / max(1, actor.health.max)
        mp = actor.mana.current / max(1, actor.mana.max)
        # Restore before entering the old policy's 25% threshold; do not
        # burn potions while nearly full or use a potion that cannot help.
        if "Use Item" in actions:
            if hp <= 0.60 and mp <= 0.50:
                supply = _best_supply(actor, items.Elixir)
                if supply:
                    return engine.prepare_intent("Use Item", supply)
            if hp <= self.health_supply_threshold(actor):
                if "Heal" in learned and hp <= 0.50:
                    return intent("Heal")
                supply = self.health_supply(actor)
                if supply:
                    return engine.prepare_intent("Use Item", supply)
            if (
                mp <= 0.18
                and not _active(actor, "status_effects", "Silence")
                and any(
                    not getattr(spell, "passive", False)
                    and not getattr(spell, "exploration_cast", False)
                    for spell in actor.spellbook["Spells"].values()
                )
            ):
                supply = _best_supply(actor, items.ManaPotion)
                if supply:
                    return engine.prepare_intent("Use Item", supply)
        # Limited, status-aware openings; do not spam buffs every turn.
        for name, mapping, effect in (
            ("Divine Protection", "stat_effects", "Defense"),
            ("Reflect", "magic_effects", "Reflect"),
            ("Mirror Image", "magic_effects", "Duplicates"),
            ("Boost", "stat_effects", "Magic"),
            ("Regen", "magic_effects", "Regen"),
        ):
            if name == "Reflect" and (
                not enemy.spellbook.get("Spells") or enemy.name in {"Wendigo", "Domingo"}
            ):
                # Wendigo mostly attacks physically and its only direct
                # damage spell is a one-time fear attempt. Domingo's primary
                # missiles cannot be reflected; guard/wisdom are better here.
                continue
            if name == "Regen" and hp > 0.78:
                continue
            if hp < 0.35:
                continue
            chosen = support(name, mapping, effect, cooldown=6)
            if chosen:
                return chosen
        if "Summon" in actions and actor.summons and not engine.summon_active:
            return engine.prepare_intent("Summon", next(iter(sorted(actor.summons))))
        if "Totem" in actions and not _active(actor, "magic_effects", "Totem"):
            return engine.prepare_intent("Totem", "Earth")

        scores = []
        for name, entry in learned.items():
            ability = actor.spellbook[
                "Spells" if entry.engine_action == "Cast Spell" else "Skills"
            ][name]
            if engine.target_scope_for_action(entry.engine_action, name) not in (
                TargetScope.SINGLE_OPPONENT,
                TargetScope.ALL_OPPONENTS,
            ):
                continue
            score = self.damage_score(actor, enemy, ability, entry.engine_action)
            if score > 0:
                scores.append((score, name))
        if scores:
            score, name = max(scores)
            if score >= self.attack_score(actor, enemy) * self.damage_preference(actor):
                return intent(name)
        return engine.prepare_intent("Attack")


def benefits_from_mana(actor):
    """Whether an owned combat action can spend mana, including martial skills."""
    return any(
        getattr(ability, "cost", 0) > 0
        and not getattr(ability, "passive", False)
        and not getattr(ability, "exploration_cast", False)
        and (getattr(ability, "_raw_data", {}) or {}).get("taxonomy", {}).get("primary_intent")
        in {"damage", "control", "heal", "buff", "debuff", "support"}
        for book in ("Skills", "Spells")
        for ability in actor.spellbook.get(book, {}).values()
    )


class ExpeditionPolicy(ReadinessPolicy):
    """Opt-in comparison: recover wielded weapons and fund martial skills.

    The historical readiness policy remains unchanged for matched balance
    studies. All choices here use the engine's currently legal actions.
    """

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        actions = engine.available_actions
        if actor is engine.player:
            if "Defend" in actions and guardable_enemy_charge_active(enemy):
                return super().__call__(engine)
            if "Pickup Weapon" in actions and actor.is_disarmed():
                # Weapon-dependent classes otherwise continue fighting with
                # reduced weapon rating even after the charge is cancelled.
                if not any(
                    getattr(spell, "cost", 0) <= actor.mana.current
                    and self.damage_score(actor, enemy, spell, "Cast Spell") > 0
                    for spell in actor.spellbook.get("Spells", {}).values()
                ):
                    return engine.prepare_intent("Pickup Weapon")
            if (
                "Use Item" in actions
                and actor.health.current >= actor.health.max * 0.75
                and actor.mana.current <= actor.mana.max * 0.18
                and not _active(actor, "status_effects", "Silence")
                and benefits_from_mana(actor)
            ):
                supply = _best_supply(actor, items.ManaPotion)
                if supply:
                    return engine.prepare_intent("Use Item", supply)
        return super().__call__(engine)


class EncounterReviewPolicy(ExpeditionPolicy):
    """Opt-in target-aware diagnostic, preserving the historical comparison.

    This is a heuristic, not an estimate of exact damage or optimal play.
    The actual engine continues to decide damage, contact and legality.
    """

    def attack_score(self, actor, enemy):
        return super().attack_score(actor, enemy) * _weapon_factor(actor, enemy)

    def damage_score(self, actor, enemy, ability, action):
        if getattr(ability, "_grounded_damage", False) and enemy.flying:
            return 0.0
        if ability.name in {"Cripple", "Maim"} and not enemy.can_be_disarmed():
            return 0.0
        score = super().damage_score(actor, enemy, ability, action)
        if score <= 0:
            return score
        if ability.name == "Shield Slam":
            # The actual effect deals STR + shield weight, not weapon rating.
            return (actor.stats.strength + actor.equipment["OffHand"].weight) / (
                1 + ability.cost / max(20, actor.mana.current)
            )
        if action == "Use Skill":
            if getattr(ability, "weapon", False) or ability.name == "Kidney Punch":
                slot = "OffHand" if ability.name == "Kidney Punch" else "Weapon"
                score *= _weapon_factor(actor, enemy, slot)
            else:
                score *= max(0, 1 - enemy.resistance.get("Physical", 0))
        if ability.name == "Ice Lance" and enemy.resistance.get("Ice", 0) < 0:
            # Account for its on-hit extra-damage potential conservatively.
            score *= 1.25
        return score


class StatusReviewPolicy(EncounterReviewPolicy):
    """Counterfactual policy: use already-owned cures for visible disabling statuses."""

    def __call__(self, engine):
        actor = engine.attacker
        if actor is engine.player:
            active = [
                name
                for name in ("Doom", "Blind", "Silence", "Poison")
                if _active(actor, "status_effects", name)
            ]
            if active:
                actions = engine.available_actions
                if "Use Item" in actions:
                    cures = {
                        "Doom": "Phoenix Down",
                        "Blind": "Eye Drop",
                        "Silence": "Echo Screen",
                        "Poison": "Antidote",
                    }
                    # Prefer the specific cure over consuming a multi-status remedy.
                    for name in (cures[active[0]], "Remedy", "Cleanse Scroll"):
                        if actor.inventory.get(name):
                            return engine.prepare_intent("Use Item", name)
                for entry in learned_action_presentations(actor, engine=engine):
                    if (
                        entry.choice == "Cleanse"
                        and entry.enabled
                        and entry.engine_action in actions
                    ):
                        return engine.prepare_intent(entry.engine_action, entry.choice)
        return super().__call__(engine)


class ActionEconomyReviewPolicy(StatusReviewPolicy):
    """Test visible reflected casts, charge opportunity cost and dispel options."""

    def damage_score(self, actor, enemy, ability, action):
        score = super().damage_score(actor, enemy, ability, action)
        raw = getattr(ability, "_raw_data", {}) or {}
        if (
            action == "Cast Spell"
            and raw.get("type") == "Spell"
            and _active(enemy, "magic_effects", "Reflect")
        ):
            return 0.0
        if raw.get("type") == "WeaponSpell":
            # Smite is a weapon hit followed by a holy effect, not a pure
            # spell-rating attack. Score the weapon portion as a lower bound.
            score = max(score, self.attack_score(actor, enemy)) / (
                1 + ability.cost / max(20, actor.mana.current)
            )
        return score / (1 + max(0, raw.get("charge_time") or 0))

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        if actor is engine.player:
            actions = engine.available_actions
            if guardable_enemy_charge_active(enemy):
                return super().__call__(engine)
            if actor.health.current >= 0.57 * actor.health.max:
                shielded = any(
                    _active(enemy, "magic_effects", name)
                    for name in ("Reflect", "Mana Shield", "Ice Block")
                )
                if shielded and self.turn - self.last_support.get("Dispel", -10) >= 3:
                    for entry in learned_action_presentations(actor, engine=engine):
                        if (
                            entry.choice == "Dispel"
                            and entry.enabled
                            and entry.engine_action in actions
                        ):
                            self.last_support["Dispel"] = self.turn
                            self.turn += 1
                            return engine.prepare_intent(entry.engine_action, entry.choice)
                if "Defend" in actions and _active(enemy, "magic_effects", "Ice Block"):
                    self.turn += 1
                    return engine.prepare_intent("Defend")
        return super().__call__(engine)


class PreparedReviewPolicy(ActionEconomyReviewPolicy):
    """Mid-campaign player policy using visible effects and actual weapon elements.

    Kept separate from the historical review and action-economy controls.
    Ratings are heuristics; the battle engine still owns damage and legality.
    """

    def damage_score(self, actor, enemy, ability, action):
        raw = getattr(ability, "_raw_data", {}) or {}
        if raw.get("type") == "WeaponSpell" and not _weapon_factor(actor, enemy):
            # These need a damaging weapon hit before their spell rider.
            return 0.0
        return super().damage_score(actor, enemy, ability, action)

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        if actor is engine.player:
            actions = engine.available_actions
            doom = actor.status_effects.get("Doom")
            urgent_doom = doom and doom.active and doom.duration <= 2
            if "Defend" in actions and guardable_enemy_charge_active(enemy) and not urgent_doom:
                self.turn += 1
                return engine.prepare_intent("Defend")
            if (
                not urgent_doom
                and "Use Item" in actions
                and actor.inventory.get("Dispel Scroll")
                and actor.health.current >= 0.57 * actor.health.max
                and self.turn - self.last_support.get("Dispel", -10) >= 3
                and any(
                    _active(enemy, "magic_effects", name)
                    for name in ("Reflect", "Mana Shield", "Ice Block")
                )
                and not any(
                    entry.choice == "Dispel" and entry.enabled and entry.engine_action in actions
                    for entry in learned_action_presentations(actor, engine=engine)
                )
            ):
                self.last_support["Dispel"] = self.turn
                self.turn += 1
                return engine.prepare_intent("Use Item", "Dispel Scroll")
        return super().__call__(engine)


class NightmareReadinessPolicy(EncounterReviewPolicy):
    """Opt-in Nightmare-only tactical comparison, using the earned class kit.

    The scores are bounded heuristics, not damage estimates. A dual-wield
    basic attack can resolve both weapon slots; the early single-hit skills
    generally cannot. Shock trades some Ice Lance throughput for a chance
    to deny an enemy opportunity. Neither change alters actual combat.
    """

    def health_supply_threshold(self, actor):
        # A Sorcerer otherwise spends too many opportunities replacing less
        # damage than the next enemy action inflicts.
        return 0.40 if actor.cls.name == "Sorcerer" else super().health_supply_threshold(actor)

    @staticmethod
    def _dual_wield_ranger(actor):
        return actor.cls.name == "Ranger" and actor.equipment["OffHand"].typ == "Weapon"

    def attack_score(self, actor, enemy):
        score = super().attack_score(actor, enemy)
        if self._dual_wield_ranger(actor):
            score += actor.check_mod("offhand") * _weapon_factor(actor, enemy, "OffHand")
        return score

    def damage_preference(self, actor):
        # Require a skill to beat the combined rating, not merely 85% of it.
        return 1.0 if self._dual_wield_ranger(actor) else super().damage_preference(actor)

    def damage_score(self, actor, enemy, ability, action):
        score = super().damage_score(actor, enemy, ability, action)
        if (
            actor.cls.name == "Sorcerer"
            and ability.name == "Shock"
            and not enemy.incapacitated()
            and "Stun" not in enemy.status_immunity
        ):
            score *= 1.65
        return score


class ContinuityReviewPolicy(PreparedReviewPolicy):
    """Spend earned combat opportunities on the existing Fire promotion branch."""

    def damage_score(self, actor, enemy, ability, action):
        score = super().damage_score(actor, enemy, ability, action)
        if actor.cls.name == "Sorcerer" and action == "Cast Spell" and score > 0:
            from src.core.classes import mage_mechanics, wizard

            school = mage_mechanics.school_from_ability(ability)
            affinity = wizard.ensure_affinity(actor)
            # The existing authored-order promotion plan begins with Fireball.
            # Favor safe training on ordinary enemies, not an immune target.
            if school == "Fire" and affinity["Fire"] < wizard.SORCERER_UNLOCK_THRESHOLD:
                score *= 1.6
        return score


class NightmareReturnPolicy(NightmareReadinessPolicy):
    """Reserve one separately purchased normal potion for the exposed return."""

    def health_supply(self, actor):
        supply = super().health_supply(actor)
        if supply == "Health Potion" and len(actor.inventory.get(supply, ())) == 1:
            return None
        return supply


class CerberusReadinessPolicy(PreparedReviewPolicy):
    """Encounter-local tactics using the actual class kit and visible hide phase.

    No invented supplies, spell unlocks, companion or future RNG. The player
    can defend the maul or use an already learned Ice Block to shelter from it.
    """

    CLASSES = frozenset({"Ninja", "Wizard", "Beast Master"})

    def health_supply_threshold(self, actor):
        # Test trading a moderate-health potion opportunity for offense;
        # the matched cohort determines whether this helps the earned kit.
        return 0.43 if actor.cls.name == "Beast Master" else super().health_supply_threshold(actor)

    def attack_score(self, actor, enemy):
        score = super().attack_score(actor, enemy)
        if actor.equipment["OffHand"].typ == "Weapon":
            score += actor.check_mod("offhand") * _weapon_factor(actor, enemy, "OffHand")
        return score

    def damage_preference(self, actor):
        return (
            1.0 if actor.equipment["OffHand"].typ == "Weapon" else super().damage_preference(actor)
        )

    def damage_score(self, actor, enemy, ability, action):
        if actor.cls.name == "Ninja" and (enemy.maul_phase == "guarding" or enemy.incapacitated()):
            # Prefer the disabling/armor-bypassing setup while the hide is
            # hot, or its legal Backstab follow-up, over repeated retaliation.
            score = super().damage_score(actor, enemy, ability, action)
            return score * (2 if ability.name == "Backstab" else 1)
        score = super().damage_score(actor, enemy, ability, action)
        raw = getattr(ability, "_raw_data", {}) or {}
        if action == "Use Skill" and ability.name == "Triple Strike":
            # Unlike the historical score, count the authored three strikes.
            score *= raw.get("strikes", 1)
        return score

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        if actor is not engine.player:
            return super().__call__(engine)
        learned = {
            entry.choice: entry
            for entry in learned_action_presentations(actor, engine=engine)
            if entry.enabled and entry.engine_action in engine.available_actions
        }
        hp = actor.health.current / max(1, actor.health.max)
        charging = guardable_enemy_charge_active(enemy)
        recovering = enemy.maul_phase == "recovering"

        def choose(name):
            self.turn += 1
            self.last_support[name] = self.turn
            return engine.prepare_intent(learned[name].engine_action, name)

        def ready(name, cooldown):
            return name in learned and self.turn - self.last_support.get(name, -10) >= cooldown

        if actor.cls.name == "Wizard":
            if (
                hp <= 0.55
                and ready("Ice Block", 3)
                and not _active(actor, "magic_effects", "Ice Block")
            ):
                return choose("Ice Block")
            if not charging:
                if (
                    hp > 0.55
                    and not recovering
                    and ready("Mirror Image II", 5)
                    and not _active(actor, "magic_effects", "Duplicates")
                ):
                    return choose("Mirror Image II")
                if hp > 0.40 and "Ice Lance" in learned:
                    return choose("Ice Lance")
                if (
                    hp > 0.57
                    and "Dispel" in learned
                    and _active(enemy, "stat_effects", "Magic Defense")
                    and enemy.stat_effects["Magic Defense"].duration >= 2
                ):
                    return choose("Dispel")

        if (
            actor.cls.name == "Beast Master"
            and not charging
            and not recovering
            and hp > 0.43
            and ready("Natural Attunement", 3)
            and not _active(actor, "stat_effects", "Defense")
        ):
            return choose("Natural Attunement")

        if charging:
            return super().__call__(engine)

        # Preserve the short cooled window for legal damage when healthy.
        # Avoid reimplementing recovery, guard or cure behavior when injured.
        if recovering and hp > 0.52 and not actor.is_disarmed():
            scores = []
            for name, entry in learned.items():
                if engine.target_scope_for_action(entry.engine_action, name) not in (
                    TargetScope.SINGLE_OPPONENT,
                    TargetScope.ALL_OPPONENTS,
                ):
                    continue
                book = "Spells" if entry.engine_action == "Cast Spell" else "Skills"
                score = self.damage_score(
                    actor, enemy, actor.spellbook[book][name], entry.engine_action
                )
                if score > 0:
                    scores.append((score, name))
            self.turn += 1
            if scores:
                score, name = max(scores)
                if score >= self.attack_score(actor, enemy) * self.damage_preference(actor):
                    entry = learned[name]
                    return engine.prepare_intent(entry.engine_action, name)
            return engine.prepare_intent("Attack")
        return super().__call__(engine)


class EarnedTamingMixin:
    """Try the already-owned Tame command, without a guaranteed success roll."""

    def __init__(self):
        super().__init__()
        self.tame_attempts = 0

    @staticmethod
    def eligible(actor, enemy):
        from src.core.classes import ability_mechanics

        return (
            actor.cls.name in {"Ranger", "Beast Master"}
            and "Tame" in actor.spellbook["Skills"]
            and not ability_mechanics.has_living_tamed_companion(actor)
            and enemy.enemy_typ == "Animal"
            and not getattr(enemy, "boss", False)
            and not getattr(enemy, "boss_type", None)
            and not getattr(enemy, "class_ring_trial_enemy", False)
        )

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        if (
            actor is engine.player
            and self.tame_attempts < 2
            and self.eligible(actor, enemy)
            and actor.health.current >= actor.health.max * 0.60
            and "Tame" in engine.available_actions
            and not guardable_enemy_charge_active(enemy)
        ):
            self.tame_attempts += 1
            self.turn += 1
            return engine.prepare_intent("Tame")
        return super().__call__(engine)


class EarnedTamingReviewPolicy(EarnedTamingMixin, EncounterReviewPolicy):
    """Retain the original review policy except for eligible taming."""


class EarnedTamingPreparedPolicy(EarnedTamingMixin, PreparedReviewPolicy):
    """Retain the original prepared policy except for eligible taming."""


class ProgressionReviewPolicy(ContinuityReviewPolicy):
    """Class readiness: compare mitigated damage and spend existing defensive tools.

    No damage, resource or enemy rules are replaced. Scores estimate relative
    action value from the currently visible equipment, ratings and statuses.
    """

    @staticmethod
    def mitigation(actor, enemy, rating, *, ignore=False):
        from src.core.constants import ARMOR_SCALING_FACTOR

        defense = max(0, enemy.check_mod(rating, enemy=actor, ignore=ignore))
        return ARMOR_SCALING_FACTOR / (ARMOR_SCALING_FACTOR + defense)

    def attack_score(self, actor, enemy):
        return super().attack_score(actor, enemy) * self.mitigation(actor, enemy, "armor")

    def damage_score(self, actor, enemy, ability, action):
        raw = getattr(ability, "_raw_data", {}) or {}
        if raw.get("type") == "WeaponSpell" and ability.name == "Smite":
            # The actual rider calls weapon_damage first. Do not score a
            # disarmed or immune hit as if it could deliver Holy damage.
            weapon = self.attack_score(actor, enemy)
            if actor.is_disarmed() or weapon <= 0:
                return 0.0
            multiplier = float(raw.get("damage_mod", 1.0))
            holy = (
                actor.check_mod("magic", enemy=enemy)
                * self.mitigation(actor, enemy, "magic def")
                * (1 - enemy.check_mod("resist", enemy=actor, typ="Holy"))
            )
            return max(0.0, (weapon + holy) * multiplier) / (
                1 + ability.cost / max(20, actor.mana.current)
            )
        score = super().damage_score(actor, enemy, ability, action)
        if action == "Cast Spell":
            # Multi-missile spells resolve every missile independently;
            # unlike normal spells they are not reflected.
            return (
                score
                * self.mitigation(actor, enemy, "magic def")
                * max(1, int(raw.get("missiles", 1)))
            )
        if action == "Use Skill":
            return score * self.mitigation(
                actor, enemy, "armor", ignore=bool(raw.get("ignore_armor"))
            )
        return score

    def health_supply_threshold(self, actor):
        # Casters with fragile health pools need to use earned potions before
        # the old 57% threshold exposes them to a second heavy hit.
        return 0.65 if actor.cls.name == "Sorcerer" else super().health_supply_threshold(actor)

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        if (
            actor is engine.player
            and not guardable_enemy_charge_active(enemy)
            and not any(
                _active(actor, "status_effects", status)
                for status in ("Doom", "Blind", "Silence", "Poison")
            )
        ):
            actions = engine.available_actions
            hp = actor.health.current / max(1, actor.health.max)
            if actor.cls.name in {"Cleric", "Templar"}:
                # Avoid a low-output Heal loop when a stronger earned potion
                # is available. Do not consume a large potion near full HP.
                if (
                    hp <= 0.50
                    and "Use Item" in actions
                    and not (
                        actor.mana.current <= actor.mana.max * 0.50
                        and _best_supply(actor, items.Elixir)
                    )
                ):
                    supply = self.health_supply(actor)
                    if supply and actor.inventory[supply][0].percent >= 0.5:
                        self.turn += 1
                        return engine.prepare_intent("Use Item", supply)
                from src.core.classes.promotion_kits import combat_state

                stacks = combat_state(actor).get("devotion", 0)
                if (
                    actor.cls.name == "Templar"
                    and 0.57 <= hp <= 0.85
                    and stacks >= 4
                    and actor.equipment["OffHand"].subtyp == "Shield"
                    and not _active(actor, "magic_effects", "Nature Shield")
                    and not _active(actor, "status_effects", "Doom")
                ):
                    for entry in learned_action_presentations(actor, engine=engine):
                        if (
                            entry.choice == "Relic Aegis"
                            and entry.enabled
                            and entry.engine_action in actions
                        ):
                            self.turn += 1
                            return engine.prepare_intent(entry.engine_action, entry.choice)
        return super().__call__(engine)


class FocusedCounterplayPolicy(ProgressionReviewPolicy):
    """Spend actionable turns against Antlion and Shadow Serpent, not on minor upkeep."""

    def immediate_recovery_threshold(self):
        return 0.45

    def recovery_elixir_threshold(self):
        return 0.50

    def should_guard(self, engine):
        return guardable_enemy_charge_active(engine.defender)

    def needs_status_response(self, actor):
        return any(
            _active(actor, "status_effects", status) for status in ("Doom", "Blind", "Silence")
        )

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        if (
            actor is not engine.player
            or self.should_guard(engine)
            or self.needs_status_response(actor)
        ):
            return super().__call__(engine)
        actions = engine.available_actions
        learned = {
            entry.choice: entry
            for entry in learned_action_presentations(actor, engine=engine)
            if entry.enabled and entry.engine_action in actions
        }
        hp = actor.health.current / max(1, actor.health.max)
        mp = actor.mana.current / max(1, actor.mana.max)
        if hp <= self.immediate_recovery_threshold():
            if "Use Item" in actions:
                supply = (
                    _best_supply(actor, items.Elixir)
                    if mp <= self.recovery_elixir_threshold()
                    else None
                ) or self.health_supply(actor)
                if supply:
                    self.turn += 1
                    return engine.prepare_intent("Use Item", supply)
            if "Heal" in learned:
                self.turn += 1
                return engine.prepare_intent(learned["Heal"].engine_action, "Heal")
        if "Pickup Weapon" in actions and actor.is_disarmed() and actor.cls.name == "Templar":
            self.turn += 1
            return engine.prepare_intent("Pickup Weapon")
        scores = []
        for name, entry in learned.items():
            if entry.engine_action not in ("Cast Spell", "Use Skill"):
                continue
            ability = actor.spellbook[
                "Spells" if entry.engine_action == "Cast Spell" else "Skills"
            ][name]
            if engine.target_scope_for_action(entry.engine_action, name) not in (
                TargetScope.SINGLE_OPPONENT,
                TargetScope.ALL_OPPONENTS,
            ):
                continue
            if (getattr(ability, "_raw_data", {}) or {}).get("charge_time"):
                continue
            score = self.damage_score(actor, enemy, ability, entry.engine_action)
            if score > 0:
                scores.append((score, name))
        self.turn += 1
        if scores:
            score, name = max(scores)
            if score >= self.attack_score(actor, enemy) * self.damage_preference(actor):
                return engine.prepare_intent(learned[name].engine_action, name)
        if mp <= 0.18 and "Use Item" in actions:
            supply = _best_supply(actor, items.ManaPotion)
            if supply:
                return engine.prepare_intent("Use Item", supply)
        return engine.prepare_intent("Attack")


class ClericAttritionPolicy(FocusedCounterplayPolicy):
    """Use neutral damage through Holy absorption and pressure through brief ailments."""

    def damage_score(self, actor, enemy, ability, action):
        if enemy.name == "Unicorn" and getattr(ability, "subtyp", "") == "Holy":
            return 0.0
        return super().damage_score(actor, enemy, ability, action)

    def needs_status_response(self, actor):
        # Blind and Silence leave an attack or spell available. Stop for Doom
        # or poison whose remaining damage threatens the current health pool.
        poison = actor.status_effects.get("Poison")
        return _active(actor, "status_effects", "Doom") or bool(
            poison
            and poison.active
            and 1.5 * poison.extra * poison.duration >= actor.health.current
        )

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        if (
            actor is engine.player
            and enemy.name == "Jester"
            and actor.is_disarmed()
            and "Pickup Weapon" in engine.available_actions
            and not self.needs_status_response(actor)
        ):
            self.turn += 1
            return engine.prepare_intent("Pickup Weapon")
        return super().__call__(engine)


class FunhouseMimicAttritionPolicy(ClericAttritionPolicy):
    """Answer Doom before it expires and use the health already carried into the trap."""

    def immediate_recovery_threshold(self):
        return 0.60


class IronGolemRecoveryPolicy(FocusedCounterplayPolicy):
    """Test recovery ahead of a forced-attack window against Iron Golem."""

    def immediate_recovery_threshold(self):
        return 0.72

    def recovery_elixir_threshold(self):
        return 0.65


class SorcererGolemPolicy(FocusedCounterplayPolicy):
    """Use earlier owned recovery without preempting most elemental attacks."""

    def immediate_recovery_threshold(self):
        return 0.60

    def recovery_elixir_threshold(self):
        return 0.75


class SorcererGolemShockPolicy(SorcererGolemPolicy):
    """Prioritize the Golem's Electric weakness and use earned Elixirs early."""

    def recovery_elixir_threshold(self):
        return 0.95

    def damage_score(self, actor, enemy, ability, action):
        score = super().damage_score(actor, enemy, ability, action)
        return 3 * score if ability.name == "Shock" else score


class WizardArchvilePolicy(FocusedCounterplayPolicy):
    """Use the Wizard's learned Ice Block when health runs low against Archvile."""

    def __call__(self, engine):
        actor = engine.attacker
        if (
            actor is engine.player
            and actor.health.current < 0.48 * actor.health.max
            and not _active(actor, "magic_effects", "Ice Block")
            and self.turn - self.last_support.get("Ice Block", -10) >= 4
        ):
            for entry in learned_action_presentations(actor, engine=engine):
                if (
                    entry.choice == "Ice Block"
                    and entry.enabled
                    and entry.engine_action in engine.available_actions
                ):
                    self.turn += 1
                    self.last_support["Ice Block"] = self.turn
                    return engine.prepare_intent(entry.engine_action, entry.choice)
        return super().__call__(engine)


class SustainedOrdinaryPolicy(FocusedCounterplayPolicy):
    """Keep ordinary openings and press opponents that retain most of their health."""

    opening_policy = EncounterReviewPolicy

    def __init__(self):
        super().__init__()
        self.opening = self.opening_policy()
        self.pressure_started = False

    def __call__(self, engine):
        enemy = engine.defender
        if not self.pressure_started:
            self.pressure_started = (
                engine.total_started_actor_turns >= 14
                and enemy.health.current > enemy.health.max / 2
            )
            if not self.pressure_started:
                return self.opening(engine)
        return super().__call__(engine)


class PreparedSustainedOrdinaryPolicy(SustainedOrdinaryPolicy):
    """Use the prepared ordinary opening before switching to pressure."""

    opening_policy = PreparedReviewPolicy


class LateWindowPolicy(FocusedCounterplayPolicy):
    """Spend exposed boss opportunities attacking and retain established closed-phase tactics."""

    def __init__(self):
        super().__init__()
        self.closed_policy = None

    def __call__(self, engine):
        enemy = engine.defender
        if (
            getattr(enemy, "flight_phase", None) == "grounded"
            or getattr(enemy, "maul_phase", None) == "recovering"
            or getattr(enemy, "final_pattern", None) == "exposed"
        ):
            return super().__call__(engine)
        if self.closed_policy is None:
            self.closed_policy = (
                CerberusReadinessPolicy()
                if enemy.name == "Cerberus" and engine.attacker.cls.name == "Wizard"
                else EncounterReviewPolicy()
            )
        return self.closed_policy(engine)


class TimedBossGuardPolicy(FocusedCounterplayPolicy):
    """Use the visible timeline to guard at the last predicted safe opportunity."""

    SKILLS = {"Red Dragon": "Dragon Breath (Fire)", "Cerberus": "Three-Headed Maul"}

    def should_guard(self, engine):
        if not super().should_guard(engine):
            return False
        enemy = engine.defender
        skill = enemy.spellbook["Skills"].get(self.SKILLS.get(enemy.name))
        if skill is None or not skill.charging or len(engine.encounter.members) != 1:
            return True
        remaining = skill.charge_turns
        if remaining < 1:
            return True
        # The first entry is the current player opportunity. Guard now if
        # the forecast reaches release before the player can act again.
        for entry in engine.timeline_entries(8)[1:]:
            if entry.actor_id == engine.current_actor_id:
                return False
            if entry.actor_id == engine.focus_target_id:
                remaining -= 1
                if remaining == 0:
                    return True
        return True


class NightmareExpeditionPolicy(FocusedCounterplayPolicy):
    """Use weaker airborne turns for recovery and press the grounded target."""

    def immediate_recovery_threshold(self):
        return 0.55

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        if (
            actor is engine.player
            and actor.cls.name in {"Footpad", "Inquisitor"}
            and enemy.flight_phase == "airborne"
            and actor.health.current <= 0.75 * actor.health.max
            and "Use Item" in engine.available_actions
            and (supply := self.health_supply(actor))
        ):
            self.turn += 1
            return engine.prepare_intent("Use Item", supply)
        return super().__call__(engine)


class ArchdruidPressurePolicy(ClericAttritionPolicy):
    """Use Regrowth before damage becomes lethal and attack through legal types."""

    def attack_score(self, actor, enemy):
        if getattr(enemy, "shadow_armor_active", False):
            return 0.0
        return super().attack_score(actor, enemy)

    def damage_score(self, actor, enemy, ability, action):
        if getattr(enemy, "shadow_armor_active", False) and getattr(ability, "weapon", False):
            return 0.0
        return super().damage_score(actor, enemy, ability, action)

    def __call__(self, engine):
        actor, enemy = engine.attacker, engine.defender
        if actor is engine.player and not self.needs_status_response(actor):
            learned = {
                entry.choice: entry
                for entry in learned_action_presentations(actor, engine=engine)
                if entry.enabled and entry.engine_action in engine.available_actions
            }
            if (
                "Regrowth" in learned
                and not _active(actor, "magic_effects", "Regen")
                and actor.health.current
                <= (0.55 if enemy.name == "Vesperion" else 0.70) * actor.health.max
            ):
                self.turn += 1
                return engine.prepare_intent(learned["Regrowth"].engine_action, "Regrowth")
            if "Fourfold Surge" in learned and (
                getattr(enemy, "final_pattern", None) == "exposed"
                or (enemy.name == "Archvile" and not enemy.shadow_armor_active)
            ):
                from src.core.classes.promotion_kits import combat_state

                aspects = combat_state(actor).get("aspect_harmony", {})
                if len(aspects) >= 2 and {"Storm", "Venom"}.intersection(aspects):
                    self.turn += 1
                    return engine.prepare_intent(
                        learned["Fourfold Surge"].engine_action, "Fourfold Surge"
                    )
            if (
                getattr(enemy, "shadow_armor_active", False)
                and "Defend" in engine.available_actions
                and not any(
                    self.damage_score(actor, enemy, spell, "Cast Spell") > 0
                    for name, spell in actor.spellbook["Spells"].items()
                    if name in learned
                )
            ):
                self.turn += 1
                return engine.prepare_intent("Defend")
        return super().__call__(engine)
