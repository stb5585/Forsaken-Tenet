"""The dungeon renderer keeps optional source art outside shipped resources."""

from pathlib import Path

import pytest

from tools import build_dungeon_render_assets as builder


def test_optional_sources_live_outside_runtime_tree():
    assert builder.DUNGEON_ROOT not in builder.SOURCE_ROOT.parents
    assert builder.SOURCE_BOARD.parent == builder.SOURCE_ROOT
    assert builder.ORGANIC_FLOOR_ATLAS.parent == builder.SOURCE_ROOT / "ai"
    assert builder.ORGANIC_OVERLAY_ATLAS.parent == builder.SOURCE_ROOT / "ai"


def test_legacy_source_art_requires_explicit_migration(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(builder, "DUNGEON_ROOT", tmp_path / "runtime")
    monkeypatch.setattr(builder, "SOURCE_ROOT", tmp_path / "archive")
    legacy = builder.DUNGEON_ROOT / "source" / "ai" / "atlas.png"
    legacy.parent.mkdir(parents=True)
    builder.check_legacy_sources()
    legacy.write_bytes(b"source art")
    with pytest.raises(ValueError, match="Move source artwork"):
        builder.check_legacy_sources()
    assert legacy.read_bytes() == b"source art"
