# Balance Evidence Tools

`tools/run_balance_suite.py` remains the representative build and player-policy
owner. `tools/capture_balance_suite.py` preserves the reusable December 14 study
adapter: it invokes that suite from a selected checkout, records compact per-seed
JSONL plus suite text, and supports named singleton opponents missing from the
stock list. It never edits the selected checkout or gameplay values. Run it in a
fresh Python process, with the project virtual environment and `PYTHONHASHSEED=0`.

```bash
PYTHONHASHSEED=0 ./.venv/bin/python tools/capture_balance_suite.py --root /tmp/balance-before --output reports/balance_baselines/priest_before.jsonl --tier base --level 10 --classes Footpad --enemy-classes WaywardPriest --iters 100 --seed 1337
PYTHONHASHSEED=0 ./.venv/bin/python tools/capture_balance_suite.py --root . --output reports/balance_baselines/priest_after.jsonl --tier base --level 10 --classes Footpad --enemy-classes WaywardPriest --iters 100 --seed 1337
./.venv/bin/python tools/compare_balance_reports.py --before reports/balance_baselines/priest_before.jsonl --after reports/balance_baselines/priest_after.jsonl --output reports/balance_baselines/priest_comparison.json
```

Prepare `/tmp/balance-before` from the desired baseline commit using `git archive`
and extraction into an empty directory. The December 14 baseline was
`ab5f59b0b0367f242ada20bd44a87e374719389a`. Use the same virtual environment
for both checkouts. Output paths resolve relative to the invoking directory;
existing JSONL or text captures and comparison files are never overwritten.
Use distinct filenames when extending sample sizes.

Capture options include race, classes, singleton enemy classes, level, tier,
iterations, seed, gear, meta-loadouts and progression. Defaults match the study:
Human, tiered gear, meta-loadouts/progression on. Without `--enemy-classes`, use
the stock singleton roster. `Mimic` is instantiated with `z=2` and the requested
player level, matching the stock suite. This is not a curated-pair runner.

`--runtime-race-rules` opts into first-promotion-only race gating, matching current
runtime restrictions and allowing Human Demonologist/Shadowcaster despite stale
suite second-promotion lists. Record this choice; it changes benchmark coverage,
not gameplay. Historical base/first/second levels 10/20/30 are regression profiles.
Validate promoted outliers at reachable global promotion levels 30/60 before
proposing tuning.

The adapter seeds both core and legacy standard-library RNG per battle. Scoped
patches capture passive damage events and substitute measurement callbacks while
retaining the suite's player factory. Only the known `RuntimeError: Actor cycle
has no valid actors.` is isolated: its seed and message are recorded, and the
battle is excluded from paired outcomes. All other failures propagate. Full
traces are discarded after each matchup to bound memory.

The comparison accepts multiple files per side, matches tier/level/class/enemy/
race/gear/meta/progression and battle seed, rejects duplicate matchup rows or
seeds, and reports unmatched matchups and seed coverage. Pass one final capture
per matchup per side; it deliberately does not silently combine overlapping
reruns. Legacy study captures without build fields use the study defaults.
It reports win-rate changes, mean turns, HP, event-recorded damage, discordant
wins/losses, exact two-sided McNemar p-values, and approximate paired 95% intervals.
Intervals are normal approximations; prefer the exact p-value for sparse outcomes.
Screening many matchups is exploratory and does not correct for multiple testing.

Incoming damage counts emitted `DAMAGE_DEALT` and damaging `STATUS_TICK` events,
excluding direct HP edits without events. Stock incoming-damage totals and
consumable counts have known reporting gaps; consumable deltas are diagnostic
only. The 200-opportunity cap, automatic reference builds, and player policy
limit extrapolation to manual play. Inspect errors, invalid intents, capped
battles and coverage before interpreting win rates.

The [balance decision reference](COMBAT_BALANCE_DESIGN_GATES.md) owns tuning
requirements. The [archived study](history/balance/2026-12-14-enemy-ai/REPORT.md)
and its adjacent CSV/source metadata preserve findings even when ignored raw
reports are removed. One-off orchestration and AI-rule ablations remain in the
local raw report; the reusable capture and comparison tools are tracked here.
