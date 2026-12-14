"""Story 7.4 follow-up (FR-52; AD-7, AD-8): `paths` relocates the Baseline, relative to the project root.

AD-8: `paths.baseline` defaults to `<paths.root>/governance/uxui-baseline.json` (Story 5.6 AC 1) and the command owning
the entry moves it when `paths` changes. The Framework zone admits the Baseline by its reserved file name outside the
Framework's own directories, so the Journal and recovery accept it there and still refuse any other repo path.
Fixture: the staged Reference consumer `enterprise` with a git root and a Lock (`tests.sweep_repos`).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture, read_config, write_config
from tests.sweep_repos import sweep_repo, verify
from uxui_cli.cli import bundled_trust_catalog
from uxui_cli.frameworkdata import has_open_journal, open_runtime
from uxui_cli.lifecycle import BaselineRequest, baseline_project, framework_zone, recover_incomplete_transaction
from uxui_cli.kernel import UxuiError
from uxui_cli.main import main

DEFAULT_REL = "governance/uxui-baseline.json"
ROOTED_REL = "docs/uxui/governance/uxui-baseline.json"
MANIFEST_REL = ".uxui/managed-files.json"
TX_DIR = ".uxui/transactions/"  # the Transaction directory (lock, ignore file) stays
RAW_CSS = ".x { color: #ff0000; }\n"
DENIED = "PATH_BOUNDARY_DENIED"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _repo(enterprise: Path, dest: Path, **paths: str) -> Path:
    repo = sweep_repo(enterprise, dest, {"src/bad.css": RAW_CSS}, release=True)
    if paths:
        cfg = read_config(repo)
        write_config(repo, {**cfg, "paths": {**cfg.get("paths", {}), **paths}})
    return repo


def _set_paths(repo: Path, **paths: str) -> None:
    cfg = read_config(repo)
    write_config(repo, {**cfg, "paths": {**{k: v for k, v in cfg.get("paths", {}).items() if k not in paths},
                                          **{k: v for k, v in paths.items() if v}}})


def _baseline(capsys: pytest.CaptureFixture[str], repo: Path) -> tuple[int, dict[str, Any]]:
    code = main(["baseline", "--project", str(repo), "--apply", "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    return code, env


def _record(repo: Path, text: str, **kw: Any) -> dict[str, Any]:
    """`baseline_project` with a fixed Baseline text (the lifecycle half of `uxui baseline`)."""
    catalog = bundled_trust_catalog()
    runtime = open_runtime(repo, catalog)
    return baseline_project(repo, BaselineRequest(apply=True), render=lambda _: (text, {}), based_on_lock=runtime.lock,
                            runtime_digest=runtime.digest, trust_catalog=catalog, **kw)


def _baseline_entries(repo: Path) -> dict[str, Any]:
    files = json.loads((repo / MANIFEST_REL).read_text(encoding="utf-8"))["files"]
    return {rel: meta for rel, meta in files.items() if meta.get("source") == "baseline"}


def _tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes()
            for p in sorted(root.rglob("*")) if p.is_file() and ".git/" not in p.as_posix()}


def test_story_7_4_followup_paths_root_places_the_baseline_under_it(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r", root="docs/uxui")
    code, env = _baseline(capsys, repo)
    assert (code, env["baselinePath"], env["fileAction"]) == (0, ROOTED_REL, "create"), env
    assert (repo / ROOTED_REL).is_file() and not (repo / DEFAULT_REL).exists()
    assert list(_baseline_entries(repo)) == [ROOTED_REL]
    out, _ = verify(repo)
    assert out["status"] == "NO_NEW_ISSUES" and out["baselinedIssueCount"] > 0, out


@pytest.mark.parametrize("declared", ["../outside/uxui-baseline.json", "/tmp/uxui-baseline.json",
                                      "docs/baseline.json", ".uxui/uxui-baseline.json",
                                      "vendor/rulebook/uxui-baseline.json", ".claude/skills/uxui-baseline.json"])
def test_story_7_4_followup_baseline_outside_the_project_or_in_framework_dirs_is_denied(
        declared: str, enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r", baseline=declared)
    before = _tree(repo)
    code, env = main(["baseline", "--project", str(repo), "--apply", "--json"]), json.loads(capsys.readouterr().out)
    assert code == 2 and env["reasonCode"] in (DENIED, "CONFIG_INVALID"), env
    if declared.endswith("/uxui-baseline.json") and not declared.startswith(("/", "..")):
        assert env["reasonCode"] == DENIED, env
    assert _tree(repo) == before


def test_story_7_4_followup_baseline_through_a_symlink_is_denied(enterprise: Path, tmp_path: Path) -> None:
    repo = _repo(enterprise, tmp_path / "r", baseline="qa/uxui-baseline.json")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (repo / "qa").symlink_to(elsewhere, target_is_directory=True)
    before = _tree(repo)
    with pytest.raises(UxuiError) as caught:
        _record(repo, '{"schemaVersion": 1, "entries": []}\n')
    assert caught.value.reason_code == DENIED and caught.value.exit_code == 2
    assert _tree(repo) == before and list(elsewhere.iterdir()) == []


def test_story_7_4_followup_path_change_moves_the_baseline(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    assert _baseline(capsys, repo)[0] == 0 and (repo / DEFAULT_REL).is_file()
    _set_paths(repo, root="docs/uxui")
    code, env = _baseline(capsys, repo)
    assert code == 0 and env["baselineMoves"] == [{"from": DEFAULT_REL, "to": ROOTED_REL, "action": "deleted"}], env
    assert (repo / ROOTED_REL).is_file() and not (repo / DEFAULT_REL).exists()
    assert list(_baseline_entries(repo)) == [ROOTED_REL]


def test_story_7_4_followup_edited_old_baseline_is_kept_and_reported(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path / "r")
    assert _baseline(capsys, repo)[0] == 0
    edited = (repo / DEFAULT_REL).read_bytes() + b"\n"
    (repo / DEFAULT_REL).write_bytes(edited)
    _set_paths(repo, root="docs/uxui")
    code, env = _baseline(capsys, repo)
    assert code == 0 and env["baselineMoves"] == [{"from": DEFAULT_REL, "to": ROOTED_REL, "action": "kept-modified"}]
    assert (repo / DEFAULT_REL).read_bytes() == edited and list(_baseline_entries(repo)) == [ROOTED_REL]


def test_story_7_4_followup_zone_admits_the_baseline_by_its_reserved_name_only() -> None:
    zone = framework_zone()
    assert zone.contains(ROOTED_REL) and zone.contains("ops/qa/uxui-baseline.json") and zone.contains(DEFAULT_REL)
    for rel in ("package.json", "docs/baseline.json", "docs/uxui/governance/exceptions.json", "../uxui-baseline.json"):
        assert not zone.contains(rel), rel
    assert not zone.is_baseline_file(".uxui/uxui-baseline.json") and not zone.is_named_only(ROOTED_REL)


@pytest.mark.parametrize("stage", ["FILES_WRITTEN", "LOCK_WRITTEN"])
@pytest.mark.parametrize(("paths", "rel"), [({}, DEFAULT_REL), ({"root": "docs/uxui"}, ROOTED_REL)])
def test_story_7_4_followup_crashed_baseline_under_paths_root_recovers_like_the_default_path(
        stage: str, paths: dict[str, str], rel: str, enterprise: Path, tmp_path: Path) -> None:
    """The Journal naming the Baseline under `paths.root` is trusted (no `UNTRUSTED_JOURNAL`) and recovery treats it
    as at the default path: forward keeps the new bytes; backward keeps the created Baseline (no Ownership manifest
    entry proves it yet, Story 7.4 behaviour) and puts every other file back."""
    repo = _repo(enterprise, tmp_path / "r", **paths)
    before = _tree(repo)
    text = '{"schemaVersion": 1, "entries": []}\n'
    with pytest.raises(RuntimeError, match="Injected crash"):
        _record(repo, text, inject_crash_stage=stage)
    report = recover_incomplete_transaction(repo)
    assert report is not None and not has_open_journal(repo), report
    assert (repo / rel).read_text(encoding="utf-8") == text
    if stage == "LOCK_WRITTEN":
        assert report["direction"] == "forward", report
    else:
        assert report["direction"] == "backward" and report["kept"] == [rel], report
        after = {k: v for k, v in _tree(repo).items() if k != rel and not k.startswith(TX_DIR)}
        assert after == {k: v for k, v in before.items() if not k.startswith(TX_DIR)}
