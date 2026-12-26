# Execution plan: Nightmare class-specific readiness

Status: Review-ready. Base: PR 155 merge `e1062cf19e8c09b1ee02a79c0289889edb46dac9`.

## Goal and scope

- Reproduce the twelve full-matrix Nightmare failures (three distinct earned
  entry states), compare copied rested and continuous resource states.
- Separate class toolkit and policy omissions from genuine runtime balance.
- Preserve the established level-30 first-promotion target, Nightmare's
  existing flight/landing and elemental rules, authored rewards, optional
  content and all earlier campaign mechanics.
- Keep the existing full-matrix controls untouched; introduce only an opt-in
  Nightmare policy when the actual class is Sorcerer at level 31 or below, or Ranger.
- Continue the formerly blocked routes without granting free resources.
  Record the next blockers; do not retune ordinary enemies or promotion gates
  from the same sample.

## Milestones

- [x] Reproduce all three distinct failure states and compare matched tactical,
  rested and legal higher-potency reserve alternatives.
- [x] Implement the bounded opt-in verification policy and copied diagnostics.
- [x] Re-run the 88-route prefix and all twelve originally blocked full routes.
- [x] Verify focused tests and CI gates; update owner evidence and hand off.

See [campaign verification](../../CAMPAIGN_PROGRESSION_VERIFICATION.md)
for the eventual results and limitations. Upstream attrition, earned Wizard
affinity, and additional optional Cambion access remain distinct follow-ups.

## Verification and handoff

The final complete 88-prefix matrix won 88/88 (previously 76/88); all twelve
former failures were continued, with three ending/save-round-trip victories
and nine later blockers. Four independently seeded 2027 prefixes also won.
The unrestricted Sorcerer policy regressed optional higher-level cases; the
final intended-tier boundary avoids that regression. The report generator
validated original failed entry resources and prefix/follow-through identity
and emitted all three committed CSVs.

Local checks: 133 focused campaign/readiness/encounter tests; four dedicated
Nightmare tests after narrowing the policy; five report/development-tool
tests; Nightmare flight runtime replay; repository-wide Black and isort,
Ruff, agent context, dependency architecture, asset budget, taxonomy,
deterministic contact fit, strict mypy (31 files), compileall. The full
coverage suite and all other hosted CI workflows are not claimed locally;
the PR's unchanged hosted gates must complete before merge. No runtime
asset or gameplay data exports were affected.

Next: upstream attrition, including the newly exposed Orc return corridor
and War Turtle supply/retreat failure, then actual Wizard affinity and the
Iron Golem Sorcerer failure. Confirm full 88-route ending outcomes after
the subsequent readiness work. Manual acceptance remains outstanding.
