# Pathfinder Ability Tree Implementation Reference

Status: `Finished`

Pathfinder has 39 development nodes across `Druid`, `Naturalism`, `Ranger`, `Melee`,
`Shaman`, `Elemental`, and `Diviner`. Authored shared-track joins create four
different but level-30-affordable promotion routes.
[Runtime diagram](pathfinder.svg).

Nature typing, shared prerequisites, promotion costs, animal utility,
Geomancy, Control Z, stable IDs, and retention are covered by
`tests/core/test_pathfinder_tree.py`, `tests/core/test_nature_totems.py`, and
`tests/core/test_flat_progression.py`.

Naturalism advances through Detect Animal (level 5), Razor Talons (level 10),
and Call Animal (level 15), before Creature Comforts (level 25). Ranger
requires Detect Animal, Bounce Back, and True Strike. Shaman requires
Quickstep, Primal Trance, and Scorch. Diviner requires Detect Elemental and
Control Z; Blinding Fog follows Chronology without a Magic rating node.
