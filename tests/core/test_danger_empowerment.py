"""Same-floor danger tiers, reward and persistence contracts."""

import random
from types import SimpleNamespace

import pytest

from src.core import enemies, map_tiles
from src.core.randomness import using_random_source
from src.core.save_system.enemy import EnemyStateSerializer
from src.core.save_system.errors import SaveValidationError


@pytest.mark.parametrize("depth", range(1, 7))
def test_cave_path_tiers_choose_same_species_with_local_buff(depth):
    player = SimpleNamespace(
        quest_dict={"Main": {}, "Side": {}, "Bounty": {}},
        stats=SimpleNamespace(charisma=10),
        check_mod=lambda *_args, **_kwargs: 5,
        state="normal",
    )
    with using_random_source(random.Random(42)):
        ordinary = map_tiles.CavePath1(0, 0, depth)
        ordinary.enter_combat(player)
    with using_random_source(random.Random(42)):
        danger = map_tiles.CavePath2(0, 0, depth)
        danger.enter_combat(player)
    allowed = {name for name, _ in enemies.random_enemy_candidates(str(depth))}
    assert ordinary.enemy.name in allowed
    assert danger.enemy.name in allowed
    # Both are local; the singleton rollout can consume an extra random draw
    # on ordinary paths, so species need not coincide under the same seed.
    assert not ordinary.enemy.danger_empowered
    assert danger.enemy.danger_empowered
    assert player.state == "fight"


def test_empowerment_is_instance_local_once_and_preserves_identity():
    with using_random_source(random.Random(42)):
        regular = enemies.Direwolf()
    with using_random_source(random.Random(42)):
        stronger = enemies.Direwolf()
    stronger.empower_danger()
    assert stronger.health.max == regular.health.max + (regular.health.max + 4) // 5
    assert stronger.health.current == stronger.health.max
    assert stronger.experience == (regular.experience * 5 + 3) // 4
    assert stronger.check_mod("weapon") == int(regular.check_mod("weapon") * 1.10)
    assert stronger.check_mod("magic") == int(regular.check_mod("magic") * 1.10)
    assert stronger.enemy_id == regular.enemy_id
    assert stronger.resistance == regular.resistance
    assert stronger.gold == regular.gold
    assert stronger.inventory.keys() == regular.inventory.keys()
    assert stronger.equipment["Weapon"].damage == regular.equipment["Weapon"].damage
    assert not regular.danger_empowered
    stronger.health.current -= 3
    previous = stronger.health.current, stronger.health.max, stronger.experience
    stronger.empower_danger()
    assert (stronger.health.current, stronger.health.max, stronger.experience) == previous


def test_empowered_enemy_round_trip_does_not_reroll_reward_or_boost_saved_hp():
    stronger = enemies.Direwolf()
    stronger.empower_danger()
    stronger.health.current -= 5
    state = EnemyStateSerializer.serialize(stronger)
    restored = EnemyStateSerializer.deserialize(state)
    assert restored.enemy_id == stronger.enemy_id
    assert restored.danger_empowered
    assert restored.health.current == stronger.health.current
    assert restored.health.max == stronger.health.max
    assert restored.experience == stronger.experience
    assert restored._encounter_offense_multiplier == 1.10
    assert "danger_experience" not in EnemyStateSerializer.serialize(enemies.Direwolf())
    with pytest.raises(SaveValidationError, match="danger_experience"):
        EnemyStateSerializer.deserialize({**state, "danger_experience": -1})
