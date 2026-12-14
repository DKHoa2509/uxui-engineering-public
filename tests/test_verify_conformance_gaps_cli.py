"""Story 3.4b (FR-12, FR-25; AD-5, AD-10; audit TP-14): `conformanceGaps` in every `uxui verify` Envelope, and the
alpha.1 exception register as the R1 source of `EXCEPTIONS_ACTIVE`.

Staged Reference consumer `enterprise`, run in process through `uxui_cli.main`. One Envelope per status is checked
against the kernel schema of the verify Envelope.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.exception_fixtures import live_expires  # Story 6.9: at most 365 days ahead
from tests.regression import build_fixtures
from uxui_cli import verify
from uxui_cli.kernel import verify_envelope_errors
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[1]
EXCEPTION_CSS = "\n.test-exception { padding:13px; }\n"
EXCEPTION_ENTRY = {"id": "EX-TEST", "ruleId": "FND-001", "file": "src/app.css", "property": "padding", "value": "13px",
                   "reason": "Fixture", "owner": "A", "reviewer": "B", "expires": live_expires(), "mitigation": "Fixture"}
RAW_COLOR_CSS = "\n.test-invalid { color:#abc; }\n"
BOOM = "check exploded"


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s34b"))
    return fixtures / "enterprise"


def _copy(src: Path, dest: Path) -> Path:
    shutil.copytree(src, dest)
    return dest


def _config(repo: Path) -> dict[str, Any]:
    cfg: dict[str, Any] = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    return cfg


def _edit_config(repo: Path, **changes: Any) -> None:
    cfg = {**_config(repo), **changes}
    (repo / "design.config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def _append(path: Path, text: str) -> None:
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


def _with_exception(repo: Path) -> Path:
    """The alpha.1 exception register with one live entry matching a raw length Issue in `src/app.css`."""
    _append(repo / "src" / "app.css", EXCEPTION_CSS)
    register = repo / _config(repo)["exceptionRegisterRef"]
    register.write_text(json.dumps([EXCEPTION_ENTRY], indent=2) + "\n", encoding="utf-8")
    return repo


def _verify(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), *argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code
    return code, env


# --- exceptions register (alpha.1 form) -> EXCEPTIONS_ACTIVE ------------------------------------------------------


@pytest.mark.parametrize("tier", ["lite", "standard"])
def test_story_3_4b_live_exception_is_no_new_issues_exceptions_active(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], tier: str) -> None:
    repo = _with_exception(_copy(enterprise, tmp_path / tier))
    _edit_config(repo, tier=tier)
    code, env = _verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (0, "NO_NEW_ISSUES", "EXCEPTIONS_ACTIVE")
    assert env["conformanceGaps"] == [{"code": "EXCEPTIONS_ACTIVE", "count": 1, "detail": "EX-TEST"}]  # count = exempted places
    assert [r["exceptionId"] for r in env["acceptedRisks"]] == ["EX-TEST"] and env["issues"] == []
    assert env["certifiesFullRepo"] is False


def test_story_3_4b_strict_tier_fails_and_still_lists_the_gap(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _with_exception(_copy(enterprise, tmp_path / "strict"))
    _edit_config(repo, tier="strict")
    code, env = _verify(capsys, repo)
    assert (code, env["status"]) == (1, "FAIL")  # as alpha.1
    assert any("Strict tier" in i["message"] for i in env["issues"])
    assert env["conformanceGaps"] == [{"code": "EXCEPTIONS_ACTIVE", "count": 1, "detail": "EX-TEST"}]
    assert "EXCEPTIONS_ACTIVE" in env["reasonCodes"]


def test_story_3_4b_empty_register_still_passes_with_empty_gaps(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _verify(capsys, _copy(enterprise, tmp_path / "clean"))
    assert (code, env["status"], env["reasonCode"], env["conformanceGaps"]) == (0, "PASS", None, [])


# --- conformanceGaps in every Envelope, one per status ------------------------------------------------------------


def _make(status: str, repo: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    if status == "FAIL":
        _append(repo / "src" / "app.css", RAW_COLOR_CSS)
    elif status == "NO_NEW_ISSUES":
        _with_exception(repo)
    elif status == "PARTIAL":  # Story 6.2: one File UI no Source adapter reads, the others checked
        (repo / "src" / "Page.vue").write_text("<template><p/></template>\n", encoding="utf-8")
    elif status == "NOT_RUN":  # Story 6.2: every File UI `UNSUPPORTED`, none checked (`NO_SUPPORTED_FILES`)
        for name in ("app.css", "index.html"):
            (repo / "src" / name).rename(repo / "src" / (name.split(".")[0] + ".vue"))
        (repo / "src" / "app.js").unlink()  # read by the JSX/TSX adapter whatever `adapters` says
    elif status == "BLOCKED":  # Story 3.3: the Pin that counts is the Lock's (no Lock: the repo's pins are not read)
        (repo / ".uxui").mkdir(exist_ok=True)  # Story 2.12: staged consumers already carry a Lock
        (repo / ".uxui/lock.json").write_text(json.dumps({"schemaVersion": 2, "runtimeDigest": "0" * 64}), encoding="utf-8")
    elif status == "ERROR":
        (repo / "design.config.json").unlink()
    elif status == "N/A":
        _edit_config(repo, platform="no-ui", profiles=[], sourceRoots=[])
        shutil.rmtree(repo / "src")  # review H-3: `no-ui` with File UI is CONFIG_INVALID
    return repo


@pytest.mark.parametrize("status", ["PASS", "NO_NEW_ISSUES", "N/A", "PARTIAL", "FAIL", "NOT_RUN", "BLOCKED", "ERROR"])
def test_story_3_4b_every_status_envelope_has_conformance_gaps_and_matches_schema(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
        status: str) -> None:
    _code, env = _verify(capsys, _make(status, _copy(enterprise, tmp_path / "repo"), monkeypatch))
    assert env["status"] == status, env
    assert verify_envelope_errors(env) == []
    want = [{"code": "EXCEPTIONS_ACTIVE", "count": 1, "detail": "EX-TEST"}] if status == "NO_NEW_ISSUES" else []
    assert env["conformanceGaps"] == want


def test_story_3_4b_release_refusal_and_escaped_errors_have_conformance_gaps(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _copy(enterprise, tmp_path / "repo")
    _code, env = _verify(capsys, repo, "--scope", "changed", "--release")  # INVALID_SCOPE before any file
    assert (env["status"], env["reasonCode"], env["conformanceGaps"]) == ("ERROR", "INVALID_SCOPE", [])
    assert verify_envelope_errors(env) == []
    (repo / "design.config.json").write_text("{", encoding="utf-8")  # a UxuiError escaping the run
    code, env = _verify(capsys, repo)
    assert (code, env["status"], env["conformanceGaps"]) == (2, "ERROR", [])
    assert verify_envelope_errors(env) == []


def test_story_3_4b_internal_error_envelope_has_conformance_gaps(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_a: Any) -> list[dict[str, Any]]:
        raise RuntimeError(BOOM)

    monkeypatch.setitem(verify.SOURCE_ADAPTERS, ".css", boom)
    code, env = _verify(capsys, _copy(enterprise, tmp_path / "repo"))
    assert (code, env["status"], env["reasonCode"], env["conformanceGaps"]) == (5, "ERROR", "INTERNAL_ERROR", [])
    assert verify_envelope_errors(env) == []

