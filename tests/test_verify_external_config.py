"""Story 5.7 (FR-55; AD-4, AD-5, AD-9, AD-13, AD-16): verify read-only with a config outside the repo.

Every run goes through `uxui_cli.main` in process on copies of the staged Reference consumer `enterprise`
(`tests/test_verify_pass_guarantee.py`). Owner principle: a run with an external config never yields `PASS`.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_pass_guarantee import RAW_COLOR_CSS, _edit_config, _release_repo, _verify, enterprise

__all__ = ["enterprise"]  # module fixture shared with the PASS guarantee tests
RUNTIME_DIR = "vendor/rulebook/"
GIT_TIMEOUT_SEC = 60
GIT_IDENTITY = ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid")
# `git commit` starts a detached `git maintenance run --auto`; Git 2.54 then packs even this small repo while the test
# hashes `.git`. Off for the fixture's own git commands only: git run by `verify` keeps the default, so a write shows.
GIT_NO_BACKGROUND_WRITES = ("-c", "maintenance.auto=false", "-c", "gc.auto=0")
# Directories of the fixture's governance files (`*Ref` paths): an external config reads them next to itself.
GOVERNANCE_DIRS = ("governance", "testing")


def _copy_governance(repo: Path, dest: Path) -> None:
    """The repo's governance files under `dest` (owner decision 2026-12-13: `paths.*` resolve next to an external
    config)."""
    for name in GOVERNANCE_DIRS:
        shutil.copytree(repo / name, dest / name, dirs_exist_ok=True)


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *GIT_IDENTITY, *GIT_NO_BACKGROUND_WRITES, *args], cwd=repo, check=True, capture_output=True,
                   timeout=GIT_TIMEOUT_SEC)


def _tree_hashes(repo: Path) -> dict[str, str]:
    """Every file under `repo` (`.git` included) -> SHA-256 (NFR-3)."""
    return {p.relative_to(repo).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(repo.rglob("*")) if p.is_file() and not p.is_symlink()}


def _gap(env: dict[str, Any], code: str) -> dict[str, Any] | None:
    return next((g for g in env["conformanceGaps"] if g["code"] == code), None)


def _outside(tmp_path: Path, repo: Path, name: str = "design.config.json") -> Path:
    """A byte copy of the repo's own config in a directory outside the repo, its governance files next to it."""
    out = tmp_path / "review" / name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes((repo / "design.config.json").read_bytes())
    _copy_governance(repo, out.parent)
    return out


def _runtime_sweep_only(env: dict[str, Any]) -> bool:
    """Story 6.9b: every Issue is a `raw-literal-sweep` one in the Runtime directory read without a Lock."""
    return bool(env["issues"]) and all(i["checkId"] == "raw-literal-sweep" and i["file"].startswith(RUNTIME_DIR)
                                       for i in env["issues"])


def _uninstalled(enterprise: Path, dest: Path) -> Path:
    """A git repo without Lock (`.uxui/` removed); its config, governance files and copied `vendor/` stay (without a
    Lock the Runtime directory is project content: `SCOPE_EXCLUDED` `runtime-dir-without-lock`; Story 6.9b: its token
    values are raw literals `raw-literal-sweep` reports, `_runtime_sweep_only`)."""
    repo = Path(shutil.copytree(enterprise, dest))
    shutil.rmtree(repo / ".uxui")
    _git(repo, "init", "-q")
    return repo


def test_ac_no_lock_external_config_is_cli_bundled_external_and_writes_nothing(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _uninstalled(enterprise, tmp_path / "repo")
    external = _outside(tmp_path, repo)
    (repo / "design.config.json").unlink()
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "fixture")
    before = _tree_hashes(repo)
    code, env = _verify(capsys, repo, "--config", str(external), "--scope", "full")
    assert _tree_hashes(repo) == before
    assert (env["runtimeTrust"], env["configSource"], env["configPath"]) == ("cli-bundled", "external",
                                                                             str(external.resolve())), env
    assert env["status"] == "FAIL" and _runtime_sweep_only(env), env
    assert _gap(env, "EXTERNAL_CONFIG") == {"code": "EXTERNAL_CONFIG", "count": 1, "detail": str(external.resolve())}
    assert code == 1


def test_ac_byte_copy_outside_the_repo_is_no_new_issues_never_pass(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "repo")
    own_code, own = _verify(capsys, repo, "--scope", "full")
    assert (own_code, own["status"], own["configSource"]) == (0, "PASS", "project"), own
    external = _outside(tmp_path, repo)
    for release, expected_code in ((False, 0), (True, 1)):
        code, env = _verify(capsys, repo, "--scope", "full", "--config", str(external),
                            *(["--release"] if release else []))
        assert (code, env["status"], env["reasonCode"]) == (expected_code, "NO_NEW_ISSUES", "EXTERNAL_CONFIG"), env
        assert env["conformanceGaps"] == [{"code": "EXTERNAL_CONFIG", "count": 1, "detail": str(external.resolve())}]
        assert env["certifiesFullRepo"] is False and env["runtimeTrust"] == own["runtimeTrust"]


@pytest.mark.parametrize("kind", ["tracked", "untracked", "gitignored"])
def test_ac_any_in_repo_config_other_than_the_root_file_is_external(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], kind: str) -> None:
    repo = _uninstalled(enterprise, tmp_path / "repo")
    (repo / "configs").mkdir()
    shutil.move(repo / "design.config.json", repo / "configs" / "strict.json")
    _copy_governance(repo, repo / "configs")
    if kind == "gitignored":
        (repo / ".gitignore").write_text("configs/\n", encoding="utf-8")
    if kind == "untracked":
        _git(repo, "add", "-A", "--", ".", ":!configs")
    else:  # a gitignored file is left out by `git add -A`
        _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "fixture")
    code, env = _verify(capsys, repo, "--config", "configs/strict.json")
    detail = str((repo / "configs" / "strict.json").resolve())
    assert (code, env["status"], env["configSource"]) == (1, "FAIL", "external") and _runtime_sweep_only(env), env
    assert _gap(env, "EXTERNAL_CONFIG") == {"code": "EXTERNAL_CONFIG", "count": 1, "detail": detail}
    # `--scope staged` reads an explicit config from disk, not from the index (it may be untracked or ignored).
    _, staged = _verify(capsys, repo, "--config", "configs/strict.json", "--scope", "staged")
    assert staged["reasonCode"] == "NO_CHANGED_FILES" and staged["configSource"] == "external", staged


@pytest.mark.parametrize("spelling", ["design.config.json", "./design.config.json", "absolute", "symlink"])
def test_ac_only_the_root_design_config_json_is_not_external(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], spelling: str) -> None:
    repo = _release_repo(enterprise, tmp_path / "repo")
    arg = spelling
    if spelling == "absolute":
        arg = str(repo / "design.config.json")
    elif spelling == "symlink":
        link = tmp_path / "link.json"
        os.symlink(repo / "design.config.json", link)
        arg = str(link)
    code, env = _verify(capsys, repo, "--release", "--config", arg)
    assert (code, env["status"], env["configSource"], env["conformanceGaps"]) == (0, "PASS", "project", []), env


def test_ac_external_config_check_keys_follow_the_config_rules(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Story 5.5 rules apply to a `--config` file too: a disabled Check without `reason`/`replacedBy` is refused."""
    repo = _release_repo(enterprise, tmp_path / "repo")
    external = _outside(tmp_path, repo)
    cfg = json.loads(external.read_text(encoding="utf-8"))
    cfg.update(schemaVersion=2, checks={"css-design-values": {"enabled": False}})
    external.write_text(json.dumps(cfg), encoding="utf-8")
    code, env = _verify(capsys, repo, "--config", str(external))
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "CONFIG_INVALID"), env


def test_ac_paths_resolve_from_the_project_root_and_the_repo_config_is_ignored_with_a_warning(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "repo")
    external = _outside(tmp_path, repo)  # `sourceRoots: ["src"]`, relative: read from the project root
    (repo / "legacy").mkdir()
    (repo / "legacy" / "raw.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    _edit_config(repo, sourceRoots=["src", "legacy"])
    assert _verify(capsys, repo)[1]["status"] == "FAIL"  # the repo's own config sees the raw colour
    code, env = _verify(capsys, repo, "--config", str(external))
    # Story 6.9b: the sweep still reads `legacy/` outside the external config's `sourceRoots`
    assert (code, env["status"]) == (1, "FAIL") and [i["checkId"] for i in env["issues"]] == ["raw-literal-sweep"]
    (repo / "legacy" / "raw.css").write_text(".x { margin: 0; }\n", encoding="utf-8")
    code, env = _verify(capsys, repo, "--config", str(external))
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "EXTERNAL_CONFIG"), env
    assert {"code": "PROJECT_CONFIG_IGNORED", "count": 1, "path": "design.config.json"} in env["warnings"]
    assert env["checkedFiles"] and all(not f.startswith("legacy/") for f in env["checkedFiles"])


def test_ac_redact_paths_hides_an_external_config_path(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _release_repo(enterprise, tmp_path / "repo")
    external = _outside(tmp_path, repo)
    _, env = _verify(capsys, repo, "--config", str(external), "--redact-paths")
    assert env["configPath"] is None and str(external.parent.resolve()) not in json.dumps(env), env
    assert _gap(env, "EXTERNAL_CONFIG") == {"code": "EXTERNAL_CONFIG", "count": 1, "detail": "<redacted-path>"}
