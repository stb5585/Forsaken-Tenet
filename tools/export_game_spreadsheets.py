"""Regenerate CSV snapshots for Google Sheets and repository review."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.spreadsheet_exports import write_all

if __name__ == "__main__":
    write_all()
