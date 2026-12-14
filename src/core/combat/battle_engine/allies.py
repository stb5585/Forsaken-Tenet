"""Targetable transient helpers without adding readiness actors or hostile slots."""

from __future__ import annotations

from copy import deepcopy

from ... import items
from ...character import Character, Combat, Resource
from ...classes import mage_mechanics
from ...events.event_bus import combat_event_context

CONJURED_ALLY_ID = "ally:conjuration"


class ConjuredAllyMixin:
    """Project persisted helper state into an encounter-local allied character."""

    def active_transient_companion(self) -> Character | None:
        """Return the living helper, rebuilding its combat projection after replacement."""
        state = getattr(self.player, "transient_companion", None)
        if not isinstance(state, dict):
            return None
        if state is not getattr(self, "_conjuration_state", None):
            # Version-2 helpers previously had no health. Initialize from durable
            # owner level rather than guessing an unavailable original creature.
            maximum = max(1, int(state.setdefault("max_health", self.player.level.level * 3)))
            health = max(0, int(state.setdefault("health", maximum)))
            actor = Character(
                f"Allied {state['name']}",
                Resource(maximum, health),
                Resource(0, 0),
                deepcopy(self.player.stats),
                Combat(int(state.get("damage", 1)), 0, 0, 0),
            )
            actor.level = deepcopy(self.player.level)
            actor.equipment = {
                "Weapon": items.NoWeapon(),
                "OffHand": items.NoOffHand(),
                "Armor": items.NoArmor(),
                "Helmet": items.NoHelmet(),
                "Ring": items.NoRing(),
                "Pendant": items.NoPendant(),
            }
            actor.conjuration_state = state
            self._conjuration_state = state
            self._conjuration_actor = actor
        actor = self._conjuration_actor
        return actor if actor.is_alive() else None

    def allied_targets(self) -> list[Character]:
        """Return living allies legal for an opponent's single or area action."""
        targets = [self.active_player_character] if self.active_player_character.is_alive() else []
        helper = self.active_transient_companion()
        if helper is not None:
            targets.append(helper)
        return targets

    def _choose_allied_target(self) -> Character:
        targets = self.allied_targets()
        return self._rng.choice(targets) if len(targets) > 1 else self.active_player_character

    def _settle_conjured_ally(self) -> str:
        """Persist damage and remove a defeated helper without ending its owner's battle."""
        actor = getattr(self, "_conjuration_actor", None)
        state = getattr(self, "_conjuration_state", None)
        if actor is None or state is not getattr(self.player, "transient_companion", None):
            return ""
        state["health"] = max(0, actor.health.current)
        if not actor.is_alive():
            self.player.transient_companion = None
            return f"{actor.name} has been destroyed.\n"
        return ""

    def _conjured_ally_turn(self) -> str:
        """Tick helper control and damage, then take its independent owner-turn action."""
        helper = self.active_transient_companion()
        if helper is None:
            return ""
        can_act, _reason = helper.check_active()
        message = helper.effects() or ""
        message += self._settle_conjured_ally()
        if not helper.is_alive():
            return message
        living = self.encounter.living_members
        if not living:
            return message
        target = self._rng.choice(living)
        with combat_event_context(
            encounter_id=self.encounter.encounter_id,
            actor_id=CONJURED_ALLY_ID,
            target_id=target.combatant_id,
        ):
            action = mage_mechanics.transient_companion_action(
                self.player,
                [target.enemy],
                rng=self._rng,
                can_act=can_act,
                actor=helper,
            )
        if action:
            self.logger.log_event(
                "Conjured Helper",
                helper,
                target=target.enemy,
                outcome=action,
                actor_id=CONJURED_ALLY_ID,
                target_id=target.combatant_id,
                opportunity_actor_id=self.current_actor_id,
                ready_at=self.current_readiness,
                round_number=self.round_number,
                actor_turn_id=self._current_actor_turn_id,
            )
        return message + action + self._settle_conjured_ally()
