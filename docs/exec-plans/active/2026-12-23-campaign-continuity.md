# Execution plan: Campaign continuity and critical-path closure

Status: Review-ready

## Goal and scope

- Owner instruction: close the start-to-finish campaign path after technical
  debt PR #130; remove obsolete campaign routes rather than migrate saves.
- Baseline: master `a5a527ed19adcd8c07c2b2f9263e718de584e468`, tree
  `8c8c0b45daa289d76f9efa6e9d0c00ad2f637bc9`.
- Owners: [quest story integration](../../QUEST_STORY_INTEGRATION_DESIGN.md),
  [story/endgame](../../STORY_AND_ENDGAME_DESIGN.md), [world and dungeon gates](../../DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md).
- Preserve authored mechanics, rewards, optional side content, false final,
  Liminal Gap and true final; do not tune progression, build new instances or
  claim manual completion of the game.

## Milestones

- [x] Audit canonical vs obsolete story paths and category drift.
- [x] Remove floor-two Joffrey and Busboy provisions fallback,
  opening/relic-story migrations; reset saves to schema 3.
- [x] Apply category decisions and make actual physical story gates authoritative.
- [x] Derive campaign objective and final threshold prerequisite from the same
  state; enforce reward claim and Closing Circle before the final encounter.
- [x] Add repeatable campaign checkpoint route and real journal runtime replay.
- [x] Restore owner-approved mandatory Mad Waitress rescue, escalating wails, key deception and Liora recovery.
- [x] Validate revised candidate and prepare for owner review.
- [x] Prepare candidate for owner-authorized PR publication.

## Decisions and blockers

- Older game saves are deliberately incompatible, not converted. Current
  quest and story state still persists; old files are not rewritten.
- Early story beats use existing location/scene triggers (one pending scene
  per visit). The journal directs the player to the earliest missing beat.
  Optional contracts, the Funhouse and Realm of Cambion remain optional.
- Keep unrelated technical and class-system compatibility cleanup separate
  from this canonical campaign slice; no alternate Joffrey/final boss
  campaign route is retained. The existing non-campaign Devil definition
  remains outside the authored route and should be considered separately
  for deletion.
- Instance-like world expansion belongs to the next content-design passes.
- Owner correction: restore the original Mad Waitress battle mechanics and Tavin’s deception at Joffrey’s fourth-floor cairn. Liora survives and returns to town; the quest is mandatory. The second-floor expedition corpse is ambient. No legacy storyline is reinstated.

## Verification

- `python -m tools.gameplay_verification --profile extended`: 29/29 cases
  passed, with eleven distinct campaign-continuity checkpoints per seed
  (42 and 1337), real schema-3 disk saves, fixture final-hit followed by the
  real BattleEngine victory settlement for Liora, key rejection, locker
  settlement, recovery, relic settlement and Closing Circle. All eleven
  actual Pygame runtime replays passed. Travel and combat in the campaign
  scenario are fixtures, not a difficulty playthrough.
- The character replay captured the journal at 1024×768 and 800×600; earlier
  visual inspection of the unchanged journal presentation found no clipping.
- Regression suite: 4,539 passed in 457.82 seconds, 85.27% source coverage
  against an 80% minimum, exit status 0. Command: `python -m pytest tests/
  -q --cov=src --cov-report=term-missing:skip-covered --cov-report=xml
  --cov-fail-under=80 -o faulthandler_timeout=45 --tb=short --cache-clear`.
  Separate coverage/cache output was used to isolate concurrent runs. The
  checkpoint-name and uniqueness-test follow-up (tools/tests only) was
  independently verified by 36 integration and verification-tool tests and
  the final extended matrix.
- CI Black, isort, Ruff, strict mypy (31 files), dependency architecture,
  agent context, documentation consistency (30/30), asset budget (783 files;
  227,723,827 bytes), ability taxonomy (198 typed, zero legacy), deterministic
  contact fit and source compilation passed. Generated spreadsheets were
  regenerated and checked against their runtime sources.
- `python tools/build_distribution.py --clean`: passed; frozen Linux
  application startup smoke test passed outside the checkout using dummy SDL
  video/audio and disposable writable state.

## Handoff

Manual full fresh-character playthrough, combat balance and native-display
acceptance remain outstanding; see the [playtest queue](../../playtest/CURRENT.md).
