"""Hand-made Release artifacts for the Story 2.11 intake tests (FR-7, FR-9; LC-08, LC-12, LC-14, LC-16).

`build_zip` writes the fake consumer tree (`tests/ledger/fake-consumer`) plus extra members whose names no file
system has to hold (`CON`, `a:b.md`, `trail.`, NFC and NFD twins): the ZIP is written from bytes, never from a
directory. The `MANIFEST.json` of the ZIP lists the extra files or leaves them out (`listed`), so a test shows the
CLI refuses a member for its name or for its absence from the Artifact manifest, not for a broken descriptor.
Standard library only; no `uxui_cli` import.
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_manifest
from tests.lifecycle_guards.consumer import Release

# Unix mode bits of a directory member (a ZIP directory entry ends with `/`).
DIRECTORY_MODE = 0o040755
REGULAR_FILE_MODE = 0o100644
FIXED_ZIP_DATE = (2026, 12, 7, 0, 0, 0)
UNIX_CREATE_SYSTEM = 3


def fake_consumer_files(root: Path = FAKE_CONSUMER_ROOT) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"}


def _entry(name: str, mode: int) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, FIXED_ZIP_DATE)
    info.external_attr = mode << 16
    info.create_system = UNIX_CREATE_SYSTEM
    return info


def build_zip(out: Path, version: str, files: dict[str, bytes], *, listed: dict[str, bytes] | None = None,
              dirs: tuple[str, ...] = ()) -> Release:
    """ZIP of `files` under one top directory; `MANIFEST.json` lists `listed` (default: every file of `files`)."""
    descriptor = build_manifest(files if listed is None else listed, version)
    top = f"uxui-engineering-{version}-consumer"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w") as zf:
        for d in dirs:
            zf.writestr(_entry(f"{top}/{d}/", DIRECTORY_MODE), b"")
        for rel in sorted(files):
            zf.writestr(_entry(f"{top}/{rel}", REGULAR_FILE_MODE), files[rel])
        text = json.dumps(descriptor, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
        zf.writestr(_entry(f"{top}/MANIFEST.json", REGULAR_FILE_MODE), text.encode("utf-8"))
    return Release(version, out, hashlib.sha256(out.read_bytes()).hexdigest())


def with_extra(out: Path, version: str, extra: dict[str, bytes], *, listed: bool, dirs: tuple[str, ...] = ()) -> Release:
    """The fake consumer tree plus `extra`; the descriptor lists the extra files only when `listed`."""
    base = fake_consumer_files()
    files = {**base, **extra}
    return build_zip(out, version, files, listed=files if listed else base, dirs=dirs)
