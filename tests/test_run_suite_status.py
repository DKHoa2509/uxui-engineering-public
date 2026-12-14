"""Epic 1 review L12: `tools/run_suite.py` reports FAIL when Package verify fails, not only when a suite does."""
from __future__ import annotations

import importlib
from pathlib import Path
from types import ModuleType

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"


@pytest.fixture()
def run_suite(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    monkeypatch.syspath_prepend(str(TOOLS))
    return importlib.import_module("run_suite")


@pytest.mark.parametrize(("package_status", "suite_status"), [("FAIL", "FAIL"), ("PASS", "PASS")])
def test_suite_status_includes_package_verify(run_suite: ModuleType, monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
                                              package_status: str, suite_status: str) -> None:
    passed = {"status": "PASS"}
    monkeypatch.setattr(run_suite, "check_manifest", lambda _d: {"kind": "consumer"})
    monkeypatch.setattr(run_suite, "sha", lambda _p: "0" * 64)
    monkeypatch.setattr(run_suite, "manifest", lambda _r, _k: {})
    monkeypatch.setattr(run_suite, "package", lambda _r: {"status": package_status, "rules": 0, "contrastChecks": 0})
    monkeypatch.setattr(run_suite, "stage", lambda _d, _o: {})
    monkeypatch.setattr(run_suite, "run_browser", lambda _s, _o: dict(passed))
    monkeypatch.setattr(run_suite, "run_mutations", lambda _s, _d, _o: dict(passed))
    monkeypatch.setattr(run_suite, "bind", lambda *_a: {})
    monkeypatch.setattr(run_suite, "validate_binding", lambda *_a: None)
    dist = tmp_path / "dist"
    dist.mkdir()
    assert run_suite.run(dist, tmp_path / "out")["status"] == suite_status
