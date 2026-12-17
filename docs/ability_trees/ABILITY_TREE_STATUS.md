# Ability Tree Status

All 49 playable classes have mechanically authored trees. Every runtime tree
has a colocated Markdown sidecar and generated SVG. The runtime authority
remains `src/core/progression_manifests/`; these documents record the shipped
design, boundaries, and validation expectations.

## Status Rules

- `Finished`: the graph has authored choices, prerequisites, and runtime
  mechanics. Its sidecar is an implementation reference.
- New nodes must modify an existing class mechanic or introduce a fully
  specified action. Generic rating families, repeated filler ranks, and hidden
  meter-cap padding are prohibited.
- Future structural changes belong to the foundational progression gate in
  `../FOUNDATIONAL_REFACTOR_PLAN.md`, not to an unfinished-tree queue.

Node counts are a readability guide, not a completion target. A class tier
should normally let its newly earned progression points buy only 60-70% of
the authored development-point cost after reserving any required promotion
cost. Compact trees may use meaningful two- or three-point mastery nodes when
the class also gains a broad external repertoire, such as stolen spells.

## Warrior Lineage

| Tree | Status | Nodes | Documentation | Diagram |
| --- | --- | ---: | --- | --- |
| Warrior | Finished | 30 | [Reference](warrior/base/warrior.md) | [SVG](warrior/base/warrior.svg) |
| Weapon Master | Finished | 33 | [Reference](warrior/first-promotion/weapon-master.md) | [SVG](warrior/first-promotion/weapon-master.svg) |
| Lancer | Finished | 22 | [Reference](warrior/first-promotion/lancer.md) | [SVG](warrior/first-promotion/lancer.svg) |
| Sentinel | Finished | 24 | [Reference](warrior/first-promotion/sentinel.md) | [SVG](warrior/first-promotion/sentinel.svg) |
| Paladin | Finished | 22 | [Reference](warrior/first-promotion/paladin.md) | [SVG](warrior/first-promotion/paladin.svg) |
| Berserker | Finished | 25 | [Reference](warrior/second-promotion/berserker.md) | [SVG](warrior/second-promotion/berserker.svg) |
| Grandmaster of Arms | Finished | 30 | [Reference](warrior/second-promotion/grandmaster-of-arms.md) | [SVG](warrior/second-promotion/grandmaster-of-arms.svg) |
| Dragoon | Finished | 33 | [Reference](warrior/second-promotion/dragoon.md) | [SVG](warrior/second-promotion/dragoon.svg) |
| Stalwart Defender | Finished | 25 | [Reference](warrior/second-promotion/stalwart-defender.md) | [SVG](warrior/second-promotion/stalwart-defender.svg) |
| Crusader | Finished | 26 | [Reference](warrior/second-promotion/crusader.md) | [SVG](warrior/second-promotion/crusader.svg) |

## Mage Lineage

| Tree | Status | Nodes | Documentation | Diagram |
| --- | --- | ---: | --- | --- |
| Mage | Finished | 36 | [Reference](mage/base/mage.md) | [SVG](mage/base/mage.svg) |
| Sorcerer | Finished | 29 | [Reference](mage/first-promotion/sorcerer.md) | [SVG](mage/first-promotion/sorcerer.svg) |
| Warlock | Finished | 29 | [Reference](mage/first-promotion/warlock.md) | [SVG](mage/first-promotion/warlock.svg) |
| Spellblade | Finished | 20 | [Reference](mage/first-promotion/spellblade.md) | [SVG](mage/first-promotion/spellblade.svg) |
| Conjurer | Finished | 23 | [Reference](mage/first-promotion/conjurer.md) | [SVG](mage/first-promotion/conjurer.svg) |
| Wizard | Finished | 28 | [Reference](mage/second-promotion/wizard.md) | [SVG](mage/second-promotion/wizard.svg) |
| Shadowcaster | Finished | 21 | [Reference](mage/second-promotion/shadowcaster.md) | [SVG](mage/second-promotion/shadowcaster.svg) |
| Demonologist | Finished | 24 | [Reference](mage/second-promotion/demonologist.md) | [SVG](mage/second-promotion/demonologist.svg) |
| Knight Enchanter | Finished | 28 | [Reference](mage/second-promotion/knight-enchanter.md) | [SVG](mage/second-promotion/knight-enchanter.svg) |
| Thaumaturgist | Finished | 29 | [Reference](mage/second-promotion/thaumaturgist.md) | [SVG](mage/second-promotion/thaumaturgist.svg) |

## Footpad Lineage

| Tree | Status | Nodes | Documentation | Diagram |
| --- | --- | ---: | --- | --- |
| Footpad | Finished | 34 | [Reference](footpad/base/footpad.md) | [SVG](footpad/base/footpad.svg) |
| Assassin | Finished | 25 | [Reference](footpad/first-promotion/assassin.md) | [SVG](footpad/first-promotion/assassin.svg) |
| Ninja | Finished | 28 | [Reference](footpad/second-promotion/ninja.md) | [SVG](footpad/second-promotion/ninja.svg) |
| Thief | Finished | 22 / 22 points | [Reference](footpad/first-promotion/thief.md) | [SVG](footpad/first-promotion/thief.svg) |
| Rogue | Finished | 28 / 30 points | [Reference](footpad/second-promotion/rogue.md) | [SVG](footpad/second-promotion/rogue.svg) |
| Inquisitor | Finished | 23 / 24 points | [Reference](footpad/first-promotion/inquisitor.md) | [SVG](footpad/first-promotion/inquisitor.svg) |
| Seeker | Finished | 28 / 30 points | [Reference](footpad/second-promotion/seeker.md) | [SVG](footpad/second-promotion/seeker.svg) |
| Spell Stealer | Finished | 12 / 19 points | [Reference](footpad/first-promotion/spell-stealer.md) | [SVG](footpad/first-promotion/spell-stealer.svg) |
| Arcane Trickster | Finished | 11 / 28 points | [Reference](footpad/second-promotion/arcane-trickster.md) | [SVG](footpad/second-promotion/arcane-trickster.svg) |

## Healer Lineage

| Tree | Status | Nodes | Documentation | Diagram |
| --- | --- | ---: | --- | --- |
| Healer | Finished | 36 | [Reference](healer/base/healer.md) | [SVG](healer/base/healer.svg) |
| Cleric | Finished | 26 / 26 points | [Reference](healer/first-promotion/cleric.md) | [SVG](healer/first-promotion/cleric.svg) |
| Monk | Finished | 23 / 23 points | [Reference](healer/first-promotion/monk.md) | [SVG](healer/first-promotion/monk.svg) |
| Priest | Finished | 22 / 22 points | [Reference](healer/first-promotion/priest.md) | [SVG](healer/first-promotion/priest.svg) |
| Bard | Finished | 27 | [Reference](healer/first-promotion/bard.md) | [SVG](healer/first-promotion/bard.svg) |
| Templar | Finished | 28 / 30 points | [Reference](healer/second-promotion/templar.md) | [SVG](healer/second-promotion/templar.svg) |
| Hierophant | Finished | 28 / 30 points | [Reference](healer/second-promotion/hierophant.md) | [SVG](healer/second-promotion/hierophant.svg) |
| Master Monk | Finished | 27 / 28 points | [Reference](healer/second-promotion/master-monk.md) | [SVG](healer/second-promotion/master-monk.svg) |
| Archbishop | Finished | 29 / 31 points | [Reference](healer/second-promotion/archbishop.md) | [SVG](healer/second-promotion/archbishop.svg) |
| Troubadour | Finished | 27 | [Reference](healer/second-promotion/troubadour.md) | [SVG](healer/second-promotion/troubadour.svg) |

## Pathfinder Lineage

| Tree | Status | Nodes | Documentation | Diagram |
| --- | --- | ---: | --- | --- |
| Pathfinder | Finished | 40 | [Reference](pathfinder/base/pathfinder.md) | [SVG](pathfinder/base/pathfinder.svg) |
| Druid | Finished | 28 / 28 points | [Reference](pathfinder/first-promotion/druid.md) | [SVG](pathfinder/first-promotion/druid.svg) |
| Diviner | Finished | 22 / 22 points | [Reference](pathfinder/first-promotion/diviner.md) | [SVG](pathfinder/first-promotion/diviner.svg) |
| Shaman | Finished | 19 / 21 points | [Reference](pathfinder/first-promotion/shaman.md) | [SVG](pathfinder/first-promotion/shaman.svg) |
| Ranger | Finished | 25 | [Reference](pathfinder/first-promotion/ranger.md) | [SVG](pathfinder/first-promotion/ranger.svg) |
| Lycan | Finished | 28 / 30 points | [Reference](pathfinder/second-promotion/lycan.md) | [SVG](pathfinder/second-promotion/lycan.svg) |
| Archdruid | Finished | 28 / 30 points | [Reference](pathfinder/second-promotion/archdruid.md) | [SVG](pathfinder/second-promotion/archdruid.svg) |
| Astromancer | Finished | 27 / 29 points | [Reference](pathfinder/second-promotion/astromancer.md) | [SVG](pathfinder/second-promotion/astromancer.svg) |
| Soulcatcher | Finished | 28 / 30 points | [Reference](pathfinder/second-promotion/soulcatcher.md) | [SVG](pathfinder/second-promotion/soulcatcher.svg) |
| Beast Master | Finished | 22 | [Reference](pathfinder/second-promotion/beast-master.md) | [SVG](pathfinder/second-promotion/beast-master.svg) |

## Implementation Order

All promoted class paths have authored graphs. Structural tree completion is
closed; future changes require either a focused mechanic decision or an
explicitly promoted progression redesign.

After any tree change, update its sidecar and run:

```bash
./.venv/bin/python tools/generate_ability_tree_diagrams.py
./.venv/bin/python -m pytest tests/core/test_flat_progression.py \
  tests/core/test_ability_tree_diagrams.py
```
