"""Build distinct ability portraits from retained painted motifs and catalog identities.

Run from the repository root with ``./.venv/bin/python -m tools.build_ability_icons``.
Uses project Pygame/Pillow dependencies, without system fonts or network services. Semantic
motifs identify the action; painted secondary motifs and rank marks separate related
spells without name abbreviations. Progression icons share the same painted source.
"""

from __future__ import annotations

import inspect
import json
import re
from functools import lru_cache
from html import escape
from io import BytesIO
from pathlib import Path
from typing import Any

import pygame
from PIL import Image

from src.core import abilities
from src.core.abilities.presentation import ability_category_icon_key, ability_icon_key
from src.core.data.ability_loader import AbilityFactory
from src.paths import CORE_DATA_DIR, PYGAME_ASSETS_DIR

OUTPUT = PYGAME_ASSETS_DIR / "ability_icons"
VECTOR_SOURCE = Path(__file__).resolve().parent / "artwork" / "ability_portraits.svg"
PAINTED_MOTIFS = VECTOR_SOURCE.with_name("painted_ability_motifs.png")
CELL = 64
COLUMNS = 16

# Row-major subjects in the retained 6x6 painted source sheet. Each portrait adds
# a secondary painted motif and rank marks.
MOTIFS = (
    "flame",
    "crystal",
    "bolt",
    "wave",
    "leaf",
    "wind",
    "sun",
    "moon",
    "eye",
    "skull",
    "cross",
    "shield",
    "sword",
    "bow",
    "fist",
    "paw",
    "dragon",
    "person",
    "wings",
    "star",
    "music",
    "trap",
    "chain",
    "potion",
    "book",
    "portal",
    "clock",
    "crown",
    "dagger",
    "coin",
    "totem",
    "mountain",
    "burst",
    "arrow",
    "mask",
    "rune",
)


# First matching subject owns the silhouette; delivery words add a second mark.
SUBJECTS = (
    ("dragon dilong cacus tiamat zahhak", "dragon"),
    ("animal familiar beast wolf bear serpent summon conjure call xenid enliven", "paw"),
    ("heal mend cure regen restore restoration health vitality life", "cross"),
    ("fire flame burn inferno napalm pyro combustion heat blaze", "flame"),
    ("ice frost frozen snow cold subzero glacial winter absolutezero", "crystal"),
    ("lightning electric shock thunder charge paralyzer", "bolt"),
    ("water wave aqua drowning aspirate deluge jet refresh", "wave"),
    ("wind gust gale air tornado tempest zephyr cyclone", "wind"),
    ("earth stone rock tremor quake tectonic mountain aftershock", "mountain"),
    ("holy divine light hallowed gospel sacred celestial bless angel solar", "sun"),
    ("death soul shadow dark demon curse doom necro undead skull devil", "skull"),
    ("poison venom toxin toxic plague blight lotus disease", "potion"),
    ("blade sword strike slash cut pierce thrust stab weapon shuriken knife", "sword"),
    ("bow arrow shot archery volley bolt missile", "bow"),
    ("shield guard barrier wall armor defense protection block ward bastion", "shield"),
    ("music song melody chord verse chorus rhythm bard symphony resonance", "music"),
    ("steal thief stealth sneak hide invisible conceal silent ghost evade", "dagger"),
    ("sleep dream nightmare illusion mirror decoy confusion mask", "mask"),
    ("detect sight vision watch truth knowledge insight seek reveal", "eye"),
    ("bind bound shackle web snare chain restrain grip", "chain"),
    ("potion elixir drink brew distill", "potion"),
    ("time tempo delay haste slow hour", "clock"),
    ("move step teleport shift portal warp volitation escape flee", "portal"),
    ("luck slot coin gamble fortune jester gold bounty", "coin"),
    ("nature leaf root thorn vine grow bloom plant seed forest", "leaf"),
    ("totem spirit ancestral shaman", "totem"),
    ("trap mine detonate explosive bomb", "trap"),
    ("study studies book spell magic arcane miracle lore tradition", "book"),
    ("fist kick punch chi martial flurry brawl", "fist"),
    ("wing fly flying leap jump", "wings"),
    ("rage fury burst explosion smash crush devastation", "burst"),
    ("master mastery royal king queen authority command", "crown"),
)

# Compact vector lettering keeps the atlas independent of installed font versions.
FONT = {
    "0": "01110 10001 10011 10101 11001 10001 01110",
    "1": "00100 01100 00100 00100 00100 00100 01110",
    "2": "01110 10001 00001 00010 00100 01000 11111",
    "3": "11110 00001 00001 01110 00001 00001 11110",
    "4": "00010 00110 01010 10010 11111 00010 00010",
    "5": "11111 10000 10000 11110 00001 00001 11110",
    "6": "01110 10000 10000 11110 10001 10001 01110",
    "7": "11111 00001 00010 00100 01000 01000 01000",
    "8": "01110 10001 10001 01110 10001 10001 01110",
    "9": "01110 10001 10001 01111 00001 00001 01110",
}


def ability_inventory() -> dict[str, Any]:
    """Collect every concrete exported, catalog, and YAML ability, including passives."""
    inventory = {}
    for name, constructor in sorted(vars(abilities).items()):
        if name.startswith("_") or not inspect.isclass(constructor):
            continue
        if not constructor.__module__.startswith("src.core.abilities."):
            continue
        try:
            inspect.signature(constructor).bind()
        except TypeError:
            # Abstract/parameterized base constructors have no standalone portrait.
            continue
        ability = constructor()
        if getattr(ability, "name", None):
            inventory[ability_icon_key("", ability)] = ability
    for path in sorted((CORE_DATA_DIR / "abilities").glob("*.yaml")):
        ability = AbilityFactory.create_from_yaml(path, combat_ready=True)
        inventory[ability_icon_key("", ability)] = ability
    return dict(sorted(inventory.items()))


def lettering(text: str, *, left: float = 19, top: float = 50) -> str:
    """Render a three-character label from fixed vector pixels."""
    result = []
    for index, letter in enumerate(text[:3]):
        for y, row in enumerate(FONT[letter].split()):
            for x, value in enumerate(row):
                if value == "1":
                    result.append(
                        f'<rect x="{left + index * 9 + x * 1.5}" y="{top + y * 1.5}" width="1.5" height="1.5"/>'
                    )
    return '<g fill="#fff2d8">' + "".join(result) + "</g>"


def portrait_metadata(key: str, ability: Any) -> dict[str, str]:
    """Describe the semantic subject and numbered tier of an ability."""
    name = ability.name.lower()
    subject = next(
        (
            motif
            for words, motif in SUBJECTS
            if any(re.search(r"\b" + re.escape(word), name) for word in words.split())
        ),
        "rune",
    )
    if subject == "rune":
        book = "Spells" if isinstance(ability, abilities.Spell) else "Skills"
        category = ability_category_icon_key(book, ability)
        subject = {
            "skill_passive": "star",
            "skill_offense": "fist",
            "skill_support": "crown",
            "skill_defense": "shield",
            "skill_control": "chain",
            "skill_stealth": "dagger",
            "skill_truth": "eye",
            "skill_luck": "coin",
            "skill_martial_arts": "fist",
            "skill_drain": "skull",
            "skill_mobility": "arrow",
            "spell_arcane": "book",
            "spell_support": "wings",
            "spell_status": "chain",
            "spell_summon": "paw",
            "spell_shadow": "moon",
            "spell_fire": "flame",
            "spell_earth": "mountain",
            "spell_holy": "sun",
            "spell_transform": "person",
            "spell_ice": "crystal",
            "spell_heal": "cross",
            "spell_water": "wave",
            "spell_time": "clock",
            "spell_wind": "wind",
            "spell_illusion": "mask",
            "spell_poison": "potion",
            "spell_movement": "portal",
        }.get(category, "rune")
    subject = {
        "Adrenaline": "cross",
        "Bullionaire": "coin",
        "Conjure Blade": "sword",
        "Conjure Potion": "potion",
        "Conjure Elixir": "potion",
        "Conjure Humanoid": "person",
        "Conjure Monster": "paw",
        "Conjure Spirit": "moon",
        "Conjure Fiend": "skull",
        "Conjure Celestial": "wings",
        "Conjure Dragon": "dragon",
        "Plural Conjuration": "person",
    }.get(ability.name, subject)
    rank = {" ii": 2, " iii": 3, " iv": 4}.get(
        next((suffix for suffix in (" iii", " ii", " iv") if name.endswith(suffix)), ""), 1
    )
    if name[-1:].isdigit():
        rank = min(4, int(name[-1]))
    identity_suffix = key.rsplit("_", 1)[-1]
    if identity_suffix.isdigit():
        rank = min(4, int(identity_suffix))
    if ability.name.startswith("Magic Missile"):
        subject = "rune"
    delivery_kind = (
        "orb"
        if any(word in name for word in ("ball", "orb", "sphere"))
        else (
            "storm"
            if any(word in name for word in ("storm", "rain", "volley", "multi", "mass"))
            else (
                "beam"
                if any(word in name for word in ("bolt", "ray", "beam", "missile", "jet"))
                else "passive" if getattr(ability, "passive", False) else "single"
            )
        )
    )
    metadata = {
        "name": ability.name,
        "subject": subject,
        "rank": str(rank),
        "delivery": delivery_kind,
    }
    return metadata


@lru_cache(maxsize=1)
def painted_source() -> Image.Image:
    """Keep the generated painterly source image with the reproducible tool inputs."""
    with Image.open(PAINTED_MOTIFS) as image:
        return image.convert("RGBA")


def painted_image_svg(subject, x, y, width, height):
    """Reference a source cell without embedding repeated image data in the SVG."""
    source = painted_source()
    index = MOTIFS.index(subject)
    size = source.width // 6
    left, top = index % 6 * size, index // 6 * size
    return (
        f'<svg x="{x}" y="{y}" width="{width}" height="{height}" viewBox="{left} {top} {size} {size}" preserveAspectRatio="none">'
        f'<image href="painted_ability_motifs.png" width="{source.width}" height="{source.height}"/></svg>'
    )


def portrait_badges(rank):
    """Keep numbered tiers readable without any abbreviated ability names."""
    art = ""
    if rank > 1:
        art += '<path d="M47 3H61L59 20H49Z" fill="#21141c" stroke="#dfb35c" stroke-width="1"/>'
        art += lettering(str(rank), left=50, top=6)
    return art


def portrait_art(metadata):
    """Compose a dominant subject with a smaller painted identity accent."""
    variant = int(metadata["variant"])
    width = 18 + (variant % 6) * 2
    height = 18 + (variant // 6 % 6) * 2
    corner = variant // 36 % 4
    x = 0 if corner % 2 == 0 else 64 - width
    y = 0 if corner < 2 else 64 - height
    return [
        (metadata["subject"], 2, 2, 60, 60),
        (metadata["accent"], x, y, width, height),
    ]


@lru_cache(maxsize=None)
def painted_tile(subject, width, height):
    """Resample a single source icon once for each runtime atlas size."""
    source = painted_source()
    size = source.width // 6
    index = MOTIFS.index(subject)
    left, top = index % 6 * size, index // 6 * size
    return source.crop((left, top, left + size, top + size)).resize(
        (width, height), Image.Resampling.LANCZOS
    )


def raster_portrait(metadata):
    """Pack painted subjects and delivery variants with numbered tier badges."""
    image = Image.new("RGBA", (64, 64))
    for subject, x, y, width, height in portrait_art(metadata):
        image.alpha_composite(painted_tile(subject, width, height), (x, y))
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
        + portrait_badges(int(metadata["rank"]))
        + "</svg>"
    )
    badge = pygame.image.load(BytesIO(svg.encode()), "badge.svg")
    image.alpha_composite(Image.frombytes("RGBA", (64, 64), pygame.image.tobytes(badge, "RGBA")))
    return image


def render_all() -> tuple[str, dict[str, Any]]:
    """Return the editable painted-art layout and reviewable per-ability manifest."""
    inventory = ability_inventory()
    height = ((len(inventory) + COLUMNS - 1) // COLUMNS) * CELL
    groups = []
    manifest = {}
    variants = {}
    for index, (key, ability) in enumerate(inventory.items()):
        metadata = portrait_metadata(key, ability)
        # Stable catalog order assigns distinct painted compositions within each subject.
        subject = metadata["subject"]
        variant = variants.get(subject, 0)
        variants[subject] = variant + 1
        if variant >= len(MOTIFS) * 4:
            raise ValueError(f"Too many portraits for painted subject {subject}")
        metadata["variant"] = str(variant)
        metadata["accent"] = subject
        art = "".join(painted_image_svg(*layer) for layer in portrait_art(metadata))
        art += portrait_badges(int(metadata["rank"]))
        x, y = index % COLUMNS * CELL, index // COLUMNS * CELL
        groups.append(
            f'<g transform="translate({x} {y})"><title>{escape(ability.name)}</title>{art}</g>'
        )
        manifest[key] = {"x": x, "y": y, "w": CELL, "h": CELL, **metadata}
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{COLUMNS * CELL}" height="{height}" viewBox="0 0 {COLUMNS * CELL} {height}">'
        + "\n"
        + "\n".join(groups)
        + "\n</svg>\n"
    )
    return svg, manifest


def write_all(output: Path = OUTPUT) -> None:
    """Save editable SVG artwork, runtime PNG, and identity mapping together."""
    svg, manifest = render_all()
    output.mkdir(parents=True, exist_ok=True)
    VECTOR_SOURCE.parent.mkdir(parents=True, exist_ok=True)
    VECTOR_SOURCE.write_text(svg, encoding="utf-8")
    (output / "ability_portraits.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    height = ((len(manifest) + COLUMNS - 1) // COLUMNS) * CELL
    image = Image.new("RGBA", (COLUMNS * CELL, height))
    for metadata in manifest.values():
        image.alpha_composite(raster_portrait(metadata), (metadata["x"], metadata["y"]))
    image.quantize(colors=192, method=Image.Quantize.FASTOCTREE).save(
        output / "ability_portraits.png", optimize=True
    )
    write_category_atlas(output)
    print(f"Built {len(manifest)} distinct ability portraits in {output}")


CATEGORY_SUBJECTS = (
    "sword",
    "shield",
    "chain",
    "cross",
    "wings",
    "book",
    "mask",
    "skull",
    "fist",
    "eye",
    "coin",
    "rune",
    "flame",
    "crystal",
    "bolt",
    "wave",
    "mountain",
    "wind",
    "sun",
    "moon",
    "potion",
    "cross",
    "star",
    "trap",
    "mask",
    "portal",
    "clock",
    "totem",
    "paw",
    "sword",
    "book",
    "shield",
    "rune",
    "crown",
)


def category_atlas():
    """Retain the category frame contract while sharing painted ability materials."""
    image = Image.new("RGBA", (256, 160))
    for index, subject in enumerate(CATEGORY_SUBJECTS):
        image.alpha_composite(painted_tile(subject, 32, 32), (index % 8 * 32, index // 8 * 32))
    return image


def write_category_atlas(output):
    """Rebuild stat, promotion, and ability-category artwork in the same style."""
    category_atlas().save(output / "ability_icons.png", optimize=True)


if __name__ == "__main__":
    write_all()
