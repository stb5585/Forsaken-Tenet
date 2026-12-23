# Execution plan: Asset cache profiling and behavioral regressions

Status: Review-ready

- Audit phase 10, following PR #129, starting remote revision
  `b9bc37fc9207bf4ceecc9727dcea6c20a266d52a`.
- Preserve gameplay, assets, cache identities while retained and existing display
  semantics. No agentic-driver work or speculative performance changes.
- [x] Measure current viewport and art catalog retention with a repeatable tool.
- [x] Limit viewport-specific history and measured decoded/derived art caches.
- [x] Add behavioral tests for eviction, regeneration, resize, and pixels.
- [x] Record measured retention and cold-revisit costs in the
  [evidence report](../../history/ASSET_CACHE_AUDIT_2026_12_23.md).
- Manual checks remain in the [playtest queue](../../playtest/CURRENT.md).

This is the final slice of the approved ten-item technical-debt audit, not a
claim that all technical debt or hardware performance work has been eliminated.
