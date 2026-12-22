"""Audit 2026-12-22, items 1 and 2: custom property names keep their case, and CSS nesting is read with the selector a
nested rule stands for (`verify/adapters/css_nesting.py`)."""
from __future__ import annotations

import time
import tracemalloc
from pathlib import Path

import pytest

from tests.test_tokens_resolve import _bridge, _source
from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.tokens import resolve_scope_tokens
from uxui_cli.verify import DeclarationFact, SourceFacts, css_facts, jsx_facts

COLOR_ROLE = "semantic.color.action.primary.bg"
DEEP = 40  # past `MAX_NESTING_DEPTH`
FND = "FND-001"
CSS_FILE = "tokens.css"


def _decls(source: SourceFacts) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(f.property, f.value, f.context) for f in source.facts if isinstance(f, DeclarationFact)]


# --- item 1 ---------------------------------------------------------------------------------------------------

def test_custom_property_names_keep_their_case_and_others_do_not() -> None:
    names = [d[0] for d in _decls(css_facts(":root { --Brand: #fff; --brand: #000; COLOR: red; }", "a.css"))]
    assert names == ["--Brand", "--brand", "color"]


def test_two_tokens_that_differ_only_in_case_have_their_own_values() -> None:
    css = ":root { --brandFg: #000000; --brandfg: #ffffff; }"
    bridge = _bridge({"--brandFg": COLOR_ROLE}, tokenSources=[CSS_FILE])
    values = resolve_scope_tokens(bridge, [_source(CSS_FILE, css, None)], "web")
    assert values.value("--brandFg").text == "#000000"


# --- item 2 ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("css", "context"), [
    (".a { &:hover { color: red; } }", (".a:hover",)),
    (".a { .b { color: red; } }", (".a .b",)),
    (".a { > .b { color: red; } }", (".a > .b",)),
    (".a { .b & { color: red; } }", (".b .a",)),
    (".a { + & { color: red; } }", (".a + .a",)),
    (".a { @media (width < 48rem) { color: red; } }", ("@media (width < 48rem)", ".a")),
    (".a { @starting-style { color: red; } }", ("@starting-style", ".a")),
    (":root { &.dark { color: red; } }", (":root.dark",)),
])
def test_a_nested_rule_has_the_selector_it_stands_for(css: str, context: tuple[str, ...]) -> None:
    source = css_facts(css, "a.css")
    assert _decls(source) == [("color", "red", context)] and not source.diagnostics


def test_declarations_after_a_nested_rule_belong_to_the_outer_rule() -> None:
    source = css_facts(".a { color: red; &:hover { color: blue; } margin: 13px; }", "a.css")
    assert _decls(source) == [("color", "red", (".a",)), ("color", "blue", (".a:hover",)), ("margin", "13px", (".a",))]


def test_nested_theme_block_gives_the_theme_value() -> None:
    css = ":root { --primary: #000000; &.dark { --primary: #ffffff; } }"
    bridge = _bridge({"--primary": COLOR_ROLE}, tokenSources=[CSS_FILE],
                     themes={"light": ":root", "dark": ":root.dark"})
    values = resolve_scope_tokens(bridge, [_source(CSS_FILE, css, None)], "web")
    assert (values.value("--primary", "light").text, values.value("--primary", "dark").text) == ("#000000", "#ffffff")


def test_nested_raw_values_are_issues_and_valid_nesting_is_no_syntax_issue(enterprise: Path,  # noqa: F811
                                                                      tmp_path: Path) -> None:
    css = ".a { &:hover { color: #123456; }\n  .b { padding: 13px; }\n  margin: 17px; }\n"
    env, code = _verify(_project(enterprise, tmp_path, {"src/x.css": css}))
    found = [(i["ruleId"], i["line"], i["literal"]) for i in env["issues"] if i["file"] == "src/x.css"]
    assert sorted(found) == [(FND, 1, "#123456"), (FND, 2, "13px"), (FND, 3, "17px")] and code == 1


def test_nesting_too_deep_to_read_is_a_diagnostic_not_silence() -> None:
    source = css_facts(".a {" * DEEP + "color: #123456;" + "}" * DEEP, "a.css")
    assert len(source.diagnostics) == 1 and _decls(source) == []


def test_nested_rule_of_a_css_in_js_template_is_not_the_templates_own() -> None:
    code = "const A = styled.div`color: #111111; &:hover { color: #222222; }`;\n"
    contexts = {d[1]: d[2] for d in _decls(jsx_facts(code, "a.tsx"))}
    assert contexts["#111111"] != contexts["#222222"]


@pytest.mark.parametrize("css", [".a { color: red; margin 13px; }", ".a { : red; }"])
def test_a_declaration_error_without_nesting_stays_one_parse_error(css: str) -> None:
    assert len(css_facts(css, "a.css").diagnostics) == 1


def test_many_parent_marks_of_a_long_parent_are_not_multiplied_out() -> None:
    parent, marks = "." + "a" * 3000, 10_000  # 30 MB of selector text if it were written out
    tracemalloc.start()
    try:
        source = css_facts(parent + "{" + "&" * marks + "{color:#123456}}", "a.css")
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert [d[1] for d in _decls(source)] == ["#123456"]
    assert peak < len(parent) * marks


def test_empty_members_of_selector_lists_are_not_multiplied_out() -> None:
    commas = 1500  # 2.25 million empty selectors if every pair were written out
    tracemalloc.start()
    try:
        source = css_facts("," * commas + "{" + "," * commas + "{color:#123456}}", "a.css")
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert [d[1] for d in _decls(source)] == ["#123456"]
    assert peak < commas * commas


def test_many_rules_in_a_long_selector_list_take_linear_time() -> None:
    rules, bound = 20_000, 6.0  # CPU seconds: a fraction of one when linear, far more when each rule walks the list
    start = time.process_time()
    source = css_facts("a," * rules + "b{" + "&{color:red}" * rules + "}", "a.css")
    assert time.process_time() - start < bound
    assert len(_decls(source)) == rules
