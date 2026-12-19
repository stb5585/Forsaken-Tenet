# Continuous repository maintenance

The repository maintenance audit closes the feedback loop between the
[agent context](../AGENTS.md), [architecture policy](ARCHITECTURE.md),
[runtime inspection](RUNTIME_INSPECTION_HARNESS.md), and
[quality evidence](QUALITY_SCORE.md). It is read-only: it produces observations
for a later bounded task, not a second roadmap, a release tool, or an autonomous
code-cleanup agent.

## Run and review

From the checkout root using the repository environment:

```bash
./.venv/bin/python -m tools.repo_health \
  --output-dir tmp/repo-health/first
./.venv/bin/python -m tools.repo_health \
  --previous tmp/repo-health/first/report.json \
  --output-dir tmp/repo-health/followup
```

Output must be a new directory (use the ignored temporary directory above).
The tool uses Python 3.12's standard library and Git and does not initialize
the game, install dependencies, modify tracked files, or access user saves.
Local scans include tracked and nonignored new files; ignored working copies
cannot satisfy a tracked documentation link. The revision and dirty-worktree
flag describe the evidence, not a guarantee that the worktree was clean.
The default audit date is UTC; use an explicit date for repeatable plan-aging
checks.

Reports:

- `summary.md`: bounded human-readable findings, source locations, specific
  recommended actions and metrics.
- `report.json`: schema-versioned full report with check outcomes, severity,
  stable finding IDs, metrics, source hotspots and consumer candidates.
- `dependencies.json`: the existing dependency checker's full measured graph
  for investigating exact imports and cyclic components, when available.

Exit 0 means no mechanical errors (advisory items may remain); exit 1 means
at least one mechanical error or incomplete audit check; exit 2 means invalid
invocation or report creation failure. A failed audit still writes the
available evidence when possible. If a check cannot complete, it is explicitly
classified as incomplete rather than silently passed.

## Audited surfaces

| Surface | Evidence and semantics |
| --- | --- |
| Context | Runs the actual existing context navigation, guide budget, and foundational import checks. Existing failures are errors. |
| Architecture | Reuses the dependency scanner and reviewed cycle baseline; reports directions and cycle violations as errors. Includes module, edge and SCC counts; does not regenerate baseline debt. |
| Documentation | Scans all Markdown files in the checkout inventory for the same simple inline relative link syntax as the context checker. Missing/escaping targets are errors. Literal rooted code-span file or directory paths absent from the inventory are advisory candidates (excluding historical/archive documents and fenced examples). |
| Release and save metadata | Reads the static package version from pyproject and the literal save schema constant from source (no runtime import); compares the explicit current declarations in the root README, docs index and roadmap. Mismatches or missing/duplicate declarations are errors. Latest changelog version mismatch is advisory because a release may be staged. |
| Semantic documentation | Checks explicitly registered current claims against literal Python/JSON/TOML authorities and the actual CI/agent verification declarations. Missing, duplicate, stale, or unverifiable claims are errors. See the scope below. |
| Execution plans | Checks active/completed directory against explicit plan status, dated filenames and active plans aged 30 days or more. These are advisory: the filename is the planning date, not last activity or proof that work is abandoned. The existing context gate enforces indexed plan links. |
| Assets | Uses the committed asset budget and the existing scan; limit violations are errors. Within 1 MiB of the total limit is advisory. No budget or asset is changed. |
| Source review | Lists explicit TODO/FIXME/HACK/XXX in comments/docstrings as advisory, ranks the ten largest and highest fan-in/out runtime modules, and investigates modules without inbound runtime imports for explicit test/tool consumers. No-consumer candidates are advisory, never proof a module is unused. A development source parse failure is an incomplete scan. |

Documentation link checks do not validate URL availability, reference-style
links, heading anchors, Markdown images or arbitrary Markdown syntax. The
separate semantic check validates only the explicitly registered claims below,
not arbitrary prose. Literal path candidates can be legitimate optional, local, or
archived material. Dependency and consumer checks cover explicit recognized
imports only, not arbitrary dynamic access, external consumers, or data-driven
lookups. Source size and coupling are inspection evidence, not refactor
thresholds. Static results do not replace tests, profiling, gameplay acceptance
or the existing [Game CI](../.github/workflows/main.yml).

## Semantic documentation drift gate

Run the focused, standard-library-only check from the checkout root:

```bash
python -m tools.check_doc_drift
./.venv/bin/python -m pytest tests/tools/test_doc_drift.py -q
```

The [implementation](../tools/check_doc_drift.py) compares current
owner documents to the following source/configuration authorities rather than
a duplicate hardcoded snapshot of their values:

| Claim family | Authority | Current documentation or consumer |
| --- | --- | --- |
| Replay catalog and bounds | [Runtime session supervisor](../tools/runtime_session.py): scenarios, operation names, schema version, input size, steps, frames, timeout, text length, resize range | [Runtime inspection](RUNTIME_INSPECTION_HARNESS.md) and the CI scenario loop |
| Campaign scenario catalog | [Checkpoint harness](../tools/campaign_checkpoints.py) | [Checkpoint coverage](CAMPAIGN_CHECKPOINT_HARNESS.md) |
| Runtime artwork limits | [Runtime art exporter](../tools/export_runtime_art.py), including Vesperion's exception | [Mobile platform roadmap](MOBILE_PLATFORM_ROADMAP.md) |
| Asset budget | [Budget configuration](../tools/asset_budget.json) | [Development roadmap](DEVELOPMENT_ROADMAP.md) |
| Dialogue presentation | [Dialogue mapping](../src/ui_pygame/assets/player_dialogue/dialogue_art_map.json), [story scene](../src/ui_pygame/gui/story_scene.py) portrait cap | [Presentation design gates](PRESENTATION_ASSET_DESIGN_GATES.md), [roadmap](DEVELOPMENT_ROADMAP.md) |
| Ordinary pair qualification | [Encounter generation](../src/core/enemies/encounters.py) qualified pair key tuple | [Multi-enemy runtime contract](MULTI_ENEMY_COMBAT_DESIGN.md) |
| Quality gates | [Package coverage policy](../pyproject.toml) and [agent verification profile](../tools/agent_task_process.py) strict typing targets | [Game CI](../.github/workflows/main.yml), [test guide](../tests/README.md), [autonomous task contract](AUTONOMOUS_TASK_EXECUTION.md) |

Each rule compares a stable named fact or inventory. Catalog order is
irrelevant; missing, extra or duplicate entries are not. Scalar declarations
must match the documented format exactly once; prose reformatting that
changes the protected declaration may require updating its narrow matcher.
Fenced examples are not claim evidence, except the test guide's explicit
strict-mypy command. The check parses literal source assignments without
importing runtime modules or executing arbitrary expressions. Unsupported,
missing or malformed authorities fail closed; other claim families still
produce evidence. Historical evidence, design intent, balance rationale,
example outcomes and unregistered prose are outside this gate. Matching a
catalog or bound is not proof that the corresponding behavior works.

The audit records `semantic_documentation` and counts attempted/passed facts.
A mismatch is a blocking `doc.semantic_drift` finding with the expected and
observed values. An unreadable or unsupported input produces
`doc.semantic_authority` and marks the check incomplete. Existing maintenance
CI and the autonomous runner's maintenance verification run the same gate;
there is no second policy or independent workflow. Neither command edits
documents, regenerates policy, or approves behavioral changes.

When a source contract changes intentionally, update its current owner
declaration and relevant consumers in the same PR; link to the owner rather
than repeating facts in other docs. If expanding checks, choose a consequential
and objectively testable claim, identify its existing authority, add a stable
subject with an exact extraction boundary, and add failing source-only and
doc-only mutations plus a passing coordinated change. Do not broadly
pattern-match all prose or grandfather a mismatch into a baseline. Human
approval remains required for design, gameplay, quality-gate and budget changes.

## Recurring execution and comparison

The [Repository Maintenance workflow](../.github/workflows/repository-maintenance.yml)
runs on pull requests, pushes to master, manual dispatch, and Mondays at
13:17 UTC (8:17 AM Eastern Standard Time / 9:17 AM Eastern Daylight Time).
GitHub's scheduled workflow timing is best effort. The job has read-only
contents/actions permissions, no package installation, a five-minute limit,
and disabled checkout credential persistence. It does not write issues, push
commits, approve or merge PRs, or change a game version.

Every run appends the Markdown summary to the job summary and uploads its
available evidence, including the intake snapshot described below, as the
`repository-health` artifact (30-day retention),
including on audit failures. It attempts to retrieve the artifact from the
most recent completed maintenance run on master. The first run, an expired or
unavailable artifact, invalid prior schema, a different check inventory, or an incomplete audit yields
current evidence without claiming historical resolutions. A manual audit can
use an explicit previous report from any compatible revision. The addition of
the semantic check makes reports from before this phase incompatible for one
comparison; the first new-format report supplies the new baseline. Comparisons
show new, persistent, resolved and severity-changed findings and numeric
metric deltas. Findings are identified by check code, path and subject; line
movement alone does not generate a new ID for a stable observation. An altered
subject can appear as resolved/new; that is not proof the underlying issue was
fixed.

## Automated maintenance intake and triage

The [intake tool](../tools/maintenance_intake.py) converts current audit
observations into a ranked, deduplicated **review snapshot**, not a priority
backlog. It runs on every maintenance workflow invocation after the audit
(including mechanical failures); the existing job still fails if the audit
fails. If no report is produced, there is no intake and no inferred state.
The workflow uses only its existing read permissions: no GitHub issues, labels,
comments, commits, approved tasks or PRs are created by intake.

For a local snapshot, use complete reports from each revision where possible:

```bash
./.venv/bin/python -m tools.maintenance_intake triage \
  --report tmp/repo-health/followup/report.json \
  --previous tmp/repo-health/first/report.json \
  --output-dir tmp/maintenance-intake/followup
```

The command validates bounded audit JSON, schema, revision, check outcomes,
finding identities and counts. It recomputes comparison from the two inputs
rather than accepting embedded comparison claims. Each stable finding ID
appears once, even when evidence lines move; duplicate IDs within a report
are invalid, not silently merged. New, persistent, escalated and deescalated
findings are distinguished when both snapshots have complete, clean evidence
and the same current check inventory. Missing, invalid, dirty, incomplete,
incompatible or future-dated prior evidence yields **uncompared** observations,
not invented new or resolved work. Incomplete current evidence remains visible,
but cannot support draft tasks. IDs absent from the current snapshot are recorded
only for compatible comparisons; absence does not prove a fix or close work.

Review order is mechanical, not roadmap priority:

| Review group | Interpretation |
| --- | --- |
| Blocking | Every mechanical error, including persistent errors and incomplete checks. |
| Review | Advisory findings that are new, escalated/deescalated or uncompared. |
| Watch | Persistent advisory findings; remain visible for owner review, not dismissed. |

Within a group, escalation and novelty precede persistent evidence; stable
IDs break ties. Routes distinguish evidence repair, documentation, path
investigation, contract reconciliation, plan review, source investigation,
asset, release, architecture, context and general owner review. These routes
suggest the next investigation, not a fix. Unknown codes require owner review;
TODOs, absent consumers, old plans and optional paths never authorize
implementation, deletion or closure. Other blocking findings prevent a
one-document task draft from being presented as eligible, because the runner
must pass the complete existing maintenance gate.

Outputs are `intake.json` (versioned snapshot, canonical evidence digests,
comparison, counts, candidate IDs and full observations) and `triage.md`
(bounded human-readable review order). CI appends the latter to the job
summary and retains both in the `repository-health/intake/` artifact
subdirectory. Each run creates a fresh snapshot; there is no persistent
issue database or historical acknowledgement tracking. Recurring observations
keep their IDs. The workflow labels master events as `master`, PR/non-master
events as `review`, and local runs default to `local`. Review evidence can
identify regressions relative to master but is not a master task queue.
A scope label is descriptive, not proof of revision provenance.

Intake exit 0 means the snapshot was produced (even with blockers); exit 2
means invalid input or output failure. An unavailable previous report does
not suppress current evidence. Output directories must be new.

### From intake to a human-approved task

For the initial tier, only a verified `doc.link` or `doc.path_candidate`
in an unprotected, ordinary owner Markdown document can produce a task
draft. Manually confirm the reference is actually broken or stale first.
An optional source path or intentional historical reference may require no
change. Review the original audit and associated owner document, then select
one exact ID:

```bash
# On a refreshed clean current master checkout, with its matching complete audit:
./.venv/bin/python -m tools.maintenance_intake draft \
  --report tmp/repo-health/followup/report.json \
  --finding "$CONFIRMED_FINDING_ID" --confirm-doc-drift \
  --output ../maintenance-task-draft.json
```

The draft command checks the local `origin/master` ref and reruns the audit
on the selected report's date to verify current revision, checkout cleanliness,
check outcomes and exact findings. It rejects stale or tampered observations,
protected paths and other blocking findings. Local refs can be stale; the
existing runner's preparation fetches current remote master and refuses a
mismatched report. The draft is written to a new external file, validates
against the existing task contract, and contains only the exact observed
Markdown path, docs verification, bounded default limits and the stable
maintenance source reference. No task is approved, prepared or executed by
this command. Inspect and adjust the scope and acceptance criteria, then use
the existing [autonomous task execution](AUTONOMOUS_TASK_EXECUTION.md) process
with the original report if the owner explicitly approves. Other routes need
manual scoping and a human decision; do not weaken any gate to force a task.

## Maintenance review loop

1. Review the ranked intake snapshot and mechanical errors first; investigate **new and severity-changed**
   findings before persistent advisories. Inspect the exact location and the
   previous evidence for a real regression.
2. Separate intentional local/historical paths, test/tool consumers and
   planned debt from a genuine implementation problem. Review the roadmap,
   owner doc and current playtest queue before proposing a change.
3. Turn repeatable proven regressions into focused tests or checks, and submit
   small repair PRs with measured before/after evidence. Keep gameplay design,
   save compatibility, asset/licensing decisions and merge authority with the
   human. Do not auto-delete a candidate, fabricate evidence, or relax a gate.
4. Rerun the audit after a repair with the previous report; retain evidence in
   the owning plan/contract and link the relevant Actions run. No new priority
   backlog is introduced: the [development roadmap](DEVELOPMENT_ROADMAP.md)
   remains the priority owner.
