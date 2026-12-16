"""A6-T2 (FR-57, AD-14): `color-mix(in srgb, A, B)` of two tokens, checked against the CSS Color 5 result."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tests.a6_two_apps import PAGE, SURFACE, TEXT
from tests.test_verify_jsx_run import enterprise, _verify  # noqa: F401  (module fixture)
from uxui_cli.tokens import Rgba
from uxui_cli.verify import (DECLARATION_CONTRAST_CHECK_ID, IMAGE_OR_GRADIENT, INVALID_MIX, UNSUPPORTED_EXPRESSION,
                             UNSUPPORTED_MIX, VALUE_TOO_LONG, read_color)

RED, BLUE = Rgba(1.0, 0.0, 0.0, 1.0), Rgba(0.0, 0.0, 1.0, 1.0)
HALF_RED = Rgba(1.0, 0.0, 0.0, 0.5)
VALUES = {"--r": RED, "--b": BLUE, "--h": HALF_RED}
CHANNEL = 255.0


def _mix(a: str, b: str) -> str:
    return f"color-mix(in srgb, {a}, {b})"


# Expected RGBA (0-255 channels, alpha) as Chromium computes it; `tools/browser_mix.py` compares such mixes with it.
@pytest.mark.parametrize("a, b, expected", [
    ("var(--r)", "var(--b)", (127.5, 0, 127.5, 1)),  # default 50/50
    ("var(--r) 30%", "var(--b)", (76.5, 0, 178.5, 1)),
    ("30% var(--r)", "var(--b)", (76.5, 0, 178.5, 1)),  # the percentage may come first
    ("var(--r)", "var(--b) 30%", (178.5, 0, 76.5, 1)),
    ("var(--r) 25%", "var(--b) 75%", (63.75, 0, 191.25, 1)),
    ("var(--r) 20%", "var(--b) 20%", (127.5, 0, 127.5, 0.4)),  # sum below 100%: the sum becomes the alpha
    ("var(--r) 100%", "var(--b) 100%", (127.5, 0, 127.5, 1)),  # sum above 100%: scaled
    ("var(--h)", "var(--b)", (85, 0, 170, 0.75)),  # premultiplied
    ("var(--r) 0%", "var(--b)", (0, 0, 255, 1)),
    ("var(--r) 30%", "transparent", (255, 0, 0, 0.3)),
    ("transparent 30%", "var(--r)", (255, 0, 0, 0.7)),
])
def test_a6_t2_mix_matches_css_color_5(a: str, b: str, expected: tuple[float, float, float, float]) -> None:
    read = read_color(_mix(a, b))
    assert read.paint is not None and read.cause is None
    got = read.paint.color(VALUES.get)
    assert got is not None
    assert [got.r * CHANNEL, got.g * CHANNEL, got.b * CHANNEL] == pytest.approx(expected[:3], abs=1.0)
    assert got.a == pytest.approx(expected[3], abs=1 / CHANNEL)


@pytest.mark.parametrize("value, cause", [
    (_mix("var(--r) 0%", "var(--b) 0%"), INVALID_MIX),
    (_mix("var(--r) 101%", "var(--b)"), INVALID_MIX),
    (_mix("var(--r) -5%", "var(--b)"), UNSUPPORTED_MIX),
    (_mix("10% var(--r) 10%", "var(--b)"), UNSUPPORTED_MIX),
    (_mix("var(--r) calc(10% + 5%)", "var(--b)"), UNSUPPORTED_MIX),
    (_mix("var(--r, red)", "var(--b)"), UNSUPPORTED_MIX),
    (_mix(_mix("var(--r)", "var(--b)"), "var(--b)"), UNSUPPORTED_MIX),
    ("color-mix(in oklch, var(--r), var(--b))", UNSUPPORTED_MIX),
    (_mix("var(--r)", "white"), UNSUPPORTED_MIX),
    ("rgb(from var(--r) r g b / 0.5)", UNSUPPORTED_EXPRESSION),
    ("var(--r) " + " " * 300, VALUE_TOO_LONG),
])
def test_a6_t2_other_expressions_stay_not_evaluated(value: str, cause: str) -> None:
    read = read_color(value)
    assert (read.paint, read.cause, read.raw) == (None, cause, False)


def test_a6_t2_gradient_and_image_backgrounds_stay_not_evaluated() -> None:
    for value in ("linear-gradient(var(--r), var(--b))", "url(a.png) var(--r)"):
        assert read_color(value, shorthand=True).cause == IMAGE_OR_GRADIENT


def test_a6_t2_a_token_without_a_value_gives_no_color() -> None:
    read = read_color(_mix("var(--r)", "var(--missing)"))
    assert read.paint is not None and read.paint.color(VALUES.get) is None


def _css_run(enterprise: Path, tmp_path: Path, css: str) -> dict:  # noqa: F811
    repo = Path(shutil.copytree(enterprise, tmp_path / "repo"))
    (repo / "src/app.css").write_text(css, encoding="utf-8")
    return _verify(repo)[0]


def test_a6_t2_readable_mix_passes_and_is_not_counted_as_unevaluated(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env = _css_run(enterprise, tmp_path, f".a {{ color: var({TEXT}); background-color: "
                                         f"color-mix(in srgb, var({SURFACE}) 60%, var({PAGE})); }}\n")
    assert (env["status"], env["classContrastNotEvaluated"], env["contrastIssueCount"]) == ("PASS", 0, 0), env["issues"]


def test_a6_t2_mix_under_the_threshold_is_one_a11y_issue(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env = _css_run(enterprise, tmp_path, f".a {{ color: color-mix(in srgb, var({TEXT}) 20%, var({PAGE})); "
                                         f"background-color: var({PAGE}); }}\n")
    [issue] = [i for i in env["issues"] if i["checkId"] == DECLARATION_CONTRAST_CHECK_ID]
    assert issue["ruleId"] == "A11Y-001" and issue["ratio"] < issue["minimum"]
    assert env["classContrastNotEvaluated"] == 0 and env["contrastDiagnostics"]["total"] == 0
