"""Story 6.8 follow-up (FR-6, FR-23; AD-6, AD-8, AD-22): `init` re-run and `rollback` keep the Lock's `tokensExports`.

`update` already kept the record. `init` run again on an installed project keeps it too. `rollback` keeps, per
format, the Backup slot Lock's path, else the current one, and renders those exports from the slot's Runtime, so the
files match the Runtime it restores (`tokens.is_framework_token_file` holds afterwards). Releases are fake alpha.1
ZIPs whose Runtime carries the Framework's `tokens/` (one value changed in the second release). CLI child only.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_fake_consumer_zip
from tests.lifecycle_guards.consumer import Release, init, ok, refused, rollback, update
from tests.frameworkdata.trust import trusting
from uxui_cli.frameworkdata import OpenedRuntime, bundled_trust_catalog, open_runtime
from uxui_cli.tokens import export_files, is_framework_token_file, token_set_from_dir

ROOT = Path(__file__).resolve().parents[1]
R1, R2 = "4.0.0-alpha.1", "4.0.0-alpha.2"
LOCK_REL = ".uxui/lock.json"
MANIFEST_REL = ".uxui/managed-files.json"
# A semantic token whose value the second release changes, so the two Runtimes render different exports.
CHANGED_TOKEN = ("semantic", "border", "control-width")
CHANGED_VALUE = "{primitive.border.2}"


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
    base = tmp_path_factory.mktemp("token-releases")
    return {R1: _token_release(base, R1, changed=False), R2: _token_release(base, R2, changed=True)}


def _export(project: Path, out: str, releases: dict[str, Release] | None = None) -> None:
    trust = tuple(r.zip_path for r in (releases or {}).values())  # `open_runtime` checks the Trust catalog
    ok(run_cli("tokens", "export", "--project", project, "--format", "ts", "--out", out, "--apply", "--json",
               trust_zips=trust))


def _record(project: Path) -> dict[str, str]:
    lock = json.loads((project / LOCK_REL).read_text(encoding="utf-8"))
    return {e["format"]: e["path"] for e in lock.get("tokensExports", [])}


def _rendered(release_src: Path, out: str) -> bytes:
    ((_, text),) = export_files(token_set_from_dir(release_src / "tokens"), "ts", out).items()
    return text.encode("utf-8")


def _src(releases: dict[str, Release], version: str) -> Path:
    return releases[version].zip_path.parent.parent / f"src-{version}"


def _opened(project: Path, releases: dict[str, Release]) -> OpenedRuntime:
    return open_runtime(project, trusting(*(r.zip_path for r in releases.values())))


def _manifest_files(project: Path) -> dict[str, dict[str, str]]:
    return json.loads((project / MANIFEST_REL).read_text(encoding="utf-8"))["files"]


def _project(tmp_path: Path, releases: dict[str, Release]) -> Path:
    project = tmp_path / "app"
    project.mkdir()
    ok(init(project, releases[R1]))
    return project


def test_story_6_8_followup_init_rerun_keeps_tokens_exports(tmp_path: Path) -> None:
    project = tmp_path / "app"
    project.mkdir()
    ok(run_cli("init", "--project", project, "--agents", "claude", "--apply", "--json"))
    _export(project, "src")
    before = (project / "src/tokens.ts").read_bytes()
    ok(run_cli("init", "--project", project, "--apply", "--json"))
    assert _record(project) == {"ts": "src/tokens.ts"}
    assert _manifest_files(project)["src/tokens.ts"]["source"] == "tokens-export"
    assert (project / "src/tokens.ts").read_bytes() == before
    rt = open_runtime(project, bundled_trust_catalog())
    assert is_framework_token_file("src/tokens.ts", before, rt)


def test_story_6_8_followup_rollback_takes_the_slot_record_and_renders_from_the_slot_runtime(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases)
    _export(project, "lib", releases)
    ok(update(project, releases[R2]))  # the R1 slot Lock records lib/tokens.ts
    _export(project, "src", releases)  # moves the export to src/ and renders it from R2
    assert _record(project) == {"ts": "src/tokens.ts"} and not (project / "lib/tokens.ts").exists()
    env = ok(rollback(project, R1))
    assert _record(project) == {"ts": "lib/tokens.ts"}, env
    assert env["tokensExports"] == [{"format": "ts", "path": "lib/tokens.ts"}]
    data = (project / "lib/tokens.ts").read_bytes()
    assert data == _rendered(_src(releases, R1), "lib") != _rendered(_src(releases, R2), "lib")
    assert not (project / "src/tokens.ts").exists(), "the moved export's old file is deleted"
    files = _manifest_files(project)
    assert "src/tokens.ts" not in files
    assert files["lib/tokens.ts"] == {"sha256": hashlib.sha256(data).hexdigest(), "owner": "framework",
                                     "source": "tokens-export"}
    assert is_framework_token_file("lib/tokens.ts", data, _opened(project, releases))


def test_story_6_8_followup_rollback_keeps_the_current_record_when_the_slot_has_none(
        tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases)
    ok(update(project, releases[R2]))  # the R1 slot Lock records no export
    _export(project, "src", releases)
    env = ok(rollback(project, R1))
    assert _record(project) == {"ts": "src/tokens.ts"}, env
    data = (project / "src/tokens.ts").read_bytes()
    assert data == _rendered(_src(releases, R1), "src")
    assert _manifest_files(project)["src/tokens.ts"]["sha256"] == hashlib.sha256(data).hexdigest()
    assert is_framework_token_file("src/tokens.ts", data, _opened(project, releases))


def test_story_6_8_followup_rollback_refuses_a_hand_edited_export(tmp_path: Path, releases: dict[str, Release]) -> None:
    project = _project(tmp_path, releases)
    ok(update(project, releases[R2]))
    _export(project, "src", releases)
    edited = (project / "src/tokens.ts").read_bytes() + b"export const RED = '#ff0000'\n"
    (project / "src/tokens.ts").write_bytes(edited)
    env = refused(rollback(project, R1), "MODIFIED_MANAGED_FILE")
    assert env["paths"] == ["src/tokens.ts"] or "src/tokens.ts" in json.dumps(env), env
    assert (project / "src/tokens.ts").read_bytes() == edited
    assert json.loads((project / LOCK_REL).read_text(encoding="utf-8"))["runtimeVersion"] == R2
