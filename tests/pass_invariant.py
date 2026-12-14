"""Story 7.5b (FR-51, FR-52; AD-5, AD-14): what every verify Envelope with status `PASS` must show.

`PASS` has one meaning: every `static` Check of the selected App scopes ran on every File UI in scope, with no Issue
and no conformance gap. `pass_violations` lists, by name, each condition an Envelope breaks; `tests/conftest.py`
applies it to every Envelope `run_verify` builds in the whole suite (Epics 5, 6 and 7 included). Imports nothing from
`uxui_cli` at module level (the conftest is loaded under the baseline interpreter, Story 1.1).
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

PASS = "PASS"
NA = "N/A"
# Envelope fields that must be zero, and lists that must be empty, in a `PASS` Envelope.
ZERO_FIELDS = ("bridgedTokenUsageCount", "contrastPairsNotEvaluated", "classContrastNotEvaluated",
               "partiallyCheckedFiles", "unanalyzedClassExpressions", "uncoveredUiFileCount", "baselinedIssueCount")
EMPTY_FIELDS = ("conformanceGaps", "tokenBridgeInUse", "outOfScopeAppScopes", "unsupportedFiles", "notRunFiles",
                "issues", "partialFiles", "checksDisabled", "acceptedRisks")
# Reason codes a `PASS` Envelope never cites (a part not checked).
FORBIDDEN_CODES = frozenset({"TOKEN_ROLE_UNMAPPED", "TOKEN_THEME_UNDECLARED", "TOKEN_UNRESOLVED", "PARSE_ERROR_RECOVERED",
                             "CLASS_EXPRESSION_UNANALYZED", "TAILWIND_CLASS_UNRESOLVED", "TAILWIND_CONFIG_UNRESOLVED"})
APP_SCOPE_PASS_STATUSES = (PASS, NA)
FULL_SCOPE = "full"


def _app_scope_statuses(env: Mapping[str, Any]) -> dict[str, str]:
    return {name: str(r.get("status")) for name, r in (env.get("appScopes") or {}).items()}


def pass_violations(env: Mapping[str, Any]) -> list[str]:
    """Names of the conditions `env` breaks (empty: it may be `PASS`). AD-5 holds for every status: an App scope is
    `PASS` only in a `PASS` run."""
    status = env.get("status")
    scopes = _app_scope_statuses(env)
    if status != PASS:
        return [f"appScopes.{n}.status=PASS in a {status} run" for n, s in scopes.items() if s == PASS]
    out = [f"{name}={env[name]!r}" for name in ZERO_FIELDS if env.get(name)]
    out += [f"{name} not empty" for name in EMPTY_FIELDS if env.get(name)]
    if env.get("scope") != FULL_SCOPE:
        out.append(f"scope={env.get('scope')!r}")
    out += [f"appScopes.{n}.status={s}" for n, s in scopes.items() if s not in APP_SCOPE_PASS_STATUSES]
    codes = set(env.get("reasonCodes") or [])
    out += [f"reasonCodes has {c}" for c in sorted(codes & FORBIDDEN_CODES)]
    from uxui_cli.kernel import Level, reason  # lazily: see the module text
    out += [f"reasonCodes has the {reason(c).level.value} code {c}" for c in sorted(codes - FORBIDDEN_CODES)
            if reason(c).level in (Level.CHECK, Level.FILE)]
    return out
