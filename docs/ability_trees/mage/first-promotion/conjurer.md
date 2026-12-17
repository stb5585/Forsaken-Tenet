# Conjurer Ability Tree Implementation Reference

Status: `Finished`

Conjurer has 23 nodes (25 total points) across `Constructs`, `Binding`, `Illusion / Movement`, and
`Calling`. Six location-aware Callings and Conjure Animal create transient
companions and feed alternative routes to Thaumaturgist.
[Runtime diagram](conjurer.svg).

Plural Conjuration is an optional one-point level-50 Constructs branch after
Conjure Elixir. It raises transient helper capacity from one to two, without
gating Barrier Wall or promotion. Each helper acts, takes damage, expires, and
saves independently. Duplicate active spells are unavailable; casting a different
spell at capacity replaces the oldest helper, named in the description. Permanent
Xenids retain their separate single active slot. Regression coverage is in
`tests/core/test_conjured_allies.py` and `tests/core/test_mage_tree.py`; manual
balance evidence for the extra helper remains pending.

Transient-slot rules, duration, location selection, Calling ownership,
promotion joins, and the separation from permanent Xenids are covered by
`tests/core/test_class_ability_mechanics.py` and
`tests/core/test_promotion_class_kits.py`.
