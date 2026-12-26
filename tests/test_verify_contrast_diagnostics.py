"""A6-T1 / A6-T3 (FR-57, FR-53; AD-5): contrast not evaluated counts in the App scope where it happened, with its cause.

alpha.5 gave every App scope the run's contrast `NOT_RUN` outcomes, so `beta` was `PARTIAL` when only `alpha` had a color
the Check could not compute. Fixture: `tests/a6_two_apps.py`.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest

from tests.a6_two_apps import ALPHA, BETA, CLEAN_CSS, UNRESOLVED_CSS, css_path, two_app_repo
from tests.app_scope_repos import read_config, write_config
from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import bridged_project, full_bridge_doc
from uxui_cli.mcp import UxuiMcpServer
from uxui_cli.verify import (CONTRAST_DIAGNOSTICS_LIMIT, Unevaluated, VerifyRequest, diagnostics_report, run_verify,
                             run_verify_request)

PARTIAL, PASS = "PARTIAL", "PASS"
VOLATILE = ("cache", "timestamp", "runId")


def test_a6_t1_unresolved_color_in_one_app_stays_in_that_app(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(two_app_repo(enterprise, tmp_path / "r", alpha=UNRESOLVED_CSS))
    apps = env["appScopes"]
    assert (env["status"], code, env["classContrastNotEvaluated"]) == (PARTIAL, 0, 1)
    assert "TOKEN_UNRESOLVED" in env["reasonCodes"]
    assert "TOKEN_UNRESOLVED" in apps[ALPHA]["reasonCodes"] and apps[ALPHA]["inheritedFromRun"] is False
    # `beta`'s own files pass: status and reasons shown are the run's, and the Envelope says so.
    assert apps[BETA]["status"] == PARTIAL and apps[BETA]["inheritedFromRun"] is True
    assert [c["appScope"] for c in env["contrastDiagnostics"]["byCause"]] == [ALPHA]
    [item] = env["contrastDiagnostics"]["items"]
    assert (item["appScope"], item["checkId"], item["file"], item["line"], item["cause"]) == (
        ALPHA, "declaration-contrast", css_path(ALPHA), 1, "unsupported-color-mix")
    assert "oklch" not in json.dumps(env["contrastDiagnostics"])  # never the CSS text


def test_a6_t1_only_the_clean_app_selected_passes(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = two_app_repo(enterprise, tmp_path / "r", alpha=UNRESOLVED_CSS)
    env, code = run_verify(repo, app_scope=BETA)
    assert (env["status"], code, env["contrastDiagnostics"]["total"]) == (PASS, 0, 0), env["reasonCodes"]


def test_a6_t1_a_shared_file_does_not_carry_the_reason_over(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = _verify(two_app_repo(enterprise, tmp_path / "r", shared=True, alpha=UNRESOLVED_CSS))
    beta = env["appScopes"][BETA]
    assert env["status"] == env["appScopes"][ALPHA]["status"] == PARTIAL
    assert (beta["status"], beta["reasonCodes"]) == ("NO_NEW_ISSUES", ["SCOPE_EXCLUDED"])  # the shared gap only


def test_a6_t1_both_apps_unresolved_keep_their_own_entry(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = _verify(two_app_repo(enterprise, tmp_path / "r", alpha=UNRESOLVED_CSS, beta=UNRESOLVED_CSS + UNRESOLVED_CSS.replace('.mix', '.mix-2')))
    diag = env["contrastDiagnostics"]
    assert [(c["appScope"], c["count"]) for c in diag["byCause"]] == [(ALPHA, 1), (BETA, 2)]
    assert diag["total"] == env["classContrastNotEvaluated"] == 3
    assert all("TOKEN_UNRESOLVED" in a["reasonCodes"] for a in env["appScopes"].values())


def test_a6_t1_clean_repo_has_no_entry(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(two_app_repo(enterprise, tmp_path / "r"))
    assert (env["status"], code) == (PASS, 0)
    assert env["contrastDiagnostics"] == {"total": 0, "truncated": False, "byCause": [], "items": []}


@pytest.mark.parametrize("no_owner", [False, True] if hasattr(os, "getuid") else [True])
def test_a6_t1_cold_warm_changed_and_staged_agree(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                 monkeypatch: pytest.MonkeyPatch, no_owner: bool) -> None:
    repo = two_app_repo(enterprise, tmp_path / "r")
    (repo / css_path(ALPHA)).write_text(UNRESOLVED_CSS, encoding="utf-8")
    # Windows cannot verify cache ownership. Exercise that policy on POSIX runners too.
    if no_owner:
        monkeypatch.delattr(os, "getuid", raising=False)
    cold, _ = _verify(repo)
    warm, _ = _verify(repo)
    if no_owner:
        assert cold["cache"] == warm["cache"] == {"state": "off", "hits": 0, "misses": 0}
    else:
        assert (cold["cache"]["state"], warm["cache"]["state"]) == ("cold", "warm")
    assert cold["contrastDiagnostics"]["total"] == 1
    assert cold["contrastDiagnostics"] == warm["contrastDiagnostics"]
    changed, _ = run_verify(repo, scope="changed")
    assert changed["contrastDiagnostics"] == cold["contrastDiagnostics"]
    staged, _ = run_verify(repo, scope="staged")  # nothing staged yet: the index holds the clean file
    assert staged["contrastDiagnostics"]["total"] == 0


def test_a6_t1_missing_bridge_role_is_named_in_its_app(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    doc = full_bridge_doc()
    dropped = next(t for t, roles in doc["mappings"].items() if "semantic.color.text.muted" in json.dumps(roles))
    del doc["mappings"][dropped]
    env, _ = _verify(bridged_project(enterprise, tmp_path, {}, doc))
    [scope] = env["tokenContrast"]
    items = [i for i in env["contrastDiagnostics"]["items"] if i["cause"] == "role-unmapped"]
    assert [i["subject"] for i in items] == scope["missingRoles"] != []
    assert {(i["appScope"], i["checkId"], i["reasonCode"], i["file"]) for i in items} == {
        (scope["appScope"], "token-contrast", "TOKEN_ROLE_UNMAPPED", None)}


def test_a6_t3_items_are_capped_ordered_and_counted_before_the_cap() -> None:
    n = CONTRAST_DIAGNOSTICS_LIMIT + 5
    places = [Unevaluated(ALPHA, "class-contrast", f"src/{i:04d}.tsx", 1, 1, "unresolved-class") for i in range(n)]
    got = diagnostics_report(reversed(places))
    assert (got["total"], got["truncated"], len(got["items"])) == (n, True, CONTRAST_DIAGNOSTICS_LIMIT)
    assert got == diagnostics_report(places) and got["items"][0]["file"] == "src/0000.tsx"
    assert got["byCause"] == [{"appScope": ALPHA, "checkId": "class-contrast", "cause": "unresolved-class", "count": n}]


@pytest.mark.parametrize("redact", [False, True])
def test_a6_t3_cli_and_mcp_give_the_same_envelope(enterprise: Path, tmp_path: Path, redact: bool) -> None:  # noqa: F811
    repo = two_app_repo(enterprise, tmp_path / "r", alpha=UNRESOLVED_CSS, beta=CLEAN_CSS + ".x { color: #ff0000; }\n")
    cli, code = run_verify_request(VerifyRequest(project=repo, redact_paths=redact))
    mcp, is_error = UxuiMcpServer(repo)._call_tool("uxui_verify", {"redactPaths": redact, "part": "full"})
    assert (code, is_error) == (1, False)  # `beta` has a raw color: FAIL is a finished run
    for env in (cli, mcp):
        for key in VOLATILE:
            env.pop(key, None)
    assert cli == mcp and cli["contrastDiagnostics"]["total"] == 1 and cli["issues"]
    if redact:
        assert str(repo) not in json.dumps(mcp)


def test_a6_t3_invalid_config_stops_with_an_empty_field(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = two_app_repo(enterprise, tmp_path / "r")
    write_config(repo, {**read_config(repo), "modes": {**read_config(repo)["modes"], "preset": "missing-preset"}})
    env, code = _verify(repo)
    assert (env["status"], code, env["contrastDiagnostics"]["total"]) == ("ERROR", 2, 0)
