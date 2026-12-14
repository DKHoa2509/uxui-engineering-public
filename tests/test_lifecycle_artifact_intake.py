"""Story 2.11 (FR-7, FR-9; AD-4, AD-20; LC-08, LC-12, LC-14, LC-16): each Release artifact is read exactly once.

`install --apply` hashes the bytes it read and extracts those same bytes (LC-08, in-process: the test patches the
hash function to swap the ZIP on disk right after hashing). The extracted tree and the installed Runtime are checked
against the Artifact manifest with no skip list (LC-12). Member names unsafe on some OS, NFC/casefold twins and a
member that is both file and directory stop the command with exit 4 before any file is extracted (LC-14, LC-16).
CLI runs go through `tests.ledger.cli.run_cli`, which trusts the Runtime of every `--artifact` ZIP (Story 2.10b).
"""
from __future__ import annotations

import inspect
import json
import os
import unicodedata
from pathlib import Path

import pytest

from tests.frameworkdata.trust import trusting
from tests.ledger.cli import run_cli
from tests.lifecycle_guards.archives import build_zip, fake_consumer_files, with_extra
from tests.lifecycle_guards.consumer import HOSTS, Release, install, ok, refused, tree_state
from uxui_cli import frameworkdata as fd
from uxui_cli.kernel import ConflictError, Level, ReasonCode, Status, sha256_bytes
from uxui_cli.lifecycle import validate_and_extract_zip
from uxui_cli.main import main

VERSION = "4.0.0-alpha.1"
VENDOR_REL = "vendor/rulebook"
FIXTURE_SKILL = "skills/uxui-fixture/SKILL.md"
EVIL = b"EVIL INSTRUCTIONS\n"
UNSAFE_NAMES = ("CON", "aux.md", "trail.", "trail ", "a:b.md", "q?.md")
CAFE = "café.md"


def _project(tmp_path: Path, name: str = "consumer") -> Path:
    project = tmp_path / name
    project.mkdir()
    (project / "index.html").write_text("<!doctype html><title>x</title>\n", encoding="utf-8", newline="\n")
    return project


def _original(tmp_path: Path) -> Release:
    return build_zip(tmp_path / "rel" / "artifact.zip", VERSION, fake_consumer_files())


def _refused_install(tmp_path: Path, rel: Release, code: str) -> dict:
    project = _project(tmp_path)
    before = tree_state(project)
    env = refused(install(project, rel), code)
    assert tree_state(project) == before, "the Consumer repo must not change"
    return env


def test_lc_08_zip_swapped_after_hashing_is_never_installed(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                            capsys: pytest.CaptureFixture[str]) -> None:
    rel = _original(tmp_path)
    evil = build_zip(tmp_path / "evil" / "artifact.zip", VERSION, {**fake_consumer_files(), FIXTURE_SKILL: EVIL})
    real_hash = sha256_bytes
    swaps: list[str] = []

    def hash_then_swap(data: bytes) -> str:
        digest = real_hash(data)
        os.replace(evil.zip_path, rel.zip_path)  # the race window: the ZIP on disk changes right after hashing
        swaps.append(digest)
        return digest

    # The hash function intake uses (patched by name: tests reach `lifecycle` only through its barrel).
    monkeypatch.setattr("uxui_cli.lifecycle.artifact.sha256_bytes", hash_then_swap)
    project = _project(tmp_path)
    argv = ["install", "--project", str(project), "--version", VERSION, "--agents", HOSTS, "--artifact",
            str(rel.zip_path), "--sha256", rel.sha256, "--apply", "--json"]
    # Both Runtimes are trusted, so only the read-once intake can keep the swapped ZIP out (AD-4 is not what stops it).
    catalog = trusting(rel.zip_path, evil.zip_path)
    capsys.readouterr()
    code = main(argv, trust_catalog=catalog)
    out = json.loads(capsys.readouterr().out)
    assert swaps == [rel.sha256], "the patched hash function must be the one intake uses"
    assert code in (0, 4), out
    assert all(EVIL not in p.read_bytes() for p in project.rglob("*") if p.is_file()), "swapped ZIP content installed"
    if code == 0:  # installed: exactly the hashed bytes
        assert (project / VENDOR_REL / FIXTURE_SKILL).read_bytes() == fake_consumer_files()[FIXTURE_SKILL]
        assert out["lock"]["assetSha256"] == rel.sha256


@pytest.mark.parametrize("extra", ["node_modules/x.js", ".git/hooks/y"])
def test_story_2_11_unlisted_file_in_artifact_is_manifest_mismatch(tmp_path: Path, extra: str) -> None:
    rel = with_extra(tmp_path / "rel" / "artifact.zip", VERSION, {extra: b"smuggled\n"}, listed=False)
    env = _refused_install(tmp_path, rel, "MANIFEST_MISMATCH")
    assert extra in env["error"]


def test_story_2_11_runtime_tree_check_has_no_skip_list(tmp_path: Path) -> None:
    tree = tmp_path / "tree"
    files = fake_consumer_files()
    for rel, data in files.items():
        (tree / rel).parent.mkdir(parents=True, exist_ok=True)
        (tree / rel).write_bytes(data)
    descriptor = {"version": VERSION, "kind": "consumer", "files": {r: sha256_bytes(d) for r, d in files.items()}}
    (tree / "MANIFEST.json").write_text(json.dumps(descriptor), encoding="utf-8")
    manifest = json.loads((tree / "MANIFEST.json").read_text(encoding="utf-8"))
    fd.verify_package_manifest(tree, manifest)
    for skipped in ("node_modules/x.js", ".git/hooks/y", "__pycache__/z.pyc", ".venv/w", ".pytest_cache/v"):
        extra = tree / skipped
        extra.parent.mkdir(parents=True, exist_ok=True)
        extra.write_bytes(b"x")
        with pytest.raises(ConflictError) as exc:
            fd.verify_package_manifest(tree, manifest)
        assert exc.value.reason_code == "MANIFEST_MISMATCH" and skipped in str(exc.value)
        extra.unlink()
    source = inspect.getsource(fd.verify_package_manifest)
    assert "IGNORED_DIRS" not in source and "skip_dirs" not in source


def test_story_2_11_status_reports_an_extra_file_in_the_installed_runtime(tmp_path: Path) -> None:
    project = _project(tmp_path)
    ok(install(project, _original(tmp_path)))
    status = ok(run_cli("status", "--project", project, "--json"))
    assert status["pinMatch"] is True
    inject = project / VENDOR_REL / "node_modules" / "inject.js"
    inject.parent.mkdir()
    inject.write_bytes(b"globalThis.x = 1;\n")
    status = ok(run_cli("status", "--project", project, "--json"))
    assert status["pinMatch"] is False
    assert "node_modules/inject.js" in status["runtimeIntegrityError"]


@pytest.mark.parametrize("name", UNSAFE_NAMES)
def test_story_2_11_unsafe_member_name_stops_before_extraction(tmp_path: Path, name: str) -> None:
    rel = with_extra(tmp_path / "rel" / "artifact.zip", VERSION, {f"notes/{name}": b"x\n"}, listed=True)
    _refused_install(tmp_path, rel, "ARCHIVE_UNSAFE_NAME")
    dest = tmp_path / "staging"
    with pytest.raises(ConflictError) as exc:
        validate_and_extract_zip(rel.zip_path, dest, expected_sha256=rel.sha256)
    assert exc.value.reason_code == "ARCHIVE_UNSAFE_NAME"
    assert not dest.exists(), "no file may be extracted before the name check"


def test_story_2_11_nfc_nfd_twins_are_duplicate_casefold_on_every_os(tmp_path: Path) -> None:
    nfc, nfd = unicodedata.normalize("NFC", CAFE), unicodedata.normalize("NFD", CAFE)
    assert nfc != nfd
    rel = with_extra(tmp_path / "rel" / "artifact.zip", VERSION, {nfc: b"a\n", nfd.upper(): b"b\n"}, listed=True)
    _refused_install(tmp_path, rel, "ARCHIVE_DUPLICATE_CASEFOLD")
    dest = tmp_path / "staging"
    with pytest.raises(ConflictError) as exc:
        validate_and_extract_zip(rel.zip_path, dest, expected_sha256=rel.sha256)
    assert exc.value.reason_code == "ARCHIVE_DUPLICATE_CASEFOLD"
    assert not dest.exists()


@pytest.mark.parametrize("dirs", [(), ("skills",)])
def test_story_2_11_file_and_directory_on_one_path_is_path_conflict(tmp_path: Path, dirs: tuple[str, ...]) -> None:
    rel = with_extra(tmp_path / "rel" / "artifact.zip", VERSION, {"skills": b"not a directory\n"}, listed=True, dirs=dirs)
    env = _refused_install(tmp_path, rel, "ARCHIVE_PATH_CONFLICT")
    assert env["exitCode"] == 4


def test_story_2_11_new_archive_codes_are_run_blocked_exit_4() -> None:
    for code in ("ARCHIVE_UNSAFE_NAME", "ARCHIVE_PATH_CONFLICT"):
        rc = ReasonCode[code]
        assert (rc.level, rc.status, rc.exit_code) == (Level.RUN, Status.BLOCKED, 4), code
