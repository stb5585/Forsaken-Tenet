"""Regression tests for non-destructive runtime PNG inventory and export."""

import json
from pathlib import Path

import pytest
from PIL import Image

from tools.measure_runtime_art import measure_runtime_art


def test_runtime_inventory_is_read_only_and_tracks_all_candidates(tmp_path: Path):
    assets = tmp_path / "assets"
    for group in ("item_art/weapons", "enemy_combat_sprites", "player_dialogue"):
        (assets / group).mkdir(parents=True)
    sources = {
        "item_art/weapons/sword.png": (400, 800),
        "item_art/weapons/icon.png": (32, 32),
        "enemy_combat_sprites/vesperion.png": (1024, 1536),
        "player_dialogue/hero.png": (512, 1068),
    }
    for filename, size in sources.items():
        with Image.new("RGBA", size, (20, 40, 60, 120)) as image:
            image.save(assets / filename)
    original = {name: (assets / name).read_bytes() for name in sources}
    output = tmp_path / "output"

    report = measure_runtime_art(assets, output)
    assert json.loads((output / "manifest.json").read_text()) == report
    entries = {entry["path"]: entry for entry in report["files"]}
    assert set(entries) == set(sources)
    expected = {
        "item_art/weapons/sword.png": [256, 512],
        "item_art/weapons/icon.png": [32, 32],
        "enemy_combat_sprites/vesperion.png": [853, 1280],
        "player_dialogue/hero.png": [403, 840],
    }
    for name, dimensions in expected.items():
        entry = entries[name]
        assert entry["runtime_dimensions"] == dimensions
        assert (assets / name).read_bytes() == original[name]
        candidate = output / "candidates" / name
        assert candidate.is_file() == entry["changed"]
        if entry["changed"]:
            assert entry["runtime_sha256"] != entry["original_sha256"]
            with Image.open(candidate) as runtime:
                assert runtime.getpixel((0, 0))[3] == 120
        else:
            assert entry["runtime_sha256"] == entry["original_sha256"]

    with pytest.raises(FileExistsError):
        measure_runtime_art(assets, output)
    with pytest.raises(ValueError, match="outside"):
        measure_runtime_art(assets, assets / "output")


def test_committed_runtime_art_fits_export_bounds():
    """Source launches and frozen distributions use the same display-sized PNGs."""
    from tools.export_runtime_art import RUNTIME_ART_BOUNDS, runtime_art_bounds
    from tools.measure_runtime_art import ASSET_ROOT

    for group in RUNTIME_ART_BOUNDS:
        candidates = sorted((ASSET_ROOT / group).rglob("*.png"))
        assert candidates, group
        for candidate in candidates:
            relative = candidate.relative_to(ASSET_ROOT)
            bounds = runtime_art_bounds(relative.parent.as_posix(), candidate.name)
            assert bounds is not None, relative
            with Image.open(candidate) as image:
                assert image.width <= bounds[0], relative
                assert image.height <= bounds[1], relative
