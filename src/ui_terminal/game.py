"""Launch an isolated curses playtest through the current core APIs."""

import argparse
import curses
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

from .menu import CursesMenu


def main(argv=None):
    """Launch with a fresh writable directory and optionally copy in a current save."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--load", type=Path, help="Copy a current .save into the temporary session")
    parser.add_argument("--seed", type=int, help="Seed the gameplay random source for reproduction")
    args = parser.parse_args(argv)
    if args.load is not None and (args.load.suffix != ".save" or not args.load.is_file()):
        parser.error("--load must be an existing .save file")
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.error("An interactive terminal is required (SSH with a TTY or tmux).")
    if not os.environ.get("TERM") or os.environ["TERM"] == "dumb":
        parser.error("Set a valid terminal type through your terminal or SSH client.")

    if "src.paths" in sys.modules:
        parser.error("Launch in a fresh process so the playtest data directory can be isolated.")

    # src.paths binds at import time. Do not import the core until after setting
    # the disposable root, even when the caller has a real campaign data dir.
    with tempfile.TemporaryDirectory(prefix="forsaken-tenet-terminal-") as directory:
        old = os.environ.get("FORSAKEN_TENET_DATA_DIR")
        os.environ["FORSAKEN_TENET_DATA_DIR"] = directory
        try:
            if args.load:
                saves = Path(directory) / "saves"
                saves.mkdir()
                shutil.copyfile(args.load, saves / args.load.name)
            from src.core.randomness import using_random_source

            from .session import TerminalApplication

            def run(screen):
                TerminalApplication(CursesMenu(screen)).run()

            if args.seed is None:
                curses.wrapper(run)
            else:
                with using_random_source(random.Random(args.seed)):
                    curses.wrapper(run)
        except KeyboardInterrupt:
            return 130
        finally:
            if old is None:
                os.environ.pop("FORSAKEN_TENET_DATA_DIR", None)
            else:
                os.environ["FORSAKEN_TENET_DATA_DIR"] = old
    return 0
