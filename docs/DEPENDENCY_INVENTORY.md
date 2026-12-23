# Runtime dependency inventory

Measured from master `91a6a70b626e32837c74b7b2d89f179a73bed6f9`
(PR #95 merged), December 17, 2026. All 406 tracked runtime Python blobs
were retrieved from that tree and their Git hashes verified before analysis.
The [architecture contract](ARCHITECTURE.md) owns the allowed directions;
the [checker](../tools/check_dependencies.py) and
[cycle baseline](../tools/dependency_baseline.json) enforce them. This is
a measured starting point, not a promise that future revisions have these counts.

## Inventory

The initial scan found 2,070 distinct internal module edges, 1,560 eager
edges and zero eager strongly connected cyclic components. The audit also
found two stale, unqualified, type-only imports: `effect_base.Effect` in
the [ability loader](../src/core/data/ability_loader/effect_base.py) and
`combat.CombatResultGroup` in [armor](../src/core/items/armor.py).
Both were corrected to their canonical runtime-resolvable definitions without
changing gameplay. After correction, the measured graph is:

| Runtime layer | Modules | Distinct outgoing internal edges |
| --- | ---: | ---: |
| Foundation | 2 | 0 |
| Contracts | 6 | 8 |
| Core (excluding contracts) | 260 | 1,430 |
| Shared UI | 6 | 3 |
| Pygame | 131 | 629 |
| Desktop entry point | 1 | 1 |
| **Total** | **406** | **2,071** |

| Observed relationship | Distinct module edges |
| --- | ---: |
| Contracts → contracts | 8 |
| Core → core | 1,415 |
| Core → contracts | 9 |
| Core → foundation | 6 |
| Shared UI → shared UI | 3 |
| Pygame → Pygame | 396 |
| Pygame → core | 178 |
| Pygame → shared UI | 31 |
| Pygame → foundation | 24 |
| Entry point → Pygame | 1 |

After repair: 1,561 eager internal edges, zero eager cycles, zero forbidden
layer or external-root imports, and zero unresolved recognized dynamic imports.
Import references (which include duplicates and external/stdlib imports):
6,502 eager, 1,114 deferred, and 112 type-only. Distinct internal edges count
each source/target pair once, regardless of scope.

## Circular dependency evidence

The broader explicit graph that includes deferred and type-only imports contains
two strongly connected components with 916 cyclic edges in total:

| Component | Members | Evidence / next possible boundary |
| --- | ---: | --- |
| Core gameplay | 189 | 73 class, 28 ability, 16 data, 10 effect, 10 map-tile, 9 item, 9 player, 8 character, 8 enemy, 8 save, and smaller combat/progression/world groups. These modules can reach one another through explicit internal imports across all scopes. |
| Story presentation | 2 | [story_scene](../src/ui_pygame/gui/story_scene.py) imports runtime states; [story_runtime](../src/ui_pygame/gui/story_runtime.py) imports scene types and popup inside a method. |

These are structural coupling groups, **not** 189 and 2 demonstrated runtime
import failures. The eager graph is acyclic. Type-only references and intentional
local imports can be useful for avoiding initialization cycles, but should not be
used to bypass the architectural directions.

The exact memberships are recorded in the baseline; CI rejects new components,
growth, merges, and stale memberships after shrinkage. It does not freeze all
edges inside an existing group, so legitimate deferred interactions between
existing members remain possible. A newly eager cycle is always a failure.

## Reproduce

```bash
./.venv/bin/python tools/check_dependencies.py --report /tmp/dependencies.json
./.venv/bin/python -m pytest tests/tools/test_dependencies.py -q
```

The JSON includes source modules, target modules, line numbers, eagerness,
deduplicated layer edge counts, SCC memberships and cyclic edges. It is
generated on demand rather than checking in thousands of volatile import lines.

The AST analyzer recognizes normal absolute/relative imports, resolves known
submodule names in from-imports, and checks straightforward absolute literal
calls to `importlib.import_module` and `__import__`. Recognized nonliteral or
relative dynamic calls fail rather than being guessed. Function-body imports
are classified as deferred; direct (including aliased) `TYPE_CHECKING` guards
are classified as type-only. Other module/class conditional imports are treated
conservatively as eager. It does not execute code, perform full alias/dataflow
analysis, infer implicit package initialization edges or inspect third-party
transitive internals. Tests and fresh-process import validation remain necessary.

Future refactors can start with the small story pair or a narrow core workload
with a lower-layer contract boundary; broad class/ability restructuring is
deliberately outside this slice. The [roadmap](DEVELOPMENT_ROADMAP.md) retains
priority and approval of those changes.


## Phase 9 follow-up (December 23, 2026)

The immediately preceding merged tree and this refactor measure as follows
(using the same analyzer, with distinct explicit internal edges):

| Metric | Before | After |
| --- | ---: | ---: |
| Runtime modules | 420 | 412 |
| Internal edges (all scopes) | 2,114 | 2,068 |
| Eager strongly connected components | 0 | 0 |
| All-scope strongly connected components | 2 | 1 |
| Largest component membership | 189 | 187 |
| All-scope cyclic edges | 914 | 908 |

The story presentation pair is now acyclic: shared models have an independent
owner and choice popup construction is injected. The core component loses
`bestiary` (structural inventory contract) and `quest_identity` (raw content
store). Analytics and spreadsheet exports are now checkout-only tools.
The exact baseline shrinks to the remaining 187-module component; no new
component or member is accepted. Broad class/ability cycle restructuring
remains outside this narrow, behavior-preserving change.
