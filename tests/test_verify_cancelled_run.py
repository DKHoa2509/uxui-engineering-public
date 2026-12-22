"""AD-24: past `verify.timeoutSeconds` the CLI process ends and leaves no worker process behind.

The CLI runs as a child process on enough files for two workers, with an adapter that would need minutes. Bounds are
wide: what is measured is minutes against seconds. The in-process cases use the cancellation itself.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.slow_worker_adapter import PIDS_ENV, SECONDS_ENV
from tests.sweep_repos import sweep_repo
from uxui_cli.verify import RunCancelled, map_chunks, run_with_deadline, stop_if_cancelled

ROOT = Path(__file__).resolve().parents[1]
FILES = 192  # three times the files one worker is started for
TIMEOUT_SEC = 12  # long enough for the workers to start on a busy machine
EXIT_MARGIN_SEC = 45
CHILD_LIMIT_SEC = 240
_CHILD = """
import sys
from tests.slow_worker_adapter import slow
from uxui_cli import verify
from uxui_cli.main import main
if __name__ == "__main__":
    verify.SOURCE_ADAPTERS[".css"] = slow
    sys.exit(main(sys.argv[1:]))
"""


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


@pytest.mark.parametrize("seconds", ["1", "600"], ids=["stops-between-files", "killed-inside-a-file"])
def test_process_ends_soon_after_the_timeout_without_workers(enterprise: Path, tmp_path: Path, seconds: str) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {f"src/many/c{i}.css": f".c{i} {{ margin: 0; }}\n" for i in range(FILES)},
                      verify={"timeoutSeconds": TIMEOUT_SEC, "workers": 2})
    pids = tmp_path / "pids"
    pids.mkdir()
    env = {**os.environ, PIDS_ENV: str(pids), SECONDS_ENV: seconds, "PYTHONPATH": str(ROOT)}
    start = time.monotonic()
    done = subprocess.run([sys.executable, "-c", _CHILD, "verify", "--project", str(repo), "--json"], cwd=ROOT, env=env,
                          capture_output=True, text=True, timeout=CHILD_LIMIT_SEC)
    elapsed = time.monotonic() - start
    out = json.loads(done.stdout)
    assert (done.returncode, out["status"], out["reasonCode"]) == (3, "NOT_RUN", "TIMEOUT"), done.stdout + done.stderr
    assert elapsed < TIMEOUT_SEC + EXIT_MARGIN_SEC
    workers = [int(p.name) for p in pids.iterdir()]
    assert workers, "the workers never started: the test shows nothing"
    if os.name == "posix":
        assert [pid for pid in workers if _alive(pid)] == []


def test_an_interrupted_caller_ends_the_run_too(monkeypatch: pytest.MonkeyPatch) -> None:
    stopped = threading.Event()

    def work() -> None:
        try:
            while True:
                stop_if_cancelled()
                time.sleep(0.01)
        except RunCancelled:
            stopped.set()
            raise

    def interrupted(_thread: threading.Thread, _seconds: float | None = None) -> None:
        raise KeyboardInterrupt
    monkeypatch.setattr(threading.Thread, "join", interrupted)
    with pytest.raises(KeyboardInterrupt):
        run_with_deadline(work, CHILD_LIMIT_SEC)
    assert stopped.wait(30)


def test_results_keep_chunk_order_and_errors_reach_the_caller() -> None:
    assert run_with_deadline(lambda: map_chunks(abs, [-3, -1, -2], 2), CHILD_LIMIT_SEC) == (True, [3, 1, 2])
    with pytest.raises(ValueError):
        run_with_deadline(lambda: map_chunks(int, ["1", "x"], 2), CHILD_LIMIT_SEC)


def test_a_run_past_its_deadline_stops_between_two_files() -> None:
    stopped = threading.Event()

    def work() -> None:
        try:
            while True:
                stop_if_cancelled()
                time.sleep(0.01)
        except RunCancelled:
            stopped.set()
            raise
    assert run_with_deadline(work, 0.2) == (False, None)
    assert stopped.wait(30)
    stop_if_cancelled()  # outside a run nothing is cancelled
