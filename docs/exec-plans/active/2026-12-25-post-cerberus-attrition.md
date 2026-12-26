# Execution plan: Post-Cerberus attrition

Status: Active; earned route verification in progress

## Goal and scope

- Starting revision: merged PR #158, master
  `cc5eef4b6866b7aa8091db4b789a93d01eaafa7d`; candidate branch
  `balance/post-cerberus-attrition`.
- Improve ordinary Archvile and Basilisk counterplay and the earned Beast
  Master companion survival problem observed on the sixth-floor approach.
- Preserve rewards, encounter identities, promotion pacing, key refunds,
  Funhouse token mechanics, recently implemented named boss phases, and
  shared player spell coefficients. No artificial heals or free resources.

## Milestones

- [x] Reproduce five named post-Cerberus failure routes from the prior cohort.
- [x] Add encounter-local armor and gaze counterplay and regression tests.
- [x] Add a separately selectable paid late-expedition reserve sensitivity.
- [ ] Complete candidate linked and companion cohorts and compare to controls.
- [ ] Complete CI checks and record manual acceptance limitations.

## Decisions

Archvile retains Demon Armor retaliation in a two-active-opportunity phase;
its depleted armor is ordinary Demon Armor for four active opportunities
(including the transition opportunity). The armor recharges automatically.
Tamed companion automatic melee waits while the retaliation is active;
explicit commands are not overridden. The intermediate companion cohort
reached Cerberus alive but lost the animals to its existing heated-hide
retaliation, so that same safety response now respects the boss's existing
heated/cooled phase without altering those phases. All four still died,
revealing a production defect in the cooled hide: the armor effect ignored
its disabled special flag. The final candidate honors the flag, with a
forced successful-hit regression in both phases. Basilisk uses an interruptible,
guardable opening Petrifying Gaze once per battle, paying its original
50 mana; the shared player Petrify spell is unchanged. The encounter's
ordinary poison and physical actions remain available.

A separate verification reserve sensitivity starts with the real town
departure for Cerberus, purchases up to six health-pool equivalents rather
than three using at most half remaining gold, and does not alter the
earlier progression policy or grant free recovery.

## Verification

See the [campaign verification owner document](../../CAMPAIGN_PROGRESSION_VERIFICATION.md)
for the control/candidate evidence. Manual checks: visible phase labels,
guarding and interrupting the gaze, actual companion commands and health
loss, and legal consumable use during the return from the sixth relic.

## Handoff

Do not infer full-campaign acceptance from a targeted cohort. A full
88-route replay with the selected policy and independent-seed playtesting
remain necessary.
