"""`--scope staged` reads the project as the index holds it (review H-5; AD-13).

Config, exception register and HTML link targets come from the index, not the work tree: an exception register
entry that is not staged must not turn a staged `FAIL` into exit 0, and a link target that exists only on disk is
missing from the commit. Staged Reference consumer `enterprise`, committed in a fresh git repo, run in process.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.exception_fixtures import live_expires  # Story 6.9: at most 365 days ahead
from tests.regression import build_fixtures
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[1]
RAW_LENGTH_CSS = "\n.staged-raw { padding:13px; }\n"
ENTRY = {"id": "EX-UNSTAGED", "ruleId": "FND-001", "file": "src/app.css", "property": "padding", "value": "13px",
         "reason": "Fixture", "owner": "A", "reviewer": "B", "expires": live_expires(), "mitigation": "Fixture"}
GIT_IDENTITY = ("-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid")


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("staged-index"))
    return fixtures / "enterprise"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *GIT_IDENTITY, *args], cwd=repo, check=True, capture_output=True)


def _committed(enterprise: Path, dest: Path) -> Path:
    repo = Path(shutil.copytree(enterprise, dest))
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "fixture")
    return repo


def _append(path: Path, text: str) -> None:
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


def _staged(capsys: pytest.CaptureFixture[str], repo: Path) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), "--scope", "staged", "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code
    return code, env


def _register(repo: Path) -> Path:
    cfg = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    return repo / cfg["exceptionRegisterRef"]


def test_h5_unstaged_exception_entry_does_not_hide_a_staged_issue(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _committed(enterprise, tmp_path / "register")
    _append(repo / "src" / "app.css", RAW_LENGTH_CSS)
    _git(repo, "add", "src/app.css")
    code, env = _staged(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL"), env
    _register(repo).write_text(json.dumps([ENTRY]) + "\n", encoding="utf-8")  # on disk only
    code, env = _staged(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL"), env
    assert env["acceptedRisks"] == []
    _git(repo, "add", str(_register(repo).relative_to(repo)))  # staged with the change: the commit carries it
    code, env = _staged(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "SCOPE_EXCLUDED"), env
    assert [r["exceptionId"] for r in env["acceptedRisks"]] == ["EX-UNSTAGED"]


def test_h5_unstaged_config_change_is_not_read(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _committed(enterprise, tmp_path / "config")
    _append(repo / "src" / "app.css", RAW_LENGTH_CSS)
    _git(repo, "add", "src/app.css")
    cfg_path = repo / "design.config.json"
    cfg_path.write_text(json.dumps({**json.loads(cfg_path.read_text(encoding="utf-8")), "tier": "bogus"}), encoding="utf-8")
    code, env = _staged(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL"), env  # the staged config is valid; the disk one is not read


def test_h5_html_link_target_only_on_disk_is_noted(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _committed(enterprise, tmp_path / "link")
    (repo / "src" / "about.css").write_text(":root { }\n", encoding="utf-8")  # not staged
    _append(repo / "src" / "index.html", '<link rel="stylesheet" href="about.css">\n')
    _git(repo, "add", "src/index.html")
    code, env = _staged(capsys, repo)
    assert code == 0 and env["issues"] == [], env  # plan alpha.13, 1b: a note, a build may make the file
    assert [i["file"] for i in env["consistencySignals"]["localLinksToReview"]] == ["src/index.html"]
