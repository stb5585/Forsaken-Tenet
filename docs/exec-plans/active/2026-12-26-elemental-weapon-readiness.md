# Execution plan: Elemental weapon readiness

Status: Review-ready implementation and matched route verification; hosted CI and the full local coverage run are tracked in the pull request.

## Scope

Start from merged PR #161 master `f620cb2816ad3e24365545fa50033351e438f573`.
The user directed separating base weapon damage from elemental damage rather
than requiring weapon swaps to overcome same-element immunity. Allocate
75%/25% of the existing damage budget, preserve hit and gear identities, and
use the same resistance formula in verification scoring. No XP, promotion,
quest, route, or boss-script changes.

## Milestones

- [x] Reproduce the earlier Sandworm/Earth Myrmidon stops and distinguish
  runtime immunity from a separate accumulated curse.
- [x] Implement mixed weapon resistance, inspection, export, policy and
  save/load regressions.
- [x] Compare earned routes and rested diagnostic replays; record limitations.
- [x] Complete focused/regression, static and runtime validation and prepare the PR.
- [ ] Record full source-coverage and hosted CI completion; do not interpret pending runs as passes.

## Remaining progression work

Polydipsia is a separate persistent-affliction risk; verify real curse
removal and readiness before considering any runtime change. Antlion control
and Shadow Serpent cure loops remain separate targets. Expand race/seed
screens after evaluating the impact of the global weapon change.

## Evidence

The matched Human controls improved from 2/32 to 5/32 ending receipts,
retaining both prior Wizard successes. All six former Earth-related weapon
timeouts are absent; one route still fails at Earth Myrmidon due to an
independently traced Polydipsia lethal tick and two now lose to Brain Gorger. All 32 routes and four repeated diverse race anchors
have zero invalid intents. The two non-Human anchor failures and both
Human anchor endings remain unchanged. See the
[campaign report](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#elemental-weapon-mitigation-pr-161-follow-up)
for exact endpoints and compact CSV receipts.

Local focused weapon, item, shop, readiness, resource and popup regressions
passed, including an equipped-item serialization round trip. Catalog
exports were regenerated and their exact-content test passed. All 23
runtime smoke scenarios and the 41-scenario extended gameplay profile
passed. Source formatting, import order, Ruff, dependency, context, asset,
taxonomy, strict type baseline and contact-fit gates passed.

The full source-coverage command was started on the final code and regenerated
catalogs. An earlier concurrently started suite loaded the exporter before the
enemy-equipment header correction; its stale-catalog assertion is superseded
by the fresh exact-content regression and the final suite. Source-coverage
completion and hosted CI remain review gates, not assumed passes. No new art
files were needed.
