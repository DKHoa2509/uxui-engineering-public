"""Story 6.8 follow-up (FR-5, FR-8, FR-23; AD-7, AD-8): no write command deletes a user's own export-named file.

The Framework zone admits `tokens export` file names (`tokens.ts`, ...) in any directory, and the Ownership manifest is
repo-editable: a forged entry may carry the real hash of the user's own `src/tokens.ts`. `uninstall`, `update`,
`rollback` and `tokens export` (a moved export's old file) delete such a file only when its bytes equal the export
rebuilt from the trusted (Lock-pinned) Runtime; otherwise it stays (`uninstall` lists it in `retainedModifiedFiles`).
Commands run through the CLI.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_fake_consumer_zip
from tests.lifecycle_guards.consumer import Release, init, ok, rollback, uninstall, update

ROOT = Path(__file__).resolve().parents[1]
R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
TS_REL = "src/tokens.ts"
USER_TS = b"export const brand = '#ff0000'\n"
MANIFEST_REL = ".uxui/managed-files.json"
SOURCES = ("tokens-export", "runtime")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _forge(project: Path, rel: str, data: bytes, source: str) -> None:
    path = project / MANIFEST_REL
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["files"][rel] = {"sha256": _sha(data), "owner": "framework", "source": source}
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def _user_file(project: Path, data: bytes = USER_TS) -> None:
    (project / TS_REL).parent.mkdir(parents=True, exist_ok=True)
    (project / TS_REL).write_bytes(data)


def _export(project: Path, out: str) -> None:
    ok(run_cli("tokens", "export", "--project", project, "--format", "ts", "--out", out, "--apply", "--json"))


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    root.mkdir()
    ok(run_cli("init", "--project", root, "--agents", "claude", "--apply", "--json"))
    return root


@pytest.mark.parametrize("source", SOURCES)
def test_story_6_8_followup_uninstall_keeps_user_tokens_ts_behind_a_forged_manifest_entry(
        source: str, project: Path) -> None:
    _user_file(project)
    _forge(project, TS_REL, USER_TS, source)
    env = ok(uninstall(project))
    assert (project / TS_REL).read_bytes() == USER_TS, env
    assert TS_REL not in env["managedFilesToRemove"], env
    assert TS_REL in env["retainedModifiedFiles"], env


def test_story_6_8_followup_uninstall_removes_a_genuine_export(project: Path) -> None:
    _export(project, "src")
    env = ok(uninstall(project))
    assert not (project / TS_REL).exists(), env
    assert TS_REL in env["managedFilesToRemove"], env


def test_story_6_8_followup_tokens_export_move_keeps_user_file_behind_a_forged_entry(project: Path) -> None:
    """The Lock records `src/tokens.ts`; the user replaced it with their own file and the manifest hash was forged."""
    _export(project, "src")
    _user_file(project)
    _forge(project, TS_REL, USER_TS, "tokens-export")
    env = ok(run_cli("tokens", "export", "--project", project, "--format", "ts", "--out", "lib", "--apply", "--json"))
    assert (project / TS_REL).read_bytes() == USER_TS, env
    assert TS_REL not in env["filesDeleted"], env


def test_story_6_8_followup_tokens_export_move_deletes_the_genuine_old_file(project: Path) -> None:
    _export(project, "src")
    env = ok(run_cli("tokens", "export", "--project", project, "--format", "ts", "--out", "lib", "--apply", "--json"))
    assert not (project / TS_REL).exists() and (project / "lib/tokens.ts").is_file(), env
    assert env["filesDeleted"] == [TS_REL], env


def _token_release(base: Path, version: str) -> Release:
    src = base / f"src-{version}"
    shutil.copytree(FAKE_CONSUMER_ROOT, src)
    shutil.copytree(ROOT / "tokens", src / "tokens")
    zip_path, sha = build_fake_consumer_zip(base / version, version, source=src)
    return Release(version, zip_path, sha)


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("uninstall-trust-releases")
    return {v: _token_release(base, v) for v in (R1, R2)}


def test_story_6_8_followup_update_keeps_user_tokens_ts_behind_a_forged_runtime_entry(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "app"
    project.mkdir()
    ok(init(project, releases[R1]))
    _user_file(project)
    _forge(project, TS_REL, USER_TS, "runtime")
    env = ok(update(project, releases[R2]))
    assert (project / TS_REL).read_bytes() == USER_TS, env
    assert TS_REL not in env["filesDeleted"], env


def test_story_6_8_followup_rollback_keeps_user_tokens_ts_behind_a_forged_runtime_entry(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = tmp_path / "app"
    project.mkdir()
    ok(init(project, releases[R1]))
    ok(update(project, releases[R2]))
    _user_file(project)
    _forge(project, TS_REL, USER_TS, "runtime")
    env = ok(rollback(project, R1))
    assert (project / TS_REL).read_bytes() == USER_TS, env
    assert TS_REL not in env["filesDeleted"], env
