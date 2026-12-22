"""Story 3.6 AC 4 and 6 (FR-12; audit MV-20): `uxui verify --redact-paths` and `uxui_verify` `redactPaths: true`.

The Reference consumer sits under the home directory (`HOME` points at a test directory); with the flag the
serialized Envelope holds no absolute path of the project root, the home directory or the working directory, and
every path is POSIX relative to the project root. Without the flag the path fields are those of alpha.1. Story 3.5:
`projectRoot` (relative to the git root) and `base` stay as they are under the flag.
MV-20 is `post-fix-only` (the flag exists only after the fix): its test calls the CLI through `tests/ledger/cli.py`.
"""
from __future__ import annotations

import json
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.regression import build_fixtures
from tests.scope_git_repos import RAW_COLOR_CSS, append, committed_copy, git, mcp_verify_env, verify_env
from uxui_cli.frameworkdata import installed_runtime_digest
from uxui_cli.kernel import verify_envelope_errors
from uxui_cli.verify import path_redactor

ROOT = Path(__file__).resolve().parents[1]
REDACT = "--redact-paths"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    repo = build_fixtures(ROOT, tmp_path_factory.mktemp("s36r"))[1] / "enterprise"
    # Story 3.3 (AD-4): without a Lock verify reads the CLI's own data, outside the project; the Lock makes the
    # installed `vendor/rulebook` the Runtime read, so `runtimeRoot` is a project path the flag must rewrite.
    lock = repo / ".uxui" / "lock.json"
    lock.parent.mkdir(exist_ok=True)  # Story 2.12: staged consumers already carry a Lock
    lock.write_text(json.dumps({"schemaVersion": 2, "runtimeDigest": installed_runtime_digest(repo / "vendor/rulebook")}),
                    encoding="utf-8")
    return repo


@pytest.fixture
def home_repo(enterprise: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, Path]:
    """(home, git root, project root): the consumer in `<home>/code/apps/web`, cwd `<home>/work`."""
    home = tmp_path / "home"
    top, repo = committed_copy(enterprise, home / "code", project="apps/web")
    work = home / "work"
    work.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.chdir(work)
    return home, top, repo


def _absolute_spellings(*paths: Path) -> set[str]:
    out: set[str] = set()
    for p in paths:
        out |= {str(p), str(p.resolve()), p.as_posix(), p.resolve().as_posix()}
    return out


def _assert_no_absolute_path(text: str, *paths: Path) -> None:
    leaked = [s for s in _absolute_spellings(*paths) if s in text]
    assert leaked == [], f"absolute paths left in the Envelope: {leaked}"


def _paths_relative(env: dict[str, Any]) -> None:
    assert env["runtimeRoot"] == "vendor/rulebook"
    assert env["environment"]["cwd"] is None  # the working directory is outside the project root
    for rel in [*env["checkedFiles"], *env["filesByAdapter"]["css"], *env["filesByAdapter"]["html"],
                *(i["file"] for i in env["issues"] if "file" in i)]:
        assert not Path(rel).is_absolute() and "\\" not in rel, rel


def test_story_3_6_redact_paths_cli_has_no_absolute_path(
        home_repo: tuple[Path, Path, Path], capsys: pytest.CaptureFixture[str]) -> None:
    home, _top, repo = home_repo
    append(repo / "src" / "app.css", RAW_COLOR_CSS)
    code, env = verify_env(capsys, repo, REDACT)
    assert (code, env["status"]) == (1, "FAIL") and verify_envelope_errors(env) == []
    _assert_no_absolute_path(json.dumps(env, ensure_ascii=False), repo, home, Path.cwd())
    _paths_relative(env)
    assert env["projectRoot"] == "apps/web"  # Story 3.5: kept under --redact-paths


def test_story_3_6_redact_paths_mcp_has_no_absolute_path(home_repo: tuple[Path, Path, Path]) -> None:
    home, _top, repo = home_repo
    env = mcp_verify_env(repo, redactPaths=True)
    _assert_no_absolute_path(json.dumps(env, ensure_ascii=False), repo, home, Path.cwd())
    _paths_relative(env)
    assert env["projectRoot"] == "apps/web" and env["status"] == "PASS"


def test_story_3_6_without_the_flag_path_fields_are_as_alpha1(
        home_repo: tuple[Path, Path, Path], capsys: pytest.CaptureFixture[str]) -> None:
    _home, _top, repo = home_repo
    _code, env = verify_env(capsys, repo)
    assert Path(env["runtimeRoot"]) == repo.resolve() / "vendor" / "rulebook"
    assert env["environment"]["cwd"] == os.getcwd()
    assert env["projectRoot"] == "apps/web"


def test_story_3_6_redact_paths_rewrites_paths_inside_messages(
        home_repo: tuple[Path, Path, Path], capsys: pytest.CaptureFixture[str]) -> None:
    home, _top, repo = home_repo
    (repo / "src" / "link.css").symlink_to(repo / "src" / "app.css")  # SYMLINK_FORBIDDEN names the absolute path
    _code, plain = verify_env(capsys, repo)
    assert str(repo.resolve()) in plain["error"]
    _code, env = verify_env(capsys, repo, REDACT)
    assert env["reasonCode"] == plain["reasonCode"] == "SYMLINK_FORBIDDEN"
    _assert_no_absolute_path(json.dumps(env, ensure_ascii=False), repo, home, Path.cwd())
    assert "src/link.css" in env["error"]


def test_story_3_5_project_root_and_base_kept_under_redact_paths(
        home_repo: tuple[Path, Path, Path], capsys: pytest.CaptureFixture[str]) -> None:
    home, top, repo = home_repo
    append(repo / "src" / "app.css", "\n/* edit */\n")
    _code, plain = verify_env(capsys, repo, "--scope", "changed", "--base", "HEAD")
    _code, env = verify_env(capsys, repo, "--scope", "changed", "--base", "HEAD", REDACT)
    head = git(top, "rev-parse", "HEAD")
    assert (env["projectRoot"], env["base"], env["baseRef"]) == (plain["projectRoot"], plain["base"], plain["baseRef"])
    assert (env["projectRoot"], env["base"], env["baseRef"]) == ("apps/web", head, "HEAD")
    assert env["changedFiles"] == plain["changedFiles"] == ["src/app.css"]
    _assert_no_absolute_path(json.dumps(env, ensure_ascii=False), repo, home, Path.cwd())


def test_mv20_redact_paths_envelope_holds_no_absolute_path(enterprise: Path, tmp_path: Path) -> None:
    home = tmp_path / "home"
    _top, repo = committed_copy(enterprise, home / "code", project="apps/web")
    work = home / "work"
    work.mkdir()
    proc = run_cli("verify", "--project", str(repo), "--json", REDACT, cwd=work, env={"HOME": str(home)})
    assert proc.returncode == 0, proc.stdout + proc.stderr
    env = json.loads(proc.stdout)
    _assert_no_absolute_path(proc.stdout, repo, home, work)
    assert env["runtimeRoot"] == "vendor/rulebook" and env["projectRoot"] == "apps/web"


_ABSOLUTE = re.compile(r"(?<![\w./<>~-])(?:/(?!/)[\w.-]+|[A-Za-z]:[\\/])[\\/]")


def _strings(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, str):
        yield value


@pytest.mark.parametrize("home_above", [True, False])
def test_git_root_above_the_project_is_redacted_whole(
        home_repo: tuple[Path, Path, Path], capsys: pytest.CaptureFixture[str], tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch, home_above: bool) -> None:
    _home, top, repo = home_repo
    if not home_above:
        monkeypatch.setenv("HOME", str(tmp_path / "elsewhere"))
    _code, plain = verify_env(capsys, repo, "--release")
    assert str(top.resolve()) in plain["error"]  # control: the message names the git root
    _code, env = verify_env(capsys, repo, "--release", REDACT)
    assert env["reasonCode"] == plain["reasonCode"]
    assert "code" not in env["error"].split() and "/code" not in env["error"], env["error"]
    assert [s for s in _strings(env) if _ABSOLUTE.search(s)] == []


@pytest.mark.parametrize(("text", "expected"), [
    ("at {home}/client/mono; run", "at <redacted-path>; run"),
    ("'{home}/My Client/mono' is", "'<redacted-path>' is"),
    ("{root}/src/app.css", "src/app.css"),
    ("{home}-other/x", "{home}-other/x"),
    ("docs{home}/x", "docs{home}/x"),
])
def test_redaction_covers_the_rest_of_an_outside_path_only(tmp_path: Path, text: str, expected: str) -> None:
    home = tmp_path / "home"
    redact = path_redactor(home / "code", [home])
    names = {"home": home.as_posix(), "root": (home / "code").as_posix()}
    assert redact(text.format(**names)) == expected.format(**names)
