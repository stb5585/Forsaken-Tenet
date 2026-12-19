# Execution plan: runtime PNG asset optimization

Status: Review-ready — owner visual acceptance pending

## Goal and scope

- Owner requested the asset optimization following PR #103. Apply the existing
  desktop exporter bounds to the checked-in runtime PNGs, after a complete
  inventory, recoverable source archive, and render/build review.
- Preserve file names, mapping IDs, full canvas, aspect-fit, transparency,
  Vesperion's special bound, gameplay behavior, save compatibility and budget.
- Move the optional dungeon regeneration inputs outside the shipped tree;
  do not regenerate the approved tile outputs or remove owner-local source art.
- Exclude lossless WebP, Git LFS, new art, budget inflation and gameplay changes.
- Source revision: `ffacd01982930ee29c6bc2a10cd744279aa77154` (PR #103).
  See [sample study](../../history/ASSET_OPTIMIZATION_SAMPLE_2026_12_18.md),
  [asset provenance](../../ASSET_PROVENANCE.md#runtime-png-export),
  [export tool](../../../tools/measure_runtime_art.py), and
  [dungeon art](../../DUNGEON_TILE_ART.md).

## Measured full-corpus export

| Category | PNGs | Resized | Original bytes | Export bytes | Saved bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Item artwork | 322 | 255 | 114,858,329 | 71,851,002 | 43,007,327 |
| Enemy combat sprites | 141 | 9 | 46,401,383 | 37,431,921 | 8,969,462 |
| Player dialogue | 70 | 70 | 44,533,038 | 28,778,458 | 15,754,580 |
| **Total targeted** | **533** | **334** | **205,792,750** | **138,061,381** | **67,731,369** |

The entire runtime budget tree retains all 783 counted files and decreases
from 295,455,231 (281.77 MiB) to 227,723,862 bytes (217.17 MiB). This is a
22.9% reduction and leaves 67,734,467 bytes of headroom without changing
the 295,458,329-byte limit. The 199 in-bound PNGs are byte-identical.
The previous extrapolated 74.09 MiB estimate was not a corpus measurement:
the actual saved quantity is 64.59 MiB. No candidate grew.

The [manifest](../../assets/runtime-art-export-2026-12-18.json) includes
every targeted path and source/runtime SHA-256, size, dimensions and original
Git blob ID. Original source blobs were verified against the source revision;
all 334 changed originals were copied into a non-runtime ignored archive
and hash-verified before replacement. Recover them from the immutable source
revision with the command in [asset provenance](../../ASSET_PROVENANCE.md#runtime-png-export)
rather than embedding another full source-quality copy in each checkout.
There was no history rewrite. Optional atlas files were not tracked in the
base revision; local owners must relocate them before regeneration.

## Milestones

- [x] Measure the complete source corpus, preserve and verify originals.
- [x] Export runtime PNGs with the existing bounds and unchanged filenames;
  retain unchanged assets and maps.
- [x] Relocate the optional source path and add migration guards, package
  exclusions, inventory and bound regression tests.
- [x] Verify decoded RGBA, Pygame resource loading, representative screenshots,
  source regression suite and frozen build.
- [ ] Owner accepts interactive native-resolution visual quality and GitHub CI.

## Verification

Environment: Python 3.12.16, project `.venv` installed with
`constraints.txt`, Pillow 12.2.0, Pygame 2.6.1 / SDL 2.28.4. Original
comparison worktree detached at PR #103 merge; candidate worktree is the
feature branch.

- `./.venv/bin/python -m tools.measure_runtime_art --output-dir tmp/runtime-art-study`:
  533 inventoried, 334 resized. Every staged candidate's decoded RGBA matches
  the expected aspect-fit pixels. All originals matched Git blob IDs, and all
  533 PNGs loaded in SDL with identical RGBA to the candidate Pillow decode.
  Resizing is not pixel-lossless relative to source.
- `./.venv/bin/python tools/check_asset_budget.py`: pass, 783 files,
  227,723,862 bytes, no oversized files.
- `./.venv/bin/python -m tools.runtime_session --scenario <scene> --output-dir <fresh-dir>`:
  both source and candidate passed story, dungeon, combat, character at seed 42;
  scripted 1920 × 1080 variants inserted a resize/width assertion before the
  original story, combat and character sequences and also passed on both trees.
- Reviewed the [1080p dialogue/equipment comparison](../../assets/review-sheets/runtime-art-replay-2026-12-18.jpg)
  and [all nine resized enemy sprite comparisons](../../assets/review-sheets/runtime-art-enemies-2026-12-18.jpg).
  No apparent framing/alpha failures in these representative snapshots; source
  portrait has slightly more fine detail when enlarged. Enemy reviews show
  identical manager fit and center crops, not combat event acceptance.
- Focused regression suite for distribution, item/enemy/dialogue managers,
  story, combat, dungeon rendering, shop, budget and new export/source tools:
  293 passed. Added the committed-size bound test and reran export tests (2 passed).
- `./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term-missing:skip-covered --cov-report=xml --cov-fail-under=80 -o faulthandler_timeout=45`:
  **4,135 passed**, **84.79% coverage**. Dummy SDL and disposable user-data
  directories were used.
- `./.venv/bin/python -m black --check src tests tools game_pygame.py`,
  `./.venv/bin/python -m isort --check-only src tests tools game_pygame.py`,
  `./.venv/bin/python -m ruff check src`,
  `./.venv/bin/python tools/check_agent_context.py`, and
  `./.venv/bin/python tools/check_dependencies.py`: passed.
- `./.venv/bin/python tools/build_distribution.py --clean` and frozen
  `forsaken-tenet --smoke-test` from a clean working location with dummy SDL
  and isolated data: passed. No source-directory files in the frozen artifact.
  Packaging already applied these bounds before this change; do not count the
  checkout byte reduction again as a measured distribution improvement.
- `./.venv/bin/python -m tools.repo_health --output-dir tmp/repo-health-assets`:
  and `./.venv/bin/python -m tools.repo_health --output-dir tmp/repo-health-assets-final`:
  0 errors, 3 advisories on both scans. Two refer to existing gameplay TODOs;
  one refers to the intentionally documented legacy local atlas path.
- Strict mypy baseline from Game CI: passed (25 source files).

## Handoff

The [playtest queue](../../playtest/CURRENT.md#runtime-png-export-acceptance)
records interactive quality checks including 4K fullscreen, item detail,
dialogue appearance and War Turtle/Vesperion/polymorph behavior. The screenshot
replays and contact sheet are not hardware acceptance, and no live frame-rate
or GPU/RAM claim is made. Additional format conversion requires a separate
Pygame loading/alpha and visual gate. Owner review and merge remain required.
