"""Story 3.5 (FR-11, AD-5, AD-13): edge cases of the Scope, the base, the git timeout key and the Envelope schema.

- AC 5: no change -> `N/A` / `NO_CHANGED_FILES` (exit 0); no git on PATH -> `NOT_RUN` / `NO_GIT` (exit 3); unknown
  `--base` -> `ERROR` / `BASE_NOT_FOUND` (exit 2); git older than 2.30 -> `NOT_RUN` / `GIT_VERSION_UNSUPPORTED`
  (exit 3); `verify.gitTimeoutSeconds` is in the config schema and reaches every git call of the Scope.
- AC 6: the default base is the fork point with the upstream, else `HEAD`; the Envelope names it (`base`); the
  schema text of the narrow fields says the status covers only `changedFiles`.
"""
from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from tests.regression import build_fixtures
from tests.scope_git_repos import RAW_COLOR_CSS, append, commit_all, committed_copy, git, verify_env
from uxui_cli import verify
from uxui_cli.config import (
    DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS,
    load_schema,
    convert_config,
    verify_git_timeout_seconds,
)
from uxui_cli.kernel import UxuiError

ROOT = Path(__file__).resolve().parents[1]
ENVELOPE_SCHEMA = ROOT / "uxui_cli" / "kernel" / "verify-envelope.schema.json"
OLD_GIT = "#!/bin/sh\necho 'git version 2.29.2'\n"
# Seconds the slow fake git sleeps; the config bounds each git call to 1 s, so the first call times out.
SLOW_GIT_SEC = 3
SLOW_GIT = f"#!/bin/sh\n/bin/sleep {SLOW_GIT_SEC}\necho 'git version 2.40.0'\n"
GIT_TIMEOUT_SET = 7
# The fake `git` is a `#!/bin/sh` script. Windows `CreateProcess` starts only `git.exe` for `git`, so a fake there
# cannot run and the call is `NO_GIT` (covered by the no-git test); the version and timeout paths run on Linux/macOS.
needs_posix_fake_git = pytest.mark.skipif(os.name == "nt", reason="fake git is a /bin/sh script; Windows runs only git.exe")


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s35-edges"))
    return fixtures / "enterprise"


def _outcome(code: int, env: dict[str, Any]) -> tuple[int, str, str | None]:
    return code, env["status"], env.get("reasonCode")


def _fake_git(bin_dir: Path, script: str) -> Path:
    bin_dir.mkdir()
    exe = bin_dir / "git"
    exe.write_text(script, encoding="utf-8")
    exe.chmod(exe.stat().st_mode | stat.S_IXUSR)
    return bin_dir


def _set_verify(repo: Path, **settings: int) -> None:
    p = repo / "design.config.json"
    cfg, _notes = convert_config(json.loads(p.read_text(encoding="utf-8")))
    cfg["verify"] = settings
    p.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


# --- AC 5: edge cases ------------------------------------------------------------------------------------------

def test_story_3_5_no_change_is_na_no_changed_files(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "clean")
    for scope in ("changed", "staged"):
        code, env = verify_env(capsys, repo, "--scope", scope)
        assert _outcome(code, env) == (0, "N/A", "NO_CHANGED_FILES") and env["changedFiles"] == []
        assert env["conformanceGaps"] == []
    # Story 6.9b (AD-13): a swept file alone (`.js`) is in the Scope file; a narrow run is never `PASS`
    (repo / "src" / "app.js").write_text("// edited, no raw value\n", encoding="utf-8")
    assert _outcome(*verify_env(capsys, repo, "--scope", "changed")) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED")


def test_story_3_5_no_git_on_path_is_not_run_no_git(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "repo")
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    assert _outcome(*verify_env(capsys, repo, "--scope", "changed")) == (3, "NOT_RUN", "NO_GIT")


def test_story_3_5_unknown_base_is_error_base_not_found(enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "repo")
    for base in ("nhanh-khong-ton-tai", "--output=x"):
        assert _outcome(*verify_env(capsys, repo, "--scope", "changed", f"--base={base}")) == (2, "ERROR", "BASE_NOT_FOUND")
    assert not (repo / "x").exists()


@needs_posix_fake_git
def test_story_3_5_git_older_than_2_30_is_not_run(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "repo")
    monkeypatch.setenv("PATH", str(_fake_git(tmp_path / "old-bin", OLD_GIT)))
    assert _outcome(*verify_env(capsys, repo, "--scope", "changed")) == (3, "NOT_RUN", "GIT_VERSION_UNSUPPORTED")


def test_story_3_5_git_timeout_key_in_config_schema() -> None:
    sub = load_schema(2)["properties"]["verify"]["properties"]["gitTimeoutSeconds"]
    assert {k: sub[k] for k in ("type", "minimum")} == {"type": "integer", "minimum": 1} and sub["description"]
    assert verify_git_timeout_seconds({}) == DEFAULT_VERIFY_GIT_TIMEOUT_SECONDS == 15
    assert verify_git_timeout_seconds({"verify": {"gitTimeoutSeconds": GIT_TIMEOUT_SET}}) == GIT_TIMEOUT_SET
    for bad in (0, -1, 1.5, "9", True, None):
        with pytest.raises(UxuiError) as e:
            verify_git_timeout_seconds({"verify": {"gitTimeoutSeconds": bad}})
        assert e.value.reason_code == "CONFIG_INVALID"


def test_story_3_5_verify_passes_the_git_timeout_to_the_scope(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "repo")
    _set_verify(repo, gitTimeoutSeconds=GIT_TIMEOUT_SET)
    seen: list[float] = []
    real = verify.resolve_scope

    def record(*args: Any, timeout: float, **kw: Any) -> verify.ScopeSelection:
        seen.append(timeout)
        return real(*args, timeout=timeout, **kw)

    monkeypatch.setattr("uxui_cli.verify.run.resolve_scope", record)
    verify_env(capsys, repo, "--scope", "changed")
    assert seen == [GIT_TIMEOUT_SET]


@needs_posix_fake_git
def test_story_3_5_slow_git_stops_with_timeout(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "repo")
    _set_verify(repo, gitTimeoutSeconds=1)
    monkeypatch.setenv("PATH", str(_fake_git(tmp_path / "slow-bin", SLOW_GIT)))
    assert _outcome(*verify_env(capsys, repo, "--scope", "changed")) == (3, "NOT_RUN", "TIMEOUT")


# --- AC 6: default base, Envelope fields --------------------------------------------------------------------------

def test_story_3_5_default_base_is_upstream_fork_point_else_head(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _top, repo = committed_copy(enterprise, tmp_path / "upstream")
    fork = git(repo, "rev-parse", "HEAD")
    git(repo, "branch", "trunk")
    append(repo / "src" / "app.css", RAW_COLOR_CSS)
    head = commit_all(repo, "violation")
    git(repo, "branch", "--set-upstream-to=trunk")
    code, env = verify_env(capsys, repo, "--scope", "changed")
    assert (env["base"], env["baseRef"], env["changedFiles"]) == (fork, "trunk", ["src/app.css"])
    assert (code, env["status"]) == (1, "FAIL")
    git(repo, "branch", "--unset-upstream")
    code, env = verify_env(capsys, repo, "--scope", "changed")
    assert (env["base"], env["baseRef"]) == (head, "HEAD") and _outcome(code, env) == (0, "N/A", "NO_CHANGED_FILES")
    # `--base` takes the fork point of the named revision and HEAD.
    env = verify_env(capsys, repo, "--scope", "changed", "--base", "trunk")[1]
    assert (env["base"], env["baseRef"], env["changedFiles"]) == (fork, "trunk", ["src/app.css"])


def test_story_3_5_narrow_envelope_matches_schema_and_says_what_it_covers(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    schema = json.loads(ENVELOPE_SCHEMA.read_text(encoding="utf-8"))
    props = schema["properties"]
    assert "projectRoot" in schema["required"]
    assert "PASS" in props["projectRoot"]["description"] and "git" in props["projectRoot"]["description"]
    for key in ("scope", "changedFiles", "scopeFileCount"):
        assert "status" in props[key]["description"] and "changedFiles" in props["scope"]["description"], key
    _top, repo = committed_copy(enterprise, tmp_path / "repo")
    append(repo / "src" / "app.css", "\n")
    code, env = verify_env(capsys, repo, "--scope", "changed")
    assert _outcome(code, env) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED")
    assert list(Draft202012Validator(schema).iter_errors(env)) == []
    assert {"scope", "base", "baseRef", "scopeFileCount", "changedFiles", "changedFilesOutsideAppScope",
            "issuesOutsideScope", "projectRoot"} <= set(env)
