"""Story 7.2 (FR-51; AD-1, AD-10, AD-14; audit TR-06, TR-07): `tokens` resolves Consumer token values per App scope,
theme and density from `custom_property` facts and the Token bridge, without reading a file.

- AC 1: App scope layering (`web`, `customer`, another App scope's file left out, later `tokenSources` entry wins).
- AC 2: bare HSL channels, `hsl()`, hex, `oklch()` give a determined sRGB color.
- AC 3: themes `:root` / `.dark`; the undeclared selectors (`.dark .print-surface`, then `.dark` without the theme).
- AC 4: nested `var()` with fallback; a cycle and an undefined token are unresolved with a reason, never raised.
- Follow-up (security review): memoized substitution (values and path-independent failures); fan-out over
  `MAX_RESOLVED_LENGTH`, chains deeper than `MAX_VAR_DEPTH` and lookups past `MAX_RESOLVE_STEPS` are unresolved with
  a reason (no exponential time, no RecursionError).
- AC 5: density `@media (pointer: coarse)`.
- AD-14: the resolver modules import nothing that reads files.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import pytest

from tests.token_bridge_fixtures import bridge_doc
from uxui_cli.tokens import (DEFAULT_DENSITY, MAX_RESOLVE_STEPS, MAX_RESOLVED_LENGTH, MAX_VAR_DEPTH, Rgba,
                             TokenSourceFacts,
                             load_token_bridge, parse_color, resolve_scope_tokens)
from uxui_cli.verify import DeclarationFact, css_facts

CUSTOM_PROPERTY = "custom_property"  # the fact kind `tokens` reads (AD-10)

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_CSS = "packages/ui/src/styles/index.css"
CUSTOMER_CSS = "apps/customer/src/index.css"
ROLES = {"semantic.color.action.primary.bg": "color", "semantic.color.bg.page": "color",
         "semantic.color.text.primary": "color", "semantic.radius.control": "dimension",
         "semantic.color.border.divider": "color"}
SCOPES = ("web", "customer", "admin")


def _bridge(mappings: dict[str, Any], **extra: Any) -> Any:
    doc = bridge_doc(mappings, **extra)
    return load_token_bridge(doc, roles=ROLES, app_scopes=SCOPES, project_paths=())


def _source(rel: str, css: str, app_scope: str | None) -> TokenSourceFacts:
    facts = css_facts(css, rel).of_kinds((CUSTOM_PROPERTY,))
    return TokenSourceFacts(rel, app_scope, tuple(f for f in facts if isinstance(f, DeclarationFact)))


def _layered() -> list[TokenSourceFacts]:
    return [_source(PACKAGE_CSS, ":root { --primary-700: 221 83% 33%; --primary: var(--primary-700); }", None),
            _source(CUSTOMER_CSS, ":root { --primary: 142 76% 26%; }", "customer"),
            _source("apps/admin/src/index.css", ":root { --primary: #ff0000; }", "admin")]


def test_story_7_2_app_scope_layering() -> None:
    bridge = _bridge({"--primary": "semantic.color.action.primary.bg"},
                     tokenSources=[PACKAGE_CSS, "apps/*/src/index.css"])
    assert resolve_scope_tokens(bridge, _layered(), "web").value("--primary").text == "hsl(221 83% 33%)"
    customer = resolve_scope_tokens(bridge, _layered(), "customer").value("--primary")
    assert (customer.text, customer.file) == ("hsl(142 76% 26%)", CUSTOMER_CSS)


def test_story_7_2_later_token_source_wins_within_one_layer() -> None:
    sources = [_source("a/tokens.css", ":root { --primary: #000000; }", None),
               _source("b/tokens.css", ":root { --primary: #ffffff; }", None)]
    later = _bridge({"--primary": "semantic.color.action.primary.bg"}, tokenSources=["b/tokens.css", "a/tokens.css"])
    assert resolve_scope_tokens(later, sources, "web").value("--primary").text == "#000000"
    earlier = _bridge({"--primary": "semantic.color.action.primary.bg"}, tokenSources=["a/tokens.css", "b/tokens.css"])
    assert resolve_scope_tokens(earlier, sources, "web").value("--primary").text == "#ffffff"


@pytest.mark.parametrize(("text", "want"), [
    ("210 40% 98%", Rgba(0.972, 0.98, 0.988, 1.0)),
    ("hsl(210 40% 98%)", Rgba(0.972, 0.98, 0.988, 1.0)),
    ("#0f172a", Rgba(0.058824, 0.090196, 0.164706, 1.0)),
    ("oklch(0.6 0.2 250)", Rgba(0.0, 0.505895, 0.94374, 1.0)),
])
def test_story_7_2_four_value_forms_give_one_srgb_color(text: str, want: Rgba) -> None:
    assert parse_color(text) == want


THEMED = """
:root { --background: 0 0% 100%; --foreground: 222 47% 11%; --muted: 210 40% 96%; }
.dark { --background: 222 47% 11%; }
.dark .print-surface { --background: 0 0% 100%; --foreground: 0 0% 0%; --not-mapped: 1px; }
"""


def _themed(themes: dict[str, str]) -> Any:
    bridge = _bridge({"--background": "semantic.color.bg.page", "--foreground": "semantic.color.text.primary"},
                     tokenSources=["src/tokens.css"], themes=themes)
    return resolve_scope_tokens(bridge, [_source("src/tokens.css", THEMED, "web")], "web")


def test_story_7_2_themes_take_their_selector_else_root() -> None:
    tokens = _themed({"light": ":root", "dark": ".dark"})
    assert tokens.value("--background", "light").text == "hsl(0 0% 100%)"
    assert tokens.value("--background", "dark").text == "hsl(222 47% 11%)"
    assert tokens.value("--foreground", "dark").text == "hsl(222 47% 11%)"  # not redefined in `.dark`: `:root`


def test_story_7_2_undeclared_selectors_redefining_mapped_tokens() -> None:
    listed = [(u.selector, u.tokens) for u in _themed({"light": ":root", "dark": ".dark"}).undeclared]
    assert listed == [(".dark .print-surface", ("--background", "--foreground"))]
    without_dark = [(u.selector, u.tokens) for u in _themed({"light": ":root"}).undeclared]
    assert without_dark == [(".dark", ("--background",)), (".dark .print-surface", ("--background", "--foreground"))]


CHAINS = """
:root { --c: #112233; --a: var(--missing-1, var(--b, var(--c))); --x: var(--y); --y: var(--x); --z: var(--nowhere); }
"""


def test_story_7_2_var_chains_cycles_and_undefined_tokens() -> None:
    bridge = _bridge({"--a": "semantic.color.bg.page"}, tokenSources=["t.css"])
    tokens = resolve_scope_tokens(bridge, [_source("t.css", CHAINS, None)], "web")
    assert tokens.value("--a").text == "#112233"
    cycle, missing = tokens.value("--x"), tokens.value("--z")
    assert cycle.text is None and cycle.reason == "var() cycle: --x -> --y -> --x"
    assert missing.text is None and missing.reason == "--nowhere is not defined"
    assert tokens.value("--never").reason == "--never is not defined"


def _one(css: str, name: str) -> Any:
    bridge = _bridge({name: "semantic.color.bg.page"}, tokenSources=["t.css"])
    return resolve_scope_tokens(bridge, [_source("t.css", css, None)], "web").value(name)


def test_story_7_2_followup_fan_out_stops_at_the_length_cap() -> None:
    # `--v0: #fff`, `--vN: var(--vN-1) var(--vN-1)`: 2**N copies of `#fff` without a cap (4 MiB at N = 20, within
    # `MAX_VAR_DEPTH`); memo and the length cap end it at once.
    levels = MAX_VAR_DEPTH - 12
    css = ":root { --v0: #fff; " + " ".join(f"--v{i}: var(--v{i - 1}) var(--v{i - 1});" for i in range(1, levels + 1))
    top = _one(css + " }", f"--v{levels}")
    assert top.text is None and str(MAX_RESOLVED_LENGTH) in (top.reason or "")


def test_story_7_2_followup_chain_deeper_than_the_cap_is_unresolved() -> None:
    depth = MAX_VAR_DEPTH * 4
    css = ":root { --c0: #fff; " + " ".join(f"--c{i}: var(--c{i - 1});" for i in range(1, depth + 1)) + " }"
    deep, shallow = _one(css, f"--c{depth}"), _one(css, f"--c{MAX_VAR_DEPTH // 2}")
    assert deep.text is None and str(MAX_VAR_DEPTH) in (deep.reason or "")
    assert shallow.text == "#fff"


FAILING_LEVELS = MAX_VAR_DEPTH // 2 - 1  # each level nests one fallback: 2 depth steps per level


def _failing_fallbacks(bottom: str) -> str:
    # `--fN: var(--fN-1, var(--fN-1))`: every name fails, so each level tries its lower level twice (2**N lookups).
    levels = " ".join(f"--f{i}: var(--f{i - 1}, var(--f{i - 1}));" for i in range(1, FAILING_LEVELS + 1))
    return ":root { " + bottom + levels + " }"


def test_story_7_2_followup_failing_fallbacks_are_memoized() -> None:
    top = _one(_failing_fallbacks(""), f"--f{FAILING_LEVELS}")  # `--f0` undefined: a memoized failure
    assert top.text is None and top.reason == "--f0 is not defined"


def test_story_7_2_followup_path_dependent_failures_stop_at_the_step_budget() -> None:
    # `--f0: var(--fN)` makes every level a cycle (path-dependent, not memoized): the budget ends the lookup.
    top = _one(_failing_fallbacks(f"--f0: var(--f{FAILING_LEVELS}); "), f"--f{FAILING_LEVELS}")
    assert top.text is None and str(MAX_RESOLVE_STEPS) in (top.reason or "")
    assert 2 ** FAILING_LEVELS > MAX_RESOLVE_STEPS  # without the budget the lookup would take longer


def test_story_7_2_followup_cycle_still_detected_and_memo_keeps_results() -> None:
    assert _one(":root { --x: var(--y); --y: var(--x); }", "--x").reason == "var() cycle: --x -> --y -> --x"
    assert _one(":root { --b: #123456; --a: var(--b) var(--b); }", "--a").text == "#123456 #123456"


DENSE = ":root { --row-height: 40px; --gap: 8px; } @media (pointer: coarse) { :root { --row-height: 48px; } }"


def test_story_7_2_density_takes_its_media_block_else_default() -> None:
    bridge = _bridge({"--row-height": "semantic.radius.control"}, tokenSources=["t.css"],
                     density={"coarse": "@media (pointer: coarse)"})
    tokens = resolve_scope_tokens(bridge, [_source("t.css", DENSE, None)], "web")
    assert tokens.value("--row-height", density=DEFAULT_DENSITY).text == "40px"
    assert tokens.value("--row-height", density="coarse").text == "48px"
    assert tokens.value("--gap", density="coarse").text == "8px"
    assert tokens.undeclared == ()


@pytest.mark.parametrize("module", ["consumer_values.py", "color_value.py", "bridge_types.py"])
def test_story_7_2_resolver_reads_no_file(module: str) -> None:
    tree = ast.parse((ROOT / "uxui_cli" / "tokens" / module).read_text(encoding="utf-8"))
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not imported & {"pathlib", "io", "os", "glob", "shutil"}
    assert not any(isinstance(n, ast.Name) and n.id == "open" for n in ast.walk(tree))


# --- Audit 2026-12-22, item 21: bare channels are substituted as written and wrapped only as a token's own value -----

@pytest.mark.parametrize(("css", "text", "color"), [
    ("--raw: 0 0% 100%; --bg: hsl(var(--raw));", "hsl(0 0% 100%)", Rgba(1.0, 1.0, 1.0, 1.0)),
    ("--raw: 0 0% 100%; --bg: hsl(var(--raw) / 0.5);", "hsl(0 0% 100% / 0.5)", Rgba(1.0, 1.0, 1.0, 0.5)),
    ("--raw: 0 0% 100% / 0.5; --bg: hsl(var(--raw));", "hsl(0 0% 100% / 0.5)", Rgba(1.0, 1.0, 1.0, 0.5)),
    ("--raw: 0 0% 100%; --mid: var(--raw); --bg: hsl(var(--mid));", "hsl(0 0% 100%)", Rgba(1.0, 1.0, 1.0, 1.0)),
    ("--raw: 0 0% 100%; --bg: hsl(var(--none, var(--raw)));", "hsl(0 0% 100%)", Rgba(1.0, 1.0, 1.0, 1.0)),
    ("--raw: 0 0%  100%; --bg: var(--raw);", "hsl(0 0% 100%)", Rgba(1.0, 1.0, 1.0, 1.0)),
    ("--raw: 255 255 255; --bg: rgb(var(--raw));", "rgb(255 255 255)", Rgba(1.0, 1.0, 1.0, 1.0)),
])
def test_bare_hsl_channels_are_wrapped_once(css: str, text: str, color: Rgba) -> None:
    top = _one(f":root {{ {css} }}", "--bg")
    assert (top.text, top.color) == (text, color)


def test_the_channels_token_keeps_its_own_color_after_another_token_used_it() -> None:
    bridge = _bridge({"--bg": "semantic.color.bg.page"}, tokenSources=["t.css"])
    css = ":root { --bg: hsl(var(--raw)); --raw: 210 40% 98%; }"
    tokens = resolve_scope_tokens(bridge, [_source("t.css", css, None)], "web")
    assert [tokens.value(n).text for n in ("--bg", "--raw")] == ["hsl(210 40% 98%)"] * 2
