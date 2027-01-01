"""Internal Pygame worker for runtime_session; launch only through its supervisor."""

from __future__ import annotations

import json
import os
import random
import traceback
from pathlib import Path

from tools.runtime_session import MAX_FRAMES, validate_script, write_json


def create_scene(scenario):
    """Initialize production controllers at a documented, isolated scenario boundary."""
    from src.core import enemies, items, map_tiles
    from src.core.combat.action_queue import ActionPriority
    from src.core.combat.encounter import CombatEncounter
    from src.ui_pygame.game import PygameGame
    from src.ui_pygame.gui.character_naming import CharacterNamingScreen
    from src.ui_pygame.gui.main_menu import MainMenuScreen
    from src.ui_pygame.gui.modern_character_screen import ModernCharacterScreen
    from src.ui_pygame.gui.story_scene import PLAYER_PORTRAIT_KEY, StoryBeat, StorySceneScreen
    from src.ui_pygame.gui.town_navigation import TownNavigationScreen

    game = PygameGame(fullscreen=False)
    presenter = game.presenter
    if scenario in ("application", "application-load"):
        from src.ui_pygame.gui.runtime_state import FlowState

        if scenario == "application-load":
            from src.core.save_system import SaveManager

            player = game.create_default_character(name="Runtime Hero")
            player.intro_shown = True
            story = player.ensure_main_story_state()
            story["arrival_scene_seen"] = True
            story["dungeon_entry_story_seen"] = True
            filename = SaveManager.player_save_filename(player.name)
            if not SaveManager.save_player(player, filename):
                raise RuntimeError("could not create isolated application replay save")
            game._random_combat = False
        flow = game._application_flow()
        return game, FlowState(game, flow, next(flow))
    if scenario == "title":
        screen = MainMenuScreen(presenter)
        screen.configure(["New Game", "Settings", "Exit"])
        return game, screen

    if scenario == "naming":
        return game, CharacterNamingScreen(presenter, "Human", "Warrior").configure()

    player = game.create_default_character(name="Runtime Hero")
    game.player_char = player
    if scenario == "town":
        return game, TownNavigationScreen(presenter).configure()
    if scenario == "character":
        return game, ModernCharacterScreen(presenter).configure(
            player, flush_events=False, require_key_release=False
        )
    if scenario == "story":
        scene = StorySceneScreen(
            presenter,
            "Runtime dialogue fixture",
            participants=("Liora", "Oren", "Pell"),
            background_image="tavern.jpg",
            player_char=player,
        )
        # Synthetic, non-canon lines exercise art, reveal and history without changing story state.
        return game, scene.configure_dialogue(
            (
                StoryBeat(
                    player.name, "I have come to ask about the road ahead.", PLAYER_PORTRAIT_KEY
                ),
                StoryBeat("Oren", "Take a seat. The road can wait a moment."),
                StoryBeat("Liora", "There is plenty to tell."),
            )
        )

    player.location_x, player.location_y, player.location_z = (5, 10, 1)
    player.facing = "east"
    if scenario == "keyed-door":
        player.location_x, player.location_y, player.location_z = (10, 18, 1)
        player.modify_inventory(items.OldKey())
    if scenario == "red-alert":
        player.location_x, player.location_y, player.location_z = (1, 3, 5)
        player.facing = "south"
        player.stats.wisdom = 15
        trap = player.world_dict[(1, 4, 5)]
        trap.trap_type = "Red Alert"
        trap.trap_triggered = trap.trap_warned = False
        game._runtime_red_alert_tile = trap
    if scenario == "watchpost":
        player.location_x, player.location_y, player.location_z = (1, 3, 2)
        player.facing = "west"
    if scenario == "patrol-report":
        from src.core import opening_story, quest_progress
        from src.core.data.data_loader import get_quests
        from src.ui_pygame.gui.quest_manager import QuestManager

        # This replay has fixed movement keys and also covers legacy patrol saves.
        player.randomize_opening_patrol = False
        player.load_tiles()
        quest_progress.ensure_uncertain_reports_quest(player)
        opening_story.record_ledger_review(player.main_story)
        name = "A Lantern Kept Lit"
        quest = get_quests()["Sergeant"]["Progression"]["1"][name]
        manager = QuestManager(
            presenter,
            player,
            quest_text_renderer=lambda _text: None,
            quest_choice_renderer=lambda _prompt, _options: 0,
        )
        if not quest_progress.can_offer_authored_quest(player, name, quest):
            raise RuntimeError("The patrol report is not available")
        if not manager._offer("Sergeant", name, quest, "Progression"):
            raise RuntimeError("Could not accept the patrol report")
    if scenario == "spring":
        from src.core.data.data_loader import get_quests
        from src.ui_pygame.gui.quest_manager import QuestManager

        player.location_x, player.location_y, player.location_z = (2, 7, 3)
        player.facing = "east"
        player.modify_inventory(items.OldKey())
        # The per-player trap seed is intentionally independent of the replay
        # RNG. Keep this door/collection fixture free of ambient alert ambushes.
        for position in ((2, 7, 3), (3, 7, 3), (4, 7, 3), (4, 8, 3), (4, 9, 3)):
            tile = player.world_dict[position]
            if hasattr(tile, "trap_type"):
                tile.trap_type = None
        # Accept the actual authored contract with a controlled menu response.
        quest = get_quests()["Alchemist"]["Side"]["45"]["Naivete"]
        quest_manager = QuestManager(
            presenter,
            player,
            quest_text_renderer=lambda _text: None,
            quest_choice_renderer=lambda _prompt, _options: 0,
        )
        if not quest_manager._offer("Alchemist", "Naivete", quest, "Side"):
            raise RuntimeError("Could not accept the spring water quest")
    if scenario == "grotto":
        from src.core import quest_progress
        from src.core.data.data_loader import get_quests
        from src.core.progression import award_experience, cumulative_experience_for_level
        from src.ui_pygame.gui.quest_manager import QuestManager

        player.location_x, player.location_y, player.location_z = (2, 7, 3)
        player.facing = "south"
        player.world_dict[(2, 7, 3)].trap_type = None
        award_experience(player, cumulative_experience_for_level(20))
        player.health.current = player.health.max
        player.mana.current = player.mana.max
        name = "Water Finds a Way"
        quest = get_quests()["Seraphine Voss"]["Side"]["18"][name]
        quest_manager = QuestManager(
            presenter,
            player,
            quest_text_renderer=lambda _text: None,
            quest_choice_renderer=lambda _prompt, _options: 0,
        )
        if not quest_progress.can_offer_authored_quest(player, name, quest):
            raise RuntimeError("The grotto quest is not available")
        if not quest_manager._offer("Seraphine Voss", name, quest, "Side"):
            raise RuntimeError("Could not accept the grotto quest")
    if scenario in ("conservatory", "foundry", "polaris-survey"):
        from src.core import quest_progress
        from src.core.constants import FOUNDRY_GUARDS, FOUNDRY_RECORDS, SURVEY_QUEST
        from src.core.data.data_loader import get_quests
        from src.core.progression import award_experience, cumulative_experience_for_level
        from src.ui_pygame.gui.quest_manager import QuestManager

        if scenario == "conservatory":
            position, giver, group, name = (
                (3, 11, 3),
                "Seraphine Voss",
                "32",
                "A Place for the Small",
            )
        elif scenario == "polaris-survey":
            position, giver, group, name = (1, 3, 5), "Sergeant", "19", SURVEY_QUEST
        else:
            position, giver, group, name = (5, 0, 4), "Griswold", "42", "The Right to Rest"
            # Presentation fixture for the final interaction, not battle evidence:
            # exercise travel through already-cleared rooms and prior read credit.
            for pos in FOUNDRY_GUARDS:
                tile = player.world_dict[pos]
                tile.defeated = tile.visited = tile.read = True
                tile.enemy = None
            for pos in FOUNDRY_RECORDS:
                player.world_dict[pos].visited = player.world_dict[pos].read = True
        player.location_x, player.location_y, player.location_z = position
        player.facing = "west"
        player.world_dict[position].trap_type = None
        award_experience(player, cumulative_experience_for_level(40))
        player.health.current = player.health.max
        player.mana.current = player.mana.max
        definition = get_quests()[giver]["Side"][group][name]
        quest_manager = QuestManager(
            presenter,
            player,
            quest_text_renderer=lambda _text: None,
            quest_choice_renderer=lambda _prompt, _options: 0,
        )
        if not quest_progress.can_offer_authored_quest(player, name, definition):
            raise RuntimeError(f"Unavailable instance quest: {name}")
        if not quest_manager._offer(giver, name, definition, "Side"):
            raise RuntimeError(f"Could not accept instance quest: {name}")
    game.initialize_managers()
    manager = game.dungeon_manager
    if scenario in (
        "dungeon",
        "keyed-door",
        "watchpost",
        "spring",
        "grotto",
        "patrol-report",
        "conservatory",
        "foundry",
        "polaris-survey",
        "red-alert",
    ):
        # Keep this controlled fixture focused on movement and UI, not ambient encounters.
        game._random_combat = False
        return game, manager.configure()
    if scenario in (
        "nightmare-flight",
        "jester-masks",
        "iron-golem-vents",
        "beholder-ray",
        "behemoth-meteor",
        "red-dragon-breath",
        "cerberus-maul",
    ):
        # Isolated visual/turn-cycle fixture: real boss, room, and engine.
        # Large player HP and attack-only enemy selection avoid hiding the
        # phase messages behind terminal defeat or random control actions.
        room_type, enemy_type = {
            "nightmare-flight": (map_tiles.NightmareBossRoom, enemies.Nightmare),
            "jester-masks": (map_tiles.JesterBossRoom, enemies.Jester),
            "iron-golem-vents": (map_tiles.IronGolemBossRoom, enemies.IronGolem),
            "beholder-ray": (map_tiles.CavePath, enemies.Beholder),
            "behemoth-meteor": (map_tiles.CavePath, enemies.Behemoth),
            "red-dragon-breath": (map_tiles.RedDragonBossRoom, enemies.RedDragon),
            "cerberus-maul": (map_tiles.CerberusBossRoom, enemies.Cerberus),
        }[scenario]
        tile = next(
            tile
            for tile in player.world_dict.values()
            if isinstance(tile, room_type)
            and (scenario not in ("beholder-ray", "behemoth-meteor") or tile.z == 5)
        )
        player.location_x, player.location_y, player.location_z = tile.x, tile.y, tile.z
        player.health.current = player.health.max = 4000
        player.stats.dex = 35 if scenario == "jester-masks" else 15
        player.state = "fight"
        enemy = enemy_type()
        attack_only = [{"ability": "Attack", "priority": ActionPriority.NORMAL}]
        if scenario == "nightmare-flight":
            enemy._all_flight_actions = attack_only
        elif scenario == "jester-masks":
            # A fixed choice isolates the presentation, not the weighted AI.
            enemy._choose_jester_form = lambda target: "amber"
            enemy.action_stack = attack_only
        elif scenario == "beholder-ray":
            player.stats.dex = 5
            enemy.stats.dex = 40
            # Force the ray commitment, without altering its release, guard,
            # cost, targeting, or the production opportunity scheduler.
            enemy.action_stack = [
                {
                    "ability": "Focused Disintegrate",
                    "priority": ActionPriority.HIGH,
                    "opening": True,
                },
                *attack_only,
            ]
        elif scenario == "behemoth-meteor":
            # A lethal first hit isolates the real death-only reaction.
            from src.core import abilities
            from src.core.combat.action_interface import (
                assign_shortcut,
                learned_action_presentations,
            )

            player.stats.dex = 80
            player.stats.strength = 50
            player.equipment["Weapon"] = items.Morgenstern()
            strike = abilities.TrueStrike()
            player.spellbook["Skills"][strike.name] = strike
            reference = next(
                action.reference
                for action in learned_action_presentations(player)
                if action.choice == strike.name
            )
            assign_shortcut(player, 0, reference)
            player.health.current = enemy.health.current = enemy.health.max = 1
        elif scenario in ("red-dragon-breath", "cerberus-maul"):
            # Actual authored opening and guard release; isolate the exposed
            # window from unrelated control or burst spells in this UI fixture.
            player.stats.dex = 5
            enemy.stats.dex = 40
            charge = (
                "Dragon Breath (Fire)" if scenario == "red-dragon-breath" else "Three-Headed Maul"
            )
            enemy._all_boss_actions = enemy.action_stack = [
                row for row in enemy.action_stack if row["ability"] in {"Attack", charge}
            ]
        else:
            enemy._sealed_actions = enemy.action_stack = attack_only
        tile.enemy = enemy
        manager.combat_manager.player_world_dict = player.world_dict
        return game, manager.combat_manager.configure(player, enemy, tile)
    # The production dungeon entry sets this flag before calling combat.
    player.state = "fight"
    player.location_x = 7  # Ordinary cave path, beyond the safe patrol record.
    # Actual encounter at an authored floor-one tile, using the same renderer and engine.
    enemy = enemies.GiantRat()
    tile = manager.get_current_tile()
    tile.enemy = enemy
    manager.combat_manager.player_world_dict = player.world_dict
    if scenario == "paired-combat":
        other = enemies.GiantRat()
        # One-HP targets isolate target selection and resolution from balancing.
        enemy.health.current = other.health.current = 1
        encounter = CombatEncounter.from_enemies(
            [enemy, other], encounter_id="runtime-pair", combatant_ids=["left", "right"]
        )
        return game, manager.combat_manager.configure(player, tile=tile, encounter=encounter)
    return game, manager.combat_manager.configure(player, enemy, tile)


def _scalar(value):
    """Only expose JSON scalar values; never serialize the arbitrary game object graph."""
    return value if type(value) in (bool, str, int, float, type(None)) else None


def snapshot(game, runtime, frame):
    """Versioned, read-only observations from the current production screen and player."""
    from src.ui_pygame.gui.dungeon_runtime import DungeonExplorationState

    current = runtime.current
    view = getattr(current, "view", current)
    result = {
        "frame": frame,
        "screen": type(current).__name__ if current else None,
        "depth": runtime.depth,
        "view_type": type(view).__name__ if view is not None else None,
        "running": runtime.running,
        "quit_requested": runtime.quit_requested,
        "size": list(game.presenter.screen.get_size()),
        "width": game.presenter.screen.get_width(),
        "height": game.presenter.screen.get_height(),
        "view": {},
        "player": None,
        "combat": None,
    }
    # Explicit read-only fields; scripts can only compare this JSON, never traverse live objects.
    for name in (
        "current_option",
        "selected_option",
        "current_node_key",
        "current_selection",
        "text",
        "sex",
        "selected_portrait_variant",
    ):
        if hasattr(view, name):
            result["view"][name] = _scalar(getattr(view, name))
    for name in ("ready", "index", "phase", "active_tab"):
        if hasattr(current, name):
            result["view"][name] = _scalar(getattr(current, name))
    if isinstance(current, DungeonExplorationState):
        # Loading completion precedes the navigation cooldown; modal returns
        # also have a release guard. Observe both without dispatching input.
        result["view"]["navigation_ready"] = (
            current.ready
            and current._armed
            and not any(view._navigation_input_suppressed(key) for key in view._navigation_keys())
        )
    tab = getattr(view, "active_tab", None)
    if tab is not None:
        result["view"]["active_tab"] = _scalar(tab.key)
    beat = getattr(view, "current_beat", None)
    if beat is not None:
        result["view"].update(
            speaker=beat.speaker, dialogue=beat.text, transcript_count=len(view.transcript)
        )
    from src.core.quest_access import BARGHEST_DOOR

    player = game.player_char
    if player is not None:
        result["player"] = {
            "name": player.name,
            "level": player.level.level,
            "gold": player.gold,
            "x": player.location_x,
            "y": player.location_y,
            "z": player.location_z,
            "facing": player.facing,
            "health": player.health.current,
            "health_max": player.health.max,
            "mana": player.mana.current,
            "mana_max": player.mana.max,
            "old_keys": len(player.inventory.get("Old Key", [])),
        }
        if "A Lantern Kept Lit" in player.quest_dict.get("Progression", {}):
            patrol = player.quest_dict["Progression"]["A Lantern Kept Lit"]
            result["patrol"] = {
                "stage": patrol["Stage"],
                "completed": bool(patrol["Completed"]),
                "tally_read": player.world_dict[(6, 10, 1)].read,
                "lantern_read": player.world_dict[(6, 9, 1)].read,
            }
        if "Naivete" in player.quest_dict.get("Side", {}):
            spring_quest = player.quest_dict["Side"]["Naivete"]
            spring_door = player.world_dict[(3, 7, 3)]
            result["spring"] = {
                "vials": len(player.special_inventory.get("Empty Vial", [])),
                "water": len(player.special_inventory.get("Spring Water", [])),
                "completed": bool(spring_quest.get("Completed")),
                "door_open": spring_door.open,
            }
        if "Water Finds a Way" in player.quest_dict.get("Side", {}):
            from src.core.constants import GROTTO_CHANNEL

            grotto_quest = player.quest_dict["Side"]["Water Finds a Way"]
            result["grotto"] = {
                "restored": player.world_dict[GROTTO_CHANNEL].read,
                "stage": grotto_quest.get("Stage"),
                "completed": bool(grotto_quest.get("Completed")),
                "spring_door_locked": player.world_dict[(3, 7, 3)].locked,
            }
        if "A Place for the Small" in player.quest_dict.get("Side", {}):
            quest = player.quest_dict["Side"]["A Place for the Small"]
            result["conservatory"] = {"stage": quest["Stage"], "completed": quest["Completed"]}
        if "The Right to Rest" in player.quest_dict.get("Side", {}):
            from src.core.constants import FOUNDRY_RELEASE

            quest = player.quest_dict["Side"]["The Right to Rest"]
            result["foundry"] = {
                "released": player.world_dict[FOUNDRY_RELEASE].read,
                "completed": quest["Completed"],
            }
        from src.core.constants import SURVEY_QUEST

        if SURVEY_QUEST in player.quest_dict.get("Side", {}):
            quest = player.quest_dict["Side"][SURVEY_QUEST]
            result["survey"] = {"stage": quest["Stage"], "completed": quest["Completed"]}
        door = player.world_dict.get(BARGHEST_DOOR)
        if door is not None:
            result["dungeon"] = {
                "barghest_door_open": _scalar(getattr(door, "open", None)),
                "barghest_door_locked": _scalar(getattr(door, "locked", None)),
            }
    manager = game.dungeon_manager
    trap = getattr(game, "_runtime_red_alert_tile", None)
    if trap is not None:
        from src.core import map_tiles

        result["red_alert"] = {
            "visible": map_tiles.red_alert_ahead(player) is not None,
            "messages": manager.messages.count("Red Alert ahead."),
            "warned": trap.trap_warned,
            "triggered": trap.trap_triggered,
        }
    combat = getattr(manager, "combat_manager", None)
    engine = getattr(combat, "engine", None)
    if engine is not None:
        result["combat"] = {
            "focus_target_id": _scalar(getattr(engine, "focus_target_id", None)),
            "living_count": len(engine.encounter.living_members),
            "actions": [str(action) for action in combat.available_actions],
            "living_slots": {
                f"slot_{member.slot}": member.is_living_hostile
                for member in engine.encounter.members
            },
            "members": [
                {
                    "name": member.enemy.name,
                    "health": member.enemy.health.current,
                    "health_max": member.enemy.health.max,
                }
                for member in engine.encounter.members
            ],
        }
        result["combat"]["phase_label"] = getattr(
            engine.encounter.primary_enemy, "encounter_phase_label", None
        )
        if getattr(engine.encounter.primary_enemy, "use_flight_phases", False):
            enemy = engine.encounter.primary_enemy
            result["combat"]["nightmare_phase"] = enemy.flight_phase
            result["combat"]["nightmare_flying"] = enemy.flying
            result["combat"]["nightmare_turns"] = enemy._flight_turns
        enemy = engine.encounter.primary_enemy
        if enemy.name == "Behemoth":
            result["combat"]["meteor_reactions"] = sum(
                "unleashes a powerful attack as it dies" in line
                for line in combat.combat_view.combat_log
            )
            outcome = engine._completed_outcome
            if outcome is not None:
                result["combat"].update(
                    outcome=outcome.result,
                    reward_xp=outcome.total_experience,
                    reward_gold=outcome.total_gold,
                )
        if hasattr(enemy, "_jester_form"):
            result["combat"]["jester_form"] = enemy._jester_form
            result["combat"]["jester_next_form"] = enemy._jester_next_form
            result["combat"]["jester_picture"] = enemy.picture
        if hasattr(enemy, "armor_phase"):
            result["combat"]["golem_phase"] = enemy.armor_phase
            result["combat"]["golem_turns"] = enemy._armor_turns
        ray = enemy.spellbook.get("Skills", {}).get("Focused Disintegrate")
        if ray is not None:
            result["combat"]["ray_charging"] = ray.charging
            result["combat"]["ray_turns"] = ray.charge_turns
            result["combat"]["ray_warning"] = any(
                "focusing its disintegration ray" in line for line in combat.combat_view.combat_log
            )
            result["combat"]["ray_guarded"] = any(
                "guard prevents disintegration" in line for line in combat.combat_view.combat_log
            )
        if getattr(enemy, "use_boss_phases", False) or hasattr(enemy, "maul_phase"):
            is_dragon = getattr(enemy, "use_boss_phases", False)
            charge = enemy.spellbook["Skills"][
                "Dragon Breath (Fire)" if is_dragon else "Three-Headed Maul"
            ]
            result["combat"]["late_phase"] = enemy.flight_phase if is_dragon else enemy.maul_phase
            result["combat"]["late_charge_active"] = charge.charging
            result["combat"]["late_charge_warning"] = any(
                ("inhaling deeply" if is_dragon else "rearing all three heads") in line
                for line in combat.combat_view.combat_log
            )
            result["combat"]["late_charge_guarded"] = any(
                ("guard dampens the breath" if is_dragon else "avoids the stun") in line
                for line in combat.combat_view.combat_log
            )
    return result


_MISSING = object()


def observed(state, path):
    value = state
    for field in path.split("."):
        if not isinstance(value, dict) or field not in value:
            return _MISSING
        value = value[field]
    return value


def matches(state, step):
    value = observed(state, step["path"])
    expected = step["equals"]
    return type(value) is type(expected) and value == expected


def execute(output: Path) -> int:
    """Perform the script against the real SDL queue and render each active frame."""
    output = output.resolve()
    data = output / "user-data"
    if (
        os.environ.get("FORSAKEN_TENET_DATA_DIR") != str(data)
        or not data.is_dir()
        or data.is_symlink()
        or any(data.iterdir())
        or os.environ.get("SDL_VIDEODRIVER") != "dummy"
        or os.environ.get("SDL_AUDIODRIVER") != "dummy"
    ):
        raise RuntimeError("worker requires a fresh isolated data directory and dummy SDL drivers")
    report_path = output / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    document = validate_script(json.loads((output / "script.json").read_text(encoding="utf-8")))
    frame = 0
    runtime = None
    game = None
    import pygame

    from src.core.randomness import using_random_source
    from src.paths import USER_DATA_DIR
    from src.ui_pygame.screen_runtime import ScreenRuntime

    def state():
        return snapshot(game, runtime, frame)

    def tick(event=None):
        nonlocal frame
        if not runtime.running:
            raise RuntimeError("screen session has ended; select a new scenario to continue")
        if frame >= MAX_FRAMES:
            raise RuntimeError("frame budget exhausted")
        if event is not None and not pygame.event.post(event):
            raise RuntimeError("SDL rejected scripted event")
        runtime.run_frame()
        frame += 1

    def capture(name):
        screen = game.presenter.screen
        pygame.image.save(screen, str(output / f"{name}.png"))
        write_json(output / f"{name}.json", state())

    with (output / "trace.jsonl").open("w", encoding="utf-8") as trace:

        def record(**entry):
            trace.write(json.dumps(entry, ensure_ascii=False) + "\n")
            trace.flush()

        try:
            if USER_DATA_DIR != data:
                raise RuntimeError("game data path was initialized outside the session")
            seed = report["seed"]
            random.seed(seed)
            gameplay_rng = random.Random(seed)
            with using_random_source(gameplay_rng):
                record(event="initializing", scenario=document["scenario"])
                game, root = create_scene(document["scenario"])
                if document["scenario"] == "combat":
                    # Keep this single-action smoke replay independent of world
                    # and enemy reward construction RNG draws.
                    gameplay_rng.seed(seed)
                runtime = ScreenRuntime(game.presenter.screen, root, presenter=game.presenter)
                tick()
                for index, step in enumerate(document["steps"], 1):
                    record(event="step-start", index=index, step=step, frame=frame)
                    op = step["op"]
                    if op == "key":
                        key = pygame.key.key_code(step["key"])
                        tick(pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=""))
                        if runtime.running:
                            tick(pygame.event.Event(pygame.KEYUP, key=key, mod=0))
                    elif op == "click":
                        pos = (step["x"], step["y"])
                        if not game.presenter.screen.get_rect().collidepoint(pos):
                            raise ValueError(f"click outside display: {pos}")
                        tick(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
                        if runtime.running:
                            tick(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1, pos=pos))
                    elif op == "resize":
                        game.presenter.apply_display_mode(
                            fullscreen=False, resolution=(step["width"], step["height"])
                        )
                        tick(
                            pygame.event.Event(
                                pygame.VIDEORESIZE, size=(step["width"], step["height"])
                            )
                        )
                    elif op == "text":
                        tick(pygame.event.Event(pygame.TEXTINPUT, text=step["text"]))
                    elif op == "wait":
                        for _ in range(step["frames"]):
                            tick()
                    elif op == "wait_for":
                        for _ in range(step["frames"]):
                            if matches(state(), step):
                                break
                            tick()
                        if not matches(state(), step):
                            raise AssertionError(
                                f"wait_for exhausted: {step['path']} != {step['equals']!r}"
                            )
                    elif op == "expect":
                        if not matches(state(), step):
                            value = observed(state(), step["path"])
                            actual = "<missing>" if value is _MISSING else repr(value)
                            raise AssertionError(
                                f"{step['path']}: expected {step['equals']!r}; observed {actual}"
                            )
                    elif op == "capture":
                        if not runtime.running:
                            raise RuntimeError("cannot capture an ended screen session")
                        capture(step["name"])
                    elif op == "quit":
                        tick(pygame.event.Event(pygame.QUIT))
                    record(event="step-end", index=index, state=state())
                report.update(status="passed", frames=frame, final_state=state())
        except Exception as exc:
            traceback.print_exc()
            report.update(status="failed", frames=frame, error=f"{type(exc).__name__}: {exc}")
            if game is not None and runtime is not None:
                try:
                    report["final_state"] = state()
                    if runtime.running:
                        capture("failure-diagnostic")
                except Exception:
                    traceback.print_exc()
            record(event="failed", error=report["error"])
        finally:
            # Persist evidence before cleanup (also supervised by the wall-clock timeout).
            write_json(report_path, report)
            if runtime is not None and runtime.running:
                runtime.quit()
            pygame.quit()
    return 0 if report["status"] == "passed" else 1
