"""Story 7.3a (FR-51, FR-57; AD-5, AD-10, AD-12, AD-14): the `token-contrast` Check on bridged token values.

Fixtures copy the Reference consumer `enterprise` (`tests/token_bridge_fixtures.py`, App scope `web` = `src`); the
«đủ vai trò» and «bảng shadcn» bridges and their `tokenSources` CSS come from `tests/contrast_fixtures.py`, values
copied from the Framework per theme so every pair passes unless a test overrides one. This module's name starts with
`test_verify`, so `exec_guard` blocks every process but `git`. AC 3's `doctor` half is in
`test_doctor_token_roles_unmapped.py`; AC 5 (empty bridge) is `test_story_7_3a_empty_bridge_is_not_applicable`.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.contrast_fixtures import SHADCN_TABLE, THEMES, TOKEN_DIR, TOKENS_CSS, token_css
from tests.test_verify_jsx_run import _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import (FULL_ROLE_TOKENS, TAILWIND_PRIMARY_ONLY, bridge_doc, bridged_project,
                                         full_bridge_doc, tsx, tsx_each)
from uxui_cli.config import CONTRAST_MINIMUM_FLOOR
from uxui_cli.kernel import Level, ReasonCode, Status, load_source_json
from uxui_cli.tokens import contrast_pairs, required_roles
from uxui_cli.verify import TOKEN_CONTRAST_CHECK_ID

PAIRS = contrast_pairs(load_source_json(TOKEN_DIR / "contrast-pairs.json"))
REQUIRED = [p for p in PAIRS if not p.optional]  # alpha.11: an optional pair counts only where both roles are mapped
FILES = {"src/a.tsx": tsx_each("bg-primary", "text-chart-1")}  # Story 7.3b: no text drawn on bg-primary
LOW_GRAY = "#606060"  # 3.2:1 on the Framework's dark `semantic.color.bg.page` (#030712)
UNMAPPED, UNDECLARED, UNRESOLVED = "TOKEN_ROLE_UNMAPPED", "TOKEN_THEME_UNDECLARED", "TOKEN_UNRESOLVED"
PRINT_SURFACE = ".dark .print-surface"


def _contrast(env: dict[str, Any]) -> list[dict[str, Any]]:
    return [i for i in env["issues"] if i["checkId"] == TOKEN_CONTRAST_CHECK_ID]


def _with_css(repo: Path, css: str) -> Path:
    (repo / TOKENS_CSS).write_text(css, encoding="utf-8")
    return repo


def _line(css: str, selector: str, name: str) -> int:
    lines = css.splitlines()
    start = lines.index(selector + " {")
    return next(n for n, text in enumerate(lines[start:], start + 1) if text.strip().startswith(name + ":"))


def _set_config(repo: Path, **extra: Any) -> None:
    path = repo / "design.config.json"
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), **extra}, indent=2), encoding="utf-8")


# --- AC 1 -----------------------------------------------------------------------------------------------------

def test_story_7_3a_low_pair_is_one_issue_per_token_combination(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    low = {"dark": {"--foreground": LOW_GRAY, "--card-foreground": LOW_GRAY}}
    css = token_css(FULL_ROLE_TOKENS, THEMES, low)
    env, code = _verify(_with_css(bridged_project(enterprise, tmp_path, FILES, full_bridge_doc()), css))
    page = [i for i in _contrast(env) if (i["foregroundRole"], i["backgroundRole"], i["theme"]) ==
            ("semantic.color.text.primary", "semantic.color.bg.page", "dark")]
    assert [(i["foregroundToken"], i["backgroundToken"], i["ratio"]) for i in page] == [
        ("--foreground", "--background", 3.2), ("--card-foreground", "--background", 3.2)]
    first = page[0]
    assert (first["ruleId"], first["appScope"], first["file"], first["line"]) == (
        "A11Y-001", "web", TOKENS_CSS, _line(css, THEMES["dark"], "--foreground"))
    assert first["snippet"] == "web dark: semantic.color.text.primary on semantic.color.bg.page" == page[1]["snippet"]
    assert "3.2" in first["message"] and "--foreground" in first["message"] and "--background" in first["message"]
    assert page[0]["line"] < page[1]["line"] and page[0]["fingerprint"] != page[1]["fingerprint"]
    assert env["contrastIssueCount"] == len(_contrast(env)) and env["status"] == "FAIL" and code == 1


# --- AC 2 -----------------------------------------------------------------------------------------------------

def test_story_7_3a_full_role_bridge_evaluates_every_pair(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    roles = {r for v in FULL_ROLE_TOKENS.values() for r in ([v] if isinstance(v, str) else v)}
    assert required_roles(PAIRS) <= roles and len(REQUIRED) == 103  # the roles are read from the file, not copied
    env, code = _verify(bridged_project(enterprise, tmp_path, FILES, full_bridge_doc()))
    assert (env["contrastPairsEvaluated"], env["contrastPairsNotEvaluated"]) == (2 * len(REQUIRED), 0)
    assert env["contrastPairsEvaluated"] + env["contrastPairsNotEvaluated"] == len(REQUIRED) * len(THEMES)
    assert TOKEN_CONTRAST_CHECK_ID in env["checksRun"] and _contrast(env) == [] and env["contrastIssueCount"] == 0
    assert (env["status"], code) == ("NO_NEW_ISSUES", 0)  # the bridge is active: never PASS


def test_story_7_3a_default_threshold_is_the_highest_pair_minimum() -> None:
    assert CONTRAST_MINIMUM_FLOOR == max(p.minimum for p in PAIRS)


def test_story_7_3a_config_minimum_only_raises(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = bridged_project(enterprise, tmp_path, FILES, full_bridge_doc())
    _set_config(repo, checks={TOKEN_CONTRAST_CHECK_ID: {"minimum": 4}})
    env, code = _verify(repo)
    assert (env["status"], code, env["reasonCode"]) == ("ERROR", 2, "CONFIG_INVALID")
    _set_config(repo, checks={TOKEN_CONTRAST_CHECK_ID: {"minimum": 21}})
    env, _ = _verify(repo)
    assert _contrast(env) and all(i["minimum"] == 21 for i in _contrast(env)) and env["status"] == "FAIL"


# --- AC 3 -----------------------------------------------------------------------------------------------------

def _shadcn_project(enterprise: Path, tmp_path: Path) -> Path:
    doc = bridge_doc({}, tokenSources=[TOKENS_CSS], themes=dict(THEMES),
                     scopes=[{"name": "web", "mappings": dict(SHADCN_TABLE)}])
    repo = bridged_project(enterprise, tmp_path, {"src/a.tsx": tsx("bg-primary"), "apps/admin/src/b.tsx": "export const B = () => <div />;\n"}, doc,
                           tailwind=TAILWIND_PRIMARY_ONLY)  # shadcn maps no `--chart-1` (sweep, Epic 7 merge)
    _set_config(repo, scopes=[{"name": "web", "sourceRoots": ["src"]},
                              {"name": "admin", "sourceRoots": ["apps/admin/src"]}])
    return repo


def test_story_7_3a_shadcn_bridge_is_partial_with_unmapped_roles(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_shadcn_project(enterprise, tmp_path))
    assert (env["contrastPairsEvaluated"], env["contrastPairsNotEvaluated"]) == (48, 158)
    (web,) = env["tokenContrast"]
    assert web["appScope"] == "web" and len(web["missingRoles"]) == 39
    assert set(web["missingRoles"]) == required_roles(PAIRS) - set(SHADCN_TABLE.values())
    assert UNMAPPED in env["reasonCodes"] and _contrast(env) == []
    assert (env["status"], code) == ("PARTIAL", 0)


def test_story_7_3a_shadcn_bridge_release_exit_is_3(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_shadcn_project(enterprise, tmp_path), release=True)
    assert (env["status"], code) == ("PARTIAL", 3)


def test_story_7_3a_unresolved_token_counts_as_not_evaluated(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    css = token_css(FULL_ROLE_TOKENS, THEMES, {"dark": {"--background": "var(--nowhere)"}})
    env, code = _verify(_with_css(bridged_project(enterprise, tmp_path, FILES, full_bridge_doc()), css))
    assert env["contrastPairsNotEvaluated"] > 0
    assert env["contrastPairsEvaluated"] + env["contrastPairsNotEvaluated"] == len(REQUIRED) * len(THEMES)
    assert UNRESOLVED in env["reasonCodes"] and (env["status"], code) == ("PARTIAL", 0)
    assert any(t["token"] == "--background" for t in env["tokenContrast"][0]["unresolvedTokens"])


@pytest.mark.parametrize("name", [UNMAPPED, UNDECLARED])
def test_story_7_3a_new_reason_codes_are_check_level_not_run(name: str) -> None:
    code = ReasonCode[name]
    assert (code.level, code.status, code.exit_code) == (Level.CHECK, Status.NOT_RUN, None)


# --- AC 4 -----------------------------------------------------------------------------------------------------

PRINT_SURFACE_CSS = f"{PRINT_SURFACE} {{\n  --background: #ffffff;\n}}\n"


@pytest.mark.parametrize("themes", [dict(THEMES), {"light": THEMES["light"]}], ids=["light-dark", "light-only"])
def test_story_7_3a_undeclared_selector_is_partial(enterprise: Path, tmp_path: Path, themes: dict[str, str]) -> None:  # noqa: F811
    repo = bridged_project(enterprise, tmp_path, FILES, full_bridge_doc(themes=themes))
    css = token_css(FULL_ROLE_TOKENS, THEMES) + "\n" + PRINT_SURFACE_CSS  # the CSS keeps `.dark`
    env, code = _verify(_with_css(repo, css))
    undeclared = env["tokenContrast"][0]["undeclaredSelectors"]
    assert {"selector": PRINT_SURFACE, "tokens": ["--background"]} in undeclared
    assert UNDECLARED in env["reasonCodes"] and (env["status"], code) == ("PARTIAL", 0)


def test_story_7_3a_declared_selector_theme_is_evaluated(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    themes = {**THEMES, "print": PRINT_SURFACE}
    repo = bridged_project(enterprise, tmp_path, FILES, full_bridge_doc(themes=themes))
    env, _ = _verify(_with_css(repo, token_css(FULL_ROLE_TOKENS, THEMES) + "\n" + PRINT_SURFACE_CSS))
    assert UNDECLARED not in env["reasonCodes"] and env["tokenContrast"][0]["undeclaredSelectors"] == []
    assert env["contrastPairsEvaluated"] + env["contrastPairsNotEvaluated"] == len(REQUIRED) * len(themes)


# --- AC 5 -----------------------------------------------------------------------------------------------------

def test_story_7_3a_empty_bridge_is_not_applicable(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(bridged_project(enterprise, tmp_path, {"src/a.tsx": "export const A = () => <div />;\n"},
                                        bridge_doc(), tailwind=None))  # no bridge in use: no repo token (sweep)
    assert {"checkId": TOKEN_CONTRAST_CHECK_ID, "reason": "token-bridge-not-in-use"} in env["checksNotApplicable"]
    assert UNMAPPED not in env["reasonCodes"] and TOKEN_CONTRAST_CHECK_ID not in env["checksRun"]
    assert (env["contrastPairsEvaluated"], env["contrastPairsNotEvaluated"]) == (0, 0)
    assert (env["status"], code) == ("PASS", 0)
