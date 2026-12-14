"""Story 5.4 (FR-53; AD-9, AD-23): `uxui context --app-scope <name>` returns the Rules of that App scope.

Rule set = Rules of the Profiles detected for the App scope (Story 5.2), plus its declared `profiles`, plus Profile
`all` (always `FND-001`, `A11Y-001`, `A11Y-005`). An unknown App scope is `UNKNOWN_APP_SCOPE` (exit 2). Without `--app-scope` the
context keeps its R1 fields. CLI and MCP take the same argument (`appScope`, derived from `ContextRequest`).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import ADMIN, WEB, app_scope_repo, enterprise_fixture
from uxui_cli.cli import main
from uxui_cli.context import ContextRequest

ALL_PROFILE_RULES = {"FND-001", "A11Y-001", "A11Y-005"}
ERP = "saas-erp-crm"
LANDING = "landing-content"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _context(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["context", "--project", str(repo), *argv, "--json"])
    out: dict[str, Any] = json.loads(capsys.readouterr().out)
    return code, out


def _rule_profiles(repo: Path) -> dict[str, list[str]]:
    index = json.loads((repo / "vendor" / "rulebook" / "rule-index.json").read_text(encoding="utf-8"))
    return {r["id"]: r["profiles"] for r in index["rules"]}


def _expected(by_rule: dict[str, list[str]], profiles: set[str]) -> set[str]:
    return {rid for rid, p in by_rule.items() if set(p) & profiles}


def test_ac_context_app_scope_returns_the_rules_of_its_profiles(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # `web` declares `landing-content`; `admin` declares none, its directory name is a `saas-erp-crm` signal.
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False, web_profiles=(LANDING,))
    by_rule = _rule_profiles(repo)
    code, web = _context(capsys, repo, "--app-scope", WEB)
    assert code == 0 and (web["appScope"], web["ruleProfiles"]) == (WEB, ["all", LANDING]), web
    web_ids = {r["id"] for r in web["rules"]}
    assert ALL_PROFILE_RULES <= web_ids and web_ids == _expected(by_rule, {"all", LANDING})
    code, admin = _context(capsys, repo, "--app-scope", ADMIN)
    assert code == 0 and admin["ruleProfiles"] == ["all", ERP], admin
    admin_ids = {r["id"] for r in admin["rules"]}
    assert ALL_PROFILE_RULES <= admin_ids and admin_ids == _expected(by_rule, {"all", ERP})
    assert web_ids != admin_ids


def test_ac_context_unknown_app_scope_is_refused(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    code, out = _context(capsys, repo, "--app-scope", "nope")
    assert code == 2 and out["reasonCode"] == "UNKNOWN_APP_SCOPE", out


def test_ac_context_without_app_scope_keeps_r1_fields(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    code, out = _context(capsys, repo)
    assert code == 0 and "appScope" not in out and "ruleProfiles" not in out


def test_ac_context_request_declares_app_scope() -> None:
    assert ContextRequest(project=Path("."), app_scope=WEB).app_scope == WEB
