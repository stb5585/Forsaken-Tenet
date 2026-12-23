"""Preview the legacy combat presenter with mock characters."""

import argparse
import sys
import time
from pathlib import Path

import pygame

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.core.character import Character, Combat, Resource, Stats
from src.ui_pygame.presentation.pygame_presenter import PygamePresenter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=int, default=180)
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("--frames must be positive")
    presenter = PygamePresenter()

    stats = Stats(strength=15, intel=10, wisdom=10, con=15, charisma=10, dex=12)
    combat_stats = Combat(attack=10, defense=8, magic=5, magic_def=5)
    health = Resource(current=80, max=100)
    mana = Resource(current=30, max=50)

    player = Character("Hero", health, mana, stats, combat_stats)
    player.status_effects = {"Stun": type("SE", (), {"active": False})()}

    enemy_health = Resource(current=60, max=80)
    enemy_mana = Resource(current=0, max=0)
    enemy = Character("Goblin", enemy_health, enemy_mana, stats, combat_stats)
    enemy.status_effects = {"Stun": type("SE", (), {"active": False})()}

    # Test render for a few frames
    presenter.player = player
    presenter.enemy = enemy
    presenter.turn_number = 1
    presenter._add_log("Combat begins!")
    presenter._add_log("Hero attacks Goblin for 15 damage!")

    try:
        for _ in range(args.frames):
            presenter.render_combat(player, enemy)
            if not pygame.get_init():
                break
            time.sleep(1 / 60)
    finally:
        presenter.cleanup()


if __name__ == "__main__":
    main()
