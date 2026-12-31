# Development resource follow-through

Status: Completed in PR #178. Capped test and projection follow-up delivered. Links to successor evidence are preserved.

Starting revision `0c0e0fcd` includes the resource changes in PRs #175 and
#176 and the opening patrol change in PR #177. Scope covers campaign resource
measurements, full-suite resource evidence, and projection report storage.
The gameplay rules, worker estimates, and CI coverage gate remain in their
existing owner contracts. See the [earlier calibration](2026-12-28-development-resource-calibration.md)
and [tooling guide](../../../tools/README.md#development-workload-limits).

## Matched campaign calibration

The standard matched cases (14, 18, 58, and 62) ran in a fresh 3,072 MiB
systemd unit for each combination. All four stopped at level 9 in the
Domingo prefix after Minotaur. The Broken Patrol Line still requires level
10. The cases produced no copied diagnostics. The staged Vesperion fixture
reached the real diagnostic path separately.

```bash
./.venv/bin/python -m tools.development_calibration \
  --output-dir /tmp/tenet-followthrough.bU2kel/campaign \
  --memory-mib 3072 --max-workers 2 --timeout 240
```

| Measurement | Effective workers | Peak MiB | Seconds | Task peak | Copied replays |
| --- | ---: | ---: | ---: | ---: | ---: |
| Matched linked only | 1 | 202.3 | 2.804 | 7 | 0 |
| Matched diagnostics enabled | 1 | 158.0 | 2.303 | 7 | 0 |
| Matched linked only | 2 | 201.6 | 1.703 | 8 | 0 |
| Matched diagnostics enabled | 2 | 201.8 | 1.703 | 8 | 0 |
| Staged Vesperion control | serial | 60.8 | 0.601 | 2 | 0 |
| Staged Vesperion with diagnostics | serial | 70.8 | 1.002 | 2 | 2 |

A second matched screen selected diverse cohort IDs 0, 11, 22, and 23
(Ninja, Knight Enchanter, Berserker, Grandmaster of Arms). It ran the
following command separately for each mode. Replace `--linked-only` with
`--diagnostics` and change both output paths for the diagnostic run.

```bash
./.venv/bin/python -m tools.development_cgroup \
  --metrics /tmp/tenet-followthrough.bU2kel/diverse-linked-only.json \
  --memory-mib 3072 --tasks 64 --timeout 180 \
  -- /usr/bin/env FORSAKEN_TENET_DATA_DIR=/tmp/tenet-followthrough.bU2kel/diverse-data \
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy "$PWD/.venv/bin/python" \
  -m tools.campaign_diversity --cohort diverse --control --counterplay --pacing \
  --workers 1 --case-index 0 --case-index 11 --case-index 22 --case-index 23 \
  --linked-only --output-dir /tmp/tenet-followthrough.bU2kel/diverse-linked-only
```

All four also reached the patrol gate at level 9. Linked-only peaked at
159.6 MiB in 2.504 seconds and diagnostics enabled peaked at 159.0 MiB in
2.503 seconds. Both peaked at seven tasks and produced zero copied replays.
None of these runs recorded a cgroup OOM. The spread in short-run peaks and
the unchanged progression blocker leave the longer-route memory estimate
open. Keep the existing worker budgets. The staged boss quantifies a copied
diagnostic in isolation.

## Scoped testing and projection publication

The [local full-test entry point](../../../tools/development_tests.py)
uses the systemd launcher and takes the same heavy-workload slot as campaign
runs. It disables xdist for the profile and writes peak resources, pytest
timings, JUnit, and coverage under the output directory.

[Campaign progression](../../../tools/campaign_progression.py) appends
completed rows to a JSONL journal and assembles the existing report schema
once into a temporary file. It publishes that file atomically. The
regression test checks that the journal has the completed projection and
threshold probe before a simulated failure and that the terminal JSON
contains both. The integration and entry-point tests passed locally (34
tests).

```bash
env OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1 \
  ./.venv/bin/python -m pytest -q tests/tools/test_development_tests.py \
  tests/integration/test_campaign_progression.py
```

The full-suite gate passed **5,029 tests** and reached **85.89%** source
coverage. The unit completed in 284.983 seconds with a 1,080.3 MiB memory
peak, 17 tasks at peak, and zero OOM events. Pytest reported 284.26 seconds.
The slowest test was the later campaign route fixture (14.83 seconds).
Repository health (10.21 seconds), documentation drift (9.90 seconds),
and the Nightmare flight runtime replay (8.69 seconds) followed. These
are duration measurements. The aggregate peak alone does not attribute
memory to a particular test.

```bash
./.venv/bin/python -m tools.development_tests \
  --output-dir /tmp/tenet-followthrough.bU2kel/full-test --memory-mib 3072 --timeout 900
```

Old and new projection drivers produced equal parsed JSON for 12
projections and four threshold probes (Templar and Wizard, two seeds,
three profiles). Each driver ran in its own 2,048 MiB unit. The old
driver peaked at 119.3 MiB and the streamed driver at 109.8 MiB in this
single run. The sample checks compatibility. The higher-memory cohort
benefit comes from keeping at most one decoded route in the writer
instead of retaining every projection.

```bash
./.venv/bin/python -m tools.campaign_progression \
  --profile named --profile watchpost --profile spring --seed 42 --seed 1337 \
  --route Templar --route Wizard --output /tmp/tenet-followthrough.bU2kel/projection-new.json
```

## Additional earned-route screen

The contract exploration option supplied extra normal encounters before
Minotaur. In two matched serial runs (Ninja and Grandmaster of Arms,
seed 42), both routes still stopped at level 9 at the same patrol gate.
The route journals contained 203 and 216 events. The diagnostic run
generated no copies. The control peaked at 123.1 MiB and the diagnostic
run at 122.7 MiB, both in 2.103 seconds with four tasks at peak.

```bash
./.venv/bin/python -m tools.campaign_resources \
  --profile expanded-instances --exploration contracts --preparation review \
  --pacing patrols-cockatrice-jester --seed 42 --route Ninja \
  --route "Grandmaster of Arms" --diagnose \
  --output /tmp/tenet-followthrough.bU2kel/contracts-diagnostics.json
```

The existing provisioned Luna reachability fixture passed inside a 2,048 MiB
unit in 4.606 seconds, peaking at 80.4 MiB and two tasks. It exercises a longer
itinerary with actual settlements after a staged level, key, and gold setup.
This supplies a longer fixture measurement while the earned-route blocker
remains in place. It gives no memory estimate for a natural Luna arrival.

```bash
./.venv/bin/python -m tools.development_cgroup \
  --metrics /tmp/tenet-followthrough.bU2kel/luna-fixture-metrics.json \
  --memory-mib 2048 --timeout 90 \
  -- /usr/bin/env FORSAKEN_TENET_DATA_DIR=/tmp/tenet-followthrough.bU2kel/luna-data \
  SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy "$PWD/.venv/bin/python" -m pytest -q \
  -o cache_dir=/tmp/tenet-followthrough.bU2kel/luna-cache \
  tests/tools/test_campaign_resources.py::test_later_route_fixture_reaches_luna_with_actual_settlements
```

The agent context and semantic documentation checks, dependency directions,
source-wide Ruff, and fixed strict mypy baseline passed. The desktop
acceptance of VS Code cancellation remains in the earlier plan.

The [earned campaign memory baseline](2026-12-31-earned-campaign-memory.md)
records the subsequent full-length serial measurements. Its profiling
itinerary reaches the actual patrol offer with additional floor-one exploration.
