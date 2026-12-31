# Execution plan: Full campaign readiness and Cambion progression

Status: In review preparation. Base: PR 154 merge
`26a10824164d71a1399f0241297b349d9a0c5012`.

- [x] Execute all 88 original routes; distinguish route, actual promotion,
  terminal encounter, resources, and final settlement.
- [x] Run matched earned class-readiness policy and explicitly staged Wizard
  affinity probes without modifying progression gates.
- [x] Implement approved one-family Chalice reward, cancellation and save/load.
- [x] Correct Nimue synchronous settlement presentation and Cambion navigation.
- [x] Capture earned clues/terminal/optional boss failure evidence and implement
  a guardable Merzhin response window.
- [x] Confirm Merzhin and optional return/settlement in two matched earned routes.
- [ ] Confirm all CI workflows on the final commit and manual acceptance.

Owner evidence and limitations:
[full campaign verification](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#full-88-route-readiness-and-optional-cambion-progression-post-pr-154).

Next priorities: Nightmare class-specific readiness; upstream HP/MP depletion
in the War Turtle/Behemoth/Basilisk segments; real Wizard affinity progression;
optional key budget on seed-42 routes. No level, XP or promotion curve change.

## Local validation

All 23 CI runtime scenarios, all 41 extended gameplay cases, the frozen
onedir startup smoke test, 1,197 focused regression tests, and the two
additional real-spring/earned-reserve fixtures passed locally.
Repository-wide Black/isort, Ruff, agent context, runtime dependency
inventory, asset budget, taxonomy, deterministic contact fit, strict
mypy (31 files), compileall and spreadsheet export passed. The coverage
suite was started before the final Merzhin and additional fixture changes;
its result cannot be treated as a full final-tree coverage certification.
GitHub CI must validate the final commit with the unchanged 80% gate.

### PR #155 CI follow-up

The initial hosted Game CI run (51867270400) completed 4,887 tests
successfully and reached 85.71% source coverage, but failed the existing
battle-engine composition contract: the Chalice scope wrapper introduced
an extra private mixin method (83 instead of 82). The correction keeps
the ability context and signature-aware dispatch in the existing
`_cast_spell_with_context` method. No compatibility assertion or coverage
threshold is changed, and no gameplay, data or export changes are needed.
The corrected commit requires a new hosted CI run.
Local correction validation: reproduced the 83/82 failure before editing;
1,123 focused core/combat/data-driven tests (including the previously
failing composition test), 27 campaign/export tests, and the combat
runtime replay passed after editing. All source-wide static gates,
strict mypy and compileall passed again. The full hosted suite must
still run on the corrected revision.

### Hosted validation timeout follow-up

Game CI run 51869204007 on the corrected spell-scope revision passed
all 4,888 tests and reached 85.70% source coverage. Pytest took 729.27
seconds; the validation job was cancelled immediately after that
summary at about 15 minutes from runner startup. Preliminary setup,
replays and static gates had all passed, but the 15-minute job budget
left no room for the remaining checks. The validation deadline is now
25 minutes to accommodate measured runner variability. The 80% source
coverage threshold, 45-second faulthandler setting, test selection,
artifact-smoke deadline and all other CI gates are unchanged. The
subsequent hosted run must confirm successful job completion.
