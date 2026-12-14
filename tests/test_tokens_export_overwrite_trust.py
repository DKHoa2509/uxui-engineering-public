"""Story 6.8 follow-up (FR-5, FR-23; AD-6, AD-8): `tokens export` and `rollback` never overwrite a user's export-named file.

The Lock's `tokensExports` and the Ownership manifest are repo-editable: forged together they point a re-export at the
user's own `src/tokens.ts`. An existing file the zone admits by its export file name alone is replaced only when its
bytes equal the new export or an export rebuilt from a trusted Runtime (installed, or an intact trusted Backup slot);
otherwise the whole command stops with `MODIFIED_MANAGED_FILE` and nothing outside `.uxui/transactions/` changes.
Commands run through the CLI.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_fake_consumer_zip
from tests.lifecycle_guards.consumer import (Release, init, ok, outside_transactions, refused, rollback, tree_state,
                                             update)

ROOT = Path(__file__).resolve().parents[1]
R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
TS_REL = "src/tokens.ts"
USER_TS = b"export const brand = '#ff0000'\n"
LOCK_REL = ".uxui/lock.json"
MANIFEST_REL = ".uxui/managed-files.json"
REFUSED = "MODIFIED_MANAGED_FILE"
# A semantic token the second release changes, so the two Runtimes render different exports.
CHANGED_TOKEN = ("semantic", "border", "control-width")
CHANGED_VALUE = "{primitive.border.2}"


def _forge(project: Path) -> None:
    """The user's own `src/tokens.ts`, a manifest entry with its real hash and a Lock record naming it."""
    (project / TS_REL).parent.mkdir(parents=True, exist_ok=True)
    (project / TS_REL).write_bytes(USER_TS)
    manifest = json.loads((project / MANIFEST_REL).read_text(encoding="utf-8"))
    manifest["files"][TS_REL] = {"sha256": hashlib.sha256(USER_TS).hexdigest(), "owner": "framework",
                                 "source": "tokens-export"}
    (project / MANIFEST_REL).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    lock = json.loads((project / LOCK_REL).read_text(encoding="utf-8"))
    lock["tokensExports"] = [{"format": "ts", "path": TS_REL}]
    (project / LOCK_REL).write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")


def _export(project: Path, *args: str, trust: tuple[Path, ...] = ()) -> subprocess.CompletedProcess[str]:
    return run_cli("tokens", "export", "--project", project, "--format", "ts", *args, "--apply", "--json",
                   trust_zips=trust)


@pytest.fixture()
def project(tmp_path: Path) -> Path:
    root = tmp_path / "app"
    root.mkdir()
    ok(run_cli("init", "--project", root, "--agents", "claude", "--apply", "--json"))
    return root


@pytest.mark.parametrize("args", [(), ("--out", "src")], ids=["recorded-path", "explicit-out"])
def test_story_6_8_followup_tokens_export_refuses_to_overwrite_a_forged_user_file(
        args: tuple[str, ...], project: Path) -> None:
    _forge(project)
    before = outside_transactions(tree_state(project))
    env = refused(_export(project, *args), REFUSED)
    assert TS_REL in env["paths"], env
    assert outside_transactions(tree_state(project)) == before
    assert (project / TS_REL).read_bytes() == USER_TS


def test_story_6_8_followup_tokens_export_refuses_a_hand_edited_export(project: Path) -> None:
    ok(_export(project, "--out", "src"))
    edited = (project / TS_REL).read_bytes() + b"export const RED = '#ff0000'\n"
    (project / TS_REL).write_bytes(edited)
    refused(_export(project), REFUSED)
    assert (project / TS_REL).read_bytes() == edited


def _token_release(base: Path, version: str, *, changed: bool) -> Release:
    src = base / f"src-{version}"
    shutil.copytree(FAKE_CONSUMER_ROOT, src)
    shutil.copytree(ROOT / "tokens", src / "tokens")
    if changed:
        path = src / "tokens" / "semantic.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        node = doc
        for key in CHANGED_TOKEN:
            node = node[key]
        node["$value"] = CHANGED_VALUE
        path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    zip_path, sha = build_fake_consumer_zip(base / version, version, source=src)
    return Release(version, zip_path, sha)


@pytest.fixture(scope="module")
def releases(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Release]:
    base = tmp_path_factory.mktemp("overwrite-trust-releases")
    return {R1: _token_release(base, R1, changed=False), R2: _token_release(base, R2, changed=True)}


def _installed(tmp_path: Path, releases: dict[str, Release]) -> Path:
    project = tmp_path / "app"
    project.mkdir()
    ok(init(project, releases[R1]))
    return project


def test_story_6_8_followup_reexport_over_an_export_of_an_earlier_trusted_runtime(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    trust = tuple(r.zip_path for r in releases.values())
    ok(_export(project, "--out", "src", trust=trust))
    old = (project / TS_REL).read_bytes()
    ok(update(project, releases[R2]))  # the R1 Runtime now lives only in the Backup slot
    env = ok(_export(project, trust=trust))
    assert (project / TS_REL).read_bytes() != old, env
    assert {"path": TS_REL, "format": "ts", "action": "replace"} in env["files"], env


def test_story_6_8_followup_rollback_refuses_to_overwrite_a_forged_user_file(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _installed(tmp_path, releases)
    ok(update(project, releases[R2]))
    _forge(project)
    before = outside_transactions(tree_state(project))
    env = refused(rollback(project, R1), REFUSED)
    assert TS_REL in env["paths"], env
    assert outside_transactions(tree_state(project)) == before
    assert (project / TS_REL).read_bytes() == USER_TS
