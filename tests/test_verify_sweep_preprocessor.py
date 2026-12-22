"""Audit 2026-12-22 item 10 (FND-001): the sweep reads SCSS/Less statement by statement: maps, values over several
lines, one-line rules and several declarations on a line. Selectors, comments and strings give no hit, a value it
cannot read is `unanalyzed`, text whose brackets or quotes do not close is `recovered`, and time stays linear."""
from __future__ import annotations

import time

import pytest

from uxui_cli.verify import SWEEP_MAX_LINE_CHARS, css_sweep, markup_sweep

NO_STRUCTURAL: frozenset[tuple[float, str]] = frozenset()
TIME_BOUND_SECONDS = 4.0  # CPU time (a busy machine does not count): linear work takes a fraction of a second
LINES = 5


def _hits(text: str, suffix: str = ".scss") -> list[tuple[int, int, str, str]]:
    swept = css_sweep(text, suffix, NO_STRUCTURAL)
    assert not swept.recovered and not swept.unanalyzed, text
    return [(h.line, h.column, h.literal, h.prop) for h in swept.hits]


@pytest.mark.parametrize("text, expected", [
    ("$p: (primary: #ff0000,\n  danger: #00ff00,\n);\n", [(1, 15, "#ff0000", "$p"), (2, 11, "#00ff00", "$p")]),
    ("$p: (\n  red: #ff0000,\n  a: (b: 13px)\n) !default;\n", [(2, 8, "#ff0000", "$p"), (3, 10, "13px", "$p")]),
    ("$t: map.merge($t, (blue: #0000ff));\n", [(1, 26, "#0000ff", "$t")]),
    (".a { color: #ff0000; }\n", [(1, 13, "#ff0000", "color")]),
    (".a { color: #ff0000 }\n", [(1, 13, "#ff0000", "color")]),
    (".a{color:red;padding:13px}.b{margin:7px}\n",
     [(1, 10, "red", "color"), (1, 22, "13px", "padding"), (1, 37, "7px", "margin")]),
    (".a {\n  box-shadow:\n    0 0 13px #ff0000,\n    0 0 rgba(1, 2, 3, .5);\n}\n",
     [(3, 9, "13px", "box-shadow"), (3, 14, "#ff0000", "box-shadow"), (4, 9, "rgba(1 , 2 , 3 , 0.5)", "box-shadow")]),
    (".a { &:hover { color: #f00 } }\n", [(1, 23, "#f00", "color")]),
    ("@media (min-width: 700px) { .a { color: #f00 } }\n", [(1, 41, "#f00", "color")]),
    ("@include x($a: #f00);\n", [(1, 16, "#f00", "")]),
    (".a { @include ns.x(\n  $a: #f00,\n  $b: 13px\n); }\n", [(2, 7, "#f00", ""), (3, 7, "13px", "")]),
    ('@use "lib" with (\n  $brand: #f00\n);\n', [(2, 11, "#f00", "$brand")]),
    ("@mixin m($c: #f00) { color: $c; }\n", [(1, 14, "#f00", "$c")]),
    ("$x: 1px;\r\n$y: #f00;\r\n", [(1, 5, "1px", "$x"), (2, 5, "#f00", "$y")]),
    ("$é: 1;\n.a { /* đỏ */ color: #f00; }\n", [(2, 22, "#f00", "color")]),
])
def test_scss_values_are_read_wherever_they_stand(text: str, expected: list[tuple[int, int, str, str]]) -> None:
    assert _hits(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("@c: #f00;\n.a { .m(#0f0; 13px); }\n", [(1, 5, "#f00", "@c"), (2, 9, "#0f0", ""), (2, 15, "13px", "")]),
    (".m(@c: #f00; @d: 13px) { color: @c; }\n", [(1, 8, "#f00", "@c"), (1, 18, "13px", "@d")]),
    ("@r: { color: #f00 };\n", [(1, 14, "#f00", "color")]),
    ("each(@l, { color: #f00; });\n", [(1, 19, "#f00", "color")]),
    (".a { width: ~\"calc(100% - 13px)\"; }\n", []),
])
def test_less_forms(text: str, expected: list[tuple[int, int, str, str]]) -> None:
    assert _hits(text, ".less") == expected


@pytest.mark.parametrize("text", [
    "a:hover { }\n", ".a:hover,\n.b:focus,\na:red {\n}\n", "li:not(.red):hover, a:nth-child(2) { }\n",
    "// color: #f00;\n", ".a { // color: #f00; }\n}\n", "/* .a { color: #f00;\n } */\n", ".a { color: $x; // #f00\n}\n",
    '$s: "color: #f00; } { /*";\n', "$s: 'it\\'s #f00';\n", "$red: $b;\n$p: (red: $x, blue: $y);\n",
    ".a { background: url(//x.test/a;b.png#fff); }\n", '@import "a#fff";\n', "@if $c == #f00 { }\n",
    ".a { @extend .red; }\n", "@include up($from: 768px) { }\n", "@media (min-width: 13px) and (max-width: 99px) { }\n",
    ".a-#{$b}:hover, .#{$c} { }\n", "$c: red($x);\n",
])
def test_text_that_holds_no_raw_value_gives_nothing(text: str) -> None:
    assert _hits(text) == []


def test_interpolation_is_unanalyzed_and_hides_no_other_value() -> None:
    swept = css_sweep("$p: (a: #ff0000, b: #{$x}, c: #00ff00);\n.a { width: #{f(\"}\")}px; color: #0000ff; }\n"
                      '.b { content: "#{$z}"; border-#{$side}: 13px solid; }\n', ".scss", NO_STRUCTURAL)
    assert [(h.line, h.column, h.literal) for h in swept.hits] == [
        (1, 9, "#ff0000"), (1, 31, "#00ff00"), (2, 33, "#0000ff"), (3, 41, "13px")]
    assert [(p.line, p.column) for p in swept.unanalyzed] == [(1, 5), (2, 13), (3, 15)]
    assert not swept.recovered


@pytest.mark.parametrize("text", [
    "$p: (a: 1;\n.b { color: $x; }\n", "/* open\n.a { color: #f00; }\n", ".a { color: $x;\n", ".a { } }\n",
    '$s: "open;\n$c: $x;\n', ".a { width: #{$x; }\n",
])
def test_text_that_does_not_close_is_recovered_never_clean(text: str) -> None:
    assert css_sweep(text, ".scss", NO_STRUCTURAL).recovered


def test_a_style_block_that_does_not_close_is_recovered_too() -> None:
    text = '<template><p/></template>\n<style lang="scss">\n$p: (a: $x;\n</style>\n'
    assert markup_sweep(text, ".vue", NO_STRUCTURAL).recovered
    assert not markup_sweep(text.replace("$x;", "$x);"), ".vue", NO_STRUCTURAL).recovered


def test_the_text_after_an_open_quote_is_still_read() -> None:
    assert [h.literal for h in css_sweep('$s: "open;\n$c: #f00;\n', ".scss", NO_STRUCTURAL).hits] == ["#f00"]


@pytest.mark.parametrize("suffix", [".sass", ".styl"])
def test_indented_syntax_ends_a_statement_at_the_line(suffix: str) -> None:
    text = "$c: #f00\na:hover,\n.b\n  color: red\n  box-shadow: 0 0 13px $c,\n    0 0 7px $c\n  &:focus\n    margin: 5px\n"
    assert _hits(text, suffix) == [(1, 5, "#f00", "$c"), (4, 10, "red", "color"), (5, 19, "13px", "box-shadow"),
                                   (6, 9, "7px", "box-shadow"), (8, 13, "5px", "margin")]


@pytest.mark.parametrize("unit", ["(", ")", "{", "}", "a:", "a(", "url(", "$a:(", "#{", '"#{', "/*", "//", "'", "\\",
                                  ",", "a,", "@include a(", ".a(", "+a(", "rgba(", "[", "a: b(1px[", "a:\t", "-", "@", "#{a}", "a: b;", "a:(b:c,", "calc("])
@pytest.mark.parametrize("suffix", [".scss", ".less", ".sass"])
def test_hostile_text_is_read_in_linear_time(unit: str, suffix: str) -> None:
    line = unit * (SWEEP_MAX_LINE_CHARS // len(unit))
    start = time.process_time()
    css_sweep("\n".join([line] * LINES) + "\n", suffix, NO_STRUCTURAL)
    assert time.process_time() - start < TIME_BOUND_SECONDS


@pytest.mark.parametrize("pair", ["()", "[]", "{}"])
def test_a_value_nested_too_deep_is_unanalyzed_not_a_crash(pair: str) -> None:
    deep = 3000  # past the interpreter's recursion limit
    text = f'.a {{ background: url("" {pair[0] * deep}{pair[1] * deep}); color: #ff0000; }}\n'
    swept = css_sweep(text, ".scss", NO_STRUCTURAL)
    assert len(swept.unanalyzed) == 1
    assert [h.literal for h in swept.hits] == ["#ff0000"]
