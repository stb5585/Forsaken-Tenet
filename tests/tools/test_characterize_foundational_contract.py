"""Tests for the foundational characterization tool."""

from tools.characterize_foundational_contract import (
    ability_inventory,
    approved_contact_matrix,
    contact_matrix,
)


def test_ability_inventory_captures_current_legacy_metadata_shape():
    inventory = ability_inventory()

    assert inventory["ability_count"] == 198
    assert inventory["filename_slugs_unique"] is True
    assert inventory["legacy_value_counts"]["type"]["Skill"] == 82
    assert inventory["legacy_value_counts"]["type"]["Spell"] == 47
    assert inventory["missing_legacy_fields"]["subtype"] == 12
    assert inventory["missing_legacy_fields"]["school"] == 159


def test_contact_matrix_is_seeded_and_records_both_legacy_rolls():
    first = contact_matrix(samples=5, seed=1337)
    second = contact_matrix(samples=5, seed=1337)

    assert first == second
    assert first["ordinary_stats"] == [6, 10, 14, 18, 22]
    assert set(first["matrices"]) == {"weapon", "spell"}
    assert len(first["matrices"]["weapon"]) == 25
    assert len(first["matrices"]["spell"]) == 25
    assert all(0 <= cell["land_rate"] <= 1 for cell in first["matrices"]["weapon"])


def test_approved_contact_matrix_is_seeded_and_covers_decided_axes():
    first = approved_contact_matrix(samples=2, seed=1337)
    second = approved_contact_matrix(samples=2, seed=1337)

    assert first == second
    assert len(first["weapon"]["cells"]) == 100
    assert len(first["spell"]["cells"]) == 75
    assert first["weapon"]["armor_groups"] == ["none", "light", "medium", "heavy"]
    assert first["spell"]["charisma_terms"] == [-5, 0, 5]


def test_neutral_reference_matches_pre_retirement_seeded_samples():
    import hashlib
    import json

    # Captured before removing the Character hit/dodge compatibility methods.
    matrices = [
        contact_matrix(samples=20, seed=1337),
        approved_contact_matrix(samples=20, seed=1337),
    ]
    canonical = json.dumps(matrices, sort_keys=True, separators=(",", ":")).encode()
    assert hashlib.sha256(canonical).hexdigest() == (
        "6515427a4a47d7f9b31e82610394945e85941f01ae5a1dd78f0a8cf9c54ae4a0"
    )
