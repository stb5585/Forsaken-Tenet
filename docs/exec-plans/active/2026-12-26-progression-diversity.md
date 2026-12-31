# Execution plan: Templar, Sorcerer and diverse progression

Status: Implementation, matched cohorts, and local validation complete.

## Goal and scope

- Start at PR #160 merge, master `1fe310ce4e96ee19746f1341bad63f180a2125b0`.
- Preserve the original 88 Human route definitions and compact receipts;
  re-run the 32 corresponding Templar/Wizard identities as a targeted cohort.
- Introduce a separate deterministic screen covering all 24 authored final
  class paths, all seven races, two previously unused seeds and two matching
  Human race controls. Do not replace existing evidence or bypass the actual
  base-class and first-promotion racial gates.
- Use the existing engine and earned resource ledger. Distinguish prospective
  preparation heuristics from production combat balance. Keep XP, promotions,
  optional instances, Golem keys, Funhouse tokens and boss phases untouched.

## Milestones

- [x] Inspect the prior 32 Templar/Wizard receipts and failure replays.
- [x] Add legal diverse case definitions, identity checks and strict exports.
- [x] Implement a scoped post-Nightmare readiness candidate and bounded
  Warforged repair, with regression tests.
- [x] Complete targeted, diverse and matched production control receipts.
  Extend the two initial control cases to all 32 after the sensitivity
  regressed a previously successful Wizard.
- [x] Record local CI, exports, limitations, and prepare branch for review.

## Decisions

An initial tactics-only sensitivity (interrupted before either complete
cohort) used a defense-adjusted action score, Smite weapon/Holy rider,
multi-missile value, earlier Sorcerer potion timing and conditional Templar
Relic Aegis. It let three prior Templar timeouts pass Domingo but those
routes then lost to Basilisk. Several Clerics still failed Warforged even
with rested copies. The old Warforged had an unlimited 25%-per-pulse
armoured repair once below 10% HP; bound it to two repair pulses per
encounter, retaining the armor window and exposing remaining pulses.
The traces also identify one permanent Silence application followed by
weapon-only actions. The Warforged-specific spell now has three owner
status ticks and one attempted use; ordinary Silence elsewhere is unchanged.

A second, incomplete sensitivity forcing shields on both Cleric and Templar
showed earlier Cleric failures. Do not force Cleric to abandon a legal caster
loadout: the final candidate prefers a class-legal shield/one-handed weapon
pair in actual post-Nightmare town visits only for promoted Templar. Both
classes can purchase one missing earned Silence cure within the remaining
budget. The previous two exploratory sweeps were interrupted, not reported
as complete cohorts.
Sorcerer uses at most half remaining gold for up to five health pools and two
mana pools; this policy stops at promotion. No modifications to core
inventory, progression, or damage formulas. The independent control uses
the new production encounter with PR 160 preparation, not the old encounter.

## Verification

All 32 targeted preparation cases, 32 production-only matched controls,
and 26 diverse cases have complete strict exports with zero invalid intents.
An additional initial two-case production check is a repeated subset of the
32, not additional distinct cases. The targeted experimental preparation
regresses one of two previously successful Wizards; retain it as opt-in.
Production-only retains both endings and raises Templar attainment 7/16 to
12/16. The diverse screen has 15 endings, all with epilogue save/load, and
22 final-class attainments. Its initial transformed Druid route exposed two
harness defects (promotion lookup and town equipment); both are now tested
and the affected same-seed case replayed successfully through the ending.

Reproduce from the repository root (each output directory must be new):

```sh
python -m tools.campaign_diversity --cohort targeted --workers 6 --output-dir tmp/progression-targeted
python -m tools.campaign_diversity --cohort targeted --control --workers 6 --output-dir tmp/progression-control
python -m tools.campaign_diversity --cohort diverse --workers 6 --output-dir tmp/progression-diverse
python -m tools.campaign_diversity --cohort diverse --output-dir tmp/progression-diverse --export-dir reports/campaign_progression --prefix 2026-12-26-progression-diverse
```

For the targeted exports use the corresponding cohort, directory,
`--control` for production-only, distinct prefix, and
`--baseline reports/campaign_progression/2026-12-26-finale-readiness-routes.csv`.
Full route and benchmark results are in
[the verification owner guide](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#templar-sorcerer-and-diverse-classrace-progression-pr-160-follow-up).

Manual acceptance still includes checking Warforged's
repair label, visible armored stance and release, and experimenting with
shield-focused and school-diverse progression rather than treating one
heuristic as the optimal player build.

## Local CI and exports

- Full workflow-equivalent coverage suite: 4,947 passed, 85.78% source
  coverage (80% gate), 22m42s during concurrent campaign runs. This run
  began before the two final transformed-form harness corrections; all
  production code was already final. The later harness-only changes were
  exercised by targeted suites: 177 passed after the first correction,
  37 passed after both corrections (all seven diversity and 30 readiness
  tests), and 45 passed for final documentation/drift and diversity checks.
  The 7 diversity tests include the two newly added form regressions.
  No claim of a second full-suite rerun on the final harness.
- All 23 Game CI runtime scenario replays passed; extended gameplay profile
  passed 41/41.
- Context and dependency guards, Black, isort, Ruff, asset budget, complete
  ability taxonomy, deterministic contact check, strict typing baseline
  (31 source files), compileall and diff whitespace checks passed.
- Regenerated the game spreadsheet exports; no tracked catalog or visual
  asset differences. The package-change gate does not require a frozen
  build for this slice. The compact CSV receipts are newly generated;
  historical 88-route exports were retained and not rewritten.
- Hosted checks are independent of the local run and must be observed on the
  pull request. Manual Pygame Warforged and class/race playtests remain open.
