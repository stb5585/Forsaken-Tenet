# Playtest follow-up

Status: Review-ready

## Goal and scope

Correct identifiable appearance mappings and Footpad starting equipment and
skill gating; document optional dungeon-area feedback and investigate the
Liminal Gap map. Preserve existing saves and other class lines' equipment rules.
Owner documents: ability tree, dungeon gates, asset provenance and playtest queue.
Starting revision: b70386e on fix/playtest-character-equipment.

## Milestones

- [x] Trace appearance, equipment and map loading.
- [x] Implement bounded fixes and document dungeon feedback.
- [x] Run focused and repository quality checks, review diff and record evidence.
- [ ] Human visual and gameplay acceptance.

## Decisions and blockers

Existing equipped items are preserved on load. Only equip actions are gated.
Some portraits lack an obvious matching cutout and require human art review.
The text map is an explicitly supported tab-delimited special-area format;
conversion requires preserving tile coordinates and is outside this report.

## Verification and handoff

- `./.venv/bin/python -m pytest tests/core/test_equipment.py tests/ui_pygame/test_player_dialogue_art_manager.py -q`: 32 passed.
- `./.venv/bin/python -m pytest tests/ui_pygame/test_portrait_manager.py tests/core/test_player_progression_systems.py -q`: 25 passed.
- `./.venv/bin/python -m ruff check src`, the CI strict mypy baseline, and
  `./.venv/bin/python tools/check_agent_context.py`: passed.
- `./.venv/bin/python -m tools.runtime_session --scenario story --seed 42 --output-dir /tmp/forsaken-playtest-story-20261218`: passed; inspected dialogue PNG and state. The fixture uses a human, so it does not validate corrected half-giant presentation.
- Manual checks and unresolved appearance art are in `docs/playtest/CURRENT.md`.
  Review the patch and conduct those checks before merging.
