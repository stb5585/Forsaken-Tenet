# Runtime asset optimization sample — 2026-12-18

Status: **Measured exploration; no runtime assets changed.**

Base: `37ee19a6b604870019bcab3db7968759e3ec5341` (PR #102 merge).
A clean CI audit reported 295,455,231 bytes of 295,458,329 allowed
(3,098 bytes headroom). Three PNG groups account for 205,792,750
bytes (196.26 MiB). The asset scanner counts the working runtime tree,
so local archives under it can distort local measurements.

## Method

The complete tracked asset tree was inventoried through GitHub. For each of
the three target PNG groups, files were sorted by original byte size, divided
into eight equal-count strata (integer partition boundaries), and the middle
file of each stratum was selected. All 24 retrieved files were verified against
their Git blob SHA and exact byte length before processing. This sampled
9.88 MiB across 24 of 533 PNGs. The external audit host used Pillow
13.0.0; it was not a repository virtual environment. Tests of candidate
encoding ran on temporary copies only.

- PNG: encode original RGBA with `optimize=True`, retaining original if smaller.
- WebP: original RGBA, `lossless=True, quality=100, method=6, exact=True`.
- Runtime PNG: aspect-fit with LANCZOS to the existing bounds in
  [export_runtime_art.py](../../tools/export_runtime_art.py), then optimize.
  Images already within bounds are not enlarged and retain the smaller PNG.
- Runtime WebP: same aspect-fit, then lossless WebP.
- The original-size lossless encodes and scaled WebP encodes were decoded and
  their RGBA bytes compared to the corresponding input or resized pixels.
  All comparisons passed. Resizing is not lossless relative to the original.

The existing bounds are item artwork 640 × 512, enemy combat sprites
768 × 900 and player dialogue 512 × 840. The exporter's Vesperion exception
(1024 × 1280) remains required; Vesperion was not among the selected files.
These are packaging bounds, not newly verified maximum in-game display sizes.

## Results

| Encoding | Measured sample size (MiB) | Measured sample saved (MiB) | Estimated full three-group savings (MiB) | Estimated total asset tree (MiB) |
| --- | ---: | ---: | ---: | ---: |
| Original PNG | 9.88 | 0.00 | 0.00 | 281.77 |
| Optimized PNG | 9.82 | 0.05 | 1.58 | 280.19 |
| Lossless WebP | 6.63 | 3.25 | 65.20 | 216.57 |
| Runtime-sized PNG | 6.49 | 3.39 | 74.09 | 207.68 |
| Runtime-sized lossless WebP | 4.43 | 5.45 | 113.11 | 168.65 |

Extrapolation multiplies each stratum's total original bytes by the sampled
file's candidate/original ratio, then sums the strata. The whole-tree estimate
leaves every nontarget asset unchanged. These are planning estimates, not exact
whole-corpus measurements or confidence intervals; file dimensions and image
complexity vary. Measure every actual candidate before adopting a new budget
or replacing artwork.

| Group | PNG count | Current size (MiB) | Estimated savings runtime PNG (MiB) | Estimated savings runtime WebP (MiB) |
| --- | ---: | ---: | ---: | ---: |
| `item_art` | 322 | 109.54 | 48.31 | 68.10 |
| `enemy_combat_sprites` | 141 | 44.25 | 10.75 | 21.32 |
| `player_dialogue` | 70 | 42.47 | 15.03 | 23.69 |

## Sample evidence

All sizes below are bytes. Paths are relative to the runtime asset root on the
specified revision. Strata are zero-indexed, sorted by byte size; the stratum
total is the denominator's weighting input.

| File | Stratum | Stratum bytes | Original dimensions | Runtime dimensions | Original | PNG | WebP | Runtime PNG | Runtime WebP |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `item_art/helmets/cloth/circlet.png` | 0 | 4170456 | 512 × 512 | 512 × 512 | 107597 | 107302 | 68784 | 107302 | 68784 |
| `item_art/weapons/hammers_clubs/war_hammer.png` | 1 | 7658552 | 423 × 768 | 282 × 512 | 190733 | 188686 | 118014 | 88398 | 55606 |
| `item_art/consumables/toxins/neurotoxin.png` | 2 | 10064037 | 286 × 768 | 191 × 512 | 250106 | 250106 | 190196 | 121508 | 95620 |
| `item_art/weapons/ninja_blades/tanto.png` | 3 | 12953379 | 440 × 768 | 293 × 512 | 318374 | 314884 | 194914 | 148908 | 92960 |
| `item_art/keys/brass_key.png` | 4 | 14720699 | 478 × 768 | 319 × 512 | 365503 | 362426 | 245776 | 163300 | 110878 |
| `item_art/offhand/tomes/vedas.png` | 5 | 17647070 | 512 × 513 | 511 × 512 | 446140 | 439745 | 291148 | 430189 | 284286 |
| `item_art/consumables/potions/stats/hp_potion.png` | 6 | 20426895 | 405 × 768 | 270 × 512 | 510041 | 507010 | 339236 | 235145 | 159282 |
| `item_art/consumables/potions/stats/strength_potion.png` | 7 | 27217241 | 495 × 768 | 330 × 512 | 597834 | 591228 | 407190 | 275348 | 194010 |
| `enemy_combat_sprites/water_elemental.png` | 0 | 508345 | 384 × 384 | 384 × 384 | 31094 | 31094 | 14234 | 31094 | 14234 |
| `enemy_combat_sprites/flame_wisp.png` | 1 | 3287788 | 512 × 512 | 512 × 512 | 202725 | 201084 | 167418 | 201084 | 167418 |
| `enemy_combat_sprites/nightmare.png` | 2 | 3988036 | 512 × 512 | 512 × 512 | 235992 | 234756 | 169194 | 234756 | 169194 |
| `enemy_combat_sprites/harpy.png` | 3 | 4490009 | 512 × 512 | 512 × 512 | 248913 | 246293 | 167886 | 246293 | 167886 |
| `enemy_combat_sprites/naga.png` | 4 | 4805840 | 512 × 512 | 512 × 512 | 265795 | 263588 | 179800 | 263588 | 179800 |
| `enemy_combat_sprites/cockatrice.png` | 5 | 4923783 | 512 × 512 | 512 × 512 | 288285 | 285903 | 193232 | 285903 | 193232 |
| `enemy_combat_sprites/hydra.png` | 6 | 5535697 | 512 × 512 | 512 × 512 | 306618 | 304416 | 206928 | 304416 | 206928 |
| `enemy_combat_sprites/polymorph_bunny.png` | 7 | 18861885 | 1254 × 1254 | 768 × 768 | 895194 | 875925 | 556050 | 370255 | 233614 |
| `player_dialogue/human_female_1.png` | 0 | 4127608 | 512 × 1068 | 403 × 840 | 525384 | 525384 | 351630 | 341027 | 231964 |
| `player_dialogue/half_orc_female_4.png` | 1 | 4963844 | 512 × 1068 | 403 × 840 | 554024 | 554024 | 369582 | 357248 | 242136 |
| `player_dialogue/half_elf_male_3.png` | 2 | 5276048 | 512 × 1068 | 403 × 840 | 585822 | 585822 | 392298 | 378715 | 258176 |
| `player_dialogue/gnome_female_5.png` | 3 | 5529940 | 512 × 1068 | 403 × 840 | 614327 | 614327 | 432734 | 399836 | 285472 |
| `player_dialogue/gnome_female_4.png` | 4 | 5098037 | 512 × 1068 | 403 × 840 | 635737 | 635737 | 423954 | 412467 | 277578 |
| `player_dialogue/elf_male_5.png` | 5 | 6013453 | 512 × 1068 | 403 × 840 | 671707 | 671707 | 452312 | 431266 | 294578 |
| `player_dialogue/half_giant_female_2.png` | 6 | 6339807 | 512 × 1068 | 403 × 840 | 703979 | 703979 | 470714 | 452828 | 305212 |
| `player_dialogue/dwarf_male_1.png` | 7 | 7184301 | 512 × 1068 | 403 × 840 | 803963 | 803963 | 544704 | 519203 | 356960 |

## Recommended implementation boundary

1. Run a complete read-only export inventory using the existing display bounds,
   retaining manifests and original artwork. Confirm all render consumers,
   including high-resolution displays and the Vesperion exception.
2. Preserve source originals in a separately managed, recoverable art archive.
   Export runtime-sized PNGs first. Compare screenshots and alpha handling;
   verify manifests, asset completeness, scene replays, packaging and the audit.
3. Consider lossless WebP in a separate experiment: managers and tooling still
   assume PNG paths and extensions. Verify Pygame/SDL_image loading, alpha,
   package support, cold loads and visual acceptance before changing formats.
4. Do not raise the asset budget merely to hide the current advisory. Distinguish
   ignored local source/archive material from runtime assets; the owner approved
   future relocation of optional organic atlas sources outside the runtime tree.
   Keep the existing atlas regeneration path/reference intact pending that
   separate change.

No game, CI, budget, source assets or gameplay implementation was changed by
this measurement. No Pygame replay, freeze/build, or in-game visual acceptance
was performed; the observations measure encoded bytes and decoded RGBA equality,
not runtime frame rate or visual fidelity after resizing.
