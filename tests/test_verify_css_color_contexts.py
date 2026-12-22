"""Audit 2026-12-22 items 25 and 28 (FND-001; AD-11): a named colour inside a function that takes colours is raw
whatever the property, and a relative colour that keeps every channel of a token is a token use. Both Checks agree."""
from __future__ import annotations

import pytest

from uxui_cli.config import DEFAULT_STRUCTURAL_VALUES
from uxui_cli.verify import css_issues, css_sweep, structural_keys, sweep_file

STRUCTURAL = structural_keys(DEFAULT_STRUCTURAL_VALUES)
TOKEN = "--ds-semantic-color-text-primary"


def _checked(css: str) -> list[int]:
    return [i["column"] for i in css_issues(css, {TOKEN}, "src/a.css")]


def _swept(css: str) -> list[tuple[int, str, tuple[str, ...] | None]]:
    return [(h.column, h.literal, h.token_refs) for h in css_sweep(css, ".css", STRUCTURAL).hits]


@pytest.mark.parametrize(("value", "names"), [
    ("filter: drop-shadow(0 0 0 red)", ["red"]),
    ("backdrop-filter: drop-shadow(0 0 0 Red)", ["red"]),
    ("mask-image: linear-gradient(red, blue)", ["red", "blue"]),
    ("mask: repeating-radial-gradient(circle, navy 0, transparent 100%)", ["navy"]),
    ("-webkit-mask-image: -webkit-gradient(linear, from(red), to(transparent))", ["red"]),
    ("filter: drop-shadow(0 0 0 var(--ds-semantic-color-text-primary, red))", ["red"]),
    ("filter: drop-shadow(0 0 0 light-dark(red, blue))", ["red", "blue"]),
])
def test_named_colour_in_a_colour_function_is_raw_in_any_property(value: str, names: list[str]) -> None:
    css = f".a {{ {value}; }}"
    columns = [css.lower().index(n) + 1 for n in names]
    if "text-primary, red" in value:
        columns = [css.rindex("red") + 1]
    assert _checked(css) == columns
    assert [(c, lit) for c, lit, _ in _swept(css)] == list(zip(columns, names))


@pytest.mark.parametrize("value", ["animation-name: red", "grid-area: tan", "font-family: Linen, serif",
                                   "transition: red var(--ds-semantic-color-text-primary)", "will-change: tomato",
                                   "filter: drop-shadow(0 0 0 currentColor)", "filter: url(#red)",
                                   "mask-image: linear-gradient(to right, transparent, transparent)",
                                   "content: counter(red)"])
def test_a_name_that_is_no_colour_stays_no_issue(value: str) -> None:
    css = f".a {{ {value}; }}"
    assert _checked(css) == [] and _swept(css) == []


@pytest.mark.parametrize("value", [
    f"rgb(from var({TOKEN}) r g b / 50%)", f"rgb(from var({TOKEN}) r g b)", f"RGB(FROM var({TOKEN}) R G B / alpha)",
    f"hsl(from var({TOKEN}) h s l / 0.5)", f"hwb(from var({TOKEN}) h w b / 0.5)", f"lab(from var({TOKEN}) l a b / 0.5)",
    f"oklab(from var({TOKEN}) l a b / 0.5)", f"lch(from var({TOKEN}) l c h / 0.5)",
    f"oklch(from var({TOKEN}) l c h / var({TOKEN}))", f"color(from var({TOKEN}) srgb r g b / 0.5)",
])
def test_relative_colour_that_only_changes_alpha_is_a_token_use(value: str) -> None:
    css = f".a {{ border-color: {value}; }}"
    assert _checked(css) == []
    assert {refs for _, _, refs in _swept(css)} == {(TOKEN,)}


@pytest.mark.parametrize("value", [
    "rgb(from red r g b / 50%)", "rgb(from #fff r g b)", f"rgb(from var({TOKEN}) 255 g b)",
    f"rgb(from var({TOKEN}) g r b)", f"rgb(from var({TOKEN}) r g b / 50% 1)", f"rgb(from var({TOKEN}) r g)",
    f"oklch(from var({TOKEN}) calc(l - 0.1) c h)", f"rgb(from var({TOKEN}) r g b / calc(alpha * 0.5))",
    f"hsl(from var({TOKEN}) r g b)", f"color(from var({TOKEN}) r g b)", "rgb(255 0 0 / 50%)",
])
def test_relative_colour_that_changes_a_channel_stays_raw(value: str) -> None:
    css = f".a {{ border-color: {value}; }}"
    assert css.index(value) + 1 in _checked(css)
    assert _swept(css) and all(refs is None for _, _, refs in _swept(css))


def test_relative_colour_of_an_unknown_token_is_still_an_issue() -> None:
    css = ".a { border-color: rgb(from var(--nowhere) r g b / 50%); }"
    assert [i["message"] for i in css_issues(css, {TOKEN}, "src/a.css")] == ["Unknown token --nowhere"]
    assert [refs for _, _, refs in _swept(css)] == [("--nowhere",)]


def test_preprocessor_files_are_read_like_css_and_a_js_string_keeps_the_whole_value_rule() -> None:
    scss = css_sweep(".a { filter: drop-shadow(0 0 0 red); }\n", ".scss", STRUCTURAL).hits
    assert [(h.column, h.literal) for h in scss] == [(32, "red")]
    nested = css_sweep("$m: 1; .a { mask: linear-gradient(to right, f(red), rgb(0 0 0)); transition: f(red); }\n", ".scss",
                       STRUCTURAL).hits
    assert [h.literal for h in nested] == ["red", "rgb(0 0 0)"]
    js = sweep_file('const s = { filter: "drop-shadow(0 0 0 red)" };\n', "lib/a.ts", None, STRUCTURAL, None)
    assert js.facts == []  # AD-11 condition (c): in a script string a color name counts only as the whole value
