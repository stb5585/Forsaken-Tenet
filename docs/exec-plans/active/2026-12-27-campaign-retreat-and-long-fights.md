# Campaign retreat and long fights

Status: Matched experiments complete, with the Oblivion protection fix
verified on staged and linked runs. Manual playtesting remains open.

- Use PR 165's immediate-offense itinerary as the matched control. Run
  earlier Sorcerer Iron Golem recovery and owned-drink retreat tactics
  independently and together. Include previously winning entries and
  alternative seeds or races that reach the affected leg.
- Compare Archvile and Behemoth decisions on copied earned entries, then
  follow the linked results to expose supply and survival tradeoffs.
- Compare tactics on Red Dragon, Cerberus and true Vesperion with the same
  earned entry, then rerun linked routes. Retain charge responses, phase
  windows, relic counters and established progression. Evaluate any
  production adjustment against the scoped tactical result.
- Report turns, outcomes, remaining resources and completion. Track human
  presentation and hardware checks in the playtest queue.

The control is `97c6eb31` with `--control --counterplay --pacing`. Stable
case IDs and isolated runtime data preserve comparability. Run each recipe
into a fresh directory and repeat the same arguments with `--export-dir`
to generate the reports.

| Comparison | Cohort and IDs | Added flags |
| --- | --- | --- |
| Four-way Sorcerer comparison | Targeted 18, 19, 21, 22, 62, 65, 66, 69 | No study, `--study recovery`, `--study retreat`, or both |
| Independent Sorcerer seeds | Targeted 18, 21, 66 | `--seed 2027` or `--seed 8675309`, with and without both Sorcerer studies |
| Long ordinary encounters | Targeted 10, 13, 17, 54, 56, 61, 65, 69 | `--study ordinary` |
| Immediate offense against late bosses | Targeted 10, 13, 14, 17, 21, 54, 56, 61, 65, 69 | `--study late` |
| Exposed-window offense | Full 2, 10, 13, 14, 17, 21, 41, 52, 54, 56, 61, 65, 69, 78 | `--study windows` |
| Timed guard plus finale windows | Targeted 10, 13, 14, 54, 56, 61 | `--study windows --study guard` |
| Ordinary plus late windows | Targeted 13, 56, 61 | `--study ordinary --study windows` |

```sh
./.venv/bin/python -m tools.campaign_diversity --cohort targeted --control --counterplay --pacing --study recovery --study retreat --case-index 18 --case-index 19 --case-index 21 --case-index 22 --case-index 62 --case-index 65 --case-index 66 --case-index 69 --workers 3 --output-dir tmp/sorcerer-recovery-and-retreat
```

The [campaign report](../../CAMPAIGN_PROGRESSION_VERIFICATION.md#sorcerer-recovery-and-long-fight-follow-up)
links the compact route and matched-fight receipts. The phase and equipment
probes modify copies of the same earned entries. The pre- and post-fix
Oblivion fixtures equip both copies with the same pendant. The final
16-case control rerun covers the late-window cohort and Sorcerer cases
22 and 66 after the protection fix.

## Local verification

- `./.venv/bin/python -m pytest tests/ -q --cov=src --cov-report=term-missing:skip-covered --cov-report=xml --cov-fail-under=80 -o faulthandler_timeout=45` passed all 4,992 tests at 85.85% source coverage with isolated data and coverage paths.
- Focused campaign, simulator-export, Vesperion and Oblivion regressions
  passed (82 tests). The two equipped-protection regressions reproduce the
  defect on PR 165 and pass after the fix.
- All 23 Game CI `tools.runtime_session` scenarios and all 41 cases in
  `./.venv/bin/python -m tools.gameplay_verification --profile extended --output-dir <evidence>`
  passed locally.
- Workflow checks for Black, isort, Ruff, strict mypy, context, dependencies,
  the asset budget, taxonomy, contact fit and compilation passed. The
  repository health audit reported zero errors. Catalog regeneration
  produced byte-identical spreadsheet CSVs.
