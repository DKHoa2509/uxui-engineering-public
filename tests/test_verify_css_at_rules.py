"""Story 6.6 (FR-23; AD-10, AD-11, AD-25; audit CT-10, TR-05): modern CSS at-rules and media query widths.

Fixtures: the staged Reference consumer `enterprise` (clean: `PASS`) with the AC's CSS added (helpers of Story 6.3).
- AC 1: `@import "tailwindcss"`, `@theme`, `@utility`, `@apply`, `@property`, `@scope` give no syntax Issue; each is an
  `at_rule` fact and each `@theme` variable a `custom_property` fact.
- AC 2: `rem`/`em` in a media query are converted to px at the 16px initial font size and compared with the breakpoint
  tokens; `47.99rem` gives `FND-001` with line and column.
- AC 3: `(min-width: 48rem)`, `(min-width: 768px)`, `(width < 48rem)` give no Issue (range form read like `min-`/`max-`).
- AC 4: both Reference consumers use `(width < 48rem)` and verify `PASS`.
- AC 5: a real syntax error (unclosed bracket) stays rejected (negative regression case `V-04`).
- Track rule (never weaken `PASS`): what the adapter cannot analyze is counted, never accepted as checked: an unread
  media width or Tailwind theme function is `CLASS_EXPRESSION_UNANALYZED`, an unresolved `@apply` class
  `TAILWIND_CLASS_UNRESOLVED`; an at-rule nobody knows makes the file partly checked (alpha.13).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.test_verify_jsx_run import CLASS_EXPRESSION_UNANALYZED, EXIT_OK, _partial, _project, _verify
from tests.test_verify_jsx_run import enterprise  # noqa: F401  (module fixture)
from tests.regression import build_fixtures
from uxui_cli.tokens import get_base
from uxui_cli.verify import (INITIAL_FONT_SIZE_PX, AtRuleFact, breakpoint_px, css_facts, css_issues, css_sweep,
                             media_widths)

ROOT = Path(__file__).resolve().parents[1]
RAW_RULE = "FND-001"
CSS_CHECK = "css-design-values"
CLASS_CONTRAST = "class-contrast"  # Story 7.3b: reads `class_token` facts too
UNSUPPORTED = "Unsupported at-rule in CSS adapter; @import must be a local HTML link"  # an `@import` that is not read
UNSUPPORTED_OTHER = "Unsupported at-rule @{} in CSS adapter; its content was not checked"
BREAKPOINT_MESSAGE = "Media query width is not a breakpoint token (primitive.breakpoint.*)"
TAILWIND_CLASS_UNRESOLVED = "TAILWIND_CLASS_UNRESOLVED"
AC1_CSS = ('@import "tailwindcss";\n'
           "@theme { --color-primary: oklch(0.6 0.2 250); }\n"
           "@utility tab-4 { tab-size: 4; }\n"
           ".card { @apply p-4; }\n"
           "@property --x { syntax: '<length>'; inherits: false; initial-value: 0px; }\n"
           "@scope (.card) { img { opacity: 1; } }\n")
AC1_AT_RULES = ["import", "theme", "utility", "apply", "property", "scope"]
AC2_CSS = ".a { opacity: 1; }\n@media (max-width: 47.99rem) { .a { opacity: 0; } }\n"
AC3_CSS = ("@media (min-width: 48rem) { .a { opacity: 1; } }\n"
           "@media (min-width: 768px) { .a { opacity: 1; } }\n"
           "@media (width < 48rem) { .a { opacity: 1; } }\n")
BREAKPOINTS = breakpoint_px(get_base(ROOT / "tokens")[1])


def _syntax_issues(issues: list[dict]) -> list[dict]:
    return [i for i in issues if i["property"] == "parse" or i["message"].startswith("Unsupported at-rule")]


# --- AC 1 -----------------------------------------------------------------------------------------------------------

def test_story_6_6_ac1_modern_at_rules_are_facts_without_syntax_issue() -> None:
    source = css_facts(AC1_CSS, "src/modern.css")
    at_rules = [f for f in source.facts if isinstance(f, AtRuleFact)]
    assert [(f.name, f.supported) for f in at_rules] == [(n, True) for n in AC1_AT_RULES]
    assert [(f.property, f.value) for f in source.facts if f.kind == "custom_property"] == [
        ("--color-primary", "oklch(0.6 0.2 250)")]
    assert not source.diagnostics_of("parse-error")
    assert _syntax_issues(css_issues(AC1_CSS, set(), "src/modern.css", BREAKPOINTS)) == []


def test_story_6_6_ac1_verify_gives_no_syntax_issue_and_theme_literal_is_raw(
        enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _code = _verify(_project(enterprise, tmp_path, {"src/modern.css": AC1_CSS}))
    assert _syntax_issues(env["issues"]) == []
    # PRD FR-23: a literal theme value is raw; Story 6.7: `@apply p-4` reads the v4 default spacing (raw, FND-001).
    assert [(i["line"], i["message"]) for i in env["issues"]] == [
        (2, "Raw color function; use approved token or exception"),
        (4, "Raw design length; token or reviewed structural exception required")]
    assert env["unresolvedTailwindClasses"] == []
    assert env["status"] == "FAIL"


def test_story_6_6_ac1_theme_namespace_reset_is_a_custom_property() -> None:
    source = css_facts("@theme { --color-*: initial; --*: initial; }\n", "t.css")
    assert [f.snippet for f in source.facts if f.kind == "custom_property"] == ["--color-*: initial", "--*: initial"]
    assert source.diagnostics == ()


# --- AC 2 / AC 3 ------------------------------------------------------------------------------------------------------

def test_story_6_6_ac2_rem_em_converted_at_16px_and_breakpoint_tokens_read() -> None:
    assert INITIAL_FONT_SIZE_PX == 16
    assert BREAKPOINTS == {640.0, 768.0, 1024.0, 1280.0, 1440.0}
    widths = media_widths(css_facts("@media (max-width: 47.99rem) and (min-width: 40em) {}", "m.css").facts[0]
                          .prelude_tokens)
    assert [(w.raw, w.px) for w in widths] == [("47.99rem", pytest.approx(767.84)), ("40em", 640.0)]


def test_story_6_6_ac2_off_token_media_width_is_fnd_001_with_line_and_column(
        enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/narrow.css": AC2_CSS}))
    assert (env["status"], code) == ("FAIL", 1)
    assert [(i["file"], i["line"], i["column"], i["ruleId"], i["checkId"], i["value"], i["message"])
            for i in env["issues"]] == [("src/narrow.css", 2, 20, RAW_RULE, CSS_CHECK, "47.99rem", BREAKPOINT_MESSAGE)]
    assert env["issues"][0]["snippet"] == "@media (max-width: 47.99rem)"


def test_story_6_6_ac3_token_widths_and_range_syntax_give_no_issue(
        enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/wide.css": AC3_CSS}))
    assert (env["status"], code, env["issues"]) == ("PASS", EXIT_OK, [])


@pytest.mark.parametrize("query", ["(40rem <= width < 64rem)", "(1024px > width)", "screen and (not (width >= 90em))",
                                   "(min-width: 0)", "(prefers-reduced-motion: reduce)"])
def test_story_6_6_ac3_range_bounds_read_like_min_max(query: str) -> None:
    assert css_issues(f"@media {query} {{ .a {{ opacity: 1; }} }}\n", set(), "r.css", BREAKPOINTS) == []


# --- AC 4 -------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("consumer", ["enterprise", "marketing"])
def test_story_6_6_ac4_reference_consumers_use_range_syntax_and_pass(
        tmp_path_factory: pytest.TempPathFactory, consumer: str) -> None:
    css = (ROOT / "consumers" / consumer / "src" / "app.css").read_text(encoding="utf-8")
    assert "@media (width < 48rem)" in css and "47.99rem" not in css
    fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("s66"))[1]
    env, code = _verify(fixtures / consumer)
    assert (env["status"], code, env["issues"], env["partialFiles"]) == ("PASS", EXIT_OK, [], [])


# --- AC 5 -------------------------------------------------------------------------------------------------------------

def test_story_6_6_ac5_unclosed_bracket_still_rejected() -> None:
    issues = css_issues(".x ( color: red; }\n.y { opacity: 1; }\n", set(), "b.css", BREAKPOINTS)
    assert [i["property"] for i in issues] == ["parse"]
    cases = json.loads((ROOT / "tools" / "regression-cases.json").read_text(encoding="utf-8"))["suites"]["negative"]
    assert {"id": "V-04", "name": "unclosed bracket rejected", "needsBrowser": False} in cases["cases"]


# --- Never weaken PASS ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("css", ["@media (min-width: calc(40rem + 1px)) { .a { opacity: 1; } }\n",
                                 "@media (--narrow) { .a { opacity: 1; } }\n",
                                 "@media (max-width: 50vw) { .a { opacity: 1; } }\n",
                                 ".a { margin: --spacing(4); }\n",
                                 ".a { padding: theme(spacing.4); }\n"])
def test_story_6_6_unanalyzable_media_width_or_theme_function_is_partial_not_pass(
        enterprise: Path, tmp_path: Path, css: str) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/x.css": css}))
    assert (env["status"], code, env["issues"]) == ("PARTIAL", EXIT_OK, [])
    assert (_partial(env)["src/x.css"]["reasonCode"], env["unanalyzedClassExpressions"]) == (
        CLASS_EXPRESSION_UNANALYZED, 1)


def test_story_6_6_unresolved_apply_class_makes_the_check_not_run_for_the_file(
        enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/x.css": ".a { @apply bg-primary; }\n"}))
    assert (env["status"], code, env["issues"]) == ("PARTIAL", EXIT_OK, [])
    assert env["unresolvedTailwindClasses"] == [{"file": "src/x.css", "checkIds": [CSS_CHECK, CLASS_CONTRAST],
                                                 "reasonCode": TAILWIND_CLASS_UNRESOLVED, "classes": ["bg-primary"]}]


def test_story_6_6_resolved_apply_class_is_checked_like_class_name() -> None:
    issues = css_issues(".a { @apply bg-[#123456] p-[13px]; }\n", set(), "a.css", BREAKPOINTS)
    assert [(i["line"], i["column"], i["snippet"], i["message"]) for i in issues] == [
        (1, 13, "bg-[#123456]", "Raw color literal"),
        (1, 26, "p-[13px]", "Raw design length; token or reviewed structural exception required")]


@pytest.mark.parametrize("css", ['@import url(https://cdn.example.com/x.css);\n', '@import "data:text/css,a{}";\n',
                                 "@import \"x.css\" { }\n"])
def test_story_6_6_at_rule_not_read_keeps_the_alpha1_issue(css: str) -> None:
    assert [i["message"] for i in css_issues(css, set(), "u.css", BREAKPOINTS)] == [UNSUPPORTED]


# --- Audit 2026-12-22, items 20 and 29 --------------------------------------------------------------------------------

@pytest.mark.parametrize(("css", "name"), [("@top-center { opacity: 1; }\n", "top-center"),
                                           (".a { @top-center { opacity: 1; } }\n", "top-center"),
                                           ('@charset "utf-8" { }\n', "charset")])
def test_an_unsupported_at_rule_is_named_and_not_called_an_import(css: str, name: str) -> None:
    assert [i["message"] for i in css_issues(css, set(), "u.css", BREAKPOINTS)] == [UNSUPPORTED_OTHER.format(name)]


@pytest.mark.parametrize("css", ['@charset "utf-8";\n', "@namespace svg url(http://www.w3.org/2000/svg);\n",
                                 "@view-transition { navigation: auto; }\n",
                                 '@counter-style tick { system: cyclic; symbols: "x"; suffix: " "; }\n',
                                 "@position-try --below { position-area: bottom; }\n",
                                 "@custom-variant dark (&:is(.dark *));\n", '@plugin "x";\n', '@source "../a";\n',
                                 '@source not inline("p-4");\n', '@reference "./a.css";\n', "@slot;\n",
                                 "@custom-selector :--h h1, h2;\n", "@custom-media --phone (width < 48rem);\n",
                                 "@font-feature-values Font One { @styleset { a: 1; } }\n",
                                 "@variant dark { .a { opacity: 1; } }\n", "@screen md { .a { opacity: 1; } }\n",
                                 "@page { size: A4; @top-center { content: \"x\"; } }\n",
                                 "@page :first { @bottom-right-corner { content: none; } }\n"])
def test_standard_at_rules_give_no_issue(css: str) -> None:
    source = css_facts(css, "s.css")
    assert all(f.supported for f in source.facts if isinstance(f, AtRuleFact)) and source.diagnostics == ()
    assert css_issues(css, set(), "s.css", BREAKPOINTS) == []


@pytest.mark.parametrize("css", ["@position-try --b { width: 13px; }\n", "@page { @top-center { width: 13px; } }\n",
                                 "@variant dark { .a { width: 13px; } }\n", '@plugin "x" { --a: 13px; }\n',
                                 "@screen md { .a { width: 13px; } }\n", "@custom-variant x { .a { width: 13px; } }\n"])
def test_the_blocks_of_these_at_rules_are_checked(css: str) -> None:
    assert [i["message"] for i in css_issues(css, set(), "s.css", BREAKPOINTS)] == [
        "Raw design length; token or reviewed structural exception required"]


@pytest.mark.parametrize(("css", "said"), [
    ("@tokens x;\n", "At-rule @tokens is not known"), ("@mixin a { .b { color: #f00; } }\n", "At-rule @mixin is not known"),
    ('@source inline("bg-red-500");\n', "@source inline()")])
def test_an_at_rule_nobody_knows_is_counted_and_no_issue(css: str, said: str) -> None:
    assert css_issues(css, set(), "s.css", BREAKPOINTS) == []
    assert [said in d.message for d in css_facts(css, "s.css").diagnostics] == [True]


def test_a_theme_namespace_reset_is_no_parse_error_of_the_sweep(
        enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    reset = "@theme { --color-*: initial; --*: initial; }\n"
    assert css_sweep(reset, ".css", frozenset()).recovered is False
    env, code = _verify(_project(enterprise, tmp_path, {"src/theme.css": reset}))
    assert (env["status"], code, env["reasonCodes"], env["partialFiles"]) == ("PASS", EXIT_OK, [], [])


def test_the_sweep_still_reads_and_recovers_a_theme_block() -> None:
    swept = css_sweep("@theme { --color-*: initial; --color-a: #ff0000; }\n", ".css", frozenset())
    assert [(h.column, h.literal) for h in swept.hits] == [(41, "#ff0000")] and not swept.recovered
    assert css_sweep("@theme { --color-a initial; }\n", ".css", frozenset()).recovered
    assert css_sweep(".a { --color-*: initial; }\n", ".css", frozenset()).recovered  # only `@theme` has resets
