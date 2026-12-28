"""Continuous earned-resource verification through the ordinary campaign ending.

The legacy Domingo runner remains the matched prefix. This is a known-route,
headless benchmark: presentation choices are deterministic, not playtest evidence.
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import random
import re
import traceback
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from src.core import chalice, enemies, items, main_story, map_tiles, opening_story, quest_progress
from src.core.classes import ability_mechanics
from src.core.combat.encounter import CombatEncounter
from src.core.constants import dungeon_depth
from src.core.events import event_bus
from src.core.progression.service import purchase_node
from src.core.save_system import PlayerDataSerializer
from src.ui_pygame.gui import barracks, confirmation_popup, inn, quest_manager
from src.ui_pygame.gui.combat_manager.constants import VESPERION_FALSE_FINAL_ENEMY_TURNS
from src.ui_pygame.gui.combat_manager.core import CombatManagerCoreMixin
from src.ui_pygame.gui.dungeon_manager import interactions
from src.ui_pygame.gui.dungeon_manager.story import DungeonStoryMixin
from src.ui_pygame.gui.runtime_state import LegacyCallState
from tools import cambion_navigation
from tools import campaign_progression as campaign
from tools import campaign_resources as resources
from tools import combat_readiness as readiness
from tools.analytics.readiness_policy import (
    ArchdruidPressurePolicy,
    CerberusReadinessPolicy,
    ClericAttritionPolicy,
    ContinuityReviewPolicy,
    EarnedTamingPreparedPolicy,
    EarnedTamingReviewPolicy,
    EncounterReviewPolicy,
    FocusedCounterplayPolicy,
    FunhouseMimicAttritionPolicy,
    IronGolemRecoveryPolicy,
    LateWindowPolicy,
    NightmareExpeditionPolicy,
    NightmareReadinessPolicy,
    NightmareReturnPolicy,
    PreparedReviewPolicy,
    PreparedSustainedOrdinaryPolicy,
    ProgressionReviewPolicy,
    SorcererGolemPolicy,
    SorcererGolemShockPolicy,
    StatusReviewPolicy,
    SustainedOrdinaryPolicy,
    TimedBossGuardPolicy,
    WizardArchvilePolicy,
    benefits_from_mana,
)
from tools.analytics.simulation_runner import run_battle
from tools.campaign_checkpoints import Presentation
from tools.development_pool import atomic_json, completed
from tools.development_resources import effective_workers, suite_cli
from tools.mid_campaign_readiness import linked_cases

ENDGAME_TRAVEL_LIMIT = 6500
PACING_STUDIES = (
    "recovery",
    "retreat",
    "ordinary",
    "late",
    "windows",
    "guard",
    "golem-readiness",
    "golem-shock",
    "church-return",
    "wizard-archvile",
    "death-protection",
    "sorcerer-attrition",
    "late-pressure",
    "wizard-dragon-pressure",
    "ordinary-pressure",
    "cleric-attrition",
    "four-class-balance",
    "archdruid-surge",
)
# Intended-tier routes arrive at 30–31; optional Watchpost routes arrive at 34+.
NIGHTMARE_SORCERER_TIER_MAX_LEVEL = 31


class EndingPresentation(Presentation):
    def configure_dialogue(self, beats, **kwargs):
        self.show_dialogue(beats, **kwargs)

    def configure_choice(self, *args, **kwargs):
        return self.choose(*args, **kwargs)

    def configure(self, **kwargs):
        return True


def drive(flow):
    """Run authored flows whose screens have been replaced by immediate results."""
    value = None
    while True:
        try:
            child = flow.send(value)
            value = child.execute() if isinstance(child, LegacyCallState) else child
        except StopIteration as done:
            return done.value


def settlement_adapter():
    adapter = CombatManagerCoreMixin.__new__(CombatManagerCoreMixin)
    adapter.combat_view = SimpleNamespace(
        add_combat_message=lambda message: None, reset_combat_log=lambda: None
    )
    return adapter


@dataclass(frozen=True)
class FinaleScenario(readiness.ReadinessScenario):
    """Apply the live scripted combat transitions without rendering or rewards."""

    mode: str
    script: dict = field(default_factory=dict)

    def before_action(self, engine):
        if isinstance(self.primary_enemy, enemies.Vesperion) and not engine.is_player_turn():
            self.primary_enemy.apply_phase_pressure(self.player)
        return self.player.is_alive()

    def interrupted(self):
        enemy = self.primary_enemy
        return self.mode == "false-final" and (
            not self.player.is_alive()
            or not enemy.is_alive()
            or self.script.get("enemy_turns", 0) >= VESPERION_FALSE_FINAL_ENEMY_TURNS
            or CombatManagerCoreMixin._vesperion_false_final_hp_threshold_met(enemy)
        )

    def resolve_scripted_threshold(self, engine):
        if self.mode == "false-final" and not engine.is_player_turn():
            self.script["enemy_turns"] = self.script.get("enemy_turns", 0) + 1
        return self.interrupted()

    def resolve_scripted_post_turn(self, engine):
        return self.interrupted()

    def is_non_victory_transition(self):
        return self.interrupted()

    def settle_battle(self, engine):
        adapter = settlement_adapter()
        player, enemy = self.player, self.primary_enemy
        if self.mode == "false-final":
            if self.interrupted():
                adapter._handle_vesperion_false_final(player, enemy)
            return None
        if self.mode == "guardian":
            adapter._handle_guardian_trial_echo_end(player, enemy)
            return None
        if self.mode == "reflection":
            adapter._handle_reflection_psychopomp_end(player, enemy)
            return None
        if player.is_alive() and not enemy.is_alive():
            adapter._handle_vesperion_true_final_victory(player, enemy)
            return None
        return super().settle_battle(engine)


class DungeonScenes(DungeonStoryMixin, interactions.DungeonInteractionMixin):
    """Use the production story flow; replace only screens, not game transitions."""

    def __init__(self, run):
        self.run = run
        self.player_char = run.player
        self.game = run.game
        self.presenter = run.game.presenter
        self.combat_manager = SimpleNamespace(configure=run.finale_battle)

    def add_message(self, message):
        self.run.transcript.append(message)

    def _mark_view_dirty(self):
        pass

    def _refresh_cached_frame(self):
        pass

    def _play_sfx(self, name):
        pass

    def _dungeon_dialog_background(self):
        pass

    def _animate_nimue_materialization_flow(self):
        pass

    def _sync_dungeon_music(self):
        pass

    def _detach_dungeon_background_provider(self):
        pass

    def _show_special_event_dialogue(self, event, **kwargs):
        self.add_message(event)

    _show_special_event_dialogue_flow = _show_special_event_dialogue

    def _show_dungeon_dialogue_flow(self, beats, **kwargs):
        self.run.transcript.extend(str(beat) for beat in beats)

    def _show_dungeon_dialogue(self, beats, **kwargs):
        self._show_dungeon_dialogue_flow(beats, **kwargs)

    def _show_dungeon_choice(self, prompt, options, **kwargs):
        return self._show_dungeon_choice_flow(prompt, options, **kwargs)

    def _popup_menu_flow(self, prompt, options, **kwargs):
        return options.index("Leave") if prompt == "The Hooded Figure" else 0

    def _show_dungeon_choice_flow(self, prompt, options, **kwargs):
        return 0


class EndgameRun(resources.CampaignRun):
    travel_limit = ENDGAME_TRAVEL_LIMIT

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.stage = "Domingo prefix"
        self.scenes = DungeonScenes(self)

    def offer(self, name, *, required=True):
        category, definition = self.quest_types[name]
        if name in self.player.quest_dict[category]:
            return True
        if not quest_progress.can_offer_authored_quest(self.player, name, definition):
            if required:
                raise resources.RouteStopped(f"quest unavailable: {name}")
            return False
        before = resources.snapshot(self.player)
        if not self.manager._offer(definition["Who"], name, definition, category):
            raise resources.RouteStopped(f"quest declined: {name}")
        self.log("offer", name, before)
        return True

    def town_story(self):
        p = self.player
        story = p.ensure_main_story_state()
        if opening_story.should_show_route_review(story):
            before = resources.snapshot(p)
            # The full application courtyard scene is separately runtime-verified;
            # record its presentation boundary only when the real trigger is ready.
            story["joffrey_route_review_seen"] = True
            self.log("story", "Joffrey courtyard route review", before)
        if self.offer("The Holy Relics", required=False):
            before = resources.snapshot(p)
            inn_manager = inn.InnManager.__new__(inn.InnManager)
            inn_manager.player_char = p
            inn_manager.presenter = self.game.presenter
            barracks_manager = barracks.BarracksManager.__new__(barracks.BarracksManager)
            barracks_manager.player_char = p
            barracks_manager.presenter = self.game.presenter
            with (
                patch.object(inn, "StorySceneScreen", partial(Presentation, self.transcript)),
                patch.object(barracks, "StorySceneScreen", partial(Presentation, self.transcript)),
            ):
                prior = dict(story)
                inn_manager._show_first_relic_aftermath()
                inn_manager._show_hooded_triangulus_response()
                barracks_manager._review_relic_routes(p.main_story)
                inn_manager._show_late_relic_scene()
                story = p.main_story
                if prior != story:
                    self.log(
                        "story",
                        "town relic scenes",
                        before,
                        flags={
                            key: value for key, value in story.items() if prior.get(key) != value
                        },
                    )
        if "Polaris" in p.special_inventory:
            self.offer("Dracarys")
            self.offer("Hotter Than Hades")

    def diagnose_battle(self, room, name, kind):
        return self.stage != "Domingo prefix" or super().diagnose_battle(room, name, kind)

    def nearest(self, targets):
        p = self.player
        candidates = []
        for target in targets:
            try:
                path = self.planned_path(resources.position(p), target, risk_aware=self.expedition)
            except resources.RouteStopped:
                continue
            candidates.append((len(path), target))
        if not candidates:
            raise resources.RouteStopped(f"no reachable waypoint: {sorted(targets)}")
        return min(candidates)[1]

    def waypoint(self, tile_type):
        targets = [pos for pos, tile in self.world.items() if isinstance(tile, tile_type)]
        if len(targets) != 1:
            raise AssertionError(f"Expected one {tile_type.__name__}: {targets}")
        pos = targets[0]
        self.walk(pos, recovery=False)
        return self.world[pos]

    def finale_policy(self, mode, enemy):
        return self.battle_policy("named")

    def finale_diagnostics(self, scenario, seed, won):
        if not won:
            return {"matched_replays": resources.diagnostic_replays(scenario, seed)}
        return {}

    def finale_battle(self, player, enemy, tile):
        if isinstance(enemy, enemies.Vesperion):
            mode = (
                "false-final"
                if CombatManagerCoreMixin._is_vesperion_false_final_combat(player, enemy)
                else "true-final"
            )
        elif isinstance(enemy, enemies.GuardianTrialEcho):
            mode = "guardian"
        elif isinstance(enemy, enemies.ReflectionPsychopomp):
            mode = "reflection"
        else:
            raise AssertionError(f"Unexpected finale enemy {enemy.name}")
        self.field_recovery()
        self.prepare_named(enemy)
        before = resources.snapshot(player)
        companion_before = ability_mechanics.snapshot_tamed_companion(player, clear_pending=True)
        seed = random.Random(f"{self.seed}:{mode}:{enemy.name}").randrange(2**32)
        scenario = FinaleScenario(
            player=player,
            encounter=CombatEncounter.singleton(enemy),
            using_legacy_enemy=False,
            include_flee=False,
            primary_enemy=enemy,
            paired_policy=False,
            room=tile,
            mode=mode,
        )
        # An empty action list is a genuine gameplay/presentation blocker, not
        # permission to substitute an analytics-only combat tile.
        if not tile.available_actions(player):
            raise resources.RouteStopped(f"no legal combat actions: {enemy.name}")
        diagnostic_input = (
            copy.deepcopy(scenario) if self.diagnose and mode != "false-final" else None
        )
        entry_enemy_hp = enemy.health.current
        previous_bus = event_bus._global_event_bus
        try:
            with readiness.seeded(seed):
                result = run_battle(
                    scenario,
                    resources.MAX_TURNS,
                    rng=random.Random(seed),
                    char1_policy=self.finale_policy(mode, enemy)(),
                    char2_policy=None,
                )
        finally:
            event_bus._global_event_bus = previous_bus
        transition = mode == "false-final" and player.main_story["pending_liminal_gap_entry"]
        won = (
            mode != "false-final" and result.winner == player.name and not result.max_turns_reached
        )
        diagnostics = (
            self.finale_diagnostics(diagnostic_input, seed, won)
            if diagnostic_input is not None
            else {}
        )
        if companion_before["active"]:
            diagnostics["companion_before"] = companion_before
            diagnostics["companion_after"] = ability_mechanics.snapshot_tamed_companion(
                player, clear_pending=True
            )
        self.log(
            "transition" if transition else "battle",
            enemy.name,
            before,
            encounter=mode,
            roster=[enemy.name],
            won=won,
            timeout=result.max_turns_reached,
            turns=result.turns,
            terminal_hp=result.player_hp_remaining,
            terminal_mp=result.player_mana_remaining,
            enemy_hp=sum(result.enemy_hp_remaining.values()),
            invalid=result.invalid_intents,
            consumables=result.consumables_used,
            battle_seed=seed,
            actions=[resources.normalize_action_trace(a) for a in result.action_sequence],
            statuses=result.status_effects_applied,
            enemy_opportunities=scenario.script.get("enemy_turns", 0),
            **(
                {
                    "location": [tile.x, tile.y, tile.z],
                    "entry_enemy_hp": entry_enemy_hp,
                    "outcome": resources.combat_outcome(result, player.name),
                    "telemetry": resources.combat_telemetry(result),
                }
                if self.collect_pacing
                else {}
            ),
            **diagnostics,
        )
        if result.invalid_intents or (not transition and not won):
            raise resources.RouteStopped(
                f"{'invalid intent' if result.invalid_intents else 'timeout' if result.max_turns_reached else 'defeat'}: {enemy.name} ({mode})"
            )
        if won:
            self.completed.append(f"{enemy.name} ({mode})")
        return won

    def stage_checkpoint(self, name):
        before = resources.snapshot(self.player)
        self.stage = name
        self.log("milestone", name, before)

    def optional_before_polaris(self):
        """Mandatory route does not pursue Nimue or the Chalice."""

    def optional_after_dragon(self):
        """Mandatory route does not enter Cambion."""

    def run(self):
        super().run()
        self.stage_checkpoint("Luna settled")
        # Keep the pre-Domingo itinerary and RNG intact. If the first descent
        # observation was missed, visit the actual tile instead of setting it.
        if not self.player.main_story["first_descent_story_seen"]:
            self.walk(opening_story.FIRST_DESCENT_POSITION)
            self.town("floor five")
        self.optional_before_polaris()
        self.stage_checkpoint("Polaris guardians")
        remaining = set(self.rooms["Golem"])
        while remaining:
            pos = self.nearest(remaining)
            self.boss("Golem", room_position=pos)
            if not self.world[pos].defeated:
                raise AssertionError(f"Golem room not settled: {pos}")
            remaining.remove(pos)
        self.relic(5)
        self.town("Red Dragon")
        self.stage_checkpoint("Red Dragon")
        self.boss("Red Dragon")
        self.town("Cerberus", ("Dracarys",))
        self.floor = 6
        self.optional_after_dragon()
        if self.stage == "Cambion settled":
            return
        self.stage_checkpoint("Cerberus")
        self.boss("Cerberus")
        self.relic(6)
        self.town("Vesperion", ("Hotter Than Hades", "The Holy Relics"))
        # The closing scene is a separate visit to the tavern, after Infinitas.
        self.town("Vesperion")
        self.run_finale()

    def run_finale(self):
        """Drive the actual first confrontation, trials, return and ending."""
        blocker = quest_progress.final_approach_blocker(self.player)
        if blocker:
            raise resources.RouteStopped(f"final approach: {blocker}")
        self.stage_checkpoint("First Vesperion")
        threshold_tile = self.waypoint(map_tiles.FinalRoom)
        with (
            patch.object(
                interactions, "StorySceneScreen", partial(EndingPresentation, self.transcript)
            ),
            patch.object(interactions.pygame.event, "clear"),
        ):
            drive(self.scenes._interact_final_room_flow(threshold_tile))
            if not self.player.main_story["liminal_gap_entered"]:
                raise resources.RouteStopped("false-final did not enter Liminal Gap")
            self.floor = 9
            self.stage_checkpoint("Liminal Gap")
            tile = self.waypoint(map_tiles.LiminalGuide)
            drive(self.scenes._interact_liminal_guide_flow(tile))
            for guardian in main_story.GUARDIAN_TRIALS:
                pos = next(
                    pos
                    for pos, tile in self.world.items()
                    if isinstance(tile, map_tiles.LiminalGuardianGate)
                    and tile.guardian_name == guardian
                )
                self.walk(pos, recovery=False)
                gate = self.world[pos]
                drive(self.scenes._interact_guardian_trial_flow(gate, guardian))
                story = self.player.main_story
                if not story["guardian_trials_completed"][guardian]:
                    raise resources.RouteStopped(f"guardian trial incomplete: {guardian}")
                if (
                    not story["guardian_trials_started"][guardian]
                    or not story["voluntas_clues_found"][guardian]
                    or not story["guardian_trial_vignettes_seen"][guardian]
                    or not main_story.is_guardian_trial_choice(
                        guardian, story["guardian_trial_choices"][guardian]
                    )
                    or not gate.read
                ):
                    raise resources.RouteStopped(
                        f"guardian trial settlement inconsistent: {guardian}"
                    )
                self.stage_checkpoint(f"Guardian: {guardian}")
            self.scenes._interact_liminal_seventh_seat(self.waypoint(map_tiles.LiminalSeventhSeat))
            if not self.player.main_story["voluntas_revealed"]:
                raise resources.RouteStopped("Seventh Seat did not reveal Voluntas")
            self.scenes._interact_liminal_acolyte(self.waypoint(map_tiles.LiminalAcolyte))
            if not self.player.main_story["acolyte_liminal_seen"]:
                raise resources.RouteStopped("Acolyte Liminal scene incomplete")
            drive(
                self.scenes._interact_liminal_reflection_flow(
                    self.waypoint(map_tiles.LiminalReflection)
                )
            )
            self.scenes._interact_liminal_exit_blocker(self.waypoint(map_tiles.LiminalExitBlocker))
            if not self.player.main_story["returned_from_liminal_gap"]:
                raise resources.RouteStopped("Liminal return gate unavailable")
            self.floor = 6
            self.stage_checkpoint("True Vesperion")
            ending_saves = []

            def save_ending():
                ending_saves.append(PlayerDataSerializer.serialize(self.player))
                return True

            with patch.object(self.game, "save_game", save_ending, create=True):
                drive(self.scenes._interact_final_room_flow(threshold_tile))
        story = self.player.main_story
        if (
            not story["vesperion_true_final_defeated"]
            or not story["main_story_complete"]
            or not story["epilogue_choice"]
            or not self.player.in_town()
            or self.player.state != "normal"
        ):
            raise resources.RouteStopped("ending incomplete")
        if len(ending_saves) != 1:
            raise resources.RouteStopped("ending save was not requested exactly once")
        loaded = PlayerDataSerializer.deserialize(ending_saves[0])
        if loaded.main_story != story or resources.snapshot(loaded) != resources.snapshot(
            self.player
        ):
            raise resources.RouteStopped("ending save round-trip changed story or resources")
        companion = ability_mechanics.snapshot_tamed_companion(self.player, clear_pending=True)
        if ability_mechanics.snapshot_tamed_companion(loaded, clear_pending=True) != companion:
            raise resources.RouteStopped("ending save round-trip changed companion")
        self.log(
            "story",
            "Epilogue save round-trip",
            resources.snapshot(self.player),
            companion=companion,
        )
        self.stage_checkpoint("Ending complete")


class ClassReadyRun(EndgameRun):
    """Opt-in earned-resource preparation comparison, not runtime balance tuning."""

    def additional_supplies(self):
        p = self.player
        if not self.mid_campaign() and not (
            self.route[-1] == "Wizard" and p.cls.name == "Sorcerer"
        ):
            return []
        # Keep ordinary gear spending unchanged. Invest at most one fifth of
        # remaining gold in high-potency emergency supplies sold by actual shops.
        budget = p.gold // 5
        rows = campaign.public_shop_rows(p)
        purchases = []
        for kind in (items.HealthPotion, items.ManaPotion):
            owned = sum(
                len(stack)
                for stack in p.inventory.values()
                if stack and isinstance(stack[0], kind) and stack[0].percent >= 0.5
            )
            for _ in range(max(0, 2 - owned)):
                choices = [
                    row
                    for row in rows
                    if isinstance(row[1], kind) and row[1].percent >= 0.5 and row[2] <= budget
                ]
                if not choices:
                    break
                name, item, cost, _ = max(choices, key=lambda row: (row[1].percent, -row[2]))
                p.gold -= cost
                budget -= cost
                p.modify_inventory(type(item)())
                purchases.append({"item": name, "price": cost, "purpose": "emergency reserve"})
        return purchases

    def battle_policy(self, kind="ordinary", *, enemy=None):
        if self.mid_campaign() and kind == "ordinary":
            return PreparedReviewPolicy
        if self.route[-1] == "Wizard" and self.player.cls.name in {"Sorcerer", "Wizard"}:
            return PreparedReviewPolicy
        return super().battle_policy(kind, enemy=enemy)


class NightmarePrefixComplete(Exception):
    """The requested bounded run settled Nightmare."""


class NightmareReadyRun(EndgameRun):
    """Compare a narrowly scoped class policy on real earned Nightmare entry."""

    def __init__(self, *args, prefix_only=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.prefix_only = prefix_only

    def battle_policy(self, kind="ordinary", *, enemy=None):
        if (
            kind == "named"
            and isinstance(enemy, enemies.Nightmare)
            and (
                self.player.cls.name == "Ranger"
                or (
                    self.player.cls.name == "Sorcerer"
                    and self.player.player_level() <= NIGHTMARE_SORCERER_TIER_MAX_LEVEL
                )
            )
        ):
            return NightmareReadinessPolicy
        return super().battle_policy(kind, enemy=enemy)

    def diagnose_battle(self, room, name, kind):
        return name == "Nightmare" or super().diagnose_battle(room, name, kind)

    def battle_diagnostics(self, scenario, seed, kind, won):
        if isinstance(scenario.primary_enemy, enemies.Nightmare):
            return {
                "matched_replays": resources.diagnostic_replays(
                    scenario,
                    seed,
                    policies=(EncounterReviewPolicy, NightmareReadinessPolicy),
                ),
                "battle_seed": seed,
            }
        return super().battle_diagnostics(scenario, seed, kind, won)

    def boss(self, name, **kwargs):
        if name == "Nightmare" and self.prefix_only:
            self.stage = "Nightmare"
        super().boss(name, **kwargs)
        if name == "Nightmare" and self.prefix_only:
            self.stage_checkpoint("Nightmare settled")
            raise NightmarePrefixComplete

    def run(self):
        try:
            super().run()
        except NightmarePrefixComplete:
            if not self.prefix_only:
                raise


class ContinuityReadyRun(NightmareReadyRun):
    """Opt-in earned supplies, timely retreat and ordinary affinity training."""

    def additional_supplies(self):
        p = self.player
        if not self.mid_campaign():
            # Keep the verified Nightmare fight's supply budget intact. Buy a
            # single extra normal potion from leftover gold and hold it for the
            # exposed return. No new item, hidden inventory or free recovery.
            if (
                p.cls.name != "Sorcerer"
                or not 30 <= p.player_level() <= NIGHTMARE_SORCERER_TIER_MAX_LEVEL
                or getattr(self, "_nightmare_return_reserve", False)
            ):
                return []
            with readiness.seeded(random.Random(f"{self.seed}:return-reserve").randrange(2**32)):
                rows = campaign.public_shop_rows(p)
            choice = next(
                (row for row in rows if type(row[1]) is items.HealthPotion and row[2] <= p.gold),
                None,
            )
            if choice is None:
                return []
            name, item, cost, _ = choice
            p.gold -= cost
            p.modify_inventory(type(item)())
            self._nightmare_return_reserve = True
            return [{"item": name, "price": cost, "purpose": "Nightmare return reserve"}]
        # Use remaining gold after normal gear; no economy or item changes.
        budget, hp_capacity, mp_capacity = self.reserve_budget()
        with readiness.seeded(
            random.Random(f"{self.seed}:reserve:{len(self.events)}").randrange(2**32)
        ):
            rows = campaign.public_shop_rows(p)
        purchases = []
        for kind, capacity in ((items.HealthPotion, hp_capacity), (items.ManaPotion, mp_capacity)):
            owned = sum(
                len(stack) * stack[0].percent
                for stack in p.inventory.values()
                if stack and isinstance(stack[0], kind)
            )
            while owned < capacity:
                choices = [row for row in rows if isinstance(row[1], kind) and row[2] <= budget]
                if not choices:
                    break
                name, item, cost, _ = max(choices, key=lambda row: (row[1].percent, -row[2]))
                budget -= cost
                p.gold -= cost
                p.modify_inventory(type(item)())
                owned += item.percent
                purchases.append({"item": name, "price": cost, "purpose": "expedition reserve"})
        return purchases

    def reserve_budget(self):
        return self.player.gold // 3, 3.0, 2.0

    def field_recovery(self):
        super().field_recovery()
        if not self.mid_campaign():
            return
        p = self.player
        # Use an earned elixir when both pools need it; do not waste one
        # on a nearly full pool, or use an illegal inventory item.
        if (
            p.health.current < p.health.max * 0.65
            and p.mana.current < p.mana.max * 0.65
            or p.health.current < p.health.max * 0.30
            or (benefits_from_mana(p) and p.mana.current < p.mana.max * 0.15)
        ):
            supply = next(
                (
                    stack[0]
                    for stack in p.inventory.values()
                    if stack and isinstance(stack[0], items.Elixir) and p.usable_item(stack[0])
                ),
                None,
            )
            if supply is not None:
                before = resources.snapshot(p)
                supply.use(p)
                self.log("consumable", supply.name, before)

    def need_retreat(self):
        if not self.mid_campaign():
            return super().need_retreat()
        p = self.player
        hp = sum(
            len(s) * s[0].percent
            for s in p.inventory.values()
            if s and isinstance(s[0], items.HealthPotion)
        )
        mp = sum(
            len(s) * s[0].percent
            for s in p.inventory.values()
            if s and isinstance(s[0], items.ManaPotion)
        )
        return p.health.current < p.health.max * (0.60 if hp >= 0.5 else 0.80) or (
            benefits_from_mana(p) and p.mana.current < p.mana.max * (0.25 if mp >= 0.5 else 0.45)
        )

    def planned_path(self, start, target, *, risk_aware=False):
        if not self.mid_campaign():
            return super().planned_path(start, target, risk_aware=risk_aware)
        return resources.route_path(
            self.world,
            start,
            target,
            self.floor,
            self.player,
            risk_aware=risk_aware,
            key_budget=len(self.player.inventory.get("Old Key", [])),
        )

    def walk(self, target, *, recovery=True):
        if not self.mid_campaign():
            return super().walk(target, recovery=recovery)
        p = self.player
        retreated = False
        while resources.position(p) != target:
            self.field_recovery()
            if (
                recovery
                and not retreated
                and self.recoveries < resources.MAX_RETREATS
                and resources.position(p) != resources.ENTRANCE
                and self.need_retreat()
            ):
                before = resources.snapshot(p)
                self.recoveries += 1
                retreated = True
                self.log("retreat", "pre-step resource check", before, target=list(target))
                self.town("ordinary exploration")
                if resources.position(p) == target:
                    break
            path = self.planned_path(resources.position(p), target, risk_aware=self.expedition)
            self.step(path[0], search_chests=recovery)

    def build(self):
        before = resources.snapshot(self.player)
        last_affinity = getattr(self, "_last_affinity", {})
        super().build()
        affinity = dict(getattr(self.player, "wizard_affinity", {}))
        if self.player.cls.name in {"Sorcerer", "Wizard"} and (
            affinity != last_affinity or before["class"] != self.player.cls.name
        ):
            self.log("affinity", "earned spell progression", before, affinity=affinity)
        self._last_affinity = affinity

    def battle_policy(self, kind="ordinary", *, enemy=None):
        policy = super().battle_policy(kind, enemy=enemy)
        if (
            policy is NightmareReadinessPolicy
            and self.player.cls.name == "Sorcerer"
            and getattr(self, "_nightmare_return_reserve", False)
        ):
            return NightmareReturnPolicy
        if self.mid_campaign() and kind == "ordinary" and self.player.cls.name == "Sorcerer":
            return ContinuityReviewPolicy
        return policy

    def diagnose_battle(self, room, name, kind):
        return name == "Orc" or super().diagnose_battle(room, name, kind)


class CerberusReadyRun(ContinuityReadyRun):
    """Matched Cerberus experiment; the complete earned prefix is unchanged."""

    def battle_policy(self, kind="ordinary", *, enemy=None):
        if (
            kind == "named"
            and isinstance(enemy, enemies.Cerberus)
            and self.player.cls.name in CerberusReadinessPolicy.CLASSES
        ):
            return CerberusReadinessPolicy
        return super().battle_policy(kind, enemy=enemy)

    def battle_diagnostics(self, scenario, seed, kind, won):
        if isinstance(scenario.primary_enemy, enemies.Cerberus):
            policies = (EncounterReviewPolicy,)
            if scenario.player.cls.name in CerberusReadinessPolicy.CLASSES:
                policies += (CerberusReadinessPolicy,)
            return {
                "matched_replays": resources.diagnostic_replays(scenario, seed, policies=policies),
                "battle_seed": seed,
            }
        return super().battle_diagnostics(scenario, seed, kind, won)


class CerberusCompanionRun(CerberusReadyRun):
    """Separate upstream sensitivity: tame real ordinary animals after Nightmare."""

    def battle_policy(self, kind="ordinary", *, enemy=None):
        policy = super().battle_policy(kind, enemy=enemy)
        if (
            kind == "ordinary"
            and self.mid_campaign()
            and enemy is not None
            and EarnedTamingReviewPolicy.eligible(self.player, enemy)
        ):
            if policy is EncounterReviewPolicy:
                return EarnedTamingReviewPolicy
            if policy is PreparedReviewPolicy:
                return EarnedTamingPreparedPolicy
        return policy

    def battle(self, room, enemy, kind, seed):
        p = self.player
        before = resources.snapshot(p)
        old_companion = ability_mechanics.has_living_tamed_companion(p)
        companion_before = ability_mechanics.snapshot_tamed_companion(p, clear_pending=True)
        try:
            super().battle(room, enemy, kind, seed)
        finally:
            if companion_before["active"]:
                self.log(
                    "companion",
                    "battle resources",
                    before,
                    animal=enemy.name,
                    companion_before=companion_before,
                    companion_after=ability_mechanics.snapshot_tamed_companion(
                        p, clear_pending=True
                    ),
                )
        if getattr(enemy, "tamed_by_player", False):
            state = p.tamed_companion
            self.log(
                "companion",
                "earned tame",
                before,
                animal=enemy.name,
                companion=state["name"],
                bond=state["bond"],
                victory_rewards=not enemy.no_victory_rewards,
            )
        elif old_companion and not ability_mechanics.has_living_tamed_companion(p):
            self.log("companion", "companion lost", before, animal=enemy.name)

    def battle_diagnostics(self, scenario, seed, kind, won):
        result = super().battle_diagnostics(scenario, seed, kind, won)
        if isinstance(scenario.primary_enemy, enemies.Cerberus):
            p = scenario.player
            living = ability_mechanics.has_living_tamed_companion(p)
            result["companion_at_entry"] = (
                ability_mechanics.snapshot_tamed_companion(p, clear_pending=True)
                if living
                else None
            )
        return result


class PostCerberusReserveMixin:
    """Earn a larger health reserve for the long sixth-floor round trip."""

    def town(self, next_enemy, *args, **kwargs):
        if next_enemy == "Cerberus":
            self._late_reserve = True
        return super().town(next_enemy, *args, **kwargs)

    def reserve_budget(self):
        if getattr(self, "_late_reserve", False):
            # Controlled sensitivity; legal shop inventory and existing gold.
            return self.player.gold // 2, 6.0, 2.0
        return super().reserve_budget()


class PostCerberusReadyRun(PostCerberusReserveMixin, CerberusReadyRun):
    """Keep the earlier earned prefix; increase only the late health reserve."""


class PostCerberusCompanionRun(PostCerberusReserveMixin, CerberusCompanionRun):
    """Combine the separate earned-taming and late health reserve sensitivities."""


class FinaleReadyRun(PostCerberusReserveMixin, CerberusCompanionRun):
    """Prospective policy: earned companions, differentiated reserves and finale cures."""

    def reserve_budget(self):
        # The prepared Wizard already invests in gear and cures. Preserve the
        # ordinary continuity purse for that preparation contract, independently
        # of seed or itinerary; the review Wizard keeps expanded late reserves.
        if self.player.cls.name == "Wizard" and self.preparation == "prepared":
            return ContinuityReadyRun.reserve_budget(self)
        return super().reserve_budget()

    def town(self, next_enemy, *args, **kwargs):
        self._finale_supply_visit = next_enemy == "Vesperion"
        try:
            return super().town(next_enemy, *args, **kwargs)
        finally:
            self._finale_supply_visit = False

    def additional_supplies(self):
        p = self.player
        purchases = []
        if (
            getattr(self, "_finale_supply_visit", False)
            and p.cls.name == "Beast Master"
            and not p.inventory.get("Echo Screen")
        ):
            with readiness.seeded(
                random.Random(f"{self.seed}:finale-cure:{len(self.events)}").randrange(2**32)
            ):
                rows = campaign.counterplay_shop_rows(p)
            for name, item, price, _ in rows:
                if name == "Echo Screen" and price <= p.gold:
                    p.gold -= price
                    p.modify_inventory(item)
                    purchases.append(
                        {"item": name, "price": price, "purpose": "finale silence cure"}
                    )
                    break
        return purchases + super().additional_supplies()

    def finale_policy(self, mode, enemy):
        if mode == "true-final" and self.player.cls.name == "Beast Master":
            return StatusReviewPolicy
        return super().finale_policy(mode, enemy)


class ProgressionReadyRun(FinaleReadyRun):
    """Opt-in post-Nightmare class tactics with isolated matched diagnostics."""

    def __init__(self, *args, progression_ready=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.progression_ready = progression_ready

    def prefer_shield_loadout(self):
        return self.progression_ready and self.mid_campaign() and self.player.cls.name == "Templar"

    def reserve_budget(self):
        # The prior class receipts show Sorcerer attrition before the second
        # promotion. Fund extra health capacity from leftover earned gold
        # after the established Nightmare path, never for a promoted Wizard.
        if self.progression_ready and self.mid_campaign() and self.player.cls.name == "Sorcerer":
            return self.player.gold // 2, 5.0, 2.0
        return super().reserve_budget()

    def additional_supplies(self):
        purchases = []
        p = self.player
        # Silence is a recorded Cleric/Templar failure source. Retain the
        # existing prepared stock policy and buy at most one missing cure
        # at a legal town visit from the normal remaining budget.
        if (
            self.progression_ready
            and self.mid_campaign()
            and p.cls.name in {"Cleric", "Templar"}
            and not p.inventory.get("Echo Screen")
        ):
            with readiness.seeded(
                random.Random(f"{self.seed}:cleric-cure:{len(self.events)}").randrange(2**32)
            ):
                rows = campaign.counterplay_shop_rows(p)
            for name, item, price, _ in rows:
                if name == "Echo Screen" and price <= p.gold // 5:
                    p.gold -= price
                    p.modify_inventory(item)
                    purchases.append(
                        {"item": name, "price": price, "purpose": "cleric silence cure"}
                    )
                    break
        return purchases + super().additional_supplies()

    def progression_scope(self, kind):
        return (
            self.mid_campaign()
            and kind == "ordinary"
            and self.player.cls.name in {"Cleric", "Templar", "Sorcerer"}
        )

    def battle_policy(self, kind="ordinary", *, enemy=None):
        if self.progression_ready and self.progression_scope(kind):
            return ProgressionReviewPolicy
        return super().battle_policy(kind, enemy=enemy)

    def diagnose_battle(self, room, name, kind):
        return self.progression_scope(kind) or super().diagnose_battle(room, name, kind)

    def battle_diagnostics(self, scenario, seed, kind, won):
        if not won and self.progression_scope(kind):
            control = super().battle_policy(kind, enemy=scenario.primary_enemy)
            return {
                "matched_replays": resources.diagnostic_replays(
                    scenario, seed, policies=(control, ProgressionReviewPolicy)
                ),
                "battle_seed": seed,
            }
        return super().battle_diagnostics(scenario, seed, kind, won)


class CounterplayReadyRun(ProgressionReadyRun):
    """Explicit Church retreat and encounter-scoped action economy."""

    def town_curse_recovery(self):
        from src.core.town_services import cure_church_curses

        before = resources.snapshot(self.player)
        if before["curses"]:
            message = cure_church_curses(self.player)
            self.log("curse", "Church cure", before, message=message)

    def need_retreat(self):
        from src.core.persistent_afflictions import has_curse

        return has_curse(self.player, "Polydipsia") or super().need_retreat()

    def field_recovery(self):
        from src.core.persistent_afflictions import ensure_curses

        super().field_recovery()
        p = self.player
        curse = ensure_curses(p)["Polydipsia"]
        if not curse["active"] or curse.get("held_turns") or curse.get("exploration_steps", 0) < 9:
            return
        water = next(
            (
                item
                for item in p.inventory.get("Water Bladder", [])
                if item.charges > 0 and p.usable_item(item)
            ),
            None,
        )
        if water is not None:
            before = resources.snapshot(p)
            message = water.use(p)
            self.log("curse", "Water Bladder sip", before, message=message, charges=water.charges)

    def focused(self, kind, name):
        return (
            self.mid_campaign()
            and kind == "ordinary"
            and (self.player.cls.name, name)
            in {("Sorcerer", "Antlion"), ("Templar", "Shadow Serpent")}
        )

    def battle_policy(self, kind="ordinary", *, enemy=None):
        if self.focused(kind, getattr(enemy, "name", "")):
            return FocusedCounterplayPolicy
        return super().battle_policy(kind, enemy=enemy)

    def diagnose_battle(self, room, name, kind):
        return self.focused(kind, name) or super().diagnose_battle(room, name, kind)

    def battle_diagnostics(self, scenario, seed, kind, won):
        if self.focused(kind, scenario.primary_enemy.name):
            control = super().battle_policy(kind, enemy=scenario.primary_enemy)
            return {
                "matched_replays": resources.diagnostic_replays(
                    scenario, seed, policies=(control, FocusedCounterplayPolicy)
                ),
                "battle_seed": seed,
            }
        return super().battle_diagnostics(scenario, seed, kind, won)


class PacingReadyRun(CounterplayReadyRun):
    """Compare encounter-local immediate offense with the PR 163 policy."""

    def pacing_scope(self, kind, name):
        return self.mid_campaign() and (self.player.cls.name, kind, name) in {
            ("Templar", "ordinary", "Basilisk"),
            ("Cleric", "ordinary", "Beholder"),
            ("Sorcerer", "named", "Iron Golem"),
        }

    def battle_policy(self, kind="ordinary", *, enemy=None):
        if self.pacing_scope(kind, getattr(enemy, "name", "")):
            return FocusedCounterplayPolicy
        return super().battle_policy(kind, enemy=enemy)

    def diagnose_battle(self, room, name, kind):
        return self.pacing_scope(kind, name) or super().diagnose_battle(room, name, kind)

    def battle_diagnostics(self, scenario, seed, kind, won):
        if self.pacing_scope(kind, scenario.primary_enemy.name):
            control = super().battle_policy(kind, enemy=scenario.primary_enemy)
            return {
                "matched_replays": resources.diagnostic_replays(
                    scenario, seed, policies=(control, FocusedCounterplayPolicy)
                ),
                "battle_seed": seed,
            }
        return super().battle_diagnostics(scenario, seed, kind, won)


class PacingStudyRun(PacingReadyRun):
    """Apply independent pacing experiments to the established earned itinerary."""

    def __init__(self, *args, studies, **kwargs):
        super().__init__(*args, **kwargs)
        self.studies = studies

    def spend_combat_points(self):
        if "archdruid-surge" in self.studies and self.player.cls.name == "Archdruid":
            node = campaign.TREE_NODES["archdruid.ability.fourfoldsurge"]
            if self.player.player_level() >= node.payload["level_requirement"]:
                for node_id in campaign.prerequisite_order(self.player, node):
                    if not purchase_node(self.player, node_id).success:
                        break
        super().spend_combat_points()

    def priority_supplies(self, next_enemy, rows):
        player = self.player
        purchases = super().priority_supplies(next_enemy, rows)
        if (
            "four-class-balance" in self.studies
            and self.route[-1] in {"Knight Enchanter", "Seeker"}
            and next_enemy == "Nightmare"
            and player.quest_dict.get("Side", {}).get(campaign.WATCHPOST_QUEST, {}).get("Turned In")
        ):
            return purchases + self.nightmare_reserve(rows)
        if (
            "death-protection" not in self.studies
            or next_enemy != "Vesperion"
            or player.has_status_protection("Death")
            or self.death_pendant() is not None
        ):
            return purchases
        for name, item, price, _ in rows:
            if isinstance(item, items.DharmaPendant) and price <= player.gold:
                player.gold -= price
                player.modify_inventory(item)
                purchases.append(
                    {"item": name, "price": price, "purpose": "finale Death protection"}
                )
                break
        return purchases

    def nightmare_reserve(self, rows):
        player = self.player
        owned = len(player.inventory.get("Great Health Potion", ()))
        budget = player.gold // 5
        for name, item, price, _ in rows:
            if type(item) is items.GreatHealthPotion:
                count = min(max(0, 3 - owned), budget // price)
                for _ in range(count):
                    player.gold -= price
                    player.modify_inventory(type(item)())
                return [
                    {"item": name, "price": price, "purpose": "Nightmare reserve"}
                    for _ in range(count)
                ]
        return []

    def death_pendant(self):
        return next(
            (
                stack[0]
                for stack in self.player.inventory.values()
                if stack and isinstance(stack[0], (items.DharmaPendant, items.RibbonPendant))
            ),
            None,
        )

    def finale_battle(self, player, enemy, tile):
        if (
            "death-protection" in self.studies
            and isinstance(enemy, enemies.Vesperion)
            and not CombatManagerCoreMixin._is_vesperion_false_final_combat(player, enemy)
            and not player.has_status_protection("Death")
            and (pendant := self.death_pendant()) is not None
        ):
            before = resources.snapshot(player)
            if player.equip("Pendant", pendant):
                self.log("gear", "finale Death protection", before, item=pendant.name)
        return super().finale_battle(player, enemy, tile)

    def field_recovery(self):
        from src.core.persistent_afflictions import ensure_curses

        super().field_recovery()
        player = self.player
        if (
            not {"retreat", "church-return"}.intersection(self.studies)
            or player.cls.name != "Sorcerer"
            or "Iron Golem" not in self.completed
        ):
            return
        curse = ensure_curses(player)["Polydipsia"]
        if not curse["active"] or curse.get("held_turns") or curse.get("exploration_steps", 0) < 9:
            return
        supplies = [(items.ManaPotion, player.mana)]
        if "church-return" in self.studies:
            supplies.extend(((items.HealthPotion, player.health), (items.Elixir, player.health)))
        for item_type, resource in supplies:
            if resource.current >= resource.max:
                continue
            potion = next(
                (
                    stack[0]
                    for stack in player.inventory.values()
                    if stack and isinstance(stack[0], item_type) and player.usable_item(stack[0])
                ),
                None,
            )
            if potion is not None:
                before = resources.snapshot(player)
                message = potion.use(player)
                label = (
                    "Mana Potion for thirst"
                    if item_type is items.ManaPotion
                    else f"{potion.name} for thirst"
                )
                self.log("curse", label, before, message=message)
                return

    def planned_path(self, start, target, *, risk_aware=False):
        from src.core.persistent_afflictions import has_curse

        if (
            "church-return" in self.studies
            and target == resources.ENTRANCE
            and self.player.cls.name == "Sorcerer"
            and "Iron Golem" in self.completed
            and has_curse(self.player, "Polydipsia")
        ):
            risk_aware = False
        return super().planned_path(start, target, risk_aware=risk_aware)

    def study_policy(self, kind, name):
        cls = self.player.cls.name
        if "four-class-balance" in self.studies:
            if kind == "named":
                if self.route[-1] in {"Knight Enchanter", "Seeker"} and name == "Nightmare":
                    return NightmareExpeditionPolicy
                if name == "Jester":
                    if (cls, self.route[-1]) == ("Druid", "Archdruid"):
                        return ArchdruidPressurePolicy
                    if (cls, self.route[-1]) == ("Spellblade", "Knight Enchanter"):
                        return ClericAttritionPolicy
            if (cls, kind, name) in {
                ("Knight Enchanter", "named", "Cerberus"),
                ("Knight Enchanter", "named", "Red Dragon"),
                ("Hierophant", "named", "Red Dragon"),
                ("Seeker", "named", "Cerberus"),
            }:
                return TimedBossGuardPolicy
            if (cls, kind, name) in {
                ("Archdruid", "ordinary", "Archvile"),
                ("Archdruid", "true-final", "Vesperion"),
            }:
                return ArchdruidPressurePolicy
            if (cls, kind, name) == ("Seeker", "ordinary", "Behemoth"):
                return ClericAttritionPolicy
        if not self.mid_campaign():
            return None
        if "cleric-attrition" in self.studies and cls in {"Cleric", "Hierophant"}:
            if (kind, name) == ("chest", "Mimic") and self.player.location_z == 7:
                return FunhouseMimicAttritionPolicy
            if (kind, name) in {
                ("ordinary", "Unicorn"),
                ("ordinary", "Basilisk"),
                ("named", "Jester"),
            }:
                return ClericAttritionPolicy
        if (
            "sorcerer-attrition" in self.studies
            and kind == "ordinary"
            and cls in {"Sorcerer", "Wizard"}
            and "Iron Golem" in self.completed
            and name
            in {"Earth Myrmidon", "Behemoth", "Lich", "Displacer Beast", "Warforged", "Wyvern"}
        ):
            return FocusedCounterplayPolicy
        if (cls, kind, name) == ("Sorcerer", "named", "Iron Golem"):
            if "golem-shock" in self.studies:
                return SorcererGolemShockPolicy
            if "golem-readiness" in self.studies:
                return SorcererGolemPolicy
            if "recovery" in self.studies:
                return IronGolemRecoveryPolicy
        if "wizard-archvile" in self.studies and (cls, kind, name) == (
            "Wizard",
            "ordinary",
            "Archvile",
        ):
            return WizardArchvilePolicy
        if "wizard-dragon-pressure" in self.studies and (cls, kind, name) == (
            "Wizard",
            "named",
            "Red Dragon",
        ):
            return TimedBossGuardPolicy
        if (
            "late-pressure" in self.studies
            and cls in {"Templar", "Wizard"}
            and (kind, name)
            in {
                ("named", "Red Dragon"),
                ("named", "Cerberus"),
                ("true-final", "Vesperion"),
            }
        ):
            return TimedBossGuardPolicy
        if (
            "ordinary" in self.studies
            and kind == "ordinary"
            and (cls, name)
            in {
                ("Templar", "Archvile"),
                ("Wizard", "Archvile"),
                ("Cleric", "Behemoth"),
            }
        ):
            return FocusedCounterplayPolicy
        if (
            "ordinary-pressure" in self.studies
            and kind == "ordinary"
            and (cls, name) in {("Templar", "Archvile"), ("Cleric", "Behemoth")}
        ):
            if self.preparation == "prepared":
                return PreparedSustainedOrdinaryPolicy
            return SustainedOrdinaryPolicy
        if (
            "guard" in self.studies
            and cls == "Templar"
            and kind == "named"
            and name in TimedBossGuardPolicy.SKILLS
        ):
            return TimedBossGuardPolicy
        late_target = (
            cls == "Templar"
            and (kind, name)
            in {("named", "Red Dragon"), ("named", "Cerberus"), ("true-final", "Vesperion")}
        ) or (cls, kind, name) == ("Wizard", "named", "Cerberus")
        if "late" in self.studies and late_target:
            return FocusedCounterplayPolicy
        if "windows" in self.studies and (
            late_target
            or (cls, kind, name) == ("Wizard", "named", "Red Dragon")
            or (
                cls in {"Ninja", "Grandmaster of Arms"}
                and (kind, name) == ("true-final", "Vesperion")
            )
        ):
            return LateWindowPolicy
        return None

    def battle_policy(self, kind="ordinary", *, enemy=None):
        return self.study_policy(kind, getattr(enemy, "name", "")) or super().battle_policy(
            kind, enemy=enemy
        )

    def diagnose_battle(self, room, name, kind):
        return self.study_policy(kind, name) is not None or super().diagnose_battle(
            room, name, kind
        )

    def battle_diagnostics(self, scenario, seed, kind, won):
        enemy = scenario.primary_enemy
        candidate = self.study_policy(kind, enemy.name)
        if candidate is not None:
            control = super().battle_policy(kind, enemy=enemy)
            return {
                "matched_replays": resources.diagnostic_replays(
                    scenario, seed, policies=(control, candidate)
                ),
                "battle_seed": seed,
            }
        return super().battle_diagnostics(scenario, seed, kind, won)

    def finale_policy(self, mode, enemy):
        return self.study_policy(mode, enemy.name) or super().finale_policy(mode, enemy)

    def finale_diagnostics(self, scenario, seed, won):
        enemy = scenario.primary_enemy
        candidate = self.study_policy(scenario.mode, enemy.name)
        if candidate is not None:
            control = super().finale_policy(scenario.mode, enemy)
            return {
                "matched_replays": resources.diagnostic_replays(
                    scenario, seed, policies=(control, candidate)
                )
            }
        return super().finale_diagnostics(scenario, seed, won)


class CambionAccessRun(EndgameRun):
    """Distinct optional branch: earn the Chalice and enter Cambion, not a normal-route prerequisite."""

    def interact_adjacent(self, target):
        x, y, z = target
        adjacent = [
            pos
            for pos in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z))
            if pos in self.world and self.world[pos].enter
        ]
        self.walk(self.nearest(adjacent))
        return self.world[target]

    def spring(self):
        self.walk(map_tiles.UNDERGROUND_SPRING_POS)
        tile = self.world[map_tiles.UNDERGROUND_SPRING_POS]
        before = resources.snapshot(self.player)
        old_combat = self.scenes.combat_manager

        def fight(player, enemy, room):
            seed = random.Random(f"{self.seed}:spring:{len(self.events)}").randrange(2**32)
            self.battle(room, enemy, "named", seed)
            return True

        self.scenes.combat_manager = SimpleNamespace(configure=fight)
        try:
            with (
                patch.object(
                    confirmation_popup,
                    "ConfirmationPopup",
                    partial(EndingPresentation, self.transcript),
                ),
                patch.object(quest_manager, "QuestManager", lambda *a, **kw: self.manager),
                patch.object(
                    interactions,
                    "get_npc_art_manager",
                    lambda: SimpleNamespace(get_image_path=lambda name: None),
                ),
            ):
                drive(self.scenes._interact_underground_spring_flow(tile))
        finally:
            self.scenes.combat_manager = old_combat
        self.log(
            "interaction",
            "Nimue spring",
            before,
            drink=tile.drink,
            nimue=tile.nimue,
            quests={
                name: {"completed": q.get("Completed"), "turned_in": q.get("Turned In")}
                for name, q in self.player.quest_dict["Side"].items()
                if q.get("Who") == "Nimue"
            },
        )

    def boulder(self):
        target = next(
            pos for pos, tile in self.world.items() if isinstance(tile, map_tiles.Boulder)
        )
        tile = self.interact_adjacent(target)
        before = resources.snapshot(self.player)
        drive(self.scenes._interact_boulder_flow(tile))
        self.log("interaction", "Excaliper boulder", before)

    def nimue_followup(self, name):
        # The authored follow-up gap must be earned by real movement. Visit
        # the boulder and return; don't fabricate step counters or free rest.
        if name not in self.player.quest_dict["Side"]:
            self.boulder()
            self.spring()
        if name not in self.player.quest_dict["Side"]:
            raise resources.RouteStopped(f"Nimue follow-up unavailable: {name}")

    def optional_before_polaris(self):
        self.stage_checkpoint("Nimue and Incubus")
        self.spring()
        self.boulder()
        self.spring()
        self.spring()
        if "Oedipal Complex" not in self.player.quest_dict["Side"]:
            raise resources.RouteStopped("Nimue did not offer Oedipal Complex")
        self.boss("Incubus")
        # The lair's real interaction completes the named quest on victory.
        pos = self.rooms["Incubus"][0]
        self.world[pos].defeat_incubus(self.game)
        self.spring()
        self.nimue_followup("The Holy Grail of Quests")
        if not self.player.quest_dict["Side"]["Oedipal Complex"].get("Turned In"):
            raise resources.RouteStopped("Oedipal Complex not settled")
        self.stage_checkpoint("Chalice map")
        # Town NPC clues are available only after the actual quest offer.
        # Interact with the giver during a real visit, before departing again.
        self.town_chalice_hint("Hooded Figure")
        self.boulder()
        self.town_chalice_hint("Sergeant")
        self.walk(map_tiles.CHALICE_ADVENTURER_POS)
        before = resources.snapshot(self.player)
        map_tiles.handle_chalice_adventurer(self.game)
        if not map_tiles.reveal_chalice_map_on_inspect(
            self.player, self.player.special_inventory["Chalice Map"][0]
        ):
            raise resources.RouteStopped("Chalice map could not be revealed")
        map_tiles.update_chalice_location(self.game)
        self.log("interaction", "Chalice map revealed", before)

    def town_chalice_hint(self, giver):
        self.walk(resources.ENTRANCE, recovery=False)
        before = resources.snapshot(self.player)
        self.player.to_town()
        self.player.town_heal()
        self.log("recovery", "town entry (free)", before)
        before = resources.snapshot(self.player)
        if not self.manager._handle_chalice_giver_hint(giver):
            raise resources.RouteStopped(f"Chalice clue unavailable: {giver}")
        self.log("interaction", f"Chalice clue: {giver}", before)
        before = resources.snapshot(self.player)
        self.player.change_location(*resources.ENTRANCE)
        self.player.facing = "east"
        self.log("departure", "dungeon entrance", before)

    def optional_after_dragon(self):
        self.stage_checkpoint("Golden Chalice")
        tile = self.interact_adjacent(map_tiles.CHALICE_LOCATION_POS)
        before = resources.snapshot(self.player)
        if not isinstance(tile, map_tiles.GoldenChaliceRoom) or not tile.pickup_chalice_action(
            self.game
        ):
            raise resources.RouteStopped("Golden Chalice inaccessible")
        self.log("interaction", "Golden Chalice", before)
        self.spring()
        self.nimue_followup("The Wizard's Folly")
        if self.player.location_z != 8:
            self.spring()
        if self.player.location_z != 8 or not map_tiles.cambion_anti_magic_active(self.player):
            raise resources.RouteStopped("Cambion entry not established")
        self.stage_checkpoint("Cambion access")
        self.traverse_cambion()

    def cambion_step(self, destination):
        """Perform one real movement and local tile action inside the realm."""
        p = self.player
        old = resources.position(p)
        self.field_recovery()
        before = resources.snapshot(p)
        self.travel_steps += 1
        if self.travel_steps > self.travel_limit:
            raise resources.RouteStopped("travel budget exhausted")
        self.visits[destination] += 1
        seed = random.Random(f"{self.seed}:{destination}:{self.visits[destination]}").randrange(
            2**32
        )
        tile = self.world[destination]
        with readiness.seeded(seed):
            dx, dy = destination[0] - old[0], destination[1] - old[1]
            p.facing = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}[
                (dx, dy)
            ]
            if not p.move(dx, dy) and not p.move(dx, dy):
                raise resources.RouteStopped(f"Cambion movement blocked: {destination}")
            tile.modify_player(self.game)
            quest_progress.record_location(p, destination)
        messages = map_tiles.pop_cambion_messages(p)
        self.log("interaction", f"Cambion tile {destination}", before, messages=messages)
        if not p.is_alive():
            raise resources.RouteStopped(f"Cambion trap defeat: {destination}")
        if p.location_z != 8:
            raise resources.RouteStopped("Cambion exited before Merzhin")
        if getattr(tile, "enemy", None) is not None and p.state == "fight":
            self.battle(
                tile,
                tile.enemy,
                "named" if isinstance(tile, map_tiles.BossRoom) else "ordinary",
                seed,
            )
        return messages

    def cambion_waypoint(self, target):
        """Replan after every random rotator or portal landing, never teleport directly."""
        messages = []
        for _ in range(350):
            destination = cambion_navigation.next_step(
                self.world, resources.position(self.player), target
            )
            messages.extend(self.cambion_step(destination))
            if destination == target:
                return messages
        raise resources.RouteStopped(f"Cambion waypoint budget exhausted: {target}")

    def traverse_cambion(self):
        p = self.player
        self.stage_checkpoint("Cambion clues")
        digits = {}
        ordinals = {"first": 0, "second": 1, "third": 2, "last": 3}
        for target in map_tiles.CAMBION_CODE_CLUES:
            key = f"{target[0]},{target[1]},{target[2]}"
            if not p.cambion_state["clues_found"].get(key):
                self.cambion_waypoint(target)
        for event in self.events:
            for message in event.get("messages", []):
                match = re.search(r"(first|second|third|last) digit(?: is)?:? (\d)", message)
                if match:
                    digits[ordinals[match[1]]] = match[2]
        if len(digits) != 4 or len(p.cambion_state["clues_found"]) != 4:
            raise resources.RouteStopped("Cambion code clues incomplete")
        self.stage_checkpoint("Cambion terminal")
        self.cambion_waypoint(map_tiles.CAMBION_SWITCH_POS)
        terminal = self.world[map_tiles.CAMBION_SWITCH_POS]
        before = resources.snapshot(p)
        if not terminal.attempt_disable(self.game, "".join(digits[i] for i in range(4))):
            raise resources.RouteStopped("Cambion terminal rejected discovered code")
        if map_tiles.cambion_anti_magic_active(p):
            raise resources.RouteStopped("Cambion MP Lock still active")
        self.log(
            "interaction",
            "Cambion terminal unlocked",
            before,
            messages=map_tiles.pop_cambion_messages(p),
        )
        self.stage_checkpoint("Merzhin")
        self.cambion_waypoint(self.rooms["Merzhin"][0])
        if not self.world[self.rooms["Merzhin"][0]].defeated:
            raise resources.RouteStopped("Merzhin not settled")
        # This is the production exploration victory transition, after real combat.
        before = resources.snapshot(p)
        p.exit_realm_of_cambion()
        self.log("interaction", "Merzhin victory return", before)
        if resources.position(p) != map_tiles.UNDERGROUND_SPRING_POS or p.anti_magic_active:
            raise resources.RouteStopped("Cambion return failed")
        self.spring()
        if not p.quest_dict["Side"]["The Wizard's Folly"].get("Turned In"):
            raise resources.RouteStopped("Merzhin quest not settled")
        from src.core.save_system import PlayerDataSerializer

        restored = PlayerDataSerializer.deserialize(PlayerDataSerializer.serialize(p))
        if chalice.selected_family(restored) != chalice.selected_family(
            p
        ) or not restored.quest_dict["Side"]["The Wizard's Folly"].get("Turned In"):
            raise resources.RouteStopped("Cambion reward persistence failed")
        self.stage_checkpoint("Cambion settled")


class ContinuityCambionControlRun(ContinuityReadyRun, CambionAccessRun):
    """Reproduce the pre-resupply, pre-cadence optional continuity control."""

    def battle(self, room, enemy, kind, seed):
        if isinstance(enemy, enemies.Merzhin):
            enemy.single_use_abilities = {"Focused Disintegrate"}
        return super().battle(room, enemy, kind, seed)


class ContinuityCambionRun(ContinuityReadyRun, CambionAccessRun):
    """The same earned continuity policy with the real optional Cambion itinerary."""

    def reserve_budget(self):
        if getattr(self, "_cambion_resupply", False):
            # The one-way anti-magic maze cannot retreat to town. Allocate
            # more of the earned expedition purse to health, before entry.
            return self.player.gold // 2, 6.0, 2.0
        return super().reserve_budget()

    def optional_after_dragon(self):
        # The ordinary itinerary has just returned to Silvana after Dragon.
        # Prepare for Merzhin rather than the mandatory Cerberus encounter.
        self._cambion_resupply = True
        try:
            self.town("Merzhin")
        finally:
            self._cambion_resupply = False
        super().optional_after_dragon()


def pacing_receipt(event):
    """Summarize one linked fight using the battle room and terminal state."""
    before = event["before"]
    x, y, location_z = event["location"]
    return {
        "enemy": event["label"],
        "encounter": event["encounter"],
        "floor": dungeon_depth(location_z),
        "location_x": x,
        "location_y": y,
        "location_z": location_z,
        "level": before["level"],
        "class": before["class"],
        "won": event["won"],
        "timeout": event["timeout"],
        "outcome": event["outcome"],
        "turns": event["turns"],
        "battle_seed": event["battle_seed"],
        "entry_hp": before["hp"],
        "entry_hp_max": before["hp_max"],
        "entry_mp": before["mp"],
        "entry_mp_max": before["mp_max"],
        "entry_enemy_hp": event["entry_enemy_hp"],
        "terminal_hp": event["terminal_hp"],
        "terminal_mp": event["terminal_mp"],
        "enemy_hp": event["enemy_hp"],
        "consumables": event["consumables"],
        "terminal_form": event.get("terminal_form", event["label"]),
        "telemetry": event["telemetry"],
    }


def measure(
    case,
    *,
    cambion=False,
    class_ready=False,
    nightmare_ready=False,
    prefix_only=False,
    continuity_ready=False,
    cambion_control=False,
    cerberus_ready=False,
    companion_ready=False,
    post_cerberus_ready=False,
    finale_ready=False,
    progression_ready=False,
    progression_diagnostics=False,
    counterplay_ready=False,
    pacing_ready=False,
    collect_pacing=False,
    race="Human",
    studies=(),
    diagnose=True,
):
    with readiness.seeded(case[2]):
        run_type = (
            CambionAccessRun
            if cambion
            else (
                ClassReadyRun
                if class_ready
                else NightmareReadyRun if nightmare_ready else EndgameRun
            )
        )
        if continuity_ready:
            run_type = (
                ContinuityCambionControlRun
                if cambion_control
                else ContinuityCambionRun if cambion else ContinuityReadyRun
            )
        if cerberus_ready:
            if not continuity_ready or cambion:
                raise ValueError("Cerberus readiness requires the ordinary continuity cohort")
            run_type = CerberusReadyRun
        if companion_ready:
            if not cerberus_ready:
                raise ValueError("Companion readiness requires Cerberus readiness")
            run_type = CerberusCompanionRun
        if post_cerberus_ready:
            if not cerberus_ready:
                raise ValueError("Post-Cerberus readiness requires Cerberus readiness")
            run_type = PostCerberusCompanionRun if companion_ready else PostCerberusReadyRun
        if finale_ready:
            if not cerberus_ready or companion_ready or post_cerberus_ready:
                raise ValueError("Finale readiness requires Cerberus readiness alone")
            run_type = FinaleReadyRun
        if progression_ready or progression_diagnostics:
            if not finale_ready:
                raise ValueError("Progression readiness requires finale readiness")
            run_type = ProgressionReadyRun
        if counterplay_ready:
            if not finale_ready or not progression_diagnostics or progression_ready:
                raise ValueError(
                    "Scoped counterplay requires prior preparation and progression diagnostics"
                )
            run_type = CounterplayReadyRun
        if pacing_ready:
            if not counterplay_ready:
                raise ValueError("Pacing readiness requires scoped counterplay")
            run_type = PacingReadyRun
        options = {"prefix_only": prefix_only} if nightmare_ready else {}
        if progression_ready or progression_diagnostics:
            options["progression_ready"] = progression_ready
        if studies:
            if (
                not pacing_ready
                or set(studies) - set(PACING_STUDIES)
                or {"late", "windows"}.issubset(studies)
            ):
                raise ValueError("Pacing studies require the established pacing experiment")
            run_type = PacingStudyRun
            options["studies"] = frozenset(studies)
        run = run_type(*case, diagnose=diagnose, race=race, **options)
        run.collect_pacing = collect_pacing or pacing_ready
        with resources.headless_settlement(run):
            try:
                run.run()
                failure = ""
            except resources.RouteStopped as exc:
                failure = str(exc)
        final = resources.snapshot(run.player)
        milestones = [event for event in run.events if event["kind"] == "milestone"]
        battles = [event for event in run.events if event["kind"] in ("battle", "transition")]
        return {
            "route": "/".join(case[0]),
            "race": run.player.race.name,
            **({"studies": sorted(studies)} if studies else {}),
            **(
                {"progression_ready": progression_ready}
                if progression_ready or progression_diagnostics
                else {}
            ),
            **(
                {
                    "counterplay_ready": True,
                    "curse_evidence": [
                        e
                        for e in run.events
                        if e["kind"] == "curse"
                        or (e["kind"] == "retreat" and e["before"]["curses"])
                    ],
                }
                if counterplay_ready
                else {}
            ),
            "profile": case[1],
            "seed": case[2],
            "preparation": case[4],
            "pacing": case[5],
            "stage": run.stage,
            "failure": failure,
            "level": final["level"],
            "class": final["class"],
            "promotion_tier": run.player.level.pro_level,
            "xp": final["xp"],
            "gold": final["gold"],
            "travel": run.travel_steps,
            "completed_bosses": ";".join(run.completed),
            "invalid_intents": sum(event["invalid"] for event in battles),
            "optional_cambion_access": cambion,
            **({"cerberus_ready": True} if cerberus_ready else {}),
            **({"post_cerberus_ready": True} if post_cerberus_ready else {}),
            **({"finale_ready": True} if finale_ready else {}),
            **(
                {
                    "companion_ready": True,
                    "companion_evidence": [e for e in run.events if e["kind"] == "companion"],
                }
                if companion_ready or finale_ready
                else {}
            ),
            **({"cambion_control": True} if cambion_control else {}),
            **({"class_ready": True} if class_ready else {}),
            **(
                {
                    "continuity_ready": True,
                    "affinity": dict(getattr(run.player, "wizard_affinity", {})),
                    "retreats": run.recoveries,
                    "affinity_evidence": [e for e in run.events if e["kind"] == "affinity"],
                    "resource_evidence": [
                        e for e in run.events if e["kind"] in ("retreat", "shop")
                    ],
                }
                if continuity_ready
                else {}
            ),
            **({"nightmare_ready": True, "prefix_only": prefix_only} if nightmare_ready else {}),
            **(
                {
                    "cambion_state": getattr(run.player, "cambion_state", None),
                    "chalice_family": chalice.selected_family(run.player),
                }
                if cambion
                else {}
            ),
            "milestones": [{"name": e["label"], "state": e["after"]} for e in milestones],
            **(
                {
                    "pacing_ready": pacing_ready,
                    "pacing_evidence": [pacing_receipt(e) for e in battles],
                }
                if collect_pacing or pacing_ready
                else {}
            ),
            "battle_evidence": [
                e
                for e in battles
                if e["before"]["position"][2] >= 5
                or not e["won"]
                or (
                    counterplay_ready
                    and e["label"] in {"Antlion", "Shadow Serpent"}
                    and e.get("matched_replays")
                )
                or (
                    pacing_ready
                    and e["label"] in {"Basilisk", "Beholder", "Iron Golem"}
                    and e.get("matched_replays")
                )
                or (nightmare_ready and e["label"] == "Nightmare")
                or (continuity_ready and e.get("encounter") != "ordinary")
            ],
            "story": run.player.main_story,
            "final": final,
            "interaction_evidence": [
                event
                for event in run.events
                if event["kind"] in ("offer", "story", "quest", "interaction", "relic")
            ],
        }


def measure_worker(case, **options):
    """Transport an unexpected failure as text, even for unpicklable exceptions."""
    try:
        return measure(case, **options)
    except Exception as exc:
        # A typed save validation error, for example, may require constructor
        # arguments different from Exception.args. Never lose its original
        # message or terminate the pool while reconstructing it in the parent.
        raise RuntimeError(traceback.format_exc()) from exc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--seed", type=int, help="Override route seeds for an independent cohort")
    parser.add_argument(
        "--case-index", type=int, action="append", help="Replay specific full-matrix indices"
    )
    parser.add_argument(
        "--cambion", action="store_true", help="Separate optional earned Cambion-access cohort"
    )
    parser.add_argument(
        "--golem-key-subset",
        action="store_true",
        help="Matched itineraries affected by the pre-drop Polaris key constraint",
    )
    parser.add_argument(
        "--class-ready", action="store_true", help="Opt-in emergency reserve and tactical policy"
    )
    parser.add_argument(
        "--nightmare-ready", action="store_true", help="Matched Sorcerer/Ranger Nightmare tactics"
    )
    parser.add_argument(
        "--nightmare-prefix", action="store_true", help="Stop after Nightmare settlement"
    )
    parser.add_argument(
        "--continuity-ready",
        action="store_true",
        help="Earned expedition reserves and affinity progression",
    )
    parser.add_argument(
        "--cambion-control",
        action="store_true",
        help="Reproduce pre-resupply and pre-cadence optional continuity cohort",
    )
    parser.add_argument(
        "--cerberus-ready", action="store_true", help="Matched class tactics at Cerberus only"
    )
    parser.add_argument(
        "--companion-ready", action="store_true", help="Separate earned-taming sensitivity"
    )
    parser.add_argument(
        "--post-cerberus-ready",
        action="store_true",
        help="Separate late earned health reserve sensitivity",
    )
    parser.add_argument(
        "--finale-ready",
        action="store_true",
        help="Prospective full-route reserve, companion and finale readiness policy",
    )
    args = parser.parse_args()
    if args.finale_ready and (
        not args.cerberus_ready or args.companion_ready or args.post_cerberus_ready
    ):
        parser.error("--finale-ready requires --cerberus-ready without separate sensitivities")
    if args.post_cerberus_ready and not args.cerberus_ready:
        parser.error("--post-cerberus-ready requires --cerberus-ready")
    if args.companion_ready and not args.cerberus_ready:
        parser.error("--companion-ready requires --cerberus-ready")
    if args.cerberus_ready and (not args.continuity_ready or args.cambion):
        parser.error("--cerberus-ready requires ordinary --continuity-ready")
    if args.cambion_control and not (args.continuity_ready and args.cambion):
        parser.error("--cambion-control requires --continuity-ready --cambion")
    if sum((args.class_ready, args.cambion, args.nightmare_ready)) > 1:
        parser.error("class-ready, cambion and nightmare-ready cohorts are separate")
    if args.continuity_ready and (args.class_ready or args.nightmare_ready):
        parser.error("continuity-ready is a separate cohort (may combine with cambion)")
    if args.nightmare_prefix and not args.nightmare_ready:
        parser.error("--nightmare-prefix requires --nightmare-ready")
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit must be positive")
    if args.workers <= 0:
        parser.error("--workers must be positive")
    cases = [case for mode in ("review", "prepared") for case in linked_cases(mode)[: args.limit]]
    if args.golem_key_subset:
        if args.limit is not None or args.cambion:
            parser.error("--golem-key-subset cannot be combined with --limit or --cambion")
        affected = {
            ("Ninja", "expanded", 1337, "patrols"),
            ("Grandmaster of Arms", "expanded", 42, "patrols"),
            ("Templar", "expanded", 42, "patrols"),
            ("Grandmaster of Arms", "expanded", 1337, "patrols"),
        }
        cases = [case for case in cases if (case[0][-1], case[1], case[2], case[-1]) in affected]
    selected = list(enumerate(cases))
    if args.case_index:
        if args.limit is not None or args.golem_key_subset:
            parser.error("--case-index cannot be combined with --limit or --golem-key-subset")
        if len(set(args.case_index)) != len(args.case_index) or not set(args.case_index) <= set(
            range(len(cases))
        ):
            parser.error("invalid or duplicated case index")
        selected = [(i, case) for i, case in selected if i in args.case_index]
    if args.seed is not None:
        selected = [(i, case[:2] + (args.seed,) + case[3:]) for i, case in selected]
    # Never mix stale raw rows with a smaller or interrupted cohort.
    args.output_dir.mkdir(parents=True, exist_ok=False)
    workers = effective_workers(args.workers, len(selected))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = {}
        worker = partial(
            measure_worker,
            cambion=args.cambion,
            class_ready=args.class_ready,
            nightmare_ready=args.nightmare_ready,
            prefix_only=args.nightmare_prefix,
            continuity_ready=args.continuity_ready,
            cambion_control=args.cambion_control,
            cerberus_ready=args.cerberus_ready,
            companion_ready=args.companion_ready,
            post_cerberus_ready=args.post_cerberus_ready,
            finale_ready=args.finale_ready,
        )

        # Save each terminal receipt as soon as it is available. An unusually
        # long early case must not hide later results if a job is interrupted.
        def submit(executor, indexed_case):
            return executor.submit(worker, indexed_case[1])

        errors = []
        for (index, _), future in completed(pool, selected, submit, workers=workers):
            try:
                row = future.result()
            except Exception as exc:
                # Keep collecting other completed routes. An unexpected runtime
                # or save failure is not an ordinary combat defeat.
                errors.append(index)
                (args.output_dir / f"error-{index:03d}.txt").write_text(str(exc))
                print(f"ERROR case {index}: {exc}", flush=True)
                continue
            print(
                row["route"],
                row["seed"],
                row["preparation"],
                row["stage"],
                row["failure"],
                flush=True,
            )
            atomic_json(args.output_dir / f"route-{index:03d}.json", row)
            rows[index] = {
                key: value
                for key, value in row.items()
                if key
                not in (
                    "milestones",
                    "battle_evidence",
                    "story",
                    "final",
                    "interaction_evidence",
                    "affinity_evidence",
                    "resource_evidence",
                    "companion_evidence",
                )
            }
    if rows:
        rows = [rows[index] for index in sorted(rows)]
        with (args.output_dir / "routes.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    if errors:
        raise RuntimeError(f"Unexpected campaign errors in cases: {sorted(errors)}")


if __name__ == "__main__":
    raise SystemExit(suite_cli(main))
