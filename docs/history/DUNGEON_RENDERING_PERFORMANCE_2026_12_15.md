# Dungeon Rendering Work — December 15, 2026

Baseline: merged commit `17db9f150a371784de45d764e18ae940f2debc3e` (2.2.2).
Implementation branch: `perf/dungeon-rendering-stalls`. No gameplay rules,
assets, action timing, animation pacing, or balance constants change.

## Observations And Implementation

A 20-frame cProfile sample at the floor-one entrance attributed about 142 ms
to repeated structure-overdraw `Surface.blits`, 42 ms to whole-world Jester
prewarming, and 44 ms to scene preparation. These are instrumented cumulative
costs, not independent end-to-end latency estimates. The authored world had
3,510 tiles and made 70,380 force-field prerequisite calls over those frames.

The structure renderer already caches opaque geometry but replays perspective
panels extending into the right HUD column to preserve full-surface rendering.
Both exploration and combat then paint an opaque HUD over that work. Their
call sites now request viewport clipping, including any one-pixel rounding gap
before the HUD. Raw facade callers retain the default full-surface behavior.
Nested special-tile clips intersect the caller clip, which is restored in a
`finally` block. The existing renderer still updates live effects and tile state.

Full-map force-field prewarming now runs during loading preparation, searches
only until it finds a sealed room, and yields after each body. Normal frames
retain lazy generation for visible fields if preparation was skipped or stopped.
This removes world-size-dependent frame work without storing stale quest state.

## Warm Scenery Measurements

All rows use the same authored camera `(5, 10, 1)`, facing east, three warmups
and 100 measured draws in separate processes using the project virtual
environment and dummy SDL video/audio drivers. Timing is wall-clock milliseconds.

| Resolution | Before median / p95 | After viewport clipping median / p95 | Median reduction |
| --- | ---: | ---: | ---: |
| 1024×768 | 13.13 / 15.52 | 6.69 / 11.91 | 49% |
| 1920×1080 | 25.92 / 36.86 | 6.63 / 9.22 | 74% |

The updated, deliberately unclipped control measured 13.99 / 15.67 ms at
1024×768 and 25.19 / 29.82 ms at 1920×1080. Removing the world scan alone does
not establish a consistent warm-frame median improvement here; the main measured
saving comes from skipping covered perspective overdraw. The scan regression
instead enforces bounded visible-scene work independent of offscreen population.

[Raw sample summaries](DUNGEON_RENDERING_PERFORMANCE_2026_12_15.json) retain maxima,
configuration and unprofiled controls. Maxima are noisy: the updated 1024 sample
still had a 21.43 ms outlier. These measurements isolate scenery work; they
exclude combat sprites, snapshot construction, HUD rendering, display flip,
remote streaming and input latency. They do not prove a universal 60-FPS target
or characterize every dungeon effect/cold transition. Verify real windowed and
fullscreen play, including resized views, doors, side fields and low health.

## Reproduction

Run from the checkout being measured:

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m tools.profile_dungeon_rendering --frames 100 --clip-to-viewport
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy ./.venv/bin/python -m tools.profile_dungeon_rendering --frames 100 --width 1920 --height 1080 --clip-to-viewport
```

For a baseline, extract `git archive 17db9f1` into an empty temporary directory,
copy `tools/profile_dungeon_rendering.py` into its `tools/` directory, and run
there with the original project's absolute virtual-environment Python path.
Omit `--clip-to-viewport` for the older renderer. The tool intentionally omits
the new keyword on that path, so the same measurement script runs on both trees.
Use `--position X Y Z` and `--facing` for other authored cameras. Collect
`--profile /tmp/dungeon.prof` in a separate run and inspect it with `pstats`;
profiled timings should not be compared directly with unprofiled samples.

Focused validation:

```bash
./.venv/bin/python -m pytest tests/ui_pygame/test_dungeon_manager.py tests/ui_pygame/test_dungeon_renderer_smoke.py tests/ui_pygame/test_combat_manager.py tests/ui_pygame/test_display_scaling.py tests/ui_pygame/test_dungeon_hud.py tests/ui_pygame/test_dungeon_geometry.py -q --tb=short
./.venv/bin/python -m pytest tests/test_development_tools.py -q --tb=short
./.venv/bin/python -m ruff check src
```

Tests assert pixel/work invariants rather than hardware-dependent timing limits.
The existing `tools/profile_cold_frames.py` now uses viewport clipping for its
exploration/combat draws, matching the managers' production path.

The six-file UI validation run passed 305 tests. The later nested side-clip
regression passed separately, and all three development-tool tests passed:
309 distinct focused tests in total. Source-wide Ruff, changed-file Black/isort,
the existing 22-file strict mypy baseline, and whitespace checks also passed.
Manual display/input checks remain in the
[current playtest queue](../playtest/CURRENT.md#version-223-dungeon-rendering-follow-up).
