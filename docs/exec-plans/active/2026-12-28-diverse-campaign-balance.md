# Diverse campaign balance after PR 168

Status: Measured against merged PR 168 (`b7c96958`). Hands-on
acceptance is queued.

## Goal and scope

Measure which race/class paths finish, where they stall, and which
encounters may offer too little pressure. The ordinary ending and its
save round-trip are the campaign completion criteria. The broader
matrix measures earned play, elapsed actor opportunities, recovery,
travel, and first blockers.

- Reproduce the 26 canonical diverse cases on the PR 167 merge and on
  the PR 168 merge with the same tactics.
- Compare the merged control with scoped and stacked PR 168 studies
  on all 26 cases. Extend race matching to all legal pairs on each
  class path's same seed, itinerary and preparation.
- Record slow wins alongside losses. Flag a possible low-pressure
  late boss when a character wins below the lower turn target, keeps
  at least 75% HP, and uses no consumables. Treat repetition across
  late bosses or seeds as the stronger signal.
- Recheck selected outliers on another seed. Within-class comparisons
  hold the itinerary fixed. Class comparisons retain each route's
  existing seed and preparation and are triage for further play.

The [combat gates](../../COMBAT_BALANCE_DESIGN_GATES.md) provide the
duration targets. This audit changes the analysis tools and evidence.

## Milestones

- [x] Verify baseline equivalence and all campaign receipts.
- [x] Compare the full legal grid and sample an independent seed.
- [x] Record easier and harder combinations, limitations and playtest targets.

## Reproduction

Use the project virtual environment, dummy SDL and a fresh user-data
directory. Run the same control on the PR 167 and PR 168 merge revisions
with `--cohort diverse`.

```bash
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
export FORSAKEN_TENET_DATA_DIR="$(mktemp -d)"
./.venv/bin/python -m tools.campaign_diversity --cohort diverse \
  --control --counterplay --pacing --study windows --study death-protection \
  --workers 4 --output-dir tmp/diverse-control
```

For the scoped PR 168 comparison, add `--study ordinary-pressure
--study guard --study wizard-dragon-pressure`. For the stacked
comparison, add `--study ordinary-pressure --study late-pressure
--study golem-readiness --study church-return --study wizard-archvile
--study sorcerer-attrition` to the control instead. Templar and Wizard
are the paths whose studies differ between these two candidates.

Repeat the control and scoped comparison with `--cohort race-grid
--linked-only`. The grid preserves the first 26 case IDs and adds the
other legal races for each class. The Templar and Wizard subset repeats
the stacked comparison with case IDs 6, 10, 24, 25, 49, 50, 60, 61 and
62. Repeat the scoped comparison on seed 314159 with case IDs 0, 1, 3,
5, 9, 10, 14, 15, 16, 23, 25, 26, 30, 39, 46, 59, 61, 77 and 79.
The selected paths cover previously fast bosses and difficult starts or
finishes, with several same-class race pairs.

Use `--export-dir` on each completed run to validate its identities and
produce route, milestone and pacing CSVs. All projected totals use
linked encounters. The 26-case control runs also retain matched copied
diagnostics.

The main grid's Human and Half Elf Thaumaturgist cases (57 and 58)
and the holdout Gnome case (59) stop at the Nightmare Fuel dispatch
error. Retain the original error files. Export the verified rows
with those case IDs excluded and keep each error in the comparative
CSV. For the diagnostic rerun only, move the existing Nightmare Fuel
object from the learner's `Spells` map to `Skills` after each earned
build update, with the rest of the route and policy unchanged. The
[audit results](../../CAMPAIGN_PROGRESSION_VERIFICATION.md#diverse-campaign-balance-audit-after-pr-168)
record those outcomes separately.

For the optional detour check, take scoped grid cases 5, 46, 47 and
48 and set only their itinerary pacing to `patrols-cockatrice`.
Their original seed, class, race, instance profile and preparation
remain identical. These four outcomes are in the diagnostic CSV.

## Validation

- The canonical exporter validated the four complete 26-case runs.
  The grid validated 104 linked records per policy, with two explicit
  execution errors per policy. The stacked subset validated nine.
  The holdout validated 18 linked records with one explicit error.
  Successful endings all have save round-trip receipts.
- Linked-only mode reproduced the complete linked evidence on all 26
  overlapping canonical cases in both control and scoped modes.
- `./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term-missing:skip-covered --cov-report=xml --cov-fail-under=80 -o faulthandler_timeout=45`
  passed 4,996 tests with 85.85% coverage. The three focused campaign
  suites passed 81 tests.
- `./.venv/bin/python -m tools.runtime_session --scenario behemoth-meteor --output-dir <new-directory>`
  passed on the merge revision.
- `./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir <new-directory>`
  passed all 42 cases on the audit tooling commit.
