"""Inventory and stage runtime-sized PNG candidates without editing source artwork."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image
from PIL import __version__ as pillow_version

from tools.export_runtime_art import RUNTIME_ART_BOUNDS, runtime_art_bounds, stage_runtime_art

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = PROJECT_ROOT / "src" / "ui_pygame" / "assets"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def measure_runtime_art(asset_root: Path, output: Path) -> dict:
    """Stage oversized PNGs and report every candidate's dimensions, bytes and hash.

    The output directory must be new and outside the runtime tree. Unchanged files
    are recorded but not copied. Verify the staged PNG's decoded RGBA against the
    expected resized image before reporting it as a candidate.
    """
    asset_root = asset_root.resolve()
    output = output.resolve()
    if output == asset_root or asset_root in output.parents:
        raise ValueError("candidate output must be outside the runtime asset tree")
    for group in RUNTIME_ART_BOUNDS:
        if not (asset_root / group).is_dir():
            raise FileNotFoundError(asset_root / group)
    output.mkdir(parents=True)
    entries = []
    for group in RUNTIME_ART_BOUNDS:
        for source in sorted((asset_root / group).rglob("*.png")):
            relative = source.relative_to(asset_root)
            destination = relative.parent.as_posix()
            staged = stage_runtime_art(source, destination, output / "candidates")
            bounds = runtime_art_bounds(destination, source.name)
            if bounds is None:
                raise ValueError(f"missing runtime bounds: {relative}")
            with Image.open(source) as original, Image.open(staged) as runtime:
                expected = original.convert("RGBA")
                expected.thumbnail(bounds, Image.Resampling.LANCZOS)
                if runtime.size != expected.size or runtime.convert("RGBA").tobytes() != (
                    expected.tobytes()
                ):
                    raise ValueError(f"decoded candidate mismatch: {relative}")
                entries.append(
                    {
                        "path": relative.as_posix(),
                        "original_dimensions": list(original.size),
                        "runtime_dimensions": list(runtime.size),
                        "original_bytes": source.stat().st_size,
                        "runtime_bytes": staged.stat().st_size,
                        "original_sha256": _sha256(source),
                        "runtime_sha256": _sha256(staged),
                        "changed": staged != source,
                    }
                )
    report = {"schema_version": 1, "pillow_version": pillow_version, "files": entries}
    (output / "manifest.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return report


def main() -> int:
    """Generate a read-only export report and the changed runtime candidates."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    report = measure_runtime_art(ASSET_ROOT, args.output_dir)
    files = report["files"]
    original_bytes = sum(entry["original_bytes"] for entry in files)
    runtime_bytes = sum(entry["runtime_bytes"] for entry in files)
    changed = sum(entry["changed"] for entry in files)
    print(
        f"{len(files)} PNGs, {changed} resized: {original_bytes:,} -> {runtime_bytes:,} bytes "
        f"({original_bytes - runtime_bytes:,} saved)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
