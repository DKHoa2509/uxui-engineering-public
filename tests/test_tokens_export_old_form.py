"""A Tailwind v4 export written before 4.0.0-alpha.8 (`--duration-*`) is still a Framework file (FR-23; AD-6, AD-8).

alpha.8 writes `--transition-duration-*`. `rollback` tells an export's preset from its bytes, so without the old form
every project that had exported for Tailwind v4 and then updated could not roll back. CLI child only.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.lifecycle_guards.consumer import Release, init, ok, rollback, update
from tests.test_rollback_export_preset import CLARITY, DEFAULT, _export, _text
from tests.test_tokens_export_lifecycle import R1, R2, _src, releases  # noqa: F401  (module fixture)
from uxui_cli.frameworkdata import bundled_trust_catalog, open_runtime
from uxui_cli.tokens import is_framework_token_file, runtime_export_hashes

V4, FMT = "src/tailwind-theme.css", "tailwind-v4"
MANIFEST = ".uxui/managed-files.json"


def _old_form(data: bytes) -> bytes:
    lines = [line.replace(b"--transition-duration-", b"--duration-", 1) for line in data.split(b"\n")]
    start = next(i for i, line in enumerate(lines) if line.startswith(b"@theme")) + 1
    lines[start:-2] = sorted(lines[start:-2], key=lambda line: line.split(b":")[0])
    return b"\n".join(lines)


def _project(tmp_path: Path, rels: dict[str, Release], preset: str) -> tuple[Path, bytes]:  # noqa: F811
    """A project of `R1` whose recorded export has the bytes alpha.7 wrote."""
    project = tmp_path / "app"
    project.mkdir()
    ok(init(project, rels[R1]))
    _export(project, rels, preset, FMT)
    old = _old_form((project / V4).read_bytes())
    assert b"--transition-duration-" not in old and b"  --duration-fast: " in old
    (project / V4).write_bytes(old)
    manifest = json.loads((project / MANIFEST).read_text(encoding="utf-8"))
    manifest["files"][V4]["sha256"] = hashlib.sha256(old).hexdigest()
    (project / MANIFEST).write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return project, old


@pytest.mark.parametrize("preset", [DEFAULT, CLARITY])
def test_rollback_gives_an_old_export_back_unchanged(tmp_path: Path, releases: dict[str, Release],  # noqa: F811
                                                     preset: str) -> None:
    project, old = _project(tmp_path, releases, preset)
    ok(update(project, releases[R2]))
    ok(rollback(project, R1))
    assert (project / V4).read_bytes() == old


def test_rollback_after_a_new_export_keeps_the_new_names(tmp_path: Path, releases: dict[str, Release]) -> None:  # noqa: F811
    project, _ = _project(tmp_path, releases, CLARITY)
    ok(update(project, releases[R2]))
    _export(project, releases, CLARITY, FMT)
    ok(rollback(project, R1))
    assert (project / V4).read_bytes() == _text(releases, R1, CLARITY, FMT)[1]


def test_an_old_export_is_proven_and_an_edited_one_is_not(tmp_path: Path, releases: dict[str, Release]) -> None:  # noqa: F811
    tree = _src(releases, R1)
    old = _old_form(_text(releases, R1, CLARITY, FMT)[1])
    hashes = runtime_export_hashes(tree)
    assert hashlib.sha256(old).hexdigest() in hashes
    assert hashlib.sha256(old + b"/* mine */\n").hexdigest() not in hashes


def test_an_old_export_in_the_lock_is_a_framework_token_file(tmp_path: Path) -> None:
    project = tmp_path / "app"
    project.mkdir()
    ok(run_cli("init", "--project", project, "--agents", "claude", "--apply", "--json"))
    _export(project, {}, CLARITY, FMT)
    old = _old_form((project / V4).read_bytes())
    runtime = open_runtime(project, bundled_trust_catalog())
    assert is_framework_token_file(V4, old, runtime)
    assert not is_framework_token_file(V4, old + b"a{color:red}\n", runtime)
    assert not is_framework_token_file("src/other.css", old, runtime)
