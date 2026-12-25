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
[full campaign verification](../../CAMPAIGN_PROGRESSION_VERIFICATION.md#full-88-route-readiness-and-optional-cambion-progression-post-pr-154).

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
