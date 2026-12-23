"""Load and cache raw content JSON independently of gameplay catalogs."""

from __future__ import annotations

import json
from typing import Any

from src.paths import CORE_DATA_DIR

CONTENT_DIR = CORE_DATA_DIR / "content"
# Cache for loaded data to avoid repeated file reads
_data_cache: dict[str, Any] = {}


def load_json_data(filename: str, cache: bool = True) -> dict[str, Any]:
    """
    Load JSON data from the data directory.

    Args:
        filename: Name of the JSON file (e.g., 'special_events.json')
        cache: Whether to cache the loaded data (default: True)
    Returns:
        Dictionary containing the loaded JSON data

    Raises:
        FileNotFoundError: If the JSON file doesn't exist
        json.JSONDecodeError: If the JSON file is invalid
    """
    if cache and filename in _data_cache:
        return _data_cache[filename]

    file_path = CONTENT_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Data file not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if cache:
        _data_cache[filename] = data

    return data


def clear_cache():
    """Clear the data cache. Useful for testing or reloading data."""
    _data_cache.clear()
