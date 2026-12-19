"""Stage display-sized PNGs for the desktop distribution."""

from pathlib import Path

from PIL import Image

VESPERION_ART_BOUNDS = (1024, 1280)
RUNTIME_ART_BOUNDS = {
    "item_art": (640, 512),
    "enemy_combat_sprites": (768, 900),
    "player_dialogue": (512, 840),
}


def runtime_art_bounds(destination: str, filename: str) -> tuple[int, int] | None:
    """Resolve the shared export bounds, including nested item categories."""
    asset_group = Path(destination).name
    if "item_art" in Path(destination).parts:
        asset_group = "item_art"
    if asset_group == "enemy_combat_sprites" and filename == "vesperion.png":
        return VESPERION_ART_BOUNDS
    return RUNTIME_ART_BOUNDS.get(asset_group)


def stage_runtime_art(source: Path, destination: str, stage_root: Path) -> Path:
    """Return the staged PNG when the bundled art exceeds its display bounds."""
    if source.suffix.lower() != ".png":
        return source

    bounds = runtime_art_bounds(destination, source.name)
    if bounds is None:
        return source

    with Image.open(source) as image:
        if image.width <= bounds[0] and image.height <= bounds[1]:
            return source
        runtime_image = image.convert("RGBA")
        runtime_image.thumbnail(bounds, Image.Resampling.LANCZOS)
        staged = stage_root / destination / source.name
        staged.parent.mkdir(parents=True, exist_ok=True)
        runtime_image.save(staged, optimize=True)
    return staged
