"""Story 6.9 (FR-25; AD-5, AD-10; Rules EXC-002, EXC-003): the scoped exception register through `uxui verify`."""
from __future__ import annotations

import json
import shutil
from datetime import date, datetime, timedelta, timezone, tzinfo
from pathlib import Path
from typing import Any

import pytest

from tests.exception_fixtures import live_expires
from tests.regression import build_fixtures
from uxui_cli.kernel import verify_envelope_errors
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[1]
TWO_PLACES_CSS = "\n.hero { padding:13px; }\n.hero-title { margin:13PX; }\n"
OTHER_LENGTH_CSS = "\n.card { padding:14px; }\n"


def _entry(**changes: Any) -> dict[str, Any]:
    return {"id": "EX-HERO", "ruleId": "FND-001", "checkId": "css-design-values", "glob": "src/*.css", "value": "13px",
            "ticket": "UX-12", "reason": "Brand hero", "owner": "A", "reviewer": "B", "expires": live_expires(),
            "mitigation": "Reviewed", **changes}


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s69"))
    return fixtures / "enterprise"


def _repo(enterprise: Path, dest: Path, entries: list[dict[str, Any]], css: str = TWO_PLACES_CSS,
          tier: str = "standard") -> Path:
    repo = Path(shutil.copytree(enterprise, dest))
    cfg = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    (repo / "design.config.json").write_text(json.dumps({**cfg, "tier": tier}, indent=2) + "\n", encoding="utf-8")
    app = repo / "src" / "app.css"
    app.write_text(app.read_text(encoding="utf-8") + css, encoding="utf-8")
    (repo / cfg["exceptionRegisterRef"]).write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    return repo


def _verify(capsys: pytest.CaptureFixture[str], repo: Path) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code and verify_envelope_errors(env) == []
    return code, env


@pytest.mark.parametrize("tier", ["lite", "standard"])
def test_story_6_9_ac_scoped_exception_is_no_new_issues_exit_0_with_counted_gap(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], tier: str) -> None:
    code, env = _verify(capsys, _repo(enterprise, tmp_path / "r", [_entry()], tier=tier))
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE"), env
    assert env["conformanceGaps"] == [{"code": "EXCEPTIONS_ACTIVE", "count": 2, "detail": "EX-HERO"}]
    assert env["issues"] == [] and [r["exceptionId"] for r in env["acceptedRisks"]] == ["EX-HERO", "EX-HERO"]
    assert env["exceptionsApplied"] == [{"id": "EX-HERO", "count": 2}] and env["invalidException"] is None


def test_story_6_9_ac_strict_tier_with_exempted_place_fails(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _verify(capsys, _repo(enterprise, tmp_path / "r", [_entry()], tier="strict"))
    assert (code, env["status"]) == (1, "FAIL")
    assert any(i["message"].startswith("Strict tier") for i in env["issues"])


def test_story_6_9_ac_only_listed_values_are_filtered(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _verify(capsys, _repo(enterprise, tmp_path / "r", [_entry()], TWO_PLACES_CSS + OTHER_LENGTH_CSS))
    assert (code, env["status"]) == (1, "FAIL")
    assert [i["value"] for i in env["issues"]] == ["14px"] and len(env["acceptedRisks"]) == 2


def test_story_6_9_ac_unmatched_scoped_entry_still_counts_one(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _verify(capsys, _repo(enterprise, tmp_path / "r", [_entry()], css=""))
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE")
    assert env["conformanceGaps"] == [{"code": "EXCEPTIONS_ACTIVE", "count": 1, "detail": "EX-HERO"}]
    assert env["exceptionsApplied"] == [{"id": "EX-HERO", "count": 0}]


def test_story_6_9_ac_expired_entry_fails_with_its_own_issue(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _verify(capsys, _repo(enterprise, tmp_path / "r", [_entry(expires="2000-01-01")], css=""))
    assert (code, env["status"], env["reasonCode"]) == (1, "FAIL", "EXCEPTION_EXPIRED"), env
    expired = [i for i in env["issues"] if i.get("reasonCode") == "EXCEPTION_EXPIRED"]
    assert len(expired) == 1 and expired[0]["exceptionId"] == "EX-HERO" and "EX-HERO" in expired[0]["message"]


@pytest.mark.parametrize(("change", "condition"), [
    ({"glob": "**/*"}, "glob-matches-every-file-ui-of-app-scope-default"),
    ({"expires": "2099-12-31"}, "expires-beyond-365-days"),
    ({"ruleId": "A11Y-010"}, "rule-in-mandatory-floor"),
])
def test_story_6_9_ac_invalid_entry_is_error_exit_2_naming_entry(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], change: dict[str, Any],
        condition: str) -> None:
    code, env = _verify(capsys, _repo(enterprise, tmp_path / "r", [_entry(**change)]))
    assert (code, env["status"], env["reasonCode"]) == (2, "ERROR", "EXCEPTION_INVALID"), env
    assert env["invalidException"] == {"id": "EX-HERO", "condition": condition}


@pytest.mark.parametrize(("expires", "expired"), [("2026-12-21", True), ("2026-12-22", False)])
def test_expiry_day_is_the_utc_one_on_every_machine(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
        expires: str, expired: bool) -> None:
    """00:10 UTC on 22 December, on a machine whose local day is still the 21st."""
    class Clock(datetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            moment = datetime(2026, 12, 22, 0, 10, tzinfo=timezone.utc)
            return moment if tz is not None else (moment - timedelta(hours=12)).replace(tzinfo=None)

    class LocalDay(date):
        @classmethod
        def today(cls) -> date:
            return date(2026, 12, 21)
    monkeypatch.setattr("uxui_cli.verify.exceptions.setup.datetime", Clock, raising=False)
    monkeypatch.setattr("uxui_cli.verify.exceptions.setup.date", LocalDay)
    code, env = _verify(capsys, _repo(enterprise, tmp_path / "r", [_entry(expires=expires)]))
    assert (code, "EXCEPTION_EXPIRED" in env["reasonCodes"]) == ((1, True) if expired else (0, False)), env
