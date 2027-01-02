"""Exercise the actual curses entry point through a Linux pseudo-terminal."""

import os
import select
import struct
import subprocess
import sys
import time
from pathlib import Path

import pytest

from src.core import items
from src.core.constants import WATCHPOST_ENTRANCE
from src.core.player.creation import create_player_character
from src.core.progression import (
    TREE_NODES,
    NodeState,
    available_nodes,
    ensure_progression,
    prerequisite_groups,
)
from src.core.save_system import SaveManager

pytestmark = pytest.mark.skipif(sys.platform != "linux", reason="Linux PTY qualification")


@pytest.mark.parametrize(
    "scenario", ["resize-combat", "keyed-door", "instance-return", "promotion", "town-locker"]
)
def test_real_terminal_session_copy_resize_and_exit(tmp_path, monkeypatch, scenario):
    import fcntl
    import pty
    import termios

    source = tmp_path / "source"
    monkeypatch.setattr(SaveManager, "SAVE_DIR", str(source))
    monkeypatch.setattr(SaveManager, "TMP_DIR", str(tmp_path / "temporary"))
    player = create_player_character("Human", "Warrior", name="PTY Hero")
    if scenario == "keyed-door":
        player.change_location(12, 18, 1)
        player.facing = "west"
        player.modify_inventory(items.OldKey())
    elif scenario == "instance-return":
        player.change_location(*WATCHPOST_ENTRANCE)
        player.facing = "east"
    elif scenario == "promotion":
        # Checkpoint fixture only: seed authored prerequisites, then use actual
        # progression service and selection screens for the purchase.
        player.level.level = 30
        for key in ("strength", "intel", "wisdom", "con", "charisma", "dex"):
            setattr(player.stats, key, 30)
        state = ensure_progression(player)
        state.level = 30
        state.unspent_points = 10
        node_id = "warrior.promotion.paladin"

        def own(node):
            for group in prerequisite_groups(node):
                parent = group[0]
                own(TREE_NODES[parent])
                state.purchased_node_ids.add(parent)

        own(TREE_NODES[node_id])
        options = [
            status.node.id
            for status in available_nodes(player)
            if status.state == NodeState.AVAILABLE
        ]
        promotion_index = options.index(node_id)
    assert SaveManager.save_player(player, "hero.save")
    file = source / "hero.save"
    original = file.read_bytes()
    real_data = tmp_path / "real-data"
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
    environment = dict(os.environ, TERM="xterm-256color", FORSAKEN_TENET_DATA_DIR=str(real_data))
    environment.pop("DISPLAY", None)
    environment.pop("WAYLAND_DISPLAY", None)
    root = Path(__file__).resolve().parents[2]
    process = subprocess.Popen(
        [sys.executable, str(root / "game_terminal.py"), "--load", str(file), "--seed", "1337"],
        cwd=root,
        env=environment,
        stdin=slave,
        stdout=slave,
        stderr=slave,
        start_new_session=True,
    )
    os.close(slave)

    def expect(marker):
        received = bytearray()
        deadline = time.monotonic() + 15
        while marker not in received and time.monotonic() < deadline:
            if select.select([master], [], [], 0.25)[0]:
                try:
                    received.extend(os.read(master, 65536))
                except OSError:
                    break
        assert marker in received, bytes(received[-3000:])

    def send(keys):
        os.write(master, keys)

    try:
        expect(b"Load copy: hero.save")
        send(b"2")
        if scenario == "keyed-door":
            expect(b"Dungeon practice")
            send(b"1")
            expect(b"A locked door blocks your path.")
            send(b"7")
            expect(b"Use Old Key to unlock door?")
            send(b"2")
            expect(b"The door remains locked.")
            send(b"7")
            expect(b"Use Old Key to unlock door?")
            send(b"1")
            expect(b"You unlock and open the door with an Old Key!")
            send(b"1")
            expect(b"Moved forward.")
            send(b"q")
            expect(b"terminal playtest")
            send(b"q")
        elif scenario == "instance-return":
            expect(b"Dungeon practice")
            send(b"6")
            expect(b"Abandoned Watchpost")
            send(b"6")
            expect(b"Dungeon floor 2")
            send(b"q")
            expect(b"terminal playtest")
            send(b"q")
        elif scenario == "promotion":
            expect(b"Playtest staging")
            send(b"2")
            expect(b"Promote: Paladin (2 PP)")
            send(b"s" * promotion_index + b"\n")
            expect(b"Warrior -> Paladin")
            send(b"\n")
            expect(b"2. Promote")
            send(b"2")
            expect(b"Choose Paladin vow")
            send(b"3")
            expect(b"Vow of Protection")
            send(b"\n")
            expect(b"2. Swear")
            send(b"2")
            expect(b"Promoted to Paladin")
            send(b"\n")
            expect(b"Human Paladin")
            send(b"q")
            expect(b"terminal playtest")
            send(b"q")
        elif scenario == "town-locker":
            expect(b"Playtest staging")
            send(b"4")
            expect(b"Barracks storage")
            send(b"2")
            expect(b"Retrieve items")
            send(b"2")
            expect(b"Health Potion x5")
            send(b"1")
            expect(b"Quantity 1/5")
            send(b"61")
            expect(b"Retrieved 5x Health Potion")
            send(b"\n")
            expect(b"Inspect locker")
            send(b"q")
            expect(b"Town services")
            send(b"q")
            expect(b"Playtest staging")
            send(b"q")
            expect(b"terminal playtest")
            send(b"q")
        else:
            expect(b"Playtest staging")
            # Start a new terminal size; curses must repaint without executing a move.
            fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 12, 40, 0, 0))
            import signal

            process.send_signal(signal.SIGWINCH)
            send(b"3")
            expect(b"Practice placement")
            send(b"1")
            expect(b"Dungeon practice")
            send(b"5")
            expect(b"Practice encounter")
            send(b"1")
            expect(b"Combat - choose action")
            send(b"q")
            expect(b"Discard this entire playtest?")
            send(b"2")
            expect(b"terminal playtest")
            send(b"q")
        assert process.wait(timeout=15) == 0
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        os.close(master)
    assert file.read_bytes() == original
    assert not real_data.exists()
