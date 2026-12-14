"""Story 2.13 follow-up (FR-8; AD-6, AD-8; LC-10 `fixTests`): every write command refuses a repo-edited Ownership
manifest that lists a path outside the project, before it plans: `MALFORMED_MANIFEST`, exit 4, nothing changed.

`repair` and the `rollback`/`update` flags used here exist only after alpha.1, so these are post-fix tests.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import build_fake_consumer_zip

R1_VERSION = "4.0.0-alpha.1"
R2_VERSION = "4.0.0-alpha.2"
R3_VERSION = "4.0.0-alpha.3"


def _ok(*argv: object) -> None:
    proc = run_cli(*argv, "--json")
    assert proc.returncode == 0, proc.stdout + proc.stderr


def _tree(path: Path) -> dict[str, str]:
    return {p.relative_to(path).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else "dir"
            for p in sorted(path.rglob("*"))}


@pytest.mark.parametrize("entry", ["dotdot", "absolute"])
@pytest.mark.parametrize("command", ["init", "update", "rollback", "repair"])
def test_LC_10_write_command_refuses_a_manifest_path_outside_the_project(
    tmp_path: Path, command: str, entry: str
) -> None:
    project = tmp_path / "consumer"
    project.mkdir()
    zips = {v: build_fake_consumer_zip(tmp_path / v, v) for v in (R1_VERSION, R2_VERSION, R3_VERSION)}
    r1_zip, r1_sha = zips[R1_VERSION]
    r2_zip, r2_sha = zips[R2_VERSION]
    _ok("init", "--project", project, "--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha, "--apply")
    _ok("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha, "--apply")
    outside = tmp_path / "outside-empty-dir"
    outside.mkdir()
    manifest_path = project / ".uxui/managed-files.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["directories"] = ["../outside-empty-dir" if entry == "dotdot" else str(outside)]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    before_inside, before_outside = _tree(project), _tree(tmp_path)

    argv: dict[str, tuple[object, ...]] = {
        "init": ("--agents", "claude", "--artifact", r1_zip, "--sha256", r1_sha),
        "update": ("--to", R3_VERSION, "--artifact", zips[R3_VERSION][0], "--sha256", zips[R3_VERSION][1]),
        "rollback": ("--to", R1_VERSION),
        "repair": (),
    }
    proc = run_cli(command, "--project", project, *argv[command], "--apply", "--json")
    assert proc.returncode == 4, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["reasonCode"] == "MALFORMED_MANIFEST"
    assert outside.is_dir()
    assert _tree(project) == before_inside and _tree(tmp_path) == before_outside
