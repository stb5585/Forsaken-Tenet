# Campaign attrition, pacing and finale access

Status: Measured against merged PR 167 (`281db890`). Hands-on
acceptance is queued.

## Goal and scope

- Compare the Sorcerer blockers after Iron Golem on the original routes
  and independent seeds, including carried supplies and recovery timing.
- Recheck the four reported 100-turn ordinary fights and follow each
  route through the ending with the faster policy.
- Compare late-boss actions on matched earned and rested entries against
  40–50 turn targets for Red Dragon and Cerberus and 50–60 for Vesperion.
- Audit Jeweler prices and earnings across the diverse cohort. Reproduce
  Behemoth's lethal reaction through the Pygame entry point, and record
  what remains to be accepted in a hands-on campaign session.

The [combat balance gates](../../COMBAT_BALANCE_DESIGN_GATES.md) own
enemy behavior and duration targets. The [economy gates](../../EQUIPMENT_ITEMS_ECONOMY_DESIGN_GATES.md)
own the Jeweler unlock and pricing. Keep tuning opt-in while linked
evidence shows downstream losses. Preserve earned resources, rewards,
boss phases, save format and the ordinary campaign gates.

## Milestones

- [x] Reproduce the merged route and runtime baselines.
- [x] Compare tactical and resource changes, then rerun linked routes.
- [x] Check diverse affordability and the Pygame lethal turn.
- [x] Publish measurements and manual acceptance steps for review.

## Reproduction

Use the project virtual environment and discard all test game state
after the run. The diversity tool requires a new output directory for
each run. For example:

```bash
export SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
export FORSAKEN_TENET_DATA_DIR="$(mktemp -d)"
./.venv/bin/python -m tools.campaign_diversity --cohort targeted \
  --control --counterplay --pacing --diagnostics --study windows --study death-protection \
  --study ordinary-pressure --case-index 10 --case-index 13 --case-index 14 \
  --case-index 54 --case-index 56 --case-index 61 --case-index 65 \
  --workers 3 --output-dir tmp/ordinary-pressure-recheck
./.venv/bin/python -m tools.runtime_session --scenario behemoth-meteor \
  --seed 2 --output-dir tmp/behemoth-meteor-recheck
```

| Routes | Control and comparison |
| --- | --- |
| Templar cases 10, 13, 14, 54, 56, 61 and Wizard case 65 | Start with `windows` and `death-protection`. Add `ordinary` for immediate offense or `ordinary-pressure` for the sustained-fight policy. On the six Templar cases, compare `late-pressure` alone or combined with `ordinary-pressure`. |
| Sorcerer cases 18, 19, 21, 22, 62, 65, 66, 69 | Start with `golem-readiness`, `church-return`, `wizard-archvile` and `death-protection`. Add `sorcerer-attrition`. Repeat cases 18 and 66 singly by seed with `--seed 2027`, `--seed 8675309`, and `--seed 2718`. Use `golem-shock` in place of `golem-readiness` at 2718. |
| Wizard cases 21, 22, 65, 69 | Start with the same four Sorcerer control studies. Add `late-pressure` for all three bosses, `wizard-dragon-pressure` for just the Dragon, or `wizard-dragon-pressure` plus `windows` for phase-window Cerberus. |
| All 26 entries of `--cohort diverse` | Use `--study windows` for the control. Add `--study death-protection` for the paid purchase and equipped finale. |

The canonical `--export-dir` path writes route, benchmark, copied
replay and duration CSVs. The compact reports combine these linked
runs and diagnostic copies of the *control* entries, including losses
whose location changes in the linked candidate. Archive the
Behemoth replay's `lethal-meteor.png` and `defeat.json` together
when inspecting the presentation.

The [campaign report](../../CAMPAIGN_PROGRESSION_VERIFICATION.md#post-golem-attrition-combat-duration-and-finale-access)
records retained tactics and remaining blockers. The
[playtest queue](../../playtest/CURRENT.md#campaign-duration-and-class-counterplay)
distinguishes scripted Pygame checks from hands-on acceptance.

## Validation

- `./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term-missing:skip-covered --cov-report=xml --cov-fail-under=80 -o faulthandler_timeout=45`
  passed 4,995 tests with 85.85% source coverage. The focused campaign,
  combat manager and runtime checks passed 241 tests.
- `./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir <new-directory>`
  passed all 42 cases. The seed-2 Behemoth fixture settled victory on
  the merged combat manager and defeat on the candidate after one
  Meteor. The candidate capture showed the lethal player hit, the
  Behemoth reaction and the returning damage in that order.
- Scenario experiments used dummy SDL and per-run user directories.
  Late-boss values are scheduled turns. A hands-on run is still needed
  to compare elapsed time and the clarity of those encounters.
