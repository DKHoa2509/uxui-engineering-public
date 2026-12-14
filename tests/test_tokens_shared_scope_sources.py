"""Story 7.2 follow-up (FR-51; AD-14, AD-22): an App scope takes tokens from a shared package that is its own App scope.

In a monorepo the apps read the CSS custom properties of `packages/pkg-ui`, itself an App scope. Story 7.2 leaves a
root `tokenSources` file of another App scope out; `scopes[i].tokenSources` names it explicitly for one App scope (no
implicit workspace dependency graph). The file then sits in the layer of files of no App scope: the App scope's own
files still win. Pure `tokens` tests (facts in, no file read).
"""
from __future__ import annotations

from typing import Any

from tests.token_bridge_fixtures import bridge_doc
from uxui_cli.tokens import (TokenSourceFacts, bridge_digest, load_token_bridge, resolve_scope_tokens,
                             token_bridge_errors)
from uxui_cli.verify import DeclarationFact, css_facts

SHARED_CSS = "packages/pkg-ui/src/styles/index.css"
WEB_CSS = "apps/web/src/index.css"
PRIMARY = {"--primary": "semantic.color.action.primary.bg"}
ROLES = {"semantic.color.action.primary.bg": "color"}
SCOPES = ("web", "admin", "pkg-ui")


def _bridge(**extra: Any) -> Any:
    return load_token_bridge(bridge_doc(PRIMARY, **extra), roles=ROLES, app_scopes=SCOPES, project_paths=())


def _source(rel: str, css: str, app_scope: str | None) -> TokenSourceFacts:
    facts = css_facts(css, rel).of_kinds(("custom_property",))
    return TokenSourceFacts(rel, app_scope, tuple(f for f in facts if isinstance(f, DeclarationFact)))


SOURCES = [_source(SHARED_CSS, ":root { --primary-700: 221 83% 33%; --primary: var(--primary-700); }", "pkg-ui")]


def test_shared_scope_file_is_left_out_without_a_scope_entry() -> None:
    bridge = _bridge(tokenSources=[SHARED_CSS])
    got = resolve_scope_tokens(bridge, SOURCES, "web").value("--primary")
    assert got.text is None and got.reason == "--primary is not defined"  # Story 7.2 AC 1 unchanged
    assert resolve_scope_tokens(bridge, SOURCES, "pkg-ui").value("--primary").text == "hsl(221 83% 33%)"


def test_scope_token_sources_bring_in_the_shared_package() -> None:
    bridge = _bridge(tokenSources=[SHARED_CSS], scopes=[{"name": "web", "mappings": {}, "tokenSources": [SHARED_CSS]}])
    got = resolve_scope_tokens(bridge, SOURCES, "web").value("--primary")
    assert (got.text, got.file) == ("hsl(221 83% 33%)", SHARED_CSS)
    # Only the App scope whose entry names it reads it: `admin` still leaves it out.
    assert resolve_scope_tokens(bridge, SOURCES, "admin").value("--primary").text is None


def test_own_scope_file_wins_over_the_shared_package() -> None:
    sources = [*SOURCES, _source(WEB_CSS, ":root { --primary: 142 76% 26%; }", "web")]
    bridge = _bridge(tokenSources=[WEB_CSS], scopes=[{"name": "web", "mappings": {}, "tokenSources": [SHARED_CSS]}])
    got = resolve_scope_tokens(bridge, sources, "web").value("--primary")
    assert (got.text, got.file) == ("hsl(142 76% 26%)", WEB_CSS)


def test_scope_entry_of_no_scope_file_is_read_by_that_scope_only() -> None:
    sources = [_source("packages/tokens/a.css", ":root { --primary: #000000; }", None)]
    bridge = _bridge(scopes=[{"name": "web", "mappings": {}, "tokenSources": ["packages/tokens/*.css"]}])
    assert resolve_scope_tokens(bridge, sources, "web").value("--primary").text == "#000000"
    assert resolve_scope_tokens(bridge, sources, "admin").value("--primary").text is None


def test_shared_package_undeclared_selectors_reach_the_reading_scope() -> None:
    sources = [_source(SHARED_CSS, ":root { --primary: #000; } .dark .print-surface { --primary: #fff; }", "pkg-ui")]
    bridge = _bridge(scopes=[{"name": "web", "mappings": {}, "tokenSources": [SHARED_CSS]}])
    undeclared = resolve_scope_tokens(bridge, sources, "web").undeclared
    assert [(u.selector, u.tokens) for u in undeclared] == [(".dark .print-surface", ("--primary",))]


def test_scope_token_source_must_be_css() -> None:
    doc = bridge_doc(PRIMARY, scopes=[{"name": "web", "mappings": {}, "tokenSources": ["packages/pkg-ui/theme.ts"]}])
    errors = token_bridge_errors(doc, roles=ROLES, app_scopes=SCOPES, project_paths=())
    assert [e["path"] for e in errors] == ["/scopes/0/tokenSources/0"]
    assert "must be a .css file" in errors[0]["message"]


def test_scope_token_sources_are_part_of_the_digest() -> None:
    plain = {**bridge_doc(PRIMARY, approved=False), "scopes": [{"name": "web", "mappings": {}}]}
    shared = {**plain, "scopes": [{"name": "web", "mappings": {}, "tokenSources": [SHARED_CSS]}]}
    assert bridge_digest(plain) != bridge_digest(shared)  # editing it after approval makes the approval stale
