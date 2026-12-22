"""Audit 2026-12-22, items 5 and 6: `!important` and `@layer` decide the value of a Consumer token, and selectors are
compared in one form (`uxui_cli/tokens/cascade.py`)."""
from __future__ import annotations

import pytest

from tests.test_tokens_resolve import _bridge, _source
from uxui_cli.tokens import ResolvedToken, resolve_scope_tokens

ROLE = "semantic.color.action.primary.bg"
BLACK, WHITE = "#000000", "#ffffff"
TOKEN = "--primary"
CSS_FILE = "tokens.css"


def _light(css: str) -> ResolvedToken:
    bridge = _bridge({TOKEN: ROLE}, tokenSources=[CSS_FILE])
    return resolve_scope_tokens(bridge, [_source(CSS_FILE, css, None)], "web").value(TOKEN)


@pytest.mark.parametrize(("css", "want"), [
    (":root { --primary: #000000 !important; } :root { --primary: #ffffff; }", BLACK),
    (":root { --primary: #000000; } @layer base { :root { --primary: #ffffff; } }", BLACK),
    ("@layer base { :root { --primary: #ffffff !important; } } :root { --primary: #000000 !important; }", WHITE),
    ("@layer a { :root { --primary: #000000; } } @layer b { :root { --primary: #000000; } }", BLACK),
    # Controls: source order, as before.
    (":root { --primary: #000000; } :root { --primary: #ffffff; }", WHITE),
    ("@layer base { :root { --primary: #000000; } :root { --primary: #ffffff; } }", WHITE),
    (":root { --primary: #000000; } @starting-style { :root { --primary: #ffffff; } }", BLACK),
])
def test_important_then_layer_then_order_decides(css: str, want: str) -> None:
    assert _light(css).text == want


@pytest.mark.parametrize("css", [
    "@layer a { :root { --primary: #000000; } } @layer b { :root { --primary: #ffffff; } }",
    "@layer { :root { --primary: #000000 !important; } } @layer { :root { --primary: #ffffff !important; } }",
])
def test_layers_in_an_unknown_order_are_unresolved_with_a_reason(css: str) -> None:
    value = _light(css)
    assert value.text is None and value.reason is not None and "layer" in value.reason


def test_a_fallback_does_not_stand_in_for_a_token_whose_winner_is_unknown() -> None:
    value = _light("@layer a { :root { --x: #000000; } } @layer b { :root { --x: #ffffff; } }"
                   ":root { --primary: var(--x, #123456); }")
    assert value.text is None and value.reason is not None and "layer" in value.reason


@pytest.mark.parametrize(("bridge_selector", "css_selector"), [
    ('[data-theme="dark"]', "[data-theme='dark']"),
    ("[data-theme='dark']", "[data-theme=dark]"),
    ("[data-theme=dark]", '[ data-theme = "dark" ]'),
    (":root > .dark", ":root>.dark"),
    (":is(.dark, .night)", ":is(.dark,.night)"),
    (".dark", ".dark/* night */"),
])
def test_one_selector_written_in_two_ways_is_one_theme(bridge_selector: str, css_selector: str) -> None:
    css = f":root {{ --primary: {BLACK}; }} {css_selector} {{ --primary: {WHITE}; }}"
    bridge = _bridge({TOKEN: ROLE}, tokenSources=[CSS_FILE], themes={"light": ":root", "dark": bridge_selector})
    values = resolve_scope_tokens(bridge, [_source(CSS_FILE, css, None)], "web")
    assert values.value(TOKEN, "dark").text == WHITE and values.value(TOKEN, "light").text == BLACK
    assert values.undeclared == ()


def test_density_condition_written_in_two_ways_is_one_condition() -> None:
    css = f":root {{ --primary: {BLACK}; }} @media (pointer:coarse) {{ :root {{ --primary: {WHITE}; }} }}"
    bridge = _bridge({TOKEN: ROLE}, tokenSources=[CSS_FILE], density={"touch": "@media (pointer: coarse)"})
    values = resolve_scope_tokens(bridge, [_source(CSS_FILE, css, None)], "web")
    assert values.value(TOKEN, density="touch").text == WHITE and values.undeclared == ()


@pytest.mark.parametrize("other", [".dark .panel", ".Dark", '[data-theme="Dark"]', ".dark.panel"])
def test_another_selector_is_still_undeclared(other: str) -> None:
    css = f":root {{ --primary: {BLACK}; }} {other} {{ --primary: {WHITE}; }}"
    bridge = _bridge({TOKEN: ROLE}, tokenSources=[CSS_FILE], themes={"light": ":root", "dark": ".dark"})
    values = resolve_scope_tokens(bridge, [_source(CSS_FILE, css, None)], "web")
    assert values.value(TOKEN, "dark").text == BLACK and [u.selector for u in values.undeclared] == [other]
