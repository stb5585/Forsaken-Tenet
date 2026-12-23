"""Measure retained surface buffers during resize and catalog browsing workloads."""

import json
from collections.abc import Mapping
from statistics import median
from time import perf_counter

import pygame

from src.ui_pygame.assets.ability_icon_manager import AbilityIconManager
from src.ui_pygame.assets.companion_art_manager import CompanionArtManager
from src.ui_pygame.assets.enemy_combat_sprite_manager import EnemyCombatSpriteManager
from src.ui_pygame.assets.enemy_token_manager import EnemyTokenManager
from src.ui_pygame.assets.item_render_manager import ItemRenderManager
from src.ui_pygame.assets.portrait_manager import PortraitManager
from src.ui_pygame.gui.dungeon.overlays import OverlayRenderer
from src.ui_pygame.gui.main_menu import MainMenuScreen
from src.ui_pygame.presentation.pygame_presenter import PygamePresenter

NORMAL_SIZES = ((1024, 768), (1280, 720), (1920, 1080), (1024, 768))
RESIZE_SIZES = tuple((1280 + 32 * i, 720 + 18 * i) for i in range(12))


def surface_bytes(value):
    """Count owned pixel buffers, not Python overhead or process RSS."""
    if isinstance(value, pygame.Surface):
        return value.get_pitch() * value.get_height()
    if isinstance(value, tuple):
        return sum(surface_bytes(part) for part in value)
    return 0


def cache_stats(cache):
    if hasattr(cache, "stats"):
        return cache.stats()
    if isinstance(cache, Mapping):
        return {"entries": len(cache), "bytes": sum(surface_bytes(v) for v in cache.values())}
    raise TypeError(f"Unsupported cache: {type(cache)}")


def time_draw(draw):
    start = perf_counter()
    draw()
    cold = (perf_counter() - start) * 1000
    warm = []
    for _ in range(3):
        start = perf_counter()
        draw()
        warm.append((perf_counter() - start) * 1000)
    return {"first_ms": round(cold, 2), "repeat_median_ms": round(median(warm), 2)}


def resize_workload(presenter):
    """Exercise real title and dungeon overlay drawing at successive viewport sizes."""
    menu = MainMenuScreen(presenter)
    overlay = OverlayRenderer(presenter)

    def stage(sizes):
        rows = []
        for size in sizes:
            presenter.apply_display_mode(fullscreen=False, resolution=size)
            rows.append(
                {
                    "size": size,
                    "title": time_draw(menu.draw_background),
                    "vignette": time_draw(overlay.render_vignette),
                }
            )
        return {
            "timings": rows,
            "title_cache": cache_stats(menu._background_cache),
            "vignette_cache": cache_stats(overlay._vignette_cache),
        }

    return {
        "normal": stage(NORMAL_SIZES),
        "resize": stage(RESIZE_SIZES),
        "return": stage((NORMAL_SIZES[0],)),
    }


def catalog_workload():
    """Sample real mapped asset keys, using repeated display-size requests."""
    enemies = EnemyCombatSpriteManager()
    items = ItemRenderManager()
    companions = CompanionArtManager(enemy_sprite_manager=enemies)
    tokens = EnemyTokenManager(sprite_manager=enemies)
    enemy_keys = sorted(enemies.available_keys)[::4][:32]
    item_keys = sorted(set(items.render_map.values()))[::4][:32]
    companion_keys = sorted(companions.available_keys)

    def sample(keys, getter, base, scaled, sizes):
        rows = []
        for size in sizes:
            rows.append(time_draw(lambda: [getter(key, size) for key in keys]))
        rows.append(time_draw(lambda: [getter(key, sizes[0]) for key in keys]))
        return {
            "keys": len(keys),
            "timings": rows,
            "base": cache_stats(base),
            "scaled": cache_stats(scaled),
        }

    result = {
        "enemy": sample(
            enemy_keys,
            enemies.get_scaled_sprite_by_key,
            enemies._sprite_cache,
            enemies._scaled_cache,
            ((240, 300), (360, 450), (480, 600)),
        ),
        "item": sample(
            item_keys,
            items.get_scaled_render_by_key,
            items._render_cache,
            items._scaled_cache,
            ((140, 140), (200, 200), (280, 280)),
        ),
        "companion": sample(
            companion_keys,
            companions.get_scaled_sprite,
            companions._sprite_cache,
            companions._scaled_cache,
            ((100, 100), (220, 220), (340, 340), (400, 400)),
        ),
        "enemy_token": sample(
            enemy_keys,
            tokens.get_scaled_token_by_key,
            tokens._framed_cache,
            tokens._scaled_cache,
            ((36, 36), (54, 54), (72, 72)),
        ),
    }
    # A long-session catalog sweep, not a claim that all assets load in one frame.
    for label, keys, getter, cache in (
        ("enemy", sorted(enemies.available_keys), enemies.get_sprite_by_key, enemies._sprite_cache),
        (
            "item",
            sorted(set(items.render_map.values())),
            items.get_render_by_key,
            items._render_cache,
        ),
    ):
        started = perf_counter()
        for key in keys:
            getter(key)
        result[label]["catalog_sweep"] = {
            "keys": len(keys),
            "first_ms": round((perf_counter() - started) * 1000, 2),
            "base": cache_stats(cache),
            "recent_repeat": time_draw(lambda: [getter(key) for key in keys[-8:]]),
        }
    icons = AbilityIconManager()
    result["ability_icon"] = sample(
        sorted(icons.frames),
        icons.get_scaled_icon,
        icons._icons,
        icons._scaled_icons,
        ((32, 32), (48, 48), (64, 64)),
    )
    portraits = PortraitManager()
    started = perf_counter()
    for race in sorted(portraits.sheet_image_paths):
        for gender in ("male", "female"):
            for variant in range(portraits.variant_count()):
                portraits.get_portrait(race, gender, variant=variant)
    result["portrait"] = {
        "first_ms": round((perf_counter() - started) * 1000, 2),
        "atlases": cache_stats(portraits._atlas_surfaces),
        "base": cache_stats(portraits._base_cache),
        "composed": cache_stats(portraits._portrait_cache),
    }
    return result


def main():
    presenter = PygamePresenter(1024, 768)
    try:
        print(
            json.dumps(
                {"resize": resize_workload(presenter), "catalog": catalog_workload()}, indent=2
            )
        )
    finally:
        presenter.cleanup()


if __name__ == "__main__":
    main()
