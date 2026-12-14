"""Run identity and environment facts stamped into Envelopes."""
from __future__ import annotations

import os
import platform
import sys
import uuid
from datetime import datetime, timezone

# Length of the random hex suffix of a run id (alpha.1 format `run-<12 hex>`).
RUN_ID_HEX_LEN = 12


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_run_id() -> str:
    return f"run-{uuid.uuid4().hex[:RUN_ID_HEX_LEN]}"


def os_label() -> str:
    """`<system>-<release>-<machine>` of this OS, read without starting a process (Story 3.2, AD-2).

    alpha.1 used `platform.platform()`, which runs `uname -p` and, on macOS, `file` on the interpreter
    (and `cmd /c ver` on Windows before Python 3.12); verify may start no process but `git`.
    """
    if sys.platform == "win32":
        win = sys.getwindowsversion()
        return f"Windows-{win.major}.{win.minor}.{win.build}-{os.environ.get('PROCESSOR_ARCHITECTURE', '')}"
    uts = os.uname()
    system, release = uts.sysname, uts.release
    if system == "Darwin":
        mac_release = platform.mac_ver()[0]  # reads SystemVersion.plist
        if mac_release:
            system, release = "macOS", mac_release
    return f"{system}-{release}-{uts.machine}"


def platform_info() -> dict[str, str]:
    """Interpreter and OS facts without the working directory (alpha.1 `tools/common.py:environment`)."""
    return {
        "python": platform.python_version(),
        "os": os_label(),
        "implementation": platform.python_implementation(),
    }


def env_info() -> dict[str, str]:
    return {**platform_info(), "cwd": os.getcwd()}
