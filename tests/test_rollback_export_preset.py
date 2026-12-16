"""A6-R1 (FR-6, FR-23; AD-6, AD-8): `rollback` re-renders a token export in the visual preset it had.

alpha.5 rendered every export of the Backup slot with the default preset, so a `--preset clarity` TypeScript export came
back with the default colors and nothing said so. Releases: `tests/test_tokens_export_lifecycle.py` (one token changed
in the second), plus a first release without the `clarity` preset. CLI child only.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import build_fake_consumer_zip
from tests.lifecycle_guards.consumer import Release, init, ok, refused, rollback, update
from tests.test_tokens_export_lifecycle import LOCK_REL, R1, R2, _src, releases  # noqa: F401  (module fixture)
from uxui_cli.tokens import export_files, token_set_from_dir

CLARITY, DEFAULT = "clarity", "default"
TS, V3 = "src/tokens.ts", "src/tailwind-preset.js"
PRIVATE, PRIVATE_BYTES = "notes/private.txt", b"user file\n"


def _export(project: Path, rels: dict[str, Release], preset: str, fmt: str = "ts") -> None:  # noqa: F811
    ok(run_cli("tokens", "export", "--project", project, "--format", fmt, "--out", "src", "--preset", preset, "--apply",
               "--json", trust_zips=tuple(r.zip_path for r in rels.values())))


def _text(rels: dict[str, Release], version: str, preset: str, fmt: str = "ts") -> tuple[str, bytes]:  # noqa: F811
    tokens = token_set_from_dir(_src(rels, version) / "tokens", preset=preset)
    ((rel, text),) = export_files(tokens, fmt, "src").items()
    return rel, text.encode("utf-8")


def _project(tmp_path: Path, first: Release) -> Path:
    project = tmp_path / "app"
    (project / "notes").mkdir(parents=True)
    (project / PRIVATE).write_bytes(PRIVATE_BYTES)
    ok(init(project, first))
    return project


def _tree(project: Path) -> dict[str, bytes]:
    return {p.relative_to(project).as_posix(): p.read_bytes() for p in sorted(project.rglob("*")) if p.is_file()}


def test_a6_r1_rollback_keeps_the_explicit_preset(tmp_path: Path, releases: dict[str, Release]) -> None:  # noqa: F811
    project = _project(tmp_path, releases[R1])
    before = json.loads((project / LOCK_REL).read_text(encoding="utf-8"))
    ok(update(project, releases[R2]))
    _export(project, releases, CLARITY)  # the config names no preset: only `--preset` says it
    ok(rollback(project, R1))
    want = _text(releases, R1, CLARITY)[1]
    assert (project / TS).read_bytes() == want != _text(releases, R1, DEFAULT)[1]
    after = json.loads((project / LOCK_REL).read_text(encoding="utf-8"))
    assert (after["runtimeVersion"], after["runtimeDigest"]) == (before["runtimeVersion"], before["runtimeDigest"])
    assert (project / PRIVATE).read_bytes() == PRIVATE_BYTES


def test_a6_r1_each_format_keeps_its_own_preset(tmp_path: Path, releases: dict[str, Release]) -> None:  # noqa: F811
    project = _project(tmp_path, releases[R1])
    ok(update(project, releases[R2]))
    _export(project, releases, DEFAULT, "tailwind-v3")
    _export(project, releases, CLARITY)
    ok(rollback(project, R1))
    for preset, fmt in ((CLARITY, "ts"), (DEFAULT, "tailwind-v3")):
        rel, want = _text(releases, R1, preset, fmt)
        assert (project / rel).read_bytes() == want


def test_a6_r1_an_export_older_than_the_update_comes_back_unchanged(tmp_path: Path,
                                                                    releases: dict[str, Release]) -> None:  # noqa: F811
    project = _project(tmp_path, releases[R1])
    _export(project, releases, CLARITY)
    before = (project / TS).read_bytes()
    ok(update(project, releases[R2]))  # `update` does not rewrite exports: only the slot renders these bytes
    ok(rollback(project, R1))
    assert (project / TS).read_bytes() == before


def test_a6_r1_a_deleted_export_is_restored_in_its_recorded_preset(tmp_path: Path,
                                                                   releases: dict[str, Release]) -> None:  # noqa: F811
    project = _project(tmp_path, releases[R1])
    ok(update(project, releases[R2]))
    _export(project, releases, CLARITY)
    (project / TS).unlink()
    ok(rollback(project, R1))
    assert (project / TS).read_bytes() == _text(releases, R1, CLARITY)[1]


def test_a6_r1_a_hand_edited_export_is_refused_before_any_write(tmp_path: Path,
                                                                releases: dict[str, Release]) -> None:  # noqa: F811
    project = _project(tmp_path, releases[R1])
    ok(update(project, releases[R2]))
    _export(project, releases, CLARITY)
    (project / TS).write_bytes((project / TS).read_bytes() + b"// mine\n")
    before = _tree(project)
    refused(rollback(project, R1), "MODIFIED_MANAGED_FILE")
    assert _tree(project) == before


@pytest.fixture
def old_release(tmp_path: Path, releases: dict[str, Release]) -> Release:  # noqa: F811
    """`R1` as a release from before the `clarity` preset."""
    src = tmp_path / "src-old"
    shutil.copytree(_src(releases, R1), src)
    shutil.rmtree(src / "tokens" / "presets")
    zip_path, sha = build_fake_consumer_zip(tmp_path / "old", R1, source=src)
    return Release(R1, zip_path, sha)


def test_a6_r1_a_slot_without_the_preset_is_refused_not_defaulted(tmp_path: Path, releases: dict[str, Release],  # noqa: F811
                                                                  old_release: Release) -> None:
    project = _project(tmp_path, old_release)
    ok(update(project, releases[R2]))
    _export(project, releases, CLARITY)
    before = _tree(project)
    env = refused(rollback(project, R1), "CONFLICT_OR_TRUST_FAILURE")
    assert CLARITY in json.dumps(env) and _tree(project) == before
