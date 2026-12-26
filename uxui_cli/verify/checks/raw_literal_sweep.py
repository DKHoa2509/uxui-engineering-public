"""Check `raw-literal-sweep` (Story 6.9b; Rule `FND-001`; AD-10, AD-11): raw colour and length literals in every code
and style file git lists, whatever the repo declares as its scope.

Its facts come from the sweep lexer (`verify.sweep`), not from a Source adapter: `SweepFact` is a `declaration` fact
carrying the literal, its kind, the AD-11 condition that matched first (`matchRule`) and, for a colour function whose
channels are all `var(--…)`, the custom properties it reads. Such a function is token use (no Issue) when each of them
is an approved token at this boundary: a token of `CheckContext.known` (Framework, plus the repo tokens the Token
bridge maps in the file's App scope, Story 7.1a) other than a primitive (`--ds-primitive-*`); in a `tokenSources` file
of a bridge in use (`CheckContext.token_definitions`) a custom property declaration defines a token: no Issue. `CheckDecl.adapters` names the sweep, so `run_checks`
never hands it Source adapter facts.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from ..facts import DECLARATION, DeclarationFact, Diagnostic, Fact
from ..fingerprint import CHECK_ID_FIELD, SNIPPET_FIELD
from .css_design_values import DESIGN_RULE_ID, LITERAL_FIELD
from .declaration import CheckContext, CheckDecl

SWEEP_CHECK_ID = "raw-literal-sweep"
SWEEP_ADAPTER = "raw-literal-sweep"  # the sweep lexer, not a Source adapter (no `filesByAdapter` key)
MATCH_RULE_FIELD = "matchRule"
APP_SCOPE_FIELD = "appScope"
COLOR_KIND = "color"
CUSTOM_PROPERTY_PREFIX = "--"
PRIMITIVE_PREFIX = "--ds-primitive-"  # a primitive is never token use outside the token files (alpha.1 rule)
COLOR_MESSAGE = "Raw color literal"
LENGTH_MESSAGE = "Raw length literal"


@dataclass(frozen=True)
class SweepFact(DeclarationFact):
    literal: str = ""
    literal_kind: str = ""
    match_rule: str = ""
    token_refs: tuple[str, ...] | None = None
    app_scope: str | None = None
    platform: bool = False  # a color the web platform wants written out: right when it is a token value


def approved_tokens(known: frozenset[str]) -> frozenset[str]:
    return frozenset(n for n in known if not n.startswith(PRIMITIVE_PREFIX))


def sweep_issues(facts: Sequence[Fact], diagnostics: Sequence[Diagnostic], ctx: CheckContext) -> list[dict[str, Any]]:
    approved = approved_tokens(ctx.known)
    issues: list[dict[str, Any]] = []
    for f in facts:
        if not isinstance(f, SweepFact):
            continue
        if f.token_refs is not None and all(r in approved for r in f.token_refs):
            continue  # AD-11: a colour function of approved tokens is token use
        if f.platform and ctx.contrast is not None and ctx.contrast.has_color(f.literal):
            continue  # alpha.13: `theme-color` and its like take no `var()`
        if ctx.token_definitions and f.property.startswith(CUSTOM_PROPERTY_PREFIX):
            continue  # Story 7.1a (AD-14): a custom property of a `tokenSources` file of a bridge in use defines a token
        issues.append({"file": f.file, "line": f.line, "column": f.column, "property": f.property, "value": f.value,
                       "ruleId": DESIGN_RULE_ID,
                       "message": COLOR_MESSAGE if f.literal_kind == COLOR_KIND else LENGTH_MESSAGE,
                       CHECK_ID_FIELD: SWEEP_CHECK_ID, SNIPPET_FIELD: f.snippet, LITERAL_FIELD: f.literal,
                       MATCH_RULE_FIELD: f.match_rule, APP_SCOPE_FIELD: f.app_scope})
    return issues


CHECK = CheckDecl(SWEEP_CHECK_ID, (DESIGN_RULE_ID,), frozenset({DECLARATION}), sweep_issues,
                  adapters=frozenset({SWEEP_ADAPTER}))
