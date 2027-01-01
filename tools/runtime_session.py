"""Replay bounded, isolated Pygame runtime sessions and capture inspection artifacts."""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path

# Keep the supervisor free of game/pygame imports: src.paths binds at import time.
from tools.development_process import run_group

VERSION = 1
MAX_STEPS = 200
MAX_FRAMES = 1800
MAX_BYTES = 65536
MAX_TEXT_LENGTH = 256
MIN_WIDTH = 640
MAX_WIDTH = 1920
MIN_HEIGHT = 480
MAX_HEIGHT = 1080
DEFAULT_TIMEOUT = 90
MIN_TIMEOUT = 1
MAX_TIMEOUT = 180
SCENARIOS = {
    "application": [
        {"op": "wait_for", "path": "screen", "equals": "MainMenuScreen", "frames": 30},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "application-title"},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "view_type", "equals": "RaceSelectionScreen"},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "race-selection"},
        {"op": "key", "key": "escape"},
        {"op": "expect", "path": "screen", "equals": "MainMenuScreen"},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "view_type", "equals": "ChoicePopup"},
        {"op": "resize", "width": 800, "height": 600},
        {"op": "capture", "name": "application-settings-resized"},
        {"op": "key", "key": "escape"},
        {"op": "expect", "path": "screen", "equals": "MainMenuScreen"},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "title-returned"},
    ],
    "application-load": [
        {"op": "wait_for", "path": "screen", "equals": "MainMenuScreen", "frames": 30},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "screen", "equals": "LoadGameScreen"},
        {"op": "capture", "name": "load-selection"},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "screen", "equals": "LoadProgressState"},
        {"op": "capture", "name": "loading"},
        {"op": "wait_for", "path": "view_type", "equals": "TownMenuScreen", "frames": 240},
        {"op": "expect", "path": "player.name", "equals": "Runtime Hero"},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "loaded-town"},
        {"op": "key", "key": "c"},
        {"op": "expect", "path": "screen", "equals": "CharacterWorkspaceState"},
        {"op": "key", "key": "escape"},
        {"op": "expect", "path": "view_type", "equals": "TownMenuScreen"},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "view_type", "equals": "ShopSelectionScreen"},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "view_type", "equals": "ShopScreen"},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "alchemist"},
        {"op": "key", "key": "escape"},
        {"op": "expect", "path": "screen", "equals": "ConfirmationPopup"},
        {"op": "key", "key": "escape"},
        {"op": "expect", "path": "view_type", "equals": "ShopSelectionScreen"},
        {"op": "key", "key": "escape"},
        {"op": "expect", "path": "view_type", "equals": "TownMenuScreen"},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.ready", "equals": True, "frames": 240},
        {"op": "expect", "path": "player.z", "equals": 1},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "loaded-dungeon"},
    ],
    "title": [
        {"op": "capture", "name": "title"},
        {"op": "key", "key": "down"},
        {"op": "expect", "path": "view.current_option", "equals": 1},
        {"op": "capture", "name": "settings-selected"},
    ],
    "naming": [
        {"op": "text", "text": "Agent Hero"},
        {"op": "expect", "path": "view.text", "equals": "Agent Hero"},
        {"op": "capture", "name": "naming"},
    ],
    "town": [
        {"op": "capture", "name": "town-square"},
        {"op": "key", "key": "right"},
        {"op": "expect", "path": "view.current_node_key", "equals": "Shops"},
        {"op": "capture", "name": "shops"},
    ],
    "character": [
        {"op": "expect", "path": "screen", "equals": "CharacterWorkspaceState"},
        {"op": "capture", "name": "character"},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "view_type", "equals": "QuestPopupMenu"},
        {"op": "capture", "name": "campaign-journal"},
        {"op": "resize", "width": 800, "height": 600},
        {"op": "capture", "name": "campaign-journal-resized"},
        {"op": "key", "key": "escape"},
        {"op": "expect", "path": "screen", "equals": "CharacterWorkspaceState"},
        {"op": "key", "key": "tab"},
        {"op": "expect", "path": "view.active_tab", "equals": "equipment"},
        {"op": "capture", "name": "equipment"},
    ],
    "story": [
        {"op": "key", "key": "return"},
        {"op": "capture", "name": "dialogue"},
        {"op": "key", "key": "h"},
        {"op": "expect", "path": "screen", "equals": "StoryHistoryState"},
        {"op": "capture", "name": "history"},
        {"op": "resize", "width": 800, "height": 600},
        {"op": "expect", "path": "width", "equals": 800},
        {"op": "capture", "name": "history-resized"},
        {"op": "key", "key": "escape"},
        {"op": "expect", "path": "screen", "equals": "StoryDialogueState"},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "view.speaker", "equals": "Oren"},
        {"op": "capture", "name": "next-beat"},
    ],
    "dungeon": [
        {"op": "wait_for", "path": "view.ready", "equals": True, "frames": 180},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "dungeon"},
        {"op": "key", "key": "right"},
        {"op": "expect", "path": "player.facing", "equals": "south"},
        {"op": "capture", "name": "turned"},
        {"op": "key", "key": "m"},
        {"op": "expect", "path": "screen", "equals": "DungeonMapState"},
        {"op": "capture", "name": "map"},
    ],
    "red-alert": [
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 180},
        {"op": "expect", "path": "red_alert.visible", "equals": True},
        {"op": "expect", "path": "red_alert.messages", "equals": 1},
        {"op": "key", "key": "right"},
        {"op": "expect", "path": "red_alert.visible", "equals": False},
        {"op": "key", "key": "left"},
        {"op": "expect", "path": "red_alert.messages", "equals": 1},
        {"op": "capture", "name": "red-alert-ahead"},
        {"op": "key", "key": "m"},
        {"op": "expect", "path": "screen", "equals": "DungeonMapState"},
        {"op": "capture", "name": "red-alert-map"},
        {"op": "key", "key": "escape"},
        {"op": "key", "key": "left"},
        {"op": "expect", "path": "red_alert.visible", "equals": False},
        {"op": "key", "key": "right"},
        {"op": "expect", "path": "red_alert.messages", "equals": 1},
        {"op": "expect", "path": "red_alert.warned", "equals": False},
        {"op": "expect", "path": "red_alert.triggered", "equals": False},
    ],
    "patrol-report": [
        {"op": "wait_for", "path": "view.ready", "equals": True, "frames": 180},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "expect", "path": "patrol.stage", "equals": "tally"},
        {"op": "capture", "name": "patrol-approach"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 6},
        {"op": "expect", "path": "patrol.stage", "equals": "lantern"},
        {"op": "expect", "path": "patrol.tally_read", "equals": True},
        {"op": "capture", "name": "patrol-tally"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "left"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.y", "equals": 9},
        {"op": "expect", "path": "patrol.lantern_read", "equals": True},
        {"op": "expect", "path": "patrol.completed", "equals": True},
        {"op": "capture", "name": "patrol-lantern"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "patrol-return-ready"},
    ],
    "combat": [
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 240},
        {"op": "capture", "name": "combat"},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.living_count", "equals": 0, "frames": 180},
        {"op": "capture", "name": "attack-result"},
    ],
    "nightmare-flight": [
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.nightmare_flying", "equals": True},
        {"op": "capture", "name": "nightmare-airborne"},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.nightmare_phase", "equals": "grounded", "frames": 170},
        {"op": "expect", "path": "combat.nightmare_flying", "equals": False},
        {"op": "capture", "name": "nightmare-grounded"},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.nightmare_phase", "equals": "airborne", "frames": 170},
        {"op": "expect", "path": "combat.nightmare_flying", "equals": True},
        {"op": "capture", "name": "nightmare-takeoff"},
    ],
    "jester-masks": [
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.jester_form", "equals": "crimson"},
        {"op": "capture", "name": "jester-crimson"},
        {"op": "key", "key": "return"},
        # Capture the pending warning at the next player decision, before
        # the following action can advance the enemy's phase.
        {"op": "wait_for", "path": "combat.jester_next_form", "equals": "amber", "frames": 170},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.jester_next_form", "equals": "amber"},
        {"op": "capture", "name": "jester-warning"},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.jester_form", "equals": "amber", "frames": 170},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.jester_form", "equals": "amber"},
        {"op": "expect", "path": "combat.jester_picture", "equals": "jester1.png"},
        {"op": "capture", "name": "jester-amber"},
    ],
    "iron-golem-vents": [
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.golem_phase", "equals": "sealed"},
        {"op": "capture", "name": "golem-sealed"},
        {"op": "key", "key": "return"},
        # The exposed-core countdown is stable at the next player decision.
        {"op": "wait_for", "path": "combat.golem_turns", "equals": 2, "frames": 170},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.golem_turns", "equals": 2},
        {"op": "capture", "name": "golem-warning"},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.golem_phase", "equals": "venting", "frames": 170},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.golem_phase", "equals": "venting"},
        {"op": "capture", "name": "golem-venting"},
    ],
    "beholder-ray": [
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.ray_charging", "equals": True},
        {"op": "expect", "path": "combat.ray_warning", "equals": True},
        {"op": "capture", "name": "ray-warning"},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.ray_guarded", "equals": True, "frames": 170},
        {"op": "expect", "path": "combat.ray_charging", "equals": False},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "capture", "name": "ray-guarded"},
    ],
    "behemoth-meteor": [
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "capture", "name": "before-lethal-hit"},
        {"op": "key", "key": "1"},
        {"op": "wait_for", "path": "combat.meteor_reactions", "equals": 1, "frames": 170},
        {"op": "expect", "path": "combat.living_count", "equals": 0},
        {"op": "capture", "name": "lethal-meteor"},
        {"op": "wait_for", "path": "combat.outcome", "equals": "defeat", "frames": 170},
        {"op": "expect", "path": "combat.reward_xp", "equals": 0},
        {"op": "expect", "path": "combat.reward_gold", "equals": 0},
        {"op": "capture", "name": "defeat"},
    ],
    "red-dragon-breath": [
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.late_charge_active", "equals": True},
        {"op": "expect", "path": "combat.late_charge_warning", "equals": True},
        {"op": "capture", "name": "charge-warning"},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.late_charge_guarded", "equals": True, "frames": 170},
        {"op": "expect", "path": "combat.late_charge_active", "equals": False},
        {"op": "capture", "name": "guarded-release"},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.late_phase", "equals": "grounded", "frames": 170},
        {"op": "capture", "name": "exposed-window"},
    ],
    "cerberus-maul": [
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "expect", "path": "combat.late_charge_active", "equals": True},
        {"op": "expect", "path": "combat.late_charge_warning", "equals": True},
        {"op": "capture", "name": "charge-warning"},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.late_charge_guarded", "equals": True, "frames": 170},
        {"op": "expect", "path": "combat.late_charge_active", "equals": False},
        {"op": "capture", "name": "guarded-release"},
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 170},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.late_phase", "equals": "recovering", "frames": 170},
        {"op": "capture", "name": "exposed-window"},
    ],
    "keyed-door": [
        {"op": "wait_for", "path": "view.ready", "equals": True, "frames": 180},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "expect", "path": "dungeon.barghest_door_locked", "equals": True},
        {"op": "expect", "path": "player.old_keys", "equals": 1},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 10},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "unlock-prompt"},
        {"op": "key", "key": "escape"},
        {"op": "expect", "path": "depth", "equals": 1},
        {"op": "expect", "path": "player.old_keys", "equals": 1},
        {"op": "expect", "path": "dungeon.barghest_door_locked", "equals": True},
        {"op": "expect", "path": "dungeon.barghest_door_open", "equals": False},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "depth", "equals": 1},
        {"op": "expect", "path": "player.old_keys", "equals": 0},
        {"op": "expect", "path": "dungeon.barghest_door_locked", "equals": False},
        {"op": "expect", "path": "dungeon.barghest_door_open", "equals": True},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "unlocked"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 11},
        {"op": "capture", "name": "door-entered"},
    ],
    "spring": [
        {"op": "wait_for", "path": "view.ready", "equals": True, "frames": 180},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "expect", "path": "spring.vials", "equals": 1},
        {"op": "expect", "path": "spring.completed", "equals": False},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 2},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "spring.door_open", "equals": True},
        {"op": "expect", "path": "player.old_keys", "equals": 0},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 4},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.y", "equals": 9},
        {"op": "capture", "name": "spring-arrival"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "expect", "path": "spring.water", "equals": 1},
        {"op": "expect", "path": "spring.vials", "equals": 0},
        {"op": "expect", "path": "spring.completed", "equals": True},
        {"op": "capture", "name": "spring-collection"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "o"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "expect", "path": "spring.water", "equals": 1},
        {"op": "expect", "path": "spring.completed", "equals": True},
        {"op": "capture", "name": "spring-repeat"},
    ],
    "grotto": [
        {"op": "wait_for", "path": "view.ready", "equals": True, "frames": 180},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "expect", "path": "grotto.stage", "equals": "basin"},
        {"op": "expect", "path": "grotto.spring_door_locked", "equals": True},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.y", "equals": 8},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.z", "equals": 11},
        {"op": "expect", "path": "player.x", "equals": 1},
        {"op": "expect", "path": "player.y", "equals": 7},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "grotto-entry"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 2},
        {"op": "expect", "path": "player.y", "equals": 3},
        {"op": "expect", "path": "grotto.stage", "equals": "channel"},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "grotto-basin"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "left"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "left"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 8},
        {"op": "expect", "path": "player.y", "equals": 2},
        {"op": "expect", "path": "grotto.restored", "equals": False},
        {"op": "expect", "path": "grotto.completed", "equals": False},
        {"op": "capture", "name": "grotto-blocked"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "grotto.restored", "equals": True},
        {"op": "expect", "path": "grotto.completed", "equals": True},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "grotto-restoration"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "grotto-restored"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "grotto.restored", "equals": True},
        {"op": "expect", "path": "grotto.completed", "equals": True},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "left"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 1},
        {"op": "expect", "path": "player.y", "equals": 7},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.x", "equals": 2},
        {"op": "expect", "path": "player.y", "equals": 8},
        {"op": "expect", "path": "player.z", "equals": 3},
        {"op": "expect", "path": "grotto.spring_door_locked", "equals": True},
        {"op": "expect", "path": "grotto.completed", "equals": True},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "grotto-return"},
    ],
    "conservatory": [
        {"op": "wait_for", "path": "view.ready", "equals": True, "frames": 180},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.z", "equals": 12},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "conservatory-entry"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "conservatory.stage", "equals": "nest"},
        {"op": "capture", "name": "conservatory-record"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "left"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.z", "equals": 3},
        {"op": "expect", "path": "player.x", "equals": 2},
        {"op": "expect", "path": "player.y", "equals": 11},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "conservatory-return"},
    ],
    "polaris-survey": [
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 180},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.z", "equals": 15},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "survey-entry"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "left"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "survey.stage", "equals": "ledger"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "survey.stage", "equals": "marker"},
        {"op": "capture", "name": "survey-ledger"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.z", "equals": 5},
        {"op": "expect", "path": "player.x", "equals": 0},
        {"op": "expect", "path": "player.y", "equals": 3},
        {"op": "capture", "name": "survey-return"},
    ],
    "foundry": [
        {"op": "wait_for", "path": "view.ready", "equals": True, "frames": 180},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.z", "equals": 13},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "foundry-entry"},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "expect", "path": "player.y", "equals": 2},
        {"op": "expect", "path": "foundry.released", "equals": False},
        {"op": "expect", "path": "foundry.completed", "equals": False},
        {"op": "capture", "name": "foundry-bound"},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "foundry.released", "equals": True},
        {"op": "expect", "path": "foundry.completed", "equals": True},
        {"op": "capture", "name": "foundry-release"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "up"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.z", "equals": 4},
        {"op": "expect", "path": "player.x", "equals": 4},
        {"op": "expect", "path": "player.y", "equals": 0},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "foundry-return"},
    ],
    "watchpost": [
        {"op": "wait_for", "path": "view.ready", "equals": True, "frames": 180},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "watchpost-approach"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 0},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.z", "equals": 10},
        {"op": "expect", "path": "player.x", "equals": 1},
        {"op": "expect", "path": "player.y", "equals": 7},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "capture", "name": "watchpost-entry"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.y", "equals": 2},
        {"op": "key", "key": "right"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.x", "equals": 2},
        {"op": "expect", "path": "depth", "equals": 2},
        {"op": "capture", "name": "watchpost-orders"},
        {"op": "wait", "frames": 25},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "view.navigation_ready", "equals": True, "frames": 60},
        {"op": "key", "key": "down"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "left"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "key", "key": "up"},
        {"op": "expect", "path": "player.y", "equals": 7},
        {"op": "key", "key": "o"},
        {"op": "expect", "path": "player.z", "equals": 2},
        {"op": "expect", "path": "player.x", "equals": 0},
        {"op": "expect", "path": "player.y", "equals": 3},
        {"op": "capture", "name": "watchpost-return"},
    ],
    "paired-combat": [
        {"op": "wait_for", "path": "screen", "equals": "CombatTurnState", "frames": 240},
        {"op": "expect", "path": "combat.living_count", "equals": 2},
        {"op": "expect", "path": "combat.focus_target_id", "equals": "left"},
        {"op": "key", "key": "e"},
        {"op": "expect", "path": "combat.focus_target_id", "equals": "right"},
        {"op": "key", "key": "q"},
        {"op": "expect", "path": "combat.focus_target_id", "equals": "left"},
        {"op": "key", "key": "e"},
        {"op": "capture", "name": "right-targeted"},
        {"op": "key", "key": "return"},
        {"op": "wait_for", "path": "combat.living_count", "equals": 1, "frames": 180},
        {"op": "expect", "path": "combat.living_slots.slot_0", "equals": True},
        {"op": "expect", "path": "combat.living_slots.slot_1", "equals": False},
        {"op": "expect", "path": "combat.focus_target_id", "equals": "left"},
        {"op": "capture", "name": "right-defeated"},
    ],
}


def write_json(path: Path, value) -> None:
    """Atomically replace a report within the session directory."""
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temporary.replace(path)


def validate_script(document) -> dict:
    """Reject ambiguous or unbounded instructions before launching the game."""
    if (
        not isinstance(document, dict)
        or set(document) != {"version", "scenario", "steps"}
        or type(document["version"]) is not int
        or document["version"] != VERSION
        or not isinstance(document["scenario"], str)
        or document["scenario"] not in SCENARIOS
    ):
        raise ValueError(f"expected version {VERSION}, a known scenario, and steps")
    steps = document["steps"]
    if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
        raise ValueError(f"steps must be a list of 1–{MAX_STEPS} instructions")
    fields = {
        "key": {"key"},
        "text": {"text"},
        "click": {"x", "y"},
        "resize": {"width", "height"},
        "wait": {"frames"},
        "wait_for": {"frames", "path", "equals"},
        "expect": {"path", "equals"},
        "capture": {"name"},
        "quit": set(),
    }
    names = set()
    frame_budget = 1
    for index, step in enumerate(steps, 1):
        if not isinstance(step, dict) or not isinstance(step.get("op"), str):
            raise ValueError(f"step {index}: expected an operation object")
        op = step["op"]
        if op not in fields or set(step) != fields[op] | {"op"}:
            raise ValueError(f"step {index}: unknown operation or incorrect fields")

        def require(condition, *, index=index, op=op):
            if not condition:
                raise ValueError(f"step {index}: invalid {op} arguments")

        if op == "capture":
            name = step["name"]
            require(
                isinstance(name, str)
                and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", name)
                and name.casefold() not in names
                and name.casefold() not in {"failure-diagnostic", "report", "script"}
            )
            names.add(name.casefold())
        if op in {"expect", "wait_for"}:
            require(
                isinstance(step["path"], str)
                and re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_.]{0,127}", step["path"])
            )
            require(type(step["equals"]) in (str, int, float, bool, type(None)))
            if type(step["equals"]) is float:
                require(math.isfinite(step["equals"]))
        if op in {"wait", "wait_for"}:
            require(type(step["frames"]) is int and 1 <= step["frames"] <= MAX_FRAMES)
            frame_budget += step["frames"]
        if op in {"key", "text"}:
            value = step[op]
            require(
                isinstance(value, str)
                and 1 <= len(value) <= (50 if op == "key" else MAX_TEXT_LENGTH)
            )
        if op == "click":
            require(all(type(step[k]) is int and 0 <= step[k] <= 8192 for k in ("x", "y")))
        if op == "resize":
            require(
                type(step["width"]) is int
                and MIN_WIDTH <= step["width"] <= MAX_WIDTH
                and type(step["height"]) is int
                and MIN_HEIGHT <= step["height"] <= MAX_HEIGHT
            )
        if op in {"key", "click"}:
            frame_budget += 2
        if op in {"text", "quit", "resize"}:
            frame_budget += 1
        if op == "quit":
            require(index == len(steps))
    if frame_budget > MAX_FRAMES:
        raise ValueError(f"script exceeds {MAX_FRAMES} frames")
    return document


def run_session(document: dict, output: Path, seed: int, timeout: int) -> int:
    """Supervise a fresh process; never inherit production save or display paths."""
    document = validate_script(document)
    output = output.resolve()
    report = {
        "version": VERSION,
        "scenario": document["scenario"],
        "seed": seed,
        "status": "running",
        "timeout_seconds": timeout,
        "revision": None,
        "working_tree_dirty": None,
    }
    try:
        report["revision"] = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True, timeout=5
        ).stdout.strip()
        report["working_tree_dirty"] = bool(
            subprocess.run(
                ["git", "status", "--porcelain"],
                capture_output=True,
                text=True,
                check=True,
                timeout=5,
            ).stdout.strip()
        )
    except (OSError, subprocess.SubprocessError):
        pass
    output.mkdir(parents=True, exist_ok=False)
    data = output / "user-data"
    data.mkdir()
    write_json(output / "script.json", document)
    write_json(output / "report.json", report)
    env = dict(
        os.environ,
        SDL_VIDEODRIVER="dummy",
        SDL_AUDIODRIVER="dummy",
        FORSAKEN_TENET_DATA_DIR=str(data),
        PYGAME_HIDE_SUPPORT_PROMPT="1",
        PYTHONHASHSEED="0",
        PYTHONUNBUFFERED="1",
    )
    try:
        with (output / "worker.log").open("w", encoding="utf-8") as log:
            returncode = run_group(
                [sys.executable, "-m", "tools.runtime_session", "--worker", str(output)],
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=timeout,
            )
        current = json.loads((output / "report.json").read_text(encoding="utf-8"))
        if returncode or current["status"] != "passed":
            if current["status"] != "failed":
                current.update(status="failed", error=f"worker exited with code {returncode}")
            write_json(output / "report.json", current)
            return 1
        return 0
    except KeyboardInterrupt:
        report.update(status="cancelled", error="Runtime session interrupted")
        write_json(output / "report.json", report)
        return 130
    except subprocess.TimeoutExpired:
        report.update(
            status="timeout", error=f"worker exceeded {timeout}s; see trace.jsonl and worker.log"
        )
        write_json(output / "report.json", report)
        return 1
    except OSError as exc:
        report.update(status="failed", error=str(exc))
        write_json(output / "report.json", report)
        return 1


def scenario_seed(scenario: str) -> int:
    """Return the built-in seed that exercises the scenario's asserted branch."""
    return 2 if scenario == "behemoth-meteor" else 42


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--scenario", choices=sorted(SCENARIOS))
    choice.add_argument("--script", type=Path)
    choice.add_argument("--list-scenarios", action="store_true")
    choice.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"wall-clock seconds ({MIN_TIMEOUT}–{MAX_TIMEOUT})",
    )
    args = parser.parse_args(argv)
    if args.list_scenarios:
        print("\n".join(sorted(SCENARIOS)))
        return 0
    if args.worker:
        from tools.runtime_session_worker import execute

        return execute(args.worker)
    if args.output_dir is None:
        parser.error("--output-dir is required (must not exist)")
    if (
        args.seed is not None
        and not 0 <= args.seed <= 2**32 - 1
        or not MIN_TIMEOUT <= args.timeout <= MAX_TIMEOUT
    ):
        parser.error(f"seed must be 0–4294967295 and timeout {MIN_TIMEOUT}–{MAX_TIMEOUT} seconds")
    try:
        if args.script:
            with args.script.open("rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("script exceeds 64 KiB")
            document = json.loads(raw)
        else:
            document = {
                "version": VERSION,
                "scenario": args.scenario,
                "steps": SCENARIOS[args.scenario],
            }
        document = validate_script(document)
        seed = args.seed if args.seed is not None else scenario_seed(document["scenario"])
        status = run_session(document, args.output_dir, seed, args.timeout)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(f"Runtime session: {args.output_dir.resolve() / 'report.json'}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
