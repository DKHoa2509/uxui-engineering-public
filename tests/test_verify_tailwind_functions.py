"""Tailwind values the resolver reads from the theme: `theme()`, `--theme()`, `--spacing()`, `utility-(--x)`, the
utilities of the default theme, and the `--spacing-*` namespace of `@theme`.

A function whose value the theme does not hold is unresolved (`TAILWIND_CLASS_UNRESOLVED`), never accepted.
"""
from __future__ import annotations

import pytest

from uxui_cli.verify import ModuleReader, TailwindTheme, default_theme, resolve_class, scope_tailwind


def _theme(rel: str, text: str) -> TailwindTheme:
    files = {rel: text}
    css = (rel,) if rel.endswith(".css") else ()
    (theme,) = scope_tailwind(("src",), css, frozenset(files), ModuleReader(frozenset(files), files.get, ())).themes
    return theme


def _v3(theme: str) -> TailwindTheme:
    return _theme("tailwind.config.js", "module.exports = { theme: { " + theme + " } };\n")


def _v4(block: str = "") -> TailwindTheme:
    return _theme("src/app.css", "@import \"tailwindcss\";\n@theme { " + block + " }\n")


V3_THEME, V4_THEME = default_theme(), _v4()


# --- theme functions ------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("raw", "theme", "declaration"), [
    ("bg-[theme(colors.red.500)]", V3_THEME, ("background-color", "#ef4444")),
    ("bg-[theme('colors.red.500')]", V3_THEME, ("background-color", "#ef4444")),
    ("p-[theme(spacing.4)]", V3_THEME, ("padding", "1rem")),
    ("p-[theme(spacing[2.5])]", V3_THEME, ("padding", "0.625rem")),
    ("p-[theme(spacing.2.5)]", V3_THEME, ("padding", "0.625rem")),
    ("w-[calc(theme(spacing.4)_-_1px)]", V3_THEME, ("width", "calc(1rem - 1px)")),
    ("[padding:theme(spacing.4)]", V3_THEME, ("padding", "1rem")),
    ("bg-[theme(colors.red.500/50%)]", V3_THEME,
     ("background-color", "color-mix(in oklab, #ef4444 50%, transparent)")),
    ("p-[theme(spacing.4)]", V4_THEME, ("padding", "calc(0.25rem * 4)")),
    ("m-[--spacing(4)]", V4_THEME, ("margin", "calc(0.25rem * 4)")),
    ("bg-[--theme(--color-red-500)]", V4_THEME, ("background-color", V4_THEME.scales["colors"]["red-500"])),
])
def test_theme_function_gives_the_value_of_the_theme(raw: str, theme: TailwindTheme,
                                                     declaration: tuple[str, str]) -> None:
    resolved = resolve_class(raw, theme)
    assert (resolved.declarations, resolved.unresolved) == ((declaration,), False) and resolved.theme_kinds


@pytest.mark.parametrize("raw", [
    "bg-[theme(colors.nope)]", "p-[theme(nope.4)]", "p-[theme(spacing)]", "m-[--spacing(4)]", "m-[--spacing(x)]",
    "bg-[--alpha(var(--x)/50%)]", "[padding:theme(nope.4)]", "bg-[theme(colors.red.500/x)]", "p-[theme(theme(a))]",
])
def test_theme_function_not_read_is_unresolved(raw: str) -> None:
    resolved = resolve_class(raw, V3_THEME)
    assert (resolved.declarations, resolved.unresolved) == (None, True)
    assert resolve_class(raw).unresolved  # nor without a theme


def test_theme_function_in_a_config_value_is_followed() -> None:
    theme = _v3("extend: { colors: { brand: \"theme('colors.red.500')\", gone: \"theme('colors.nope')\","
                " ink: \"theme('colors.token')\", token: 'hsl(var(--ink) / <alpha-value>)' } }")
    assert resolve_class("bg-brand", theme).declarations == (("background-color", "#ef4444"),)
    assert resolve_class("bg-ink", theme).declarations == (("background-color", "var(--ink)"),)
    assert resolve_class("bg-gone", theme).unresolved


def test_theme_function_cycle_and_growth_end() -> None:
    wide = " ".join(["theme(colors.a)"] * 50)
    theme = _v3(f"extend: {{ colors: {{ loop: 'theme(colors.loop)', a: '{wide}' }} }}")
    assert resolve_class("bg-loop", theme).unresolved and resolve_class("bg-a", theme).unresolved


@pytest.mark.parametrize(("raw", "declaration"), [
    ("bg-[--brand]", ("background-color", "var(--brand)")), ("p-[13px]", ("padding", "13px")),
    ("bg-[var(--theme)]", ("background-color", "var(--theme)"))])
def test_values_without_a_theme_function_are_unchanged(raw: str, declaration: tuple[str, str]) -> None:
    assert resolve_class(raw, V3_THEME).declarations == (declaration,)


# --- `utility-(--x)` ------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("raw", "declaration", "alpha"), [
    ("bg-(--token)", ("background-color", "var(--token)"), None),
    ("hover:text-(--my_token)/50", ("color", "var(--my_token)"), 0.5),
    ("text-(length:--x)", ("font-size", "var(--x)"), None), ("text-(color:--x)", ("color", "var(--x)"), None),
    ("p-(--gap)", ("padding", "var(--gap)"), None), ("-mt-(--gap)", ("margin-top", "calc(var(--gap) * -1)"), None),
])
def test_custom_property_in_parentheses(raw: str, declaration: tuple[str, str], alpha: float | None) -> None:
    resolved = resolve_class(raw, V4_THEME)
    assert (resolved.declarations, resolved.alpha, resolved.unresolved) == ((declaration,), alpha, False)
    assert resolve_class(raw, V3_THEME).unresolved  # Tailwind v3 has no such syntax


def test_parentheses_without_a_custom_property_are_unresolved() -> None:
    assert resolve_class("bg-(red)", V4_THEME).unresolved


# --- utilities of the default theme ---------------------------------------------------------------------------

@pytest.mark.parametrize(("raw", "theme", "declarations"), [
    ("h-px", V4_THEME, (("height", "1px"),)), ("h-px", V3_THEME, (("height", "1px"),)),
    ("w-md", V4_THEME, (("width", "28rem"),)), ("max-w-md", V4_THEME, (("max-width", "28rem"),)),
    ("stroke-2", V4_THEME, (("stroke-width", "2"),)), ("stroke-2", V3_THEME, (("stroke-width", "2"),)),
    ("max-w-screen-md", V3_THEME, (("max-width", "768px"),)),
    ("space-x-reverse", V4_THEME, None), ("divide-y-reverse", V3_THEME, None), ("bg-opacity-50", V3_THEME, None),
])
def test_default_utilities_are_resolved(raw: str, theme: TailwindTheme,
                                        declarations: tuple[tuple[str, str], ...] | None) -> None:
    resolved = resolve_class(raw, theme)
    assert (resolved.declarations, resolved.unresolved) == (declarations, False)


@pytest.mark.parametrize(("raw", "theme"), [
    ("w-md", V3_THEME), ("h-md", V4_THEME), ("bg-opacity-50", V4_THEME), ("max-w-screen-nope", V3_THEME),
    ("stroke-brand", V4_THEME)])
def test_names_the_major_lacks_stay_unresolved(raw: str, theme: TailwindTheme) -> None:
    assert resolve_class(raw, theme).unresolved


def test_screens_come_from_the_config() -> None:
    own = _v3("screens: { md: '700px' }")
    assert resolve_class("max-w-screen-md", own).declarations == (("max-width", "700px"),)
    assert resolve_class("max-w-screen-lg", own).unresolved
    for unread in ("screens: make()", "extend: { screens: make() }", "extend: { screens: { md: make() } }",
                   "extend: { screens: { ...make() } }"):
        # never the default in place of a value that could not be read
        assert resolve_class("max-w-screen-md", _v3(unread)).unresolved, unread


# --- `--spacing-*` --------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("raw", "prop"), [("p-gutter", "padding"), ("gap-gutter", "gap"), ("w-gutter", "width")])
def test_named_spacing_of_the_theme_block(raw: str, prop: str) -> None:
    theme = _v4("--spacing-gutter: var(--ds-semantic-space-gutter); --spacing: 0.5rem;")
    assert resolve_class(raw, theme).declarations == ((prop, "var(--ds-semantic-space-gutter)"),)
    assert resolve_class("p-4", theme).declarations == (("padding", "calc(0.5rem * 4)"),)
    assert resolve_class("p-nope", theme).unresolved


def test_named_spacing_reset() -> None:
    theme = _v4("--spacing-gutter: 1rem; --spacing-*: initial;")
    assert resolve_class("p-gutter", theme).unresolved
