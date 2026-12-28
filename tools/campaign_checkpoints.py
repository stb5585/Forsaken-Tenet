"""Run bounded campaign sequences through production rules and disk saves.

Run from the repository root with ``python -m tools.campaign_checkpoints``.
Only presentation is replaced; fixtures deliberately skip travel and combat balance.
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import sys
from contextlib import ExitStack
from functools import partial
from pathlib import Path
from tempfile import mkdtemp
from types import SimpleNamespace
from unittest.mock import patch

from src.core import classes, enemies, items, opening_story, quest_progress, races
from src.core.combat.battle_engine import BattleEngine
from src.core.events import event_bus
from src.core.map_tiles.bosses import MinotaurBossRoom
from src.core.player import Player
from src.core.progression import (
    ABILITY_TREES,
    NodeKind,
    apply_progression_plan,
    award_experience,
    cumulative_experience_for_level,
    initialize_progression,
    prerequisite_groups,
)
from src.core.randomness import using_random_source
from src.core.save_system import SaveManager
from src.core.save_system.item_serialization import AbilitySerializer
from src.ui_pygame.gui import barracks, inn, quest_manager
from tests.test_framework import TestGameState

SCENARIOS = (
    "collection",
    "first-report",
    "campaign-continuity",
    "promotions",
    "boss-recovery",
    "mage-promotions",
    "footpad-promotions",
    "healer-promotions",
    "pathfinder-promotions",
)
PROMOTION_ROUTES = {
    "promotions": ("Warrior", "Weapon Master", "Grandmaster of Arms"),
    "mage-promotions": ("Mage", "Spellblade", "Knight Enchanter"),
    "footpad-promotions": ("Footpad", "Thief", "Rogue"),
    "healer-promotions": ("Healer", "Priest", "Archbishop"),
    "pathfinder-promotions": ("Pathfinder", "Ranger", "Beast Master"),
}


class CheckpointFailure(AssertionError):
    """A campaign invariant failed at the reported checkpoint."""


class Presentation:
    """Record UI output and accept the first offered choice without opening windows."""

    def __init__(self, transcript: list[str], *args, reward_choice=False, **kwargs):
        self.transcript = transcript
        self.reward_choice = reward_choice
        transcript.extend(value for value in args if isinstance(value, str))

    def show(self, **kwargs):
        """Accept a confirmation or the first reward option."""
        return 0 if self.reward_choice else True

    def show_level_up(self, player, result):
        """Leave XP and growth to the progression service."""
        self.transcript.append(f"Level up: {player.level.level}")

    def show_dialogue(self, beats, **kwargs):
        """Capture authored dialogue for checkpoint diagnostics."""
        self.transcript.extend(str(beat) for beat in beats)

    def choose(self, *args, **kwargs):
        """Accept the first story choice."""
        return 0


def snapshot(player: Player) -> dict:
    """Capture campaign state that must survive the normal save/load boundary."""
    return {
        "class": player.cls.name,
        "tier": player.level.pro_level,
        "progression": player.progression.to_dict(),
        "gold": player.gold,
        "position": [player.location_x, player.location_y, player.location_z],
        "health": [player.health.max, player.health.current],
        "mana": [player.mana.max, player.mana.current],
        "attributes": {
            name: getattr(player.stats, name)
            for name in ("strength", "intel", "wisdom", "con", "charisma", "dex")
        },
        "inventory": {
            name: {key: len(stack) for key, stack in sorted(getattr(player, name).items())}
            for name in ("inventory", "special_inventory", "storage")
        },
        "abilities": {
            category: sorted(AbilitySerializer.serialize(ability) for ability in book.values())
            for category, book in player.spellbook.items()
        },
        "quests": {
            category: {
                name: {
                    key: data.get(key)
                    for key in (
                        "Completed",
                        "Turned In",
                        "Stage",
                        "Body Dropped At",
                        "Follow-up Available After Steps",
                    )
                }
                for name, data in sorted(quests.items())
            }
            for category, quests in player.quest_dict.items()
        },
        "kills": player.kill_dict,
        "bosses": {
            str(position): tile.defeated
            for position, tile in player.world_dict.items()
            if isinstance(tile, MinotaurBossRoom)
        },
        "story": player.ensure_main_story_state(),
        "gameplay_stats": player.gameplay_stats,
    }


class CampaignHarness:
    """Drive one isolated scenario and persist checkpoint diagnostics immediately."""

    def __init__(self, directory: Path, scenario: str, seed: int):
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=False)
        self.scenario = scenario
        self.seed = seed
        self.step = "setup"
        self.checkpoints: list[dict] = []
        self.transcript: list[str] = []
        self.player: Player
        self.failure_state: dict | None = None

    def setup(self) -> None:
        """Build a fixture only after RNG and application globals are isolated."""
        base = PROMOTION_ROUTES.get(self.scenario, ("Warrior",))[0]
        race_name = "Human"
        stats = {"strength": 12, "intel": 10, "wisdom": 10, "con": 12, "charisma": 10, "dex": 11}
        if base != "Warrior":
            # Use authored race and class starting attributes for the new routes.
            race = {
                "Mage": races.HalfOrc,
                "Healer": races.Gnome,
                "Footpad": races.Elf,
                "Pathfinder": races.HalfOrc,
            }[base]()
            job = getattr(classes, base)()
            race_name = race.name
            stats = {
                name: getattr(race, name) + getattr(job, bonus)
                for name, bonus in zip(
                    ("strength", "intel", "wisdom", "con", "charisma", "dex"),
                    ("str_plus", "int_plus", "wis_plus", "con_plus", "cha_plus", "dex_plus"),
                )
            }
        self.player = TestGameState.create_player(
            name="CampaignCheckpoint",
            class_name=base,
            race_name=race_name,
            level=1,
            gold=1000,
            health=(100, 100),
            mana=(50, 50),
            stats=stats,
        )
        initialize_progression(self.player)
        self.player.dungeon_trap_seed = self.seed
        self.player.load_tiles()

    def check(self, condition: bool, message: str) -> None:
        """Raise an actionable failure even when Python assertions are disabled."""
        if not condition:
            self.failure_state = snapshot(self.player)
            raise CheckpointFailure(f"{self.scenario}/{self.step}: {message}")

    def record(self) -> None:
        """Append an independent JSON snapshot of a successful checkpoint."""
        self.checkpoints.append(
            json.loads(
                json.dumps(
                    {
                        "name": self.step,
                        "state": snapshot(self.player),
                    }
                )
            )
        )
        self.write_report("running")

    def write_report(self, status: str) -> dict:
        """Persist completed checkpoints and the active failure context."""
        error = sys.exception() if status == "failed" else None
        report = {
            "scenario": self.scenario,
            "seed": self.seed,
            "status": status,
            "active_checkpoint": self.step,
            "checkpoints": self.checkpoints,
            "transcript": self.transcript,
            "failure_state": self.failure_state,
            "error": f"{type(error).__name__}: {error}" if error else None,
        }
        (self.directory / "report.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8"
        )
        return report

    def reload(self) -> None:
        """Write a real versioned save, rebuild all tiles, and check retained state."""
        before = json.loads(json.dumps(snapshot(self.player)))
        filename = f"{len(self.checkpoints):02d}-{self.step}.save"
        self.check(SaveManager.save_player(self.player, filename), "save failed")
        result = SaveManager.load_player_result(filename)
        self.check(isinstance(result.player, Player), f"load failed: {result.error}")
        self.player = result.player
        after = json.loads(json.dumps(snapshot(self.player)))
        changed = [key for key in before if before[key] != after[key]]
        self.check(not changed, f"save/reload changed: {', '.join(changed)}")
        self.record()

    def visit(self, giver: str) -> None:
        """Use the shipped GUI quest manager with headless presentation callbacks."""
        manager = quest_manager.QuestManager(
            SimpleNamespace(screen=None),
            self.player,
            quest_text_renderer=self.transcript.append,
            quest_choice_renderer=lambda prompt, options: 0,
        )
        manager.check_and_offer(giver)

    def quest(self, name: str, category: str = "Side") -> dict:
        """Require an authored quest to have been accepted by the real manager."""
        self.check(name in self.player.quest_dict[category], f"missing quest: {name}")
        return self.player.quest_dict[category][name]

    def collection(self) -> None:
        """Collect before acceptance, settle once, and revisit across disk reloads."""
        self.step = "tails-before-acceptance"
        for _ in range(6):
            self.player.modify_inventory(items.RatTail())
        self.check(self.count_item(items.RatTail().name) == 6, "early tails missing")
        self.reload()
        self.step = "accepted"
        self.visit("Barkeep")
        self.quest("Rat Trap")
        self.reload()
        self.step = "turned-in"
        gold, xp = self.player.gold, self.player.progression.total_xp
        self.visit("Barkeep")
        self.check(self.quest("Rat Trap")["Turned In"], "collection turn-in missing")
        self.check(self.player.gold == gold + 600, "expected 600 gold reward")
        self.check(self.player.progression.total_xp == xp + 100, "expected 100 XP reward")
        self.check(self.count_item(items.RatTail().name) == 0, "quest tails were not consumed")
        self.reload()
        self.step = "repeat-visits"
        rewards = self.player.gold, self.player.progression.total_xp
        for _ in range(3):
            self.visit("Barkeep")
        self.check(
            (self.player.gold, self.player.progression.total_xp) == rewards,
            "repeated visits duplicated rewards",
        )
        self.reload()

    def first_report(self) -> None:
        """Connect the first relic acquisition to its authored reporting scene."""
        self.step = "report-accepted"
        self.visit("Sergeant")
        self.quest("Uncertain Reports", "Main")
        self.reload()
        self.step = "relic-collected"
        result = quest_progress.collect_relic(self.player, 1, triangulus_answer="Deeds")
        self.check(result.collected, "first relic was not collected")
        self.check(
            self.quest("Uncertain Reports", "Main")["Completed"],
            "relic did not complete the report objective",
        )
        self.reload()
        self.step = "report-turned-in"
        xp = self.player.progression.total_xp
        self.visit("Sergeant")
        self.check(self.quest("Uncertain Reports", "Main")["Turned In"], "report not settled")
        self.check(
            self.player.progression.total_xp
            == xp + self.quest("Uncertain Reports", "Main")["Experience"],
            "report XP missing",
        )
        self.check(
            any("Barracks — The First Relic" in text for text in self.transcript),
            "authored reporting scene missing",
        )
        self.reload()
        self.step = "report-repeat-visits"
        xp = self.player.progression.total_xp
        for _ in range(3):
            self.visit("Sergeant")
        self.check(self.player.progression.total_xp == xp, "report reward repeated")
        self.check(
            quest_progress.HOLY_RELICS not in self.player.quest_dict["Main"],
            "follow-up offered before exploration delay",
        )
        self.reload()

        self.step = "report-follow-up-unlocked"
        self.player.record_step(quest_progress.FOLLOW_UP_EXPLORATION_STEPS)
        self.reload()
        self.step = "report-follow-up-accepted"
        self.visit("Sergeant")
        self.quest(quest_progress.HOLY_RELICS, "Main")
        self.reload()

    def campaign_continuity(self) -> None:
        """Connect authored town scenes, Liora’s rescue and the final gate.

        Travel and combat victories are fixtures; all relic, quest, choice and
        reward transitions use the production owners.
        """

        def town_manager(cls):
            manager = cls.__new__(cls)
            manager.player_char = self.player
            manager.presenter = SimpleNamespace(screen=None)
            return manager

        def objective(text):
            self.check(
                text in quest_progress.campaign_objective(self.player),
                f"expected campaign objective containing {text!r}",
            )

        def collect(floor):
            self.check(
                quest_progress.collect_relic(
                    self.player, floor, triangulus_answer="Deeds"
                ).collected,
                f"relic {floor} not collected",
            )

        with (
            patch.object(inn, "StorySceneScreen", partial(Presentation, self.transcript)),
            patch.object(quest_manager, "StorySceneScreen", partial(Presentation, self.transcript)),
            patch.object(barracks, "StorySceneScreen", partial(Presentation, self.transcript)),
        ):
            self.step = "opening"
            opening_story.record_arrival(self.player.main_story, "Service", "FetchHelp")
            self.visit("Sergeant")
            objective("patrol ledgers")
            town_manager(barracks.BarracksManager)._review_opening_ledgers()
            quest_progress.record_location(self.player, opening_story.FIRST_DESCENT_POSITION)
            # The application owns this witnessed courtyard scene; its existing
            # runtime/UI regressions cover presentation, while this fixture starts
            # the ensuing travel checkpoint after the player sees it.
            self.player.main_story["joffrey_route_review_seen"] = True
            collect(1)
            self.visit("Sergeant")
            objective("Continue exploring")
            self.reload()

            self.step = "first-relic-aftermath"
            self.player.record_step(quest_progress.FOLLOW_UP_EXPLORATION_STEPS)
            self.visit("Sergeant")
            self.quest(quest_progress.HOLY_RELICS, "Main")
            tavern = town_manager(inn.InnManager)
            tavern._show_first_relic_aftermath()
            tavern._show_hooded_triangulus_response()
            town_manager(barracks.BarracksManager)._review_relic_routes(self.player.main_story)
            objective("Quadrata")
            self.reload()

            self.step = "second-relic-before-departure"
            collect(2)
            self.check(
                not quest_progress.can_offer_authored_quest(
                    self.player, quest_progress.LIORA_QUEST
                ),
                "premature rescue offer",
            )
            self.check(not self.player.main_story["joffrey_departed"], "premature departure")
            town_manager(barracks.BarracksManager)._review_relic_routes(self.player.main_story)
            self.reload()

            self.step = "missing-scout"
            collect(3)
            town_manager(barracks.BarracksManager)._review_relic_routes(self.player.main_story)
            objective("missing patrol")
            town_manager(inn.InnManager)._show_joffrey_departure()
            self.visit("Waitress")
            objective("outer pens")
            self.check(
                quest_progress.recover_joffrey(
                    self.player, self.player.world_dict[quest_progress.JOFFREY_BODY_POSITION]
                ),
                "Joffrey recovery failed",
            )
            self.check(
                not quest_progress.recover_joffrey(
                    self.player, self.player.world_dict[quest_progress.JOFFREY_BODY_POSITION]
                ),
                "duplicate locket",
            )
            self.visit("Waitress")
            self.check(
                self.quest("A Bad Dream", "Main")["Turned In"], "Joffrey report was not settled"
            )
            self.check(self.player.main_story["liora_reply"] == "burial", "Liora choice missing")
            self.reload()

            self.step = "liora-rescue"
            objective("Tavin")
            self.visit("Busboy")
            objective("wails")
            self.check(quest_progress.liora_encounter_pending(self.player), "missing encounter")
            # Fixture the final hit but settle the real BattleEngine outcome.
            location = (self.player.location_x, self.player.location_y, self.player.location_z)
            target = quest_progress.JOFFREY_BODY_POSITION
            self.player.location_x, self.player.location_y, self.player.location_z = target
            enemy = enemies.MadWaitress()
            engine = BattleEngine(self.player, enemy, self.player.world_dict[target])
            engine.start_battle()
            enemy.health.current = 0
            self.check(engine.end_battle().result == "victory", "rescue victory did not settle")
            self.player.location_x, self.player.location_y, self.player.location_z = location
            self.check(
                self.quest(quest_progress.LIORA_QUEST, "Main")["Completed"],
                "rescue did not complete",
            )
            self.check(not quest_progress.rescue_liora(self.player), "duplicate rescue award")
            self.check("Brass Key" in self.player.special_inventory, "key missing")
            self.check(
                not quest_progress.open_joffrey_locker(self.player), "premature locker unlock"
            )
            self.reload()
            self.step = "liora-key-rejected-locker-open"
            objective("back to Tavin")
            self.visit("Busboy")
            objective("rejected brass key")
            self.check(quest_progress.open_joffrey_locker(self.player), "locker reward missing")
            self.check(
                not quest_progress.open_joffrey_locker(self.player), "duplicate locker reward"
            )
            self.reload()
            self.step = "liora-recovery"
            objective("show her Joffrey's letter")
            town_manager(inn.InnManager)._show_late_relic_scene()
            objective("Luna")
            self.reload()

            self.step = "late-relic-reports"
            collect(4)
            town_manager(barracks.BarracksManager)._review_relic_routes(self.player.main_story)
            collect(5)
            town_manager(inn.InnManager)._show_late_relic_scene()
            objective("Infinitas")
            self.reload()

            self.step = "six-relics-unclaimed"
            collect(6)
            self.check(quest_progress.has_all_relics(self.player), "missing relics")
            self.check(
                "claim The Holy Relics reward"
                in quest_progress.final_approach_blocker(self.player),
                "six relics bypassed reward settlement",
            )
            self.reload()

            self.step = "reward-claimed-closing-pending"
            xp = self.player.progression.total_xp
            self.visit("Sergeant")
            self.check(
                self.quest(quest_progress.HOLY_RELICS, "Main")["Turned In"],
                "relic reward not claimed",
            )
            self.check(
                self.player.progression.total_xp
                == xp + self.quest(quest_progress.HOLY_RELICS, "Main")["Experience"],
                "relic XP missing",
            )
            tavern = town_manager(inn.InnManager)
            tavern._show_late_relic_scene()
            self.check(
                "closing gathering" in quest_progress.final_approach_blocker(self.player),
                "final gate opened before closing scene",
            )
            self.reload()

            self.step = "final-threshold-open"
            town_manager(inn.InnManager)._show_late_relic_scene()
            self.check(self.player.main_story["closing_tavern_seen"], "closing scene missing")
            self.check(
                not quest_progress.final_approach_blocker(self.player), "threshold remained sealed"
            )
            objective("final chamber")
            self.reload()
            self.check(
                not quest_progress.final_approach_blocker(self.player), "reload closed threshold"
            )

    def promote(self, target: str, level: int) -> None:
        """Earn XP and buy the authored prerequisite closure with earned budgets."""
        award_experience(
            self.player, cumulative_experience_for_level(level) - self.player.progression.total_xp
        )
        tree = ABILITY_TREES[self.player.cls.name]
        by_id = {node.id: node for node in tree.nodes}
        promotion = next(
            node
            for node in tree.nodes
            if node.kind == NodeKind.PROMOTION and node.payload["target_class"] == target
        )
        ordered: list[str] = []

        def include(node_id: str) -> None:
            if node_id in ordered or node_id in self.player.progression.purchased_node_ids:
                return
            for group in prerequisite_groups(by_id[node_id]):
                # One representative route: prefer an owned option, then authored order.
                chosen = next(
                    (
                        option
                        for option in group
                        if option in self.player.progression.purchased_node_ids
                    ),
                    group[0],
                )
                include(chosen)
            ordered.append(node_id)

        include(promotion.id)
        attributes = {
            name: max(0, minimum - getattr(self.player.stats, name))
            for name, minimum in promotion.payload["requirements"].items()
        }
        # Ability upgrades may replace earlier ranks while buying prerequisites.
        result = apply_progression_plan(self.player, ordered[:-1], attributes)
        self.check(result.success, result.message)
        abilities = snapshot(self.player)["abilities"]
        result = apply_progression_plan(self.player, (promotion.id,), {})
        self.check(result.success, result.message)
        self.check(self.player.cls.name == target, f"promotion did not reach {target}")
        self.check(self.player.level.level == level, "promotion reset global level")
        retained = snapshot(self.player)["abilities"]
        self.check(
            all(set(book) <= set(retained[category]) for category, book in abilities.items()),
            "promotion lost learned abilities",
        )

    def promotions(self) -> None:
        """Connect both promotions through growth, purchases, and serialization."""
        _, first, second = PROMOTION_ROUTES[self.scenario]
        self.step = "first-promotion"
        self.promote(first, 30)
        self.check(self.player.level.pro_level == 2, "first tier missing")
        self.reload()
        self.step = "second-promotion"
        learned = set(self.player.progression.purchased_node_ids)
        self.promote(second, 60)
        self.check(self.player.level.pro_level == 3, "second tier missing")
        self.check(
            learned <= self.player.progression.purchased_node_ids,
            "second promotion lost earlier purchases",
        )
        self.reload()

    def count_item(self, name: str) -> int:
        """Count a named item across normal and special inventories."""
        return sum(
            len(stack)
            for inventory in (self.player.inventory, self.player.special_inventory)
            for stack in inventory.values()
            if stack and stack[0].name == name
        )

    def boss_tile(self) -> MinotaurBossRoom:
        """Find the real first-floor boss tile in the authored world."""
        return next(
            tile for tile in self.player.world_dict.values() if isinstance(tile, MinotaurBossRoom)
        )

    def battle(self) -> str:
        """Resolve actual actions with production enemy AI and a bounded turn budget."""
        tile = self.boss_tile()
        self.player.location_x, self.player.location_y, self.player.location_z = (
            tile.x,
            tile.y,
            tile.z,
        )
        tile.visited = True
        tile.generate_enemy()
        tile.enter_combat(self.player)
        engine = BattleEngine(self.player, tile.enemy, tile)
        engine.start_battle()
        turns = 0
        while engine.battle_continues() and turns < 200:
            pre = engine.pre_turn()
            if pre.can_act:
                forced = engine.get_forced_action()
                if forced and not forced.cancelled:
                    intent = forced.intent
                elif forced:
                    intent = engine.prepare_intent("Cancelled", None)
                else:
                    action, choice = (
                        ("Attack", None) if engine.is_player_turn() else engine.get_enemy_action()
                    )
                    intent = engine.prepare_intent(action, choice)
                self.check(intent is not None, "forced action has no intent")
                engine.execute_intent(intent)
            engine.companion_turn()
            engine.post_turn()
            engine.swap_turns()
            turns += 1
        self.check(not engine.battle_continues(), "battle exceeded 200 turns")
        outcome = engine.end_battle()
        settled = copy.deepcopy(snapshot(self.player))
        self.check(engine.end_battle() is outcome, "battle settlement was not idempotent")
        self.check(snapshot(self.player) == settled, "repeated settlement changed campaign state")
        engine.logger.export_json_file(self.directory / f"{self.step}-combat.json")
        return outcome.result

    def boss_recovery(self) -> None:
        """Lose to the boss, reload, retry, and claim the retroactive contract once."""
        self.step = "boss-defeat"
        # Explicit fixtures ensure a loss and a short win, independent of balance tuning.
        self.player.health.current = 1
        self.check(self.battle() == "defeat", "expected a loss with the one-HP fixture")
        self.check(self.player.in_town(), "death did not return player to town")
        self.check(not self.boss_tile().defeated, "loss permanently defeated the boss")
        enemy = self.boss_tile().enemy
        self.check(enemy.health.current == enemy.health.max, "boss HP did not reset after loss")
        self.check(not self.player.kill_dict, "loss incorrectly credited a kill")
        self.reload()
        self.step = "boss-retry-victory"
        self.player.health.max = self.player.health.current = 5000
        self.player.stats.strength = 100
        self.player.combat.attack = 1000
        self.check(self.battle() == "victory", "expected victory with the retry fixture")
        self.check(
            self.boss_tile().defeated and self.boss_tile().enemy is None,
            "victory did not settle boss tile",
        )
        self.check(
            sum(kills.get("Minotaur", 0) for kills in self.player.kill_dict.values()) == 1,
            "boss kill not recorded exactly once",
        )
        self.reload()
        self.step = "boss-contract-accepted"
        self.visit("Barkeep")
        self.check(
            self.quest("The Butcher", "Progression")["Completed"],
            "boss killed before acceptance was not recognized",
        )
        self.reload()
        self.step = "boss-contract-turned-in"
        keys, xp = self.count_item("Old Key"), self.player.progression.total_xp
        self.visit("Barkeep")
        self.check(self.quest("The Butcher", "Progression")["Turned In"], "boss turn-in missing")
        self.check(self.count_item("Old Key") == keys + 2, "expected two old keys")
        self.check(self.player.progression.total_xp == xp + 200, "boss contract XP missing")
        self.reload()
        self.step = "boss-repeat-visits"
        rewards = self.count_item("Old Key"), self.player.progression.total_xp
        for _ in range(3):
            self.visit("Barkeep")
        self.check(
            (self.count_item("Old Key"), self.player.progression.total_xp) == rewards,
            "boss contract rewards repeated",
        )
        self.reload()

    def run(self) -> dict:
        """Run with scoped presentation, save paths, event bus, and RNG isolation."""
        status = "failed"
        rng_state = random.getstate()
        try:
            with ExitStack() as stack:
                stack.enter_context(
                    patch.multiple(
                        SaveManager,
                        SAVE_DIR=str(self.directory),
                        TMP_DIR=str(self.directory / "tmp"),
                        last_load_result=SaveManager.last_load_result,
                    )
                )
                stack.enter_context(
                    patch.object(event_bus, "_global_event_bus", event_bus.EventBus())
                )
                stack.enter_context(using_random_source(random.Random(self.seed)))
                random.seed(self.seed)
                for name in (
                    "ConfirmationPopup",
                    "RewardSelectionPopup",
                    "LevelUpScreen",
                    "StorySceneScreen",
                ):
                    stack.enter_context(
                        patch.object(
                            quest_manager,
                            name,
                            partial(
                                Presentation,
                                self.transcript,
                                reward_choice=name == "RewardSelectionPopup",
                            ),
                        )
                    )
                self.setup()
                if self.scenario in PROMOTION_ROUTES:
                    self.promotions()
                else:
                    getattr(self, self.scenario.replace("-", "_"))()
                status = "passed"
        finally:
            random.setstate(rng_state)
            report = self.write_report(status)
        return report


def run_campaign(
    directory: Path, scenarios: tuple[str, ...] = SCENARIOS, seed: int = 1337
) -> list[dict]:
    """Run selected independent scenarios, retaining saves, reports, and battle logs.

    Args:
        directory: Artifact root; scenario subdirectories must not already exist.
        scenarios: Names from SCENARIOS, executed in the supplied order.
        seed: Each scenario starts from this seed, regardless of selection/order.

    Returns:
        Reports for completed scenarios. Failures raise with checkpoint context;
        the failing scenario's report and earlier saves remain on disk.
    """
    unknown = set(scenarios) - set(SCENARIOS)
    if unknown:
        raise ValueError(f"Unknown campaign scenarios: {sorted(unknown)}")
    if len(set(scenarios)) != len(scenarios):
        raise ValueError("Each campaign scenario may only be selected once")
    return [CampaignHarness(directory / name, name, seed).run() for name in scenarios]


def main() -> int:
    """Run the campaign harness and return a failing exit code for broken invariants."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=SCENARIOS, action="append")
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Retain reports and saves here; scenario directories must be new",
    )
    args = parser.parse_args()
    directory = args.output_dir or Path(mkdtemp(prefix="tenet-campaign-"))
    scenarios = tuple(args.scenario or SCENARIOS)
    if len(set(scenarios)) != len(scenarios):
        parser.error("each scenario may only be selected once")
    if any((directory / name).exists() for name in scenarios):
        parser.error("scenario artifact directories already exist; choose a new --output-dir")
    print(f"Artifacts: {directory}")
    try:
        reports = run_campaign(directory, scenarios, args.seed)
    except CheckpointFailure as error:
        print(f"FAIL {error}")
        return 1
    for report in reports:
        print(f"PASS {report['scenario']}: {len(report['checkpoints'])} checkpoints")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
