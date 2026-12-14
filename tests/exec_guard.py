"""Story 3.2 AC 3 (AD-2): an audit hook that records process starts and code loads made by `uxui_cli` code.

While a guard is active, every `subprocess.Popen`, `os.exec*`, `os.posix_spawn`, `os.spawn*`, `os.system`
and `os.startfile` call with a `uxui_cli` frame on the stack is recorded with the program and the innermost
`uxui_cli` file that led to it; every `exec`/`compile` audit event (module import, `runpy`, `importlib`) made
under a `uxui_cli` frame is recorded with the file it loads. `violations` keeps what AC 3 forbids: a process
that is not `git` started through `kernel/git.py`, and code loaded from a file outside `uxui_cli`, the
standard library and installed packages (a Consumer repo, a Runtime, `tools/`).

Standard library only: `tests/conftest.py` imports this under the baseline interpreter of the proof job.
An audit hook cannot be removed, so one hook is installed per process and does nothing while no guard is active.
"""
from __future__ import annotations

import os
import sys
import sysconfig
from dataclasses import dataclass, field
from importlib.util import find_spec
from pathlib import Path
from types import CodeType, FrameType

PROCESS_EVENTS = frozenset({"subprocess.Popen", "os.exec", "os.posix_spawn", "os.spawn", "os.system", "os.startfile"})
CODE_EVENTS = frozenset({"exec", "compile"})
# The one program and the one module allowed to start it (AD-2: `kernel.git` is the only process launcher).
GIT_PROGRAMS = frozenset({"git", "git.exe"})
GIT_LAUNCHER = ("kernel", "git.py")


@dataclass
class GuardRecord:
    processes: list[tuple[str, str, str]] = field(default_factory=list)  # (event, program, uxui_cli file)
    code_loads: list[tuple[str, str]] = field(default_factory=list)  # (event, file)


_state: dict[str, GuardRecord | None] = {"record": None}
_hook_installed = False


def _package_dir() -> Path | None:
    spec = find_spec("uxui_cli")
    return Path(spec.origin).resolve().parent if spec and spec.origin else None


_PACKAGE_DIR: Path | None = None
_ALLOWED_CODE_ROOTS: tuple[str, ...] = ()


def _innermost_package_file(frame: FrameType | None) -> str | None:
    pkg = str(_PACKAGE_DIR) + os.sep if _PACKAGE_DIR else None
    while frame is not None and pkg:
        name = frame.f_code.co_filename
        if name.startswith(pkg):
            return name
        frame = frame.f_back
    return None


def _windows_first_token(command_line: str) -> str:
    """Program of a Windows command line (`subprocess.list2cmdline` output): a quoted first token or up to a space."""
    if command_line.startswith('"'):
        return command_line[1:].split('"', 1)[0]
    return command_line.split(None, 1)[0] if command_line.strip() else ""


def _program(event: str, args: tuple[object, ...]) -> str:
    if event == "subprocess.Popen":
        executable, argv = args[0], args[1]
        if os.name == "nt" and not executable and isinstance(argv, str):
            # On Windows `Popen` joins a list argv into one command line before the audit event.
            argv = _windows_first_token(argv)
        first = executable or (argv if isinstance(argv, (str, bytes, os.PathLike)) else (list(argv)[0] if argv else ""))
    elif event == "os.system":
        first = str(args[0]).split(" ", 1)[0]
    elif event == "os.spawn":
        first = args[1]
    else:
        first = args[0]
    return Path(os.fsdecode(first) if isinstance(first, (bytes, os.PathLike)) else str(first)).name


def _code_file(event: str, args: tuple[object, ...]) -> str | None:
    obj = args[0] if event == "exec" else (args[1] if len(args) > 1 else None)
    name = obj.co_filename if isinstance(obj, CodeType) else obj
    if isinstance(name, bytes):
        name = os.fsdecode(name)
    if not isinstance(name, str) or not name or name.startswith("<"):
        return None  # `<string>`, `<frozen ...>`: no file
    return str(Path(name).resolve())


def _hook(event: str, args: tuple[object, ...]) -> None:
    record = _state["record"]
    if record is None or (event not in PROCESS_EVENTS and event not in CODE_EVENTS):
        return
    origin = _innermost_package_file(sys._getframe(1))
    if origin is None:
        return  # started by test code, not by `uxui_cli`
    if event in PROCESS_EVENTS:
        record.processes.append((event, _program(event, args), origin))
        return
    loaded = _code_file(event, args)
    if loaded is not None:
        record.code_loads.append((event, loaded))


def _install() -> None:
    global _hook_installed, _PACKAGE_DIR, _ALLOWED_CODE_ROOTS
    if _hook_installed:
        return
    _PACKAGE_DIR = _package_dir()
    roots = {str(_PACKAGE_DIR)} if _PACKAGE_DIR else set()
    for key in ("stdlib", "platstdlib", "purelib", "platlib"):
        if sysconfig.get_paths().get(key):
            roots.add(str(Path(sysconfig.get_paths()[key]).resolve()))
    _ALLOWED_CODE_ROOTS = tuple(sorted(roots))
    sys.addaudithook(_hook)
    _hook_installed = True


def start() -> GuardRecord:
    _install()
    record = GuardRecord()
    _state["record"] = record
    return record


def stop() -> None:
    _state["record"] = None


def violations(record: GuardRecord) -> list[str]:
    """What AC 3 forbids in `record` (empty = clean)."""
    out: list[str] = []
    git_launcher = str(Path(_PACKAGE_DIR or "", *GIT_LAUNCHER)) if _PACKAGE_DIR else None
    for event, program, origin in record.processes:
        if program not in GIT_PROGRAMS or origin != git_launcher:
            out.append(f"{event} of {program!r} from {origin}")
    for event, loaded in record.code_loads:
        if not any(loaded == root or loaded.startswith(root + os.sep) for root in _ALLOWED_CODE_ROOTS):
            out.append(f"{event} of code from {loaded}")
    return out
