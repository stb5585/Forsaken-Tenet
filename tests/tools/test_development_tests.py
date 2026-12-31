"""Regression checks for the capped local test entry point."""

from types import SimpleNamespace

from tools import development_resources, development_tests


def test_full_test_entry_uses_capped_service_and_fresh_evidence(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(development_tests, "launch", lambda *args: calls.append(args) or 7)
    output = tmp_path / "full"
    assert development_tests.main(["--output-dir", str(output)]) == 7
    [(receipt, memory, tasks, timeout, command)] = calls
    assert receipt == output / "resources.json"
    assert (memory, tasks, timeout) == (3072, 64, 900)
    assert command[-2:] == ["--inside", str(output)]
    assert development_tests.main(["--output-dir", str(output)]) == 2


def test_full_test_child_keeps_serial_coverage_and_lease(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("PYTEST_ADDOPTS", "-n auto")

    def run(command, *, env, cwd, stdout, stderr, check):
        assert command[:5] == [development_tests.sys.executable, "-m", "pytest", "tests/", "-q"]
        assert {"no:xdist", "--cov-fail-under=80", "--durations=20"} <= set(command)
        assert env["PYTEST_ADDOPTS"] == ""
        assert env[development_resources.ACTIVE] == "pytest"
        assert cwd == development_tests.ROOT
        stdout.write("timing evidence\n")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(development_tests.subprocess, "run", run)
    assert development_tests.run_tests(tmp_path) == 0
    assert (tmp_path / "pytest.log").read_text() == "timing evidence\n"
    assert development_resources.ACTIVE not in development_resources.os.environ
