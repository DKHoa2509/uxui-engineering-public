"""A Source adapter that is slow on every file and leaves the id of its process in a folder; importable by name, as a
worker process (`spawn`) needs. Set by `tests/test_verify_cancelled_run.py` through the environment."""
from __future__ import annotations

import os
import time
from pathlib import Path

from uxui_cli.verify import SourceFacts

PIDS_ENV, SECONDS_ENV = "TEST_SLOW_ADAPTER_PIDS", "TEST_SLOW_ADAPTER_SECONDS"


def slow(_text: str, rel: str) -> SourceFacts:
    (Path(os.environ[PIDS_ENV]) / str(os.getpid())).touch()
    time.sleep(float(os.environ[SECONDS_ENV]))
    return SourceFacts(rel)
