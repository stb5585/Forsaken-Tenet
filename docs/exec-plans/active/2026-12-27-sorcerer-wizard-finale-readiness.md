# Sorcerer, Wizard and earned finale protection

Status: Implemented and measured against merged PR 166. Manual
acceptance is queued.

- Match Iron Golem openings and retreat supplies across the original
  Sorcerer failures, prior winners and independent route seeds.
- Isolate Wizard Archvile survival with learned actions and earned gear,
  then verify the remainder of the linked return and finale.
- Offer the existing Dharma Pendant at the Jeweler after The Holy Relics
  is turned in and all six relics are held. Retain ordinary price scaling
  and the pendant's loot rarity and Secret Shop availability.
- Reproduce the original unprotected finale failure, then verify a paid
  purchase, deliberate equipment choice, final combat and save/load.

## Reproduction

Use dummy SDL and a disposable user-data path. The command writes to a
new output directory and emits one raw JSON receipt per route.

```bash
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
export FORSAKEN_TENET_DATA_DIR="$(mktemp -d)"
./.venv/bin/python -m tools.campaign_diversity --cohort targeted \
  --control --counterplay --pacing \
  --case-index 18 --case-index 19 --case-index 21 --case-index 22 \
  --case-index 62 --case-index 65 --case-index 66 --case-index 69 \
  --study golem-readiness --study church-return \
  --study wizard-archvile --study death-protection \
  --workers 2 --output-dir tmp/finale-readiness-recheck
```

Repeat with a new directory for each comparison:

| Cases | Comparison |
| --- | --- |
| 18, 19, 21, 22, 62, 65, 66, 69 | Omit every study for the control. Use only `golem-readiness` and `retreat` for the earlier mana-only return. Replace `golem-readiness` with `golem-shock` in the full comparison to test Shock priority. |
| 18 and 66 | Use `--seed 2027`, `--seed 8675309` or `--seed 2718` to check additional route seeds individually. Include case 21 on seed 2718 to retain the earlier Nightmare loss. |
| 21, 65, 69 | Use `--study wizard-archvile` alone to isolate the Wizard tactic. Case 69's control loss and frozen battle seed are recorded in the matched CSV. |
| 10, 13, 14, 54, 56, 61, 65 | Use `--study windows`, then add `--study death-protection` to test the paid purchase. |

Add `--export-dir` and `--prefix` to export an existing raw run. For
studied encounters, `battle_evidence[*].matched_replays` records the
control and candidate on the exact same entry with earned and rested
resources. The compact matched report also records the original forced
comparisons with earlier recovery, opening Ice Block or Mirror Image,
and alternate Elixir timings, as well as the replay of the original
Wizard loss with the learned defense.

See the [verified campaign results](../../CAMPAIGN_PROGRESSION_VERIFICATION.md#sorcerer-wizard-and-earned-finale-protection)
for outcomes and the [manual scenarios](../../playtest/CURRENT.md#campaign-duration-and-class-counterplay)
for remaining acceptance checks.
