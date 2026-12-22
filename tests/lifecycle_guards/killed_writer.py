"""Run the `uxui` CLI in a child process that dies in the middle of writing one project file.

A `sitecustomize.py` (first on the child's import path) wraps `io.open`: the first write to a file opened for writing
whose name contains `name`, below `project` but outside `.uxui/transactions/` and the Runtime, puts `after` bytes on disk and ends the process with
`os._exit` (no `except`, no `finally`, no buffer flush runs: what a `kill -9` leaves). It matches the name of a
temporary file made from the target's name too, so it does not depend on how the CLI writes.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from tests.ledger.cli import run_cli

KILLED_EXIT = 137
TORN_BYTES = 5
_NAME_ENV, _BYTES_ENV, _ROOT_ENV = "UXUI_TEST_DIE_WRITING", "UXUI_TEST_DIE_AFTER_BYTES", "UXUI_TEST_DIE_UNDER"

_SITECUSTOMIZE = f'''\
import builtins, io, os
_real, _name, _after = io.open, os.environ[{_NAME_ENV!r}], int(os.environ[{_BYTES_ENV!r}])
_root = os.environ[{_ROOT_ENV!r}] + "/"

class _Dying:
    def __init__(self, f): self._f = f
    def __enter__(self): return self
    def __exit__(self, *exc): self._f.close()
    def __getattr__(self, attr): return getattr(self._f, attr)
    def write(self, data):
        self._f.write(bytes(data[:_after]) if not isinstance(data, str) else data[:_after])
        self._f.flush()
        os._exit({KILLED_EXIT})

def _open(file, mode="r", *args, **kwargs):
    f = _real(file, mode, *args, **kwargs)
    if isinstance(file, (str, os.PathLike)) and set(mode) & set("wxa+"):
        path = os.fspath(file).replace(os.sep, "/")
        if _name in path.rsplit("/", 1)[-1] and path.startswith(_root) and not path[len(_root):].startswith(
                (".uxui/transactions/", "vendor/rulebook/")):
            return _Dying(f)
    return f

io.open = builtins.open = _open
'''


def run_cli_killed_writing(name: str, project: Path, hook_dir: Path, *args: object, after: int = TORN_BYTES) -> None:
    """Run `uxui <args>`; the process must die while writing the project file called `name`."""
    hook_dir.mkdir(parents=True, exist_ok=True)
    (hook_dir / "sitecustomize.py").write_text(_SITECUSTOMIZE, encoding="utf-8")
    proc: subprocess.CompletedProcess[str] = run_cli(
        *[str(a) for a in args], code_root=hook_dir, env={_NAME_ENV: name, _BYTES_ENV: str(after), _ROOT_ENV: project.resolve().as_posix()})
    assert proc.returncode == KILLED_EXIT, f"the process never wrote {name}: {proc.stdout}{proc.stderr}"
