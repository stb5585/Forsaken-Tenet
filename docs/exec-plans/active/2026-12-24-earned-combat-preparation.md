# Earned combat preparation and mid-campaign diagnostics

Status: Implemented; review and manual acceptance pending

## Goal and scope

Continuation of PR 148 at master `3825c06`. Improve opt-in earned-route
equipment and tactical decisions, not game AI or authored enemy statistics.
A reproduced Behemoth death-reaction and terminal-turn correctness defect
is fixed in the shared core without changing its authored chance or damage.
Preserve all four Funhouse tokens, optional content, XP thresholds, authored
rewards and level benchmarks. Retain the historical review policy; compare the
same 44 itineraries and seeds with no added resources. Use independent rested
probes at floor-five entry/exit levels and copied earned-resource replays to
assess Brain Gorger, Beholder and Lich, without assuming a gameplay nerf is
needed. No extension of the later campaign itinerary in this slice.

## Milestones

- [x] Reproduce the PR 148 master control.
- [x] Implement opt-in regional loadout and legal tactical preparation.
- [x] Compare earned routes and broad rested probes, including remaining blockers.
- [x] Document evidence, limitations and review-ready PR.

## Decisions

Equipment decisions use known regional risks before exposed travel; do not
inspect or pre-roll the actual random enemy to choose equipment. Use real
class-legal carried equipment, shop inventory and currency. Only named
encounter preparation may use the intended target name, consistent with the
known-route benchmark. The legacy review mode remains unchanged.

## Verification

191 focused tests and all 38 extended gameplay scenarios pass.
44 historical controls match PR 148, plus 14 corrected-core, 44 prepared
and three equipment-only routes. 576 primary and 240 supplementary
rested probes use matched builds. Full coverage CI and manual acceptance
remain pending. See [results](../../history/CAMPAIGN_PROGRESSION_2026_12_23_TO_26.md#earned-mid-campaign-equipment-and-tactical-preparation).

## Handoff

Retain opt-in preparation modes; equipment-only resolves two identified
loadout blockers, while the combined policy has mixed results. Investigate
Brain Gorger, Beholder and Lich specific counterplay next. The Pygame
singleton lethal-turn path still needs parity validation; extend linked
verification beyond Domingo only after this work.
