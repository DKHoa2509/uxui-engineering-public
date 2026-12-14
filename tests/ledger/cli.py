"""Run the `uxui` CLI as `sys.executable` + `uxui_cli.main:main`, never through PATH (AD-19).

Standard library only, no `uxui_cli` import: the audit-regression-proof job runs this file with
the baseline interpreter. Child processes start in a neutral temporary directory so that the
'' entry `-c` puts on sys.path can never resolve to the PR checkout.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Mapping

from .constants import CLI_TIMEOUT_SEC, ENV_CALL_LOG, ENV_FRAMEWORK_ROOT, ENV_MODULE_FILE, TESTS_DIR
from .fake_release import zip_runtime

# Child prelude: report which uxui_cli.main was imported, then hand over to the entry point. Story 2.10b (AD-4): when
# the test trusts Runtimes beyond the CLI's own Trust catalog, the entry point gets the bundled catalog extended with
# them (`trust_catalog=`). An entry point without a catalog (alpha.1 at a1e18fb) is called as before.
_PRELUDE_TEMPLATE = (
    "import os, sys\n"
    "import uxui_cli.main as _uxui_main\n"
    f"_out = os.environ.get({ENV_MODULE_FILE!r})\n"
    "if _out:\n"
    "    with open(_out, 'w', encoding='utf-8') as _f:\n"
    "        _f.write(os.path.abspath(_uxui_main.__file__))\n"
    "_trusted = {trusted!r}\n"
    "if _trusted and hasattr(_uxui_main, 'bundled_trust_catalog'):\n"
    "    sys.exit(_uxui_main.main(sys.argv[1:], trust_catalog=_uxui_main.bundled_trust_catalog().extended(_trusted)))\n"
    "sys.exit(_uxui_main.main(sys.argv[1:]))\n"
)
_PRELUDE = _PRELUDE_TEMPLATE.format(trusted={})
# Option naming the Release artifact of `init`, `install` and `update`.
ARTIFACT_FLAG = "--artifact"


def trusted_runtimes(argv: list[str], cwd: Path | None) -> dict[str, str]:
    """Runtime digest -> version of every readable consumer ZIP passed with `--artifact` (the test's own artifacts)."""
    out: dict[str, str] = {}
    for flag, value in zip(argv, argv[1:]):
        if flag != ARTIFACT_FLAG:
            continue
        path = Path(value) if Path(value).is_absolute() or cwd is None else Path(cwd) / value
        try:
            version, digest = zip_runtime(path)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            continue  # not a readable consumer ZIP (a test of a broken artifact): the CLI reports it itself
        out[digest] = version
    return out


def _prelude(argv: list[str], cwd: Path | None, trust_artifacts: bool, trust_zips: tuple[str | os.PathLike[str], ...] = ()) -> str:
    trusted = trusted_runtimes(argv, cwd) if trust_artifacts else {}
    for z in trust_zips:  # Story 3.3: read-only commands name no `--artifact`; the test names the ZIPs it trusts
        version, digest = zip_runtime(Path(z))
        trusted[digest] = version
    return _PRELUDE_TEMPLATE.format(trusted=trusted)


def framework_root() -> Path:
    """Framework data root tests read: env override (proof job: baseline worktree) or this repo."""
    override = os.environ.get(ENV_FRAMEWORK_ROOT)
    return Path(override).resolve() if override else TESTS_DIR.parent.resolve()


def clone_framework(dest: Path) -> Path:
    """`git clone` the framework root into `dest` (for tests that must edit the framework tree)."""
    dest = Path(dest)
    subprocess.run(
        ["git", "clone", "--quiet", str(framework_root()), str(dest)],
        check=True,
        capture_output=True,
        encoding="utf-8",
        timeout=CLI_TIMEOUT_SEC,
    )
    return dest.resolve()


# The CLI package directory; a wheel install puts exactly this directory into site-packages.
PACKAGE_DIR_NAME = "uxui_cli"
# Byte-code caches are not code under test and differ per interpreter.
_CACHE_DIR = "__pycache__"


def install_copy(dest: Path) -> Path:
    """Lay out `<dest>/site-packages/uxui_cli` from the framework root like a non-editable install.

    Only the package directory is copied (with its built data, if any): no Framework source sits next
    to it. Returns the import root to pass as `run_cli(code_root=...)`.
    """
    site = Path(dest) / "site-packages"
    shutil.copytree(framework_root() / PACKAGE_DIR_NAME, site / PACKAGE_DIR_NAME, ignore=shutil.ignore_patterns(_CACHE_DIR))
    return site.resolve()


def package_tree_digest(package_dir: Path) -> str:
    """SHA-256 over the sorted relative paths and bytes of every `.py` file under `package_dir`.

    The proof job accepts a CLI module outside the baseline worktree only when its package has the
    same digest as the worktree's `uxui_cli` (an `install_copy` of the baseline code).
    """
    base = Path(package_dir)
    h = hashlib.sha256()
    for path in sorted(p for p in base.rglob("*.py") if _CACHE_DIR not in p.relative_to(base).parts):
        h.update(path.relative_to(base).as_posix().encode("utf-8") + b"\0")
        h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


def is_usage_rejected(returncode: int, stderr: str) -> bool:
    """argparse rejection: exit 2 with a line starting with `usage:` on stderr."""
    return returncode == 2 and any(line.startswith("usage:") for line in stderr.splitlines())


def _child_env(env: Mapping[str, str] | None, code_root: Path | None) -> dict[str, str]:
    merged = dict(os.environ)
    if env:
        merged.update(env)
    if code_root is not None:
        parts = [str(Path(code_root).resolve())]
        if merged.get("PYTHONPATH"):
            parts.append(merged["PYTHONPATH"])
        merged["PYTHONPATH"] = os.pathsep.join(parts)
    return merged


def _append_call_log(log_path: str, record: dict[str, object]) -> None:
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def run_cli(
    *args: str | os.PathLike[str],
    cwd: Path | None = None,
    env: Mapping[str, str] | None = None,
    code_root: Path | None = None,
    input_text: str | None = None,
    timeout: float = CLI_TIMEOUT_SEC,
    trust_artifacts: bool = True,
    trust_zips: tuple[str | os.PathLike[str], ...] = (),
) -> subprocess.CompletedProcess[str]:
    """Run `uxui <args>`; returns the CompletedProcess (text mode, UTF-8, output captured).

    `trust_artifacts` (Story 2.10b): the CLI trusts the Runtime of every `--artifact` ZIP (extended Trust catalog);
    False runs it with its own catalog only (tests of `UNTRUSTED_RUNTIME`). `trust_zips` (Story 3.3): consumer ZIPs
    whose Runtime is trusted too, for commands without `--artifact` (verify, `context`, `mcp serve`).
    """
    argv = [str(a) for a in args]
    child_env = _child_env(env, code_root)
    log_path = child_env.get(ENV_CALL_LOG)
    with tempfile.TemporaryDirectory(prefix="uxui-ledger-cli-") as scratch:
        module_file = Path(scratch) / "module.txt"
        if log_path:
            child_env[ENV_MODULE_FILE] = str(module_file)
        run_dir = Path(cwd) if cwd is not None else Path(scratch) / "cwd"
        run_dir.mkdir(parents=True, exist_ok=True)
        stdin_kw: dict[str, object] = {"input": input_text} if input_text is not None else {"stdin": subprocess.DEVNULL}
        proc = subprocess.run(
            [sys.executable, "-c", _prelude(argv, cwd, trust_artifacts, trust_zips), *argv],
            cwd=str(run_dir),
            env=child_env,
            capture_output=True,
            encoding="utf-8",
            timeout=timeout,
            **stdin_kw,
        )
        _log_call(log_path, argv, proc.returncode, proc.stderr, module_file)
    return proc


def _log_call(log_path: str | None, argv: list[str], returncode: int, stderr: str, module_file: Path) -> None:
    if not log_path:
        return
    module = module_file.read_text(encoding="utf-8") if module_file.is_file() else None
    _append_call_log(
        log_path,
        {
            "args": argv,
            "returncode": returncode,
            "usageRejected": is_usage_rejected(returncode, stderr),
            "module": module,
            "moduleTreeDigest": package_tree_digest(Path(module).parent) if module else None,
            "test": os.environ.get("PYTEST_CURRENT_TEST", "").split(" ", 1)[0] or None,
        },
    )


class CliRun:
    """A `uxui` child started by `start_cli`; `wait` collects it like `run_cli` (same call log record)."""

    def __init__(self, argv: list[str], child_env: dict[str, str], cwd: Path | None, trust_artifacts: bool = True,
                 trust_zips: tuple[str | os.PathLike[str], ...] = ()) -> None:
        self.argv = argv
        self._prelude = _prelude(argv, cwd, trust_artifacts, trust_zips)
        self._scratch = tempfile.TemporaryDirectory(prefix="uxui-ledger-cli-")
        self._module_file = Path(self._scratch.name) / "module.txt"
        self._log_path = child_env.get(ENV_CALL_LOG)
        if self._log_path:
            child_env[ENV_MODULE_FILE] = str(self._module_file)
        run_dir = Path(cwd) if cwd is not None else Path(self._scratch.name) / "cwd"
        run_dir.mkdir(parents=True, exist_ok=True)
        self.proc = subprocess.Popen(
            [sys.executable, "-c", self._prelude, *argv], cwd=str(run_dir), env=child_env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8",
        )

    @property
    def pid(self) -> int:
        return self.proc.pid

    def wait(self, timeout: float = CLI_TIMEOUT_SEC) -> subprocess.CompletedProcess[str]:
        try:
            stdout, stderr = self.proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.communicate()
            self._scratch.cleanup()
            raise
        _log_call(self._log_path, self.argv, self.proc.returncode, stderr, self._module_file)
        self._scratch.cleanup()
        return subprocess.CompletedProcess([sys.executable, "-c", self._prelude, *self.argv], self.proc.returncode, stdout, stderr)


def start_cli(
    *args: str | os.PathLike[str],
    cwd: Path | None = None,
    env: Mapping[str, str] | None = None,
    code_root: Path | None = None,
    trust_artifacts: bool = True,
    trust_zips: tuple[str | os.PathLike[str], ...] = (),
) -> CliRun:
    """Start `uxui <args>` without waiting (Story 2.6a: concurrent write commands); collect with `.wait()`."""
    return CliRun([str(a) for a in args], _child_env(env, code_root), cwd, trust_artifacts, trust_zips)
