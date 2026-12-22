"""The `token-contrast` Check: Framework role pairs on the bridged token values of each App scope (Story 7.3a; FR-51,
FR-57; AD-5, AD-12, AD-14).

Scope-level, not per file: it runs once for every selected App scope where the Token bridge is in use, on the values
Story 7.2 resolved (`BridgeScan.values`), with the pairs of the opened Runtime's `tokens/contrast-pairs.json`
(`tokens.evaluate_scope`). Per App scope it is `NOT_RUN` (`check` level, so the run is at most `PARTIAL`) with:
- `TOKEN_ROLE_UNMAPPED`: a role of the pairs has no token in the effective mapping (the pairs with both roles are
  still evaluated);
- `TOKEN_THEME_UNDECLARED`: a selector of its `tokenSources` redefines a mapped token and is no declared theme or
  density (Story 7.2 `undeclared`);
- `TOKEN_UNRESOLVED`: a token of an otherwise evaluable pair does not resolve to a color, or a part of a
  `tokenSources` file it reads was not read (`token_unread.py`: another value may stand there).
Each (foreground token, background token) combination under the threshold is one Issue of `A11Y-001`: `file`/`line`
are the declaration of the foreground token for that theme, `snippet` names the App scope, the theme and both roles
(AD-12); Issues are sorted by file and foreground declaration so equal snippets number in declaration order. With no
selected App scope using the bridge, the Check is not applicable (`checksNotApplicable`, `token-bridge-not-in-use`).
"""
from __future__ import annotations

from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any

from ..config import check_minimums
from ..frameworkdata import RULE_INDEX_FILE
from ..kernel import load_json, load_source_json
from ..tokens import ContrastPair, PairFailure, ScopeContrast, contrast_pairs, evaluate_scope
from .checks import USE_CONTRAST_CHECK_IDS, runtime_rule_ids
from .contrast_diagnostics import (TOKEN_ROLE_UNMAPPED, TOKEN_THEME_UNDECLARED, TOKEN_UNRESOLVED, USE_CONTRAST_PLACES,
                                   diagnostics_report, scope_items)
from .engine import CheckOutcome
from .baseline import BASELINED_ISSUES
from .fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD, fingerprint_issues
from .token_bridge_run import BridgeScan

TOKEN_CONTRAST_CHECK_ID = "token-contrast"
CONTRAST_RULE_ID = "A11Y-001"
CONTRAST_PAIRS_FILE = "contrast-pairs.json"
RULE_NOT_IN_RUNTIME = "RULE_NOT_IN_RUNTIME"
# The Checks whose Issues `contrastIssueCount` counts (Story 7.3b: and the two per-use contrast Checks).
CONTRAST_CHECK_IDS = frozenset({TOKEN_CONTRAST_CHECK_ID, *USE_CONTRAST_CHECK_IDS})
NOT_APPLICABLE_REASON = "token-bridge-not-in-use"
# Report keys (the first four are Envelope fields of the same name).
PAIRS_EVALUATED = "contrastPairsEvaluated"
PAIRS_NOT_EVALUATED = "contrastPairsNotEvaluated"
CONTRAST_ISSUE_COUNT = "contrastIssueCount"
TOKEN_CONTRAST = "tokenContrast"
CONTRAST_OUTCOMES = "tokenContrastNotRun"  # (App scope, Reason code) of each App scope the Check did not fully run in
CONTRAST_SCOPE_ITEMS = "tokenContrastDiagnostics"  # A6-T1: the entries of `contrastDiagnostics`
CONTRAST_NOT_APPLICABLE = "tokenContrastNotApplicable"
CONTRAST_RAN = "tokenContrastRan"
# Story 7.6a: Envelope field, the two pair counts per (App scope, theme); summed, `contrastPairs(Not)Evaluated`.
PAIRS_BY_THEME = "contrastPairsByTheme"
TOKEN_DIR = "tokens"
# Digits of a ratio in an Issue message and field (WCAG tools show two).
RATIO_DIGITS = 2


def _ratio_text(value: float) -> str:
    return f"{value:.{RATIO_DIGITS}f}".rstrip("0").rstrip(".")


def _issue(app_scope: str, f: PairFailure) -> dict[str, Any]:
    fg, bg, pair = f.foreground, f.background, f.pair
    # AD-12 (Story 7.3a AC 1): a pair has no source fact; its snippet is the App scope, the theme and the two roles.
    pair_snippet = f"{app_scope} {f.theme}: {pair.foreground} on {pair.background}"
    return {
        "ruleId": CONTRAST_RULE_ID, CHECK_ID_FIELD: TOKEN_CONTRAST_CHECK_ID, "file": fg.file, "line": fg.line,
        "column": fg.column,
        "message": (f"Contrast {_ratio_text(f.ratio)}:1 < {_ratio_text(f.threshold)}:1 in App scope {app_scope}, theme "
                    f"{f.theme}: {fg.name} ({pair.foreground}) on {bg.name} ({pair.background})"),
        SNIPPET_FIELD: pair_snippet,
        "appScope": app_scope, "theme": f.theme, "foregroundRole": pair.foreground,
        "backgroundRole": pair.background, "foregroundToken": fg.name, "backgroundToken": bg.name,
        "ratio": round(f.ratio, RATIO_DIGITS), "minimum": f.threshold,
    }


def _detail(result: ScopeContrast, scan: BridgeScan) -> dict[str, Any]:
    values = scan.values[result.app_scope]
    return {
        "appScope": result.app_scope, "themes": list(result.themes), PAIRS_EVALUATED: result.evaluated,
        PAIRS_NOT_EVALUATED: result.not_evaluated, "missingRoles": list(result.missing_roles),
        "undeclaredSelectors": [{"selector": u.selector, "tokens": list(u.tokens)} for u in values.undeclared],
        "unresolvedTokens": [{"token": t.name, "reason": t.reason} for t in result.unresolved],
    }


def _not_run(result: ScopeContrast, scan: BridgeScan) -> list[str]:
    codes = [TOKEN_ROLE_UNMAPPED] if result.missing_roles else []
    if scan.values[result.app_scope].undeclared:
        codes.append(TOKEN_THEME_UNDECLARED)
    if result.unresolved or scan.values[result.app_scope].unread:
        codes.append(TOKEN_UNRESOLVED)
    return codes


def _pairs(token_dir: Path) -> tuple[ContrastPair, ...]:
    return contrast_pairs(load_source_json(token_dir / CONTRAST_PAIRS_FILE))


def token_contrast_report(scan: BridgeScan, selected: Collection[str], fw: Path, cfg: Mapping[str, Any],
                          disabled: Mapping[str, Collection[Mapping[str, str]]]
                          ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """(Issues, report fields) of the Check over the selected App scopes using the Token bridge (module text), but
    those disabling it by config (`disabled`: the scan's `disabledChecks`, Story 5.5)."""
    in_use = sorted(s for s in selected if scan.in_use(s) and s in scan.values)
    report: dict[str, Any] = {PAIRS_EVALUATED: 0, PAIRS_NOT_EVALUATED: 0, TOKEN_CONTRAST: [], CONTRAST_OUTCOMES: [],
                              CONTRAST_NOT_APPLICABLE: not in_use, CONTRAST_RAN: False, PAIRS_BY_THEME: [],
                              CONTRAST_SCOPE_ITEMS: []}
    on = [s for s in in_use if TOKEN_CONTRAST_CHECK_ID not in {d["checkId"] for d in disabled.get(s, ())}]
    if not on or scan.bridge is None:
        return [], report
    if CONTRAST_RULE_ID not in runtime_rule_ids(load_json(fw / RULE_INDEX_FILE)):
        report[CONTRAST_OUTCOMES] = [(name, RULE_NOT_IN_RUNTIME) for name in on]
        return [], report
    pairs = _pairs(fw / TOKEN_DIR)
    minimums = check_minimums(cfg, TOKEN_CONTRAST_CHECK_ID)
    report[CONTRAST_RAN] = True
    issues: list[dict[str, Any]] = []
    for name in on:
        result = evaluate_scope(scan.values[name], scan.bridge.effective(name), pairs, minimums.get(name))
        report[PAIRS_EVALUATED] += result.evaluated
        report[PAIRS_NOT_EVALUATED] += result.not_evaluated
        report[TOKEN_CONTRAST].append(_detail(result, scan))
        report[PAIRS_BY_THEME].extend({"appScope": name, "theme": theme, PAIRS_EVALUATED: ok, PAIRS_NOT_EVALUATED: no}
                                      for theme, ok, no in result.by_theme)  # Story 7.6a
        report[CONTRAST_OUTCOMES].extend((name, code) for code in _not_run(result, scan))
        report[CONTRAST_SCOPE_ITEMS].extend(scope_items(TOKEN_CONTRAST_CHECK_ID, name, result.missing_roles,
                                                        bool(scan.values[name].undeclared), result.unresolved_by_theme,
                                                        scan.values[name].unread))
        issues.extend(_issue(name, f) for f in result.failures)
    issues.sort(key=lambda i: (i["file"], i["line"], i["column"]))
    return fingerprint_issues(issues), report


def token_contrast_outcomes(raw: Mapping[str, Any], app_scope: str | None = None) -> list[CheckOutcome]:
    """One `NOT_RUN` outcome of `token-contrast` per Reason code of the report (AD-5: the run is at most `PARTIAL`);
    A6-T1: with `app_scope`, those of that App scope."""
    return [CheckOutcome(TOKEN_CONTRAST_CHECK_ID, ran=False, reason_code=code)
            for name, code in raw.get(CONTRAST_OUTCOMES, []) if app_scope is None or name == app_scope]


def contrast_diagnostics_field(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Envelope `contrastDiagnostics` (A6-T1; no entry for a run that stopped before the scan)."""
    return diagnostics_report(raw.get(USE_CONTRAST_PLACES) or [], raw.get(CONTRAST_SCOPE_ITEMS) or [])


def not_applicable_field(raw: Mapping[str, Any]) -> list[dict[str, str]]:
    """Envelope `checksNotApplicable`: `token-contrast` when no selected App scope uses the Token bridge."""
    if raw.get(CONTRAST_NOT_APPLICABLE):
        return [{"checkId": TOKEN_CONTRAST_CHECK_ID, "reason": NOT_APPLICABLE_REASON}]
    return []


def checks_run_field(raw: Mapping[str, Any], checks_run: list[str]) -> list[str]:
    """`checksRun` plus `token-contrast` (after the per-file Checks) when it ran on at least one App scope."""
    return [*checks_run, TOKEN_CONTRAST_CHECK_ID] if raw.get(CONTRAST_RAN) else checks_run


def contrast_fields(raw: Mapping[str, Any]) -> dict[str, Any]:
    """The Envelope fields of the Check (zero counts and an empty list when the scan did not run it);
    `contrastIssueCount`: the Issues of the contrast Checks, apart from the Issue total (Story 7.5a: those the Baseline
    filtered included)."""
    found = [*(raw.get("issues") or []), *(raw.get(BASELINED_ISSUES) or [])]
    issues = [i for i in found if i.get(CHECK_ID_FIELD) in CONTRAST_CHECK_IDS]
    return {PAIRS_EVALUATED: raw.get(PAIRS_EVALUATED, 0), PAIRS_NOT_EVALUATED: raw.get(PAIRS_NOT_EVALUATED, 0),
            CONTRAST_ISSUE_COUNT: len(issues), TOKEN_CONTRAST: list(raw.get(TOKEN_CONTRAST, []))}
