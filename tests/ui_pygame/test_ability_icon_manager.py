"""Regression coverage for semantic progression icon assets."""

import json

import pygame
from PIL import Image

from src.core.abilities.presentation import ability_icon_key
from src.core.progression import ABILITY_TREES, NodeKind
from src.core.progression_manifest import ABILITY_ICON_KEYS
from src.ui_pygame.assets.ability_icon_manager import (
    ABILITY_PORTRAIT_ATLAS,
    ABILITY_PORTRAIT_MANIFEST,
    AbilityIconManager,
)
from tools.build_ability_icons import VECTOR_SOURCE, ability_inventory, category_atlas, render_all


def test_ability_icon_manifest_covers_every_semantic_key():
    manager = AbilityIconManager()

    assert {key for key, frame in manager.frames.items() if not frame.portrait} == set(
        ABILITY_ICON_KEYS
    ) - {"unknown"}
    assert manager.get_icon("unknown").get_size() == (32, 32)


def test_ability_icon_frames_fit_inside_atlas():
    manager = AbilityIconManager()
    atlas = pygame.image.load(str(manager.atlas_path))
    atlas_rect = atlas.get_rect()

    assert all(
        atlas_rect.contains(frame.rect) for frame in manager.frames.values() if not frame.portrait
    )
    portrait_rect = pygame.image.load(str(ABILITY_PORTRAIT_ATLAS)).get_rect()
    assert all(
        portrait_rect.contains(frame.rect) for frame in manager.frames.values() if frame.portrait
    )


def test_ability_icon_manager_returns_native_icon_and_fallback():
    manager = AbilityIconManager()

    assert manager.get_icon("skill_offense").get_size() == (32, 32)
    assert manager.get_icon("missing_semantic_type").get_size() == (32, 32)


def test_ability_icon_manager_caches_scaled_icons(monkeypatch):
    manager = AbilityIconManager()
    calls = []
    monkeypatch.setattr(
        "src.ui_pygame.assets.ability_icon_manager.pygame.transform.smoothscale",
        lambda icon, size: calls.append((icon, size)) or pygame.Surface(size, pygame.SRCALPHA),
    )

    first = manager.get_scaled_icon("skill_offense", (44, 44))
    second = manager.get_scaled_icon("skill_offense", (44, 44))
    resized = manager.get_scaled_icon("skill_offense", (52, 52))

    assert first is second
    assert resized is not first
    assert [size for _icon, size in calls] == [(44, 44), (52, 52)]


def test_every_concrete_and_progression_ability_has_distinct_pixels_and_frame():
    manager = AbilityIconManager()
    inventory = ability_inventory()
    keys = {key for key, frame in manager.frames.items() if frame.portrait}
    assert keys == set(inventory)
    assert len({tuple(manager.frames[key].rect) for key in keys}) == len(keys)
    pixels = {pygame.image.tobytes(manager.get_icon(key), "RGBA") for key in keys}
    assert len(pixels) == len(keys)
    for tree in ABILITY_TREES.values():
        for node in tree.nodes:
            if node.kind == NodeKind.ABILITY:
                ability = node.payload["ability_class"]()
                assert ability_icon_key("", ability) in keys


def test_ability_portrait_sources_and_manifest_are_reproducible():
    svg, manifest = render_all()
    assert (
        ABILITY_PORTRAIT_MANIFEST.read_text(encoding="utf-8")
        == json.dumps(manifest, indent=2) + "\n"
    )
    assert VECTOR_SOURCE.read_text(encoding="utf-8") == svg


def test_rank_badges_distinguish_heal_tiers_with_identical_display_names():
    manifest = json.loads(ABILITY_PORTRAIT_MANIFEST.read_text(encoding="utf-8"))
    assert manifest["ability:heal"]["name"] == manifest["ability:heal_2"]["name"]
    assert manifest["ability:heal"]["rank"] == "1"
    assert manifest["ability:heal_2"]["rank"] == "2"


def test_category_icons_share_the_reproducible_painted_source():
    manager = AbilityIconManager()
    with Image.open(manager.atlas_path) as committed:
        assert committed.convert("RGBA").tobytes() == category_atlas().tobytes()


def test_ability_portraits_have_no_abbreviated_nameplates():
    _, manifest = render_all()
    assert all("monogram" not in entry for entry in manifest.values())
    assert all(entry["accent"] for entry in manifest.values())


def test_scaled_icon_eviction_rebuilds_identical_display_art(monkeypatch):
    monkeypatch.setattr(AbilityIconManager, "SCALED_CACHE_BYTES", 32 * 32 * 4)
    manager = AbilityIconManager()
    first = manager.get_scaled_icon("skill_offense", (32, 32))
    manager.get_scaled_icon("skill_offense", (24, 24))
    assert manager._scaled_icons.stats()["evictions"] == 1
    regenerated = manager.get_scaled_icon("skill_offense", (32, 32))
    assert regenerated is not first
    assert pygame.image.tobytes(regenerated, "RGBA") == pygame.image.tobytes(first, "RGBA")


def test_portrait_accents_are_related_and_adrenaline_is_healing():
    _, manifest = render_all()
    assert all(entry["accent"] == entry["subject"] for entry in manifest.values())
    adrenaline = next(entry for entry in manifest.values() if entry["name"] == "Adrenaline")
    assert adrenaline["subject"] == "cross"
    bullionaire = next(entry for entry in manifest.values() if entry["name"] == "Bullionaire")
    assert bullionaire["subject"] == "coin"
