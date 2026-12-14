"""Story 6.4 (FR-22; AD-10, AD-11): the Tailwind class resolver (`verify.adapters.tailwind.resolve_class`).

- AC 1: arbitrary values resolve to their declaration (`bg-[#123456]` -> `background-color: #123456`, `text-[11px]`
  -> `font-size: 11px`, `rounded-[18px]`, `h-[13px]`).
- AC 4: the opacity modifier is its own field (`alpha` 0.5, 0.1), split even when a theme color is not resolved;
  variants are kept (`hover`, `md`).
- AC 5: arbitrary classes that are neither a color nor a size give no declaration and are not unresolved.
- Owner decisions: a default-palette class is a raw value (its Tailwind value); a color or length utility whose value
  comes from the theme is unresolved (`TAILWIND_CLASS_UNRESOLVED`), never guessed.
"""
from __future__ import annotations

import pytest

from uxui_cli.verify import TAILWIND_PALETTE, resolve_class


@pytest.mark.parametrize(("raw", "declaration"), [
    ("bg-[#123456]", ("background-color", "#123456")), ("text-[11px]", ("font-size", "11px")),
    ("rounded-[18px]", ("border-radius", "18px")), ("h-[13px]", ("height", "13px")),
    ("w-[7px]", ("width", "7px")), ("text-[#f00]", ("color", "#f00")), ("text-[red]", ("color", "red")),
    ("text-[length:var(--x)]", ("font-size", "var(--x)")), ("bg-[--brand]", ("background-color", "var(--brand)")),
    ("-mt-[3px]", ("margin-top", "calc(3px * -1)")), ("!p-[3px]", ("padding", "3px")),
    ("[color:#ff0000]", ("color", "#ff0000")), ("bg-[rgb(0_0_0)]", ("background-color", "rgb(0 0 0)")),
])
def test_story_6_4_arbitrary_value_resolves_to_its_declaration(raw: str, declaration: tuple[str, str]) -> None:
    resolved = resolve_class(raw)
    assert resolved.declarations == (declaration,) and not resolved.unresolved


@pytest.mark.parametrize(("raw", "declaration", "alpha", "variants"), [
    ("text-[#333333]/50", ("color", "#333333"), 0.5, ()),
    ("hover:bg-[#fff]", ("background-color", "#fff"), None, ("hover",)),
    ("md:w-[13px]", ("width", "13px"), None, ("md",)),
    ("bg-[rgb(0_0_0)]/[0.37]", ("background-color", "rgb(0 0 0)"), 0.37, ()),
    ("md:[&>*]:text-white", ("color", "#fff"), None, ("md", "[&>*]")),
])
def test_story_6_4_alpha_and_variants_are_own_fields(raw: str, declaration: tuple[str, str], alpha: float | None,
                                                      variants: tuple[str, ...]) -> None:
    resolved = resolve_class(raw)
    assert (resolved.declarations, resolved.alpha, resolved.variants) == ((declaration,), alpha, variants)


@pytest.mark.parametrize(("raw", "alpha"), [("text-foreground/50", 0.5), ("bg-primary/10", 0.1)])
def test_story_6_4_theme_color_alpha_split_while_name_unresolved(raw: str, alpha: float) -> None:
    resolved = resolve_class(raw)
    assert (resolved.declarations, resolved.alpha, resolved.unresolved) == (None, alpha, True)


@pytest.mark.parametrize("raw", ["grid-cols-[1fr_2fr]", "content-['']", "bg-[url(/a.png)]", "flex", "card__title",
                                 "text-left", "w-full", "p-0", "w-1/2", "border-dashed", "from-10%"])
def test_story_6_4_class_without_color_or_size_gives_nothing(raw: str) -> None:
    resolved = resolve_class(raw)
    assert (resolved.declarations, resolved.unresolved) == (None, False)


def test_story_6_4_default_palette_is_a_raw_value() -> None:
    assert resolve_class("bg-red-500").declarations == (("background-color", TAILWIND_PALETTE["red"]["500"]),)
    assert resolve_class("hover:text-white/50").declarations == (("color", "#fff"),)
    assert resolve_class("from-red-500").declarations == (("--tw-gradient-from", TAILWIND_PALETTE["red"]["500"]),)
    assert resolve_class("bg-transparent").declarations == (("background-color", "transparent"),)


@pytest.mark.parametrize("raw", ["p-4", "text-sm", "bg-primary", "border", "rounded-lg", "shadow-lg", "ring-2"])
def test_story_6_4_theme_value_is_unresolved_never_guessed(raw: str) -> None:
    resolved = resolve_class(raw)
    assert (resolved.declarations, resolved.unresolved) == (None, True)
