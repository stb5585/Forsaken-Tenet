#!/bin/bash

(
    set -e
    cd "$(dirname "${BASH_SOURCE[0]}")"

    exec ./.venv/bin/python game_pygame.py --character-menu "$@"
)
