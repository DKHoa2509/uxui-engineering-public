"""Audit 2026-12-22 item 27 (FR-51; AD-14): the CSS Color 4 forms `parse_color` reads. The expected values are the
published ones: `green` (`#008000`) written in each color space, the D50 white and the named color table. A color
outside sRGB, or in a space that is not read, has no value: never a guess."""
from __future__ import annotations

import pytest
import tinycss2.color4

from uxui_cli.config import CSS_NAMED_COLORS
from uxui_cli.tokens import Rgba, parse_color, value_kind

GREEN = (0.0, 128 / 255, 0.0)
CLOSE = 0.0005  # the published values carry four to six digits; an eighth of an 8-bit step


def _near(text: str, want: tuple[float, float, float], alpha: float = 1.0) -> None:
    got = parse_color(text)
    assert got is not None, text
    assert (got.r, got.g, got.b, got.a) == pytest.approx((*want, alpha), abs=CLOSE), text


@pytest.mark.parametrize("text", [
    "green", "GREEN", "hwb(120 0% 49.8039%)", "hwb(120deg 0% 49.8039%)", "lab(46.2775% -47.5621 48.5837)",
    "lch(46.2775% 67.9892 134.3912)", "oklab(51.975% -0.1403 0.10768)", "oklch(51.975% 0.17686 142.495)",
    "color(srgb 0 0.50196 0)", "color(srgb 0% 50.196% 0%)", "color(srgb-linear 0 0.21586 0)",
    "color(display-p3 0.21604 0.49418 0.13151)",
])
def test_green_is_the_same_color_in_every_space(text: str) -> None:
    _near(text, GREEN)
    assert value_kind(text) == "color"


@pytest.mark.parametrize(("text", "want", "alpha"), [
    ("lab(100% 0 0)", (1.0, 1.0, 1.0), 1.0), ("lab(0 0 0)", (0.0, 0.0, 0.0), 1.0),
    ("lch(100 0 none)", (1.0, 1.0, 1.0), 1.0), ("oklab(1 0 0 / 50%)", (1.0, 1.0, 1.0), 0.5),
    ("oklab(100% 0% 0%)", (1.0, 1.0, 1.0), 1.0), ("color(display-p3 1 1 1 / 0.25)", (1.0, 1.0, 1.0), 0.25),
    ("lab(50 0 0)", (0.46633, 0.46633, 0.46633), 1.0),  # L* 50 is `#777777`
    ("hwb(0 0% 100%)", (0.0, 0.0, 0.0), 1.0), ("hwb(90 40% 80%)", (1 / 3, 1 / 3, 1 / 3), 1.0),
    ("hwb(0 20% 0%)", (1.0, 0.2, 0.2), 1.0), ("hwb(0 20 0)", (1.0, 0.2, 0.2), 1.0),
    ("lab(46.2775% -38.04968% 38.86696%)", GREEN, 1.0), ("lch(46.2775% 45.32613% 134.3912)", GREEN, 1.0),
    ("oklab(51.975% -35.075% 26.92%)", GREEN, 1.0),
])
def test_known_values_percentages_and_alpha(text: str, want: tuple[float, float, float], alpha: float) -> None:
    _near(text, want, alpha)


def test_every_named_color_has_its_css_value() -> None:
    for name in sorted(CSS_NAMED_COLORS):
        want = tinycss2.color4.parse_color(name).to("srgb")
        _near(name, (want[0], want[1], want[2]))


@pytest.mark.parametrize("text", [
    "color(display-p3 0 1 0)", "color(display-p3 1 0 0)", "lab(50 150 0)", "lch(50 150 40)", "oklab(0.6 0.4 0)",
    "color(srgb 1.2 0 0)",  # outside sRGB: how it is mapped is the screen's
    "color(rec2020 0 0.5 0)", "color(a98-rgb 0 0.5 0)", "color(--brand 0 0.5 0)", "color(0 0.5 0)",
    "lab(50, 0, 0)", "hwb(0, 0%, 0%)", "oklab(0.5, 0, 0)", "color(srgb 0, 0.5, 0)",  # only a space separates them
    "lab(50 0)", "lab(50 0 0 0)", "lab(50 10px 0)", "hwb(0 0% 0% / 1px)", "lch(50 10 10%)", "color(srgb 0 0)",
    "currentcolor", "canvastext", "rouge", "red blue", "device-cmyk(0 0 0 1)",
    "lab(" + "9" * 400 + " 0 " + "9" * 400 + ")", "oklab(0.5 1e300 1e300)", "lch(50 10 1e999)",
])
def test_a_color_that_is_not_certain_has_no_value(text: str) -> None:
    assert parse_color(text) is None


def test_the_forms_read_before_keep_their_values() -> None:
    assert parse_color("oklch(0.6 0.2 250)") == Rgba(0.0, 0.505895, 0.94374, 1.0)
    assert parse_color("rgba(0, 128, 0, 0.5)") == Rgba(0.0, 0.501961, 0.0, 0.5)
    assert parse_color("transparent") == Rgba(0.0, 0.0, 0.0, 0.0)


@pytest.mark.parametrize(("text", "want", "alpha"), [
    ("color-mix(in srgb, red, blue)", (0.5, 0.0, 0.5), 1.0),
    ("color-mix(in srgb, red 25%, blue)", (0.25, 0.0, 0.75), 1.0),
    ("color-mix(in srgb, 25% red, blue 25%)", (0.5, 0.0, 0.5), 0.5),
    ("color-mix(in srgb, #008000 40%, transparent)", GREEN, 0.4),
    ("color-mix(in srgb, hsl(0 0% 100%), rgb(0 0 0 / 0.5) 50%)", (2 / 3, 2 / 3, 2 / 3), 0.75),
])
def test_color_mix_in_srgb(text: str, want: tuple[float, float, float], alpha: float) -> None:
    _near(text, want, alpha)


@pytest.mark.parametrize("text", [
    "color-mix(in oklch, red, blue)", "color-mix(in srgb, red)", "color-mix(red, blue)",
    "color-mix(in srgb, red 0%, blue 0%)", "color-mix(in srgb, red 120%, blue)", "color-mix(in srgb, red -1%, blue)",
    "color-mix(in srgb, 10% red 10%, blue)", "color-mix(in srgb, red, currentcolor)",
    "color-mix(in srgb, red, color-mix(in srgb, red, blue))", "color-mix(in srgb, red, color(display-p3 0 1 0))",
    "color-mix(in srgb longer hue, red, blue)", "color-mix(in srgb, red, blue, lime)", "color-mix(in srgb, , blue)",
    "color-mix(in srgb, 0 0% 0%, blue)",
])
def test_a_mix_that_is_not_computed_has_no_value(text: str) -> None:
    assert parse_color(text) is None
