"""Story 8.6 (AD-2): the only non-git subprocess at run time: `doctor` asks a Host CLI found on PATH for its version.

Fixed argument list, never a shell. The caller decides which executable may be asked (never one inside the
Consumer repo: `check_cli_location`).
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from .errors import UnavailableError

HOST_VERSION_ARGS = ("--version",)
# alpha.1 `doctor` gave each Host CLI probe 5 s.
HOST_PROBE_TIMEOUT_SEC = 5
UNKNOWN_VERSION = "unknown"


def host_version(executable: Path, timeout: float = HOST_PROBE_TIMEOUT_SEC) -> str:
    """First line of `<executable> --version` (stdout, else stderr; alpha.1 text). Raises `UnavailableError`."""
    try:
        r = subprocess.run([str(executable), *HOST_VERSION_ARGS], capture_output=True, encoding="utf-8",
                           errors="replace", timeout=timeout, shell=False, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError) as e:
        raise UnavailableError(str(e)) from e
    text = r.stdout.strip() or r.stderr.strip()
    return text.splitlines()[0] if text else UNKNOWN_VERSION
