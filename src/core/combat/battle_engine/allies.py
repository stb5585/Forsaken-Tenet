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

    def active_transient_companions(self) -> list[Character]:
        """Project every helper once, preserving independent HP, control, and IDs."""
        states = mage_mechanics.transient_companions(self.player)
        projections = getattr(self, "_conjuration_projections", {})
        used_ids = set(getattr(self, "_conjuration_used_ids", ()))
        used_ids.update(state.get("combatant_id") for state in states)
        current = {}
        actors = []
        for state in states:
            if not state.get("combatant_id"):
                identity = CONJURED_ALLY_ID
                serial = 2
                while identity in used_ids:
                    identity = f"{CONJURED_ALLY_ID}:{serial}"
                    serial += 1
                state["combatant_id"] = identity
                used_ids.add(identity)
            cached = projections.get(id(state))
            if cached is None or cached[0] is not state:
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
                cached = (state, actor)
            current[id(state)] = cached
            if cached[1].is_alive():
                actors.append(cached[1])
        self._conjuration_projections = current
        self._conjuration_used_ids = used_ids
        return actors

    def active_transient_companion(self) -> Character | None:
        """Return the oldest living helper for legacy single-focus consumers."""
        actors = self.active_transient_companions()
        return actors[0] if actors else None

    def allied_targets(self) -> list[Character]:
        """Return living allies legal for an opponent's single or area action."""
        targets = [self.active_player_character] if self.active_player_character.is_alive() else []
        targets.extend(self.active_transient_companions())
        return targets

    def _choose_allied_target(self) -> Character:
        targets = self.allied_targets()
        return self._rng.choice(targets) if len(targets) > 1 else self.active_player_character

    def _settle_conjured_ally(self) -> str:
        """Persist damage and remove a defeated helper without ending its owner's battle."""
        message = ""
        states = mage_mechanics.transient_companions(self.player)
        for state, actor in getattr(self, "_conjuration_projections", {}).values():
            if not any(state is active for active in states):
                continue
            state["health"] = max(0, actor.health.current)
            if not actor.is_alive():
                mage_mechanics.remove_transient_companion(self.player, state)
                message += f"{actor.name} has been destroyed.\n"
        return message

    def _conjured_ally_turn(self) -> str:
        """Tick helper control and damage, then take its independent owner-turn action."""
        message = ""
        for helper in self.active_transient_companions():
            can_act, _reason = helper.check_active()
            message += helper.effects() or ""
            message += self._settle_conjured_ally()
            if not helper.is_alive():
                continue
            living = self.encounter.living_members
            if not living:
                break
            target = self._rng.choice(living)
            actor_id = helper.conjuration_state["combatant_id"]
            with combat_event_context(
                encounter_id=self.encounter.encounter_id,
                actor_id=actor_id,
                target_id=target.combatant_id,
            ):
                action = mage_mechanics.transient_companion_action(
                    self.player,
                    [target.enemy],
                    rng=self._rng,
                    can_act=can_act,
                    actor=helper,
                    companion=helper.conjuration_state,
                )
            if action:
                self.logger.log_event(
                    "Conjured Helper",
                    helper,
                    target=target.enemy,
                    outcome=action,
                    actor_id=actor_id,
                    target_id=target.combatant_id,
                    opportunity_actor_id=self.current_actor_id,
                    ready_at=self.current_readiness,
                    round_number=self.round_number,
                    actor_turn_id=self._current_actor_turn_id,
                )
            message += action + self._settle_conjured_ally()
        return message
