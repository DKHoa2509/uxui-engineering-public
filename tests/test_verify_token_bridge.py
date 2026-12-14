"""Story 7.1a (FR-51; AD-5, AD-14, AD-22): verify runs with a Token bridge.

Fixtures copy the Reference consumer `enterprise` (`tests/token_bridge_fixtures.py`): App scope `web`, a Tailwind
config mapping `primary` / `chart.1` to `--primary` / `--chart-1`. This module's name starts with `test_verify`, so
`exec_guard` blocks every process but `git`.
- AC 3: bridges A (approved), B (reviewer = owner), C (no `approvedOn`), D (a mapping added after the approval) on code
  using only the two bridged tokens: no Issue, `NO_NEW_ISSUES` never `PASS`; gaps and `detail` as the AC states.
- AC 2: an invalid bridge is `ERROR`, exit 2, `TOKEN_BRIDGE_INVALID`, every entry listed in `tokenBridgeErrors`.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import (APP_SCOPE, TWO_TOKENS, bridge_doc, bridged_project, full_bridge_doc, tsx,
                                         tsx_each)
from uxui_cli.tokens import bridge_digest

ACTIVE = "TOKEN_BRIDGE_ACTIVE"
UNAPPROVED = "TOKEN_BRIDGE_UNAPPROVED"
TWO_USES = {"src/a.tsx": tsx_each("bg-primary", "text-chart-1")}  # Story 7.3b: no text drawn on bg-primary


def _bridges() -> dict[str, tuple[dict[str, Any], str | None]]:
    # Story 7.3a AC 6: the «đủ vai trò» bridge (it maps `TWO_TOKENS` too), values passing every contrast pair.
    a = full_bridge_doc()
    b = {**a, "reviewer": a["owner"]}
    c = {**a, "approvedOn": ""}
    d = {**a, "mappings": {**a["mappings"], "--sidebar": "semantic.color.bg.subtle"}}
    return {"A": (a, None), "B": (b, "reviewer-equals-owner"), "C": (c, "missing-approved-on"),
            "D": (d, "approval-stale")}


@pytest.mark.parametrize("name", ["A", "B", "C", "D"])
def test_story_7_1a_bridged_tokens_give_no_issue_and_never_pass(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                                 name: str) -> None:
    doc, detail = _bridges()[name]
    repo = bridged_project(enterprise, tmp_path, TWO_USES, doc)
    env, code = _verify(repo)
    assert env["issues"] == [] and env["status"] == "NO_NEW_ISSUES" and code == 0
    assert env["tokenBridgeInUse"] == [APP_SCOPE] and env["bridgedTokenUsageCount"] == 2
    assert env["contrastPairsNotEvaluated"] == 0  # Story 7.3a
    active = {"code": ACTIVE, "count": 2}
    if detail is None:
        assert env["reasonCode"] == ACTIVE and env["conformanceGaps"] == [active]
    else:
        assert env["reasonCode"] == UNAPPROVED
        assert env["conformanceGaps"] == [{"code": UNAPPROVED, "count": 1, "detail": detail}, active]
    assert env["appScopes"][APP_SCOPE]["status"] == "NO_NEW_ISSUES"
    release_env, release_code = _verify(repo, release=True)
    assert (release_env["status"], release_code) == ("NO_NEW_ISSUES", 1)


def test_story_7_1a_details_join_in_fixed_order(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    doc = full_bridge_doc(approved=False)  # as `init` drafts it, mappings added
    env, _ = _verify(bridged_project(enterprise, tmp_path, TWO_USES, doc))
    assert env["conformanceGaps"][0] == {"code": UNAPPROVED, "count": 1,
                                         "detail": "missing-owner,missing-reviewer,missing-approved-on,approval-stale"}


def test_story_7_1a_active_counts_one_without_any_use(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = _verify(bridged_project(enterprise, tmp_path, {}, full_bridge_doc()))
    assert env["bridgedTokenUsageCount"] == 0 and env["conformanceGaps"] == [{"code": ACTIVE, "count": 1}]
    assert env["contrastPairsNotEvaluated"] == 0  # Story 7.3a


@pytest.mark.parametrize("bad", [
    {"disableChecks": ["css-design-values"]},
    {"ignore": ["src/**"]},
    {"mappings": {"--primary-700": "primitive.color.brand.700"}},
    {"mappings": {"--foreground": "semantic.color.text.default"}},
    {"mappings": {"--primary": "color.action.primary.bg"}},
    {"tokenSources": ["src/theme.ts"]},
])
def test_story_7_1a_invalid_bridge_is_an_error(enterprise: Path, tmp_path: Path, bad: dict[str, Any]) -> None:  # noqa: F811
    doc = {**bridge_doc(TWO_TOKENS), **bad}
    if "mappings" in bad:
        doc["mappings"] = {**TWO_TOKENS, **bad["mappings"]}
    env, code = _verify(bridged_project(enterprise, tmp_path, TWO_USES, doc))
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "TOKEN_BRIDGE_INVALID")
    paths = [e["path"] for e in env["tokenBridgeErrors"]]
    key = next(iter(bad))
    entry = next(iter(bad[key])) if key == "mappings" else None
    assert any(p == f"/mappings/{entry}" for p in paths) if entry else (paths and paths[0] in ("/", "/tokenSources/0"))


def test_story_7_1a_glob_token_source_matching_a_non_css_file_is_invalid(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    doc = bridge_doc(TWO_TOKENS, tokenSources=["src/**"])
    env, code = _verify(bridged_project(enterprise, tmp_path, {**TWO_USES, "src/theme.ts": "export const x = 1;\n"},
                                        doc))
    assert (code, env["reasonCode"]) == (2, "TOKEN_BRIDGE_INVALID")
    assert {e["message"].split(":")[0] for e in env["tokenBridgeErrors"]} >= {"src/a.tsx", "src/theme.ts"}


def test_story_7_1a_scope_mapping_overrides_the_root_one(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    doc = bridge_doc({"--primary": "semantic.color.action.primary.bg"},
                     scopes=[{"name": APP_SCOPE, "mappings": {"--primary": "semantic.color.action.secondary.bg",
                                                              "--chart-1": "semantic.color.chart.one"}}])
    env, _ = _verify(bridged_project(enterprise, tmp_path, TWO_USES, doc))
    assert env["issues"] == [] and env["bridgedTokenUsageCount"] == 2
    assert doc["approvedDigest"] == bridge_digest(doc)


# --- AC 3 (Chuẩn đích fixture) ---------------------------------------------------------------------------------

STYLES = "packages/ui/src/styles/index.css"
AC3_FILES = {
    STYLES: ":root {\n  --primary-700: 221 83% 33%;\n  --primary: var(--primary-700);\n}\n",
    "src/a.tsx": tsx("bg-primary text-chart-1"),
    "src/a.css": (".a { color: hsl(var(--primary)); }\n.b { color: hsl(var(--primary-700)); }\n"
                  ".c { color: hsl(var(--unmapped)); }\n"),
}


def _fnd(env: dict[str, Any]) -> list[tuple[str, int, str]]:
    return sorted((i["file"], i["line"], i["message"]) for i in env["issues"] if i["ruleId"] == "FND-001")


def test_story_7_1a_only_bridged_repo_tokens_are_valid(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    doc = bridge_doc(TWO_TOKENS, tokenSources=[STYLES])
    env, code = _verify(bridged_project(enterprise, tmp_path, AC3_FILES, doc))
    assert _fnd(env) == [("src/a.css", 2, "Unknown token --primary-700"), ("src/a.css", 3, "Unknown token --unmapped")]
    assert (env["status"], code) == ("FAIL", 1)


def test_story_7_1a_without_mappings_every_repo_token_is_unknown(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = _verify(bridged_project(enterprise, tmp_path, AC3_FILES, bridge_doc({}, tokenSources=[STYLES])))
    assert {(f, line) for f, line, _ in _fnd(env)} >= {("src/a.tsx", 1), ("src/a.css", 1), ("src/a.css", 2),
                                                       ("src/a.css", 3)}
    assert len([i for i in _fnd(env) if i[0] == "src/a.tsx"]) == 2
    assert env["tokenBridgeInUse"] == [] and not any(g["code"].startswith("TOKEN_BRIDGE") for g in
                                                     env["conformanceGaps"])


# --- AC 4 (token definitions in `tokenSources`) ----------------------------------------------------------------

SOURCE = "src/styles/index.css"
AC4_FILES = {
    SOURCE: (":root {\n  --radius: 0.5rem;\n  --primary: var(--primary-700);\n  --background: 210 40% 98%;\n"
             "  --brand: var(--ds-primitive-color-brand-700);\n  --accent-x: var(--ds-semantic-color-unknown);\n"
             "  --ds-semantic-color-text-primary: #000;\n}\n.btn { padding: 13px; color: #123456; }\n"),
    "src/app.css": ":root { --gap: 13px; }\n",
}


def test_story_7_1a_token_source_custom_properties_are_definitions(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    doc = bridge_doc({**TWO_TOKENS, "--primary-700": "semantic.color.action.primary.bg"}, tokenSources=[SOURCE])
    env, _ = _verify(bridged_project(enterprise, tmp_path, AC4_FILES, doc))
    hits = [(f, line) for f, line, _ in _fnd(env)]
    assert not {(SOURCE, 2), (SOURCE, 3), (SOURCE, 4)} & set(hits)
    assert {(SOURCE, 5, "Direct primitive use"), (SOURCE, 6, "Unknown token --ds-semantic-color-unknown"),
            (SOURCE, 7, "Override of reserved design token outside generated source")} <= set(_fnd(env))
    assert hits.count((SOURCE, 9)) == 2 and ("src/app.css", 1) in hits


def test_story_7_1a_token_sources_exempt_nothing_without_a_bridge_in_use(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = _verify(bridged_project(enterprise, tmp_path, AC4_FILES, bridge_doc({}, tokenSources=[SOURCE])))
    hits = [(f, line) for f, line, _ in _fnd(env)]
    assert (SOURCE, 2) in hits  # `--radius: 0.5rem;` as alpha.1 (bare HSL channels are no literal alpha.1 reads)
