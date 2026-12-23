# Asset cache measurements — December 23, 2026

Audit phase 10 baseline: merged PR #129, master
`b9bc37fc9207bf4ceecc9727dcea6c20a266d52a`.
The checkout's equivalent source tree is
`da7c200859f789f28e52f8d56c12529ef96128f6`.

## Workload and limits

Run from the checkout, using the pinned environment:

```bash
PYGAME_HIDE_SUPPORT_PROMPT=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
FORSAKEN_TENET_DATA_DIR="$(mktemp -d)" \
./.venv/bin/python -m tools.profile_asset_caches
```

For a historical checkout, copy only the profiler script to that checkout's
`tools/` directory. The profiler uses actual title and dungeon-overlay drawing,
three ordinary display sizes followed by 12 sequential resize samples and a
return to the original size. It exercises real asset managers: 32 enemy and
32 item keys at three synthetic render sizes, the 19 companion art keys at
four sizes, 32 enemy tokens, the authored ability-icon catalog at three sizes,
and all 70 player portrait variants. The subsequent enemy/item catalog sweep
is a long-session stress workload, not an ordinary single play session.
It includes both original and scaled surfaces where stated, and measures
retained pixel buffers (pitch times height) at stage boundaries, **not** RSS,
peak allocation, GPU residency, input delay, or display-flip latency.
Headless timing is descriptive only, not a CI performance threshold.

## Measured retention (MiB, 1 MiB = 1,048,576 bytes)

| Cache / workload | Before | After | Policy |
| --- | ---: | ---: | --- |
| Title after resize then return | 58.35 | 2.53 | Active viewport only |
| Vignette and divider after resize then return | 45.53 | 1.97 | Active viewport only |
| Enemy decoded art, 141-key sweep | 145.85 | 47.79 | 48 MiB LRU |
| Item decoded art, 334-key sweep (322 unique cached keys before) | 197.49 | 31.82 | 32 MiB LRU |
| Companion scaled art | 24.21 | 15.85 | 16 MiB LRU |
| Ability scaled icons (758 keys) | 21.47 | 16.00 | 16 MiB LRU |
| Base portrait crops | 40.23 | 15.52 | 16 MiB LRU |
| Composed portraits | 40.23 | 15.52 | 16 MiB LRU |
| Portrait sheet atlases | 42.00 | 42.00 | Unchanged, finite authored sheets |
| Enemy token framed and scaled | 1.12 / 1.15 | 1.12 / 1.15 | Unchanged |

The typical 32-key enemy/item decoded working sets were unchanged at 34.00
and 19.42 MiB respectively, with zero base-cache evictions during that sample.
The full catalog sweeps evicted 127 enemy and 278 item entries; the recent
eight-key return was approximately 0.01 ms in both runs. The existing 24 MiB
scaled enemy and item caches are unchanged. Companion decoded art remained
19 MiB, the finite set of 19 assets; ability base icons remained 11.45 MiB.
These are independent sampled retention figures, not a simultaneous memory
saving estimate.

The active-viewport policy trades old-size reuse for bounded retention: when
returning to 1024×768, title first draw was 0.46 → 10.86 ms and vignette first
draw 1.36 → 3.25 ms in these samples. Repeat draws were 0.50 → 0.52 ms and
1.32 → 1.07 ms respectively. Eviction of old decoded/derived art likewise
requires recomposition or decode on a cold revisit. The retained-byte caps
do not constrain an individually oversized transient returned surface or
surfaces still referenced elsewhere. Cache keys, aspect fit, contrast,
transparency, crop geometry, overlay order and fallbacks are unchanged.

The token sample is small relative to these buffers; no new token budgets
are justified by this evidence. Other caches (sound, town assets, special
scenery and pre-existing projection/storage budgets) are not exhaustively
profiled here. No speculative runtime changes to those systems.

## Behavioral acceptance

Regression tests exercise same-size reuse, resize/return pixel equality,
budget-driven eviction, reload identity, alpha/contrast and aspect preservation,
promotion/variant composition, independent scaled/base lifetimes and cache
clearing. The headless application and dungeon scenarios use seed 42.
Native display resizing and prolonged gameplay memory/latency still require
the [manual playtest follow-up](../playtest/CURRENT.md).
