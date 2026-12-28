"""Exercise process ownership after a leader or supervisor exits."""

import os
import select
import signal
import subprocess
import sys

from tools.development_process import run_group


def test_normal_exit_closes_descendant_pipe():
    read_end, write_end = os.pipe()
    try:
        code = (
            "import subprocess,sys;"
            "subprocess.Popen([sys.executable,'-c','import time; time.sleep(10)'],"
            "pass_fds=(int(sys.argv[1]),))"
        )
        assert (
            run_group(
                [sys.executable, "-c", code, str(write_end)], timeout=3, pass_fds=(write_end,)
            )
            == 0
        )
    finally:
        os.close(write_end)
    try:
        assert select.select([read_end], [], [], 2)[0]
        assert not os.read(read_end, 1)
    finally:
        os.close(read_end)


def test_watchdog_cleans_up_after_supervisor_sigkill():
    read_end, write_end = os.pipe()
    child = "import os,sys,time; os.write(int(sys.argv[1]), b'R'); time.sleep(10)"
    code = (
        "from tools.development_process import run_group;"
        "import sys;"
        "run_group([sys.executable,'-c',sys.argv[1],sys.argv[2]],"
        "timeout=10,pass_fds=(int(sys.argv[2]),))"
    )
    supervisor = subprocess.Popen(
        [sys.executable, "-c", code, child, str(write_end)], pass_fds=(write_end,)
    )
    os.close(write_end)
    try:
        assert select.select([read_end], [], [], 3)[0]
        assert os.read(read_end, 1) == b"R"
        supervisor.send_signal(signal.SIGKILL)
        supervisor.wait(timeout=3)
        assert select.select([read_end], [], [], 3)[0]
        assert not os.read(read_end, 1)
    finally:
        if supervisor.poll() is None:
            supervisor.kill()
            supervisor.wait(timeout=3)
        os.close(read_end)
