# Execution plan: Campaign pacing and encounter readiness

Status: Initial diagnostic implementation; runtime validation pending.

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

Example commands (use distinct empty output directories):

```sh
./.venv/bin/python -m tools.campaign_diversity --cohort targeted --control --counterplay --workers 6 --output-dir tmp/pacing-control
./.venv/bin/python -m tools.campaign_diversity --cohort targeted --control --counterplay --pacing --workers 6 --output-dir tmp/pacing-candidate
./.venv/bin/python -m tools.campaign_diversity --cohort targeted --control --counterplay --pacing --output-dir tmp/pacing-candidate --export-dir tmp/pacing-exports --prefix pacing-candidate --baseline reports/campaign_progression/2026-12-27-counterplay-routes.csv
```

No production coefficients or player resource rules changed. The initial
candidate reuses the existing focused policy; it may be inadequate for
petrification, reflected damage or construct phases. It is an experiment,
not a proven fix. Full campaign simulations, source coverage, formatting,
exports and hosted CI have not been executed in the connector-only session.
