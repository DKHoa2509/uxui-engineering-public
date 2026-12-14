"""Writers racing a read-only command (Story 3.8; AD-21): in-process `uxui verify --json` with a hook on Lock reads.

The CLI runs in this process through `uxui_cli.main.main`, so a test can act between the moment `open_runtime`
loaded and checked the Runtime bytes and the moment it reads the Lock again: `LockReadHook` wraps
`Path.read_bytes` and calls the test's action before each read of the project's Lock (`.uxui/lock.json`).
`RuntimeState` is a saved copy of what `uxui update` writes (the Runtime tree, the Lock, the config), put back in
place the way a writer would.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.fake_release import zip_runtime
from tests.runtime_trust.project import CONFIG_REL, LOCK_REL, VENDOR_REL
from uxui_cli.main import bundled_trust_catalog, main

# What `uxui update` replaces in a Consumer repo: the Runtime tree, then the Lock and the config.
STATE_FILES = (LOCK_REL, CONFIG_REL)
# Envelope fields that differ between two runs of the same check (run identity and clock; Story 7.6a: the second run
# reuses the private verify cache, so `cache` differs too).
RUN_IDENTITY_FIELDS = ("runId", "timestamp", "cache")


@dataclass(frozen=True)
class RuntimeState:
    """A saved copy of a project's Runtime tree, Lock and config."""

    root: Path

    @classmethod
    def save(cls, project: Path, dest: Path) -> "RuntimeState":
        shutil.copytree(project / VENDOR_REL, dest / VENDOR_REL)
        for rel in STATE_FILES:
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(project / rel, dest / rel)
        return cls(dest)

    def put(self, project: Path) -> None:
        """Write this state into `project` (tree first, then the Lock and config, as a writer commits)."""
        shutil.rmtree(project / VENDOR_REL)
        shutil.copytree(self.root / VENDOR_REL, project / VENDOR_REL)
        for rel in STATE_FILES:
            shutil.copy2(self.root / rel, project / rel)

    def lock(self) -> dict[str, Any]:
        lock: dict[str, Any] = json.loads((self.root / LOCK_REL).read_text(encoding="utf-8"))
        return lock


class LockReadHook:
    """Calls `action(n)` before the n-th read (1-based) of `<project>/.uxui/lock.json` through `Path.read_bytes`."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, project: Path, action: Callable[[int], None]) -> None:
        self.lock_path = (project / LOCK_REL).resolve()
        self.reads = 0
        original = Path.read_bytes
        hook = self

        def read_bytes(path: Path) -> bytes:
            if path.resolve() == hook.lock_path:
                hook.reads += 1
                action(hook.reads)
            return original(path)

        monkeypatch.setattr(Path, "read_bytes", read_bytes)


def trusted_catalog(*consumer_zips: str) -> Any:
    """The CLI's own Trust catalog plus the Runtimes of the given consumer ZIPs (the runner's `trust_zips`)."""
    return bundled_trust_catalog().extended(dict(reversed(zip_runtime(Path(z))) for z in consumer_zips))


def verify_in_process(project: Path, capsys: pytest.CaptureFixture[str], *, catalog: Any = None) -> tuple[int, dict[str, Any]]:
    """(exit code, Envelope) of `uxui verify --project <project> --json`, run in this process."""
    capsys.readouterr()
    code = main(["verify", "--project", str(project), "--json"], trust_catalog=catalog)
    out = capsys.readouterr().out
    assert out.strip(), "verify printed no Envelope"
    envelope: dict[str, Any] = json.loads(out)
    return code, envelope


def without_run_identity(envelope: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in envelope.items() if k not in RUN_IDENTITY_FIELDS}


def tree_digest(root: Path) -> str:
    """SHA-256 over every path (files and directories) under `root` and every file's bytes."""
    h = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        h.update(path.relative_to(root).as_posix().encode("utf-8") + b"\0")
        if path.is_file() and not path.is_symlink():
            with path.open("rb") as f:  # not `read_bytes`: a `LockReadHook` may be active
                h.update(hashlib.sha256(f.read()).digest())
    return h.hexdigest()


def overwrite_runtime_files(project: Path, data: bytes) -> int:
    """Replace the bytes of every file under `vendor/rulebook/` (what a writer does after the digest was checked)."""
    files = [p for p in (project / VENDOR_REL).rglob("*") if p.is_file()]
    for path in files:
        path.write_bytes(data)
    return len(files)
