# Execution plan: Contact compatibility retirement and targeting convergence

Status: Review-ready

## Goal and scope

- Owner-approved audit slice following PR #124: remove the independent
  hit/dodge runtime methods and their instance-override bypass; converge
  targeting on the canonical actor-relative contract enums.
- Preserve fitted coefficients, modifier application, explicit guaranteed
  contact, failure attribution, existing target legality and roster/charge
  behavior, save schema, and the independent agentic-driver integration.
- Owners: [contact model contract](../../CONTACT_MODEL_CONTRACT.md) and
  [foundational gameplay contract](../../FOUNDATIONAL_REFACTOR_PLAN.md).
- Starting remote revision: PR #124 merge
  `01af2f53377d4325d72989e104cdf2ebe7d6dc2e`; branch
  `refactor/contact-targeting-convergence`.

## Milestones

- [x] Trace live and test consumers, legacy characterization and scope adapters.
- [x] Retire runtime compatibility, migrate explicit contact fixtures, and
  converge runtime scope metadata and result/event values.
- [x] Verify all 198 YAML definitions use the same canonical runtime and
  config enums, with legacy authored scope strings normalized only at loading.
- [x] Preserve neutral characterization (4,500 seeded observations exactly
  match the pre-retirement reference).
- [x] Update owner docs, composition invariant and generated catalog CSVs.

## Decisions

- The original independent hit/dodge formulas are no longer character APIs.
  Only the neutral historical reference calculation remains in the
  characterization tool. No test-only runtime path is retained.
- Existing imports of the scope/loss enums from combat remain re-exports of
  the contract types. The old enemy-named enum members and adapters are
  removed; external legacy YAML can still be loaded at the content boundary.
- Explicit canonical YAML targeting metadata takes precedence over subtype
  inference. The original catalog's declared and effective scopes matched
  before migration. Authored Python abilities retain existing inference.
- Canonical scope string values now appear in runtime results/events and
  generated catalog exports; mid-combat state is not persisted.

## Verification and handoff

See PR validation for exact commands and outcomes. New regressions cover
retired override non-use, one-roll and no-roll contact, canonical metadata
precedence, legacy input normalization, and historical sample reproducibility.
The existing paired-combat, charge, visibility and class regressions remain
in place. Headless replays do not constitute manual visual acceptance.
The next audit slice is CombatSimulator decomposition; no simulator
architecture or balancing changes are included here.
