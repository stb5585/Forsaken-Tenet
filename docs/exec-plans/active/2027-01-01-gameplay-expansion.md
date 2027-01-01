# Execution plan: Gameplay expansion

Status: Review-ready

Start from `8179675a` on `feat/gameplay-expansion`. Deliver a supporting
quest copy pass, an optional Polaris navigation quest, and a passive Red
Alert cue in separate commits. Preserve the current save schema and campaign
route. Hands-on acceptance is deferred at the owner's direction.

- [Quest and progression contract](../../QUEST_STORY_INTEGRATION_DESIGN.md)
- [Dungeon world and perception contract](../../DUNGEON_WORLD_ENCOUNTER_DESIGN_GATES.md)
- [Manual queue](../../playtest/CURRENT.md)

## Verification

The full run used dummy SDL drivers and disposable game data, XDG state,
and coverage storage. The command below passed 5,049 tests at 85.90%
source coverage.

```bash
./.venv/bin/python -m pytest -o addopts= -q -p no:cacheprovider tests/ --cov=src --cov-report= --cov-fail-under=80
```

Source-wide Ruff, the CI strict mypy target list, Black and isort on changed
Python files, dependency and agent-context checks, semantic docs, and the
asset budget passed.

The side-quest pass preserved every non-dialogue quest field and passed
119 quest-access tests. The survey fixture compares settlement against a
copy of the same floor-five entrant and covers both acceptance orders,
one-time rewards, reload, and the paired return. The headless
`polaris-survey` replay exercises the entrance, explicit ledger read,
quest advance, and return through real Pygame input.

Red Alert threshold, movement, state restore, dungeon UI and focused runtime
regressions passed (144 tests). The `red-alert` replay confirmed a single
locational message, cleared the cue when turning away, and captured the
marker in both map views with both trap flags still false.

## Hands-on follow-up

Use the [survey](../../playtest/CURRENT.md#polaris-survey-station-acceptance)
and [Red Alert](../../playtest/CURRENT.md#red-alert-perception-acceptance)
checks for clue readability, actual expedition pacing, and map legibility.
The survey reward remains provisional until earned-route evidence is recorded.
