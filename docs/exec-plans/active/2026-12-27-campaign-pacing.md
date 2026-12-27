# Execution plan: Campaign pacing and encounter readiness

Status: Validated PR #164, corrected campaign reporting and Snake Fang
protection, and ran the matched and expanded cohorts. Manual acceptance and
the remaining pacing interventions are open.

Control: merged PR #163, `c841e32cc2820374a519ff07cddc3abb5b72f188`.
Preserve its curse, Antlion, elemental and companion behavior, progression
benchmarks and authored encounter mechanics.

- Collect compact duration receipts for every linked battle, including early
  ordinary victories. Use advisory thresholds, not artificial turn limits.
- Retain the 32 fixed targeted identities; expose the original 88 Human
  routes alongside the 26 diverse race/class routes.
- Isolate a legal immediate-offense candidate for Templar/Basilisk,
  Cleric/Beholder and Sorcerer/Iron Golem. Retain the existing charge/guard
  fallback and the PR 163 counterplay mode as the independent control.
- Reproduce cases 10, 11, 54, 55 (Beholder), 56–61 (Basilisk), and
  18, 22, 62, 66 (Iron Golem). Compare continuous and rested copies of
  each candidate entry, then compare the linked route outcomes.
- Review actual action and status traces before any enemy tuning. A candidate
  is not a demonstrated correction until real earned-resource runs pass.
- Expand to full and diverse cohorts, then separate earned Cambion progression.
  Regenerate affected exports and run all applicable CI and manual checks.

The validation slice compares the merged PR #164 (`6443a06e`) against the
same runtime with corrected receipts. The PR #163 exports remain the
historical baseline. Keep the original immediate-offense policies in both
comparisons so receipt changes can be verified against the same routes.

Use the same flags for execution and export. Execution creates a new raw
directory. Export reads the completed directory and rejects partial runs.

```sh
./.venv/bin/python -m tools.campaign_diversity --cohort targeted --control --counterplay --workers 6 --output-dir tmp/pacing-control
./.venv/bin/python -m tools.campaign_diversity --cohort targeted --control --counterplay --pacing --workers 6 --output-dir tmp/pacing-candidate
./.venv/bin/python -m tools.campaign_diversity --cohort targeted --control --counterplay --output-dir tmp/pacing-control --export-dir tmp/pacing-exports --prefix pacing-control --baseline reports/campaign_progression/2026-12-27-counterplay-routes.csv
./.venv/bin/python -m tools.campaign_diversity --cohort targeted --control --counterplay --pacing --output-dir tmp/pacing-candidate --export-dir tmp/pacing-exports --prefix pacing-candidate --baseline reports/campaign_progression/2026-12-27-counterplay-routes.csv
```

Review [Pygame acceptance](../../playtest/CURRENT.md#campaign-duration-and-class-counterplay)
alongside automated outcomes. Use the narrowest grounded production change
only if the earned and copied traces show a rules defect. Keep phase-specific
changes and follow-up policy experiments independently reviewable.

The merged control and candidate were replayed with receipt changes alone
before changing the production rule. Both 32-route repeats match the original
route outcomes and final state. The 88-route control uses merged receipts for
IDs 0–43 and hardened receipts for IDs 44–87, all with the pre-fix runtime.
The comparison report lists the [outcomes](../../CAMPAIGN_PROGRESSION_VERIFICATION.md#campaign-duration-and-pr-164-validation)
and the same 14 IDs checked under each policy after the fix.

```sh
./.venv/bin/python -m tools.campaign_diversity --cohort full --control --counterplay --workers 6 --output-dir tmp/pacing-full
./.venv/bin/python -m tools.campaign_diversity --cohort diverse --control --counterplay --workers 6 --output-dir tmp/pacing-diverse
./.venv/bin/python -m tools.campaign_endgame --continuity-ready --cambion --workers 2 --case-index 3 --case-index 13 --case-index 32 --case-index 36 --case-index 47 --case-index 75 --case-index 80 --output-dir tmp/pacing-cambion
```

For the post-fix targeted repeat, use the original control and candidate flags
and select IDs 10, 11, 18, 22, 54–62 and 66 with repeated `--case-index`
arguments. The six-case diverse sensitivity uses IDs 5, 6, 8, 10, 24 and 25
with the candidate flags. Keep repeat directories distinct from the control.

## Local verification

- Python 3.12.16 and Pygame 2.6.1 passed the dependency and dummy-display
  smoke checks. The pinned CI `.[dev,tools]` installation supplied the
  missing test and formatting dependencies.
- `./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term-missing:skip-covered --cov-report=xml --cov-fail-under=80 -o faulthandler_timeout=45`
  passed all 4,986 tests with 85.85% source coverage. Coverage files used a
  disposable directory. Earlier runs picked up the new telemetry fields in
  the legacy balance report subprocess. A clean master reference and the
  existing exact-payload regression both passed after restoring the legacy
  export shape.
- The 23 `tools.runtime_session` scenarios in Game CI and all 41 cases in
  `./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir <evidence>`
  passed locally with isolated runtime data.
- The workflow invocations for Black, isort, Ruff, strict mypy, context and
  dependency checks, asset budget, ability taxonomy, contact fit, and
  compilation passed. `./.venv/bin/python -m tools.export_game_spreadsheets`
  produced byte-identical catalog exports. Per-cohort campaign receipts
  were regenerated with `tools.campaign_diversity`.
