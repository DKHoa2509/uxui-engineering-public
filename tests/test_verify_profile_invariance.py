"""Story 5.4 (FR-53; AD-9): verify does not depend on the Profile.

A test-registry Check bound to `DSH-001` (a Rule of Profile `saas-erp-crm` only) is added through the Check registry
seam (`verify.checks.VERIFY_CHECKS`; Story 6.1: it reads the CSS facts). With a
violation in App scope `web` the run is `FAIL`, without it `PASS`, and the Envelopes are identical for every
`profiles` value (root and App scope) except the fields that differ on every run and the report-only Profile fields.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import WEB, app_scope_repo, enterprise_fixture, read_config, write_config
from tests.app_scope_repos import verify as run_cli_verify
from uxui_cli import verify
from uxui_cli.verify import CSS_FACT_KINDS, VERIFY_CHECKS, CheckDecl

CHECK_REGISTRY_TARGET = "uxui_cli.verify.checks.VERIFY_CHECKS"  # the registry `checks.registry()` reads
ERP_RULE = "DSH-001"  # `rule-index.json`: profiles == ["saas-erp-crm"]
ERP_CHECK = "test-erp-only"
VIOLATION_PROPERTY = "--erp-violation"
VIOLATION = ".erp { --erp-violation: 1; }\n"
# Fields that differ between any two runs, and the Profile fields that are report only (AD-9).
VOLATILE = ("runId", "timestamp", "durationMs", "detectedProfiles", "profileDetection")
PROFILE_SETS: tuple[tuple[str, ...], ...] = ((), ("saas-erp-crm",), ("landing-content",), ("saas-erp-crm", "ai-native"))


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


@pytest.fixture
def erp_check(monkeypatch: pytest.MonkeyPatch) -> None:
    # Story 6.1 (AD-10): the test Check reads the CSS facts (never the file) and reports the marked declaration.
    def erp_run(facts: Any, _diagnostics: Any, ctx: Any) -> list[dict[str, Any]]:
        return [{"ruleId": ERP_RULE, "checkId": ERP_CHECK, "file": f.file, "line": f.line, "message": "ERP-only test Rule",
                 "snippet": f.snippet} for f in facts if VIOLATION_PROPERTY in f.snippet]

    monkeypatch.setattr(CHECK_REGISTRY_TARGET, (*VERIFY_CHECKS, CheckDecl(ERP_CHECK, (ERP_RULE,), CSS_FACT_KINDS, erp_run)))


def _with_profiles(repo: Path, profiles: tuple[str, ...]) -> None:
    cfg = read_config(repo)
    cfg["profiles"] = list(profiles)
    for scope in cfg["scopes"]:
        scope["profiles"] = list(profiles)
    write_config(repo, cfg)


def _stable(env: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in env.items() if k not in VOLATILE}


@pytest.mark.usefixtures("erp_check")
@pytest.mark.parametrize("violation", [True, False])
def test_ac_verify_result_is_the_same_for_every_profile(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], violation: bool) -> None:
    repo = app_scope_repo(enterprise, tmp_path / "r", legacy=False)
    if violation:
        (repo / "src" / "erp.css").write_text(VIOLATION, encoding="utf-8")
    envelopes = []
    for profiles in PROFILE_SETS:
        _with_profiles(repo, profiles)
        code, env = run_cli_verify(capsys, repo)
        expected = (1, "FAIL") if violation else (0, "PASS")
        assert (code, env["status"]) == expected, (profiles, env)
        assert ERP_CHECK in env["checksRun"]
        if violation:
            assert [i["ruleId"] for i in env["appScopes"][WEB]["issues"]] == [ERP_RULE]
        envelopes.append(_stable(env))
    assert all(e == envelopes[0] for e in envelopes[1:])
