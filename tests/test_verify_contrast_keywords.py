"""Audit 2026-12-22, items 3 and 4: color keywords and `!important` in the per-use contrast Checks."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project
from tests.test_verify_use_contrast import (APP_CSS, MUTED_TEXT, _bridged, _low, _of, _tsx, _verify,
                                            enterprise)  # noqa: F401  (module fixture)
from uxui_cli.kernel import Status
from uxui_cli.verify import CLASS_CONTRAST_CHECK_ID, DECLARATION_CONTRAST_CHECK_ID, css_facts, read_color, rule_places

FG, BG = "color: hsl(var(--muted-foreground) / 0.5)", "background-color: hsl(var(--primary))"
WEAK_ON_PAGE = _low(MUTED_TEXT, None, fg_alpha=0.5)


def _declaration_issues(enterprise: Path, tmp_path: Path, css: str  # noqa: F811
                        ) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    env, _ = _verify(_bridged(enterprise, tmp_path, {APP_CSS: css, "src/a.tsx": _tsx("<p>x</p>")}))
    return _of(env, DECLARATION_CONTRAST_CHECK_ID), env


@pytest.mark.parametrize("word", ["transparent", "initial", "unset", "revert", "TRANSPARENT"])
def test_a_background_that_paints_nothing_leaves_the_page(word: str) -> None:
    for shorthand in (False, True):
        read = read_color(word, background=True, shorthand=shorthand)
        assert (read.paint, read.cause, read.raw) == (None, None, False)


@pytest.mark.parametrize("word", ["inherit", "currentColor", "Canvas", "ButtonFace", "revert-layer"])
def test_a_background_from_elsewhere_has_a_cause(word: str) -> None:
    for shorthand in (False, True):
        assert read_color(word, background=True, shorthand=shorthand).cause


@pytest.mark.parametrize("word", ["inherit", "currentColor", "transparent", "initial", "unset", "CanvasText"])
def test_a_text_color_keyword_has_a_cause(word: str) -> None:
    assert read_color(word).cause


@pytest.mark.parametrize("value", ["#777", "red", "rgb(1 2 3)", "oklch(0.6 0.2 250)"])
def test_a_raw_color_stays_the_raw_literal_checks(value: str) -> None:
    assert read_color(value).raw and read_color(value, background=True).raw


@pytest.mark.parametrize("background", ["background-color: transparent", "background: none", "background: unset"])
def test_text_on_no_background_is_compared_with_the_page(enterprise: Path, tmp_path: Path, background: str  # noqa: F811
                                                         ) -> None:
    assert WEAK_ON_PAGE
    issues, _ = _declaration_issues(enterprise, tmp_path, f".a {{ {FG}; {background}; }}\n")
    assert [i["themes"] for i in issues] == [sorted(WEAK_ON_PAGE)]


def test_an_inherited_background_is_not_evaluated_and_never_pass(enterprise: Path, tmp_path: Path  # noqa: F811
                                                                 ) -> None:
    issues, env = _declaration_issues(enterprise, tmp_path, f".a {{ {FG}; background-color: inherit; }}\n")
    assert issues == [] and env["status"] == Status.PARTIAL.value


def test_a_transparent_inline_style_is_not_paired_with_another_element(enterprise: Path, tmp_path: Path  # noqa: F811
                                                                      ) -> None:
    code = _tsx("<p style={{ color: 'var(--ds-semantic-color-action-primary-fg)', "
                "backgroundColor: 'var(--ds-semantic-color-action-primary-bg)' }}>x</p>",
                "<p style={{ backgroundColor: 'transparent' }}>y</p>")
    env, _ = _verify(_bridged(enterprise, tmp_path, {"src/a.tsx": code}))
    assert _of(env, DECLARATION_CONTRAST_CHECK_ID) == []


# --- item 4 ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize(("css", "background"), [
    (f".a {{ {FG}; {BG} !important; background-color: hsl(var(--background)); }}", "--primary"),
    (f".a {{ {FG}; {BG}; background-color: hsl(var(--background)); }}", "--background"),
])
def test_important_declaration_wins_its_rule(css: str, background: str) -> None:
    [place] = rule_places(css_facts(css, APP_CSS).facts)
    assert place.bg is not None and background in place.bg.label


@pytest.mark.parametrize("important", ["!bg-primary", "bg-primary!"])
def test_important_class_wins_its_element(enterprise: Path, tmp_path: Path, important: str) -> None:  # noqa: F811
    env, _ = _verify(_bridged(enterprise, tmp_path, {
        "src/a.tsx": _tsx(f'<p className="text-foreground {important} bg-background">x</p>')}))
    [issue] = _of(env, CLASS_CONTRAST_CHECK_ID)
    assert issue["background"] == important


# --- an inherited text color on no background is no pair ------------------------------------------------------

RESET_CSS = """@layer base {
  *, ::after, ::before, ::backdrop, ::file-selector-button { box-sizing: border-box; margin: 0; padding: 0; border: 0 solid; }
  html, :host { line-height: 1.5; -webkit-text-size-adjust: 100%; tab-size: 4; -webkit-tap-highlight-color: transparent; }
  hr { height: 0; color: inherit; border-top-width: 1px; }
  h1, h2, h3, h4, h5, h6 { font-size: inherit; font-weight: inherit; }
  a { color: inherit; -webkit-text-decoration: inherit; text-decoration: inherit; }
  table { text-indent: 0; border-color: inherit; border-collapse: collapse; }
  button, input, select, optgroup, textarea, ::file-selector-button { font: inherit; letter-spacing: inherit;
    color: inherit; border-radius: 0; background-color: transparent; opacity: 1; }
  button, [type="button"] { -webkit-appearance: button; background-image: none; }
  img, svg, video { display: block; max-width: 100%; height: auto; }
}
a { color: inherit; text-decoration: none; }
button { color: inherit; background: none; font: inherit; }
legend { color: unset; } mark { color: revert; background: transparent; } svg { color: currentColor; }
"""


def test_a_css_reset_passes(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, code = _verify(_project(enterprise, tmp_path, {"src/reset.css": RESET_CSS}))
    assert (env["status"], code, env["issues"], env["contrastDiagnostics"]["total"]) == (Status.PASS.value, 0, [], 0)


@pytest.mark.parametrize("element", [
    "<p style={{ color: 'inherit' }}>x</p>", "<p style={{ color: 'inherit', background: 'none' }}>x</p>",
    "<p style={{ backgroundColor: 'inherit' }}>x</p>", '<p className="text-inherit">x</p>',
    '<p className="text-current bg-transparent">x</p>', '<p className="bg-inherit">x</p>',
])
def test_an_element_without_its_own_colors_is_no_pair(enterprise: Path, tmp_path: Path, element: str  # noqa: F811
                                                      ) -> None:
    env, code = _verify(_project(enterprise, tmp_path, {"src/a.tsx": _tsx(element)}))
    assert (env["status"], code, env["contrastDiagnostics"]["total"]) == (Status.PASS.value, 0, 0)


@pytest.mark.parametrize("declarations", [
    "color: inherit; background: var(--ds-semantic-color-bg-page)", "color: inherit; background-color: inherit",
    "color: currentColor; background: Canvas", "color: unset; background: url(a.png)", "color: CanvasText",
    "color: transparent", "color: initial",
])
def test_an_unknown_text_color_on_a_painted_background_is_not_evaluated(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                                        declarations: str) -> None:
    env, _ = _verify(_project(enterprise, tmp_path, {"src/x.css": f".a {{ {declarations}; }}\n"}))
    assert env["status"] == Status.PARTIAL.value and env["contrastDiagnostics"]["total"] == 1


@pytest.mark.parametrize("element", [
    "<p style={{ color: 'inherit', backgroundColor: 'var(--ds-semantic-color-bg-page)' }}>x</p>",
    '<p className="text-inherit bg-[var(--ds-semantic-color-bg-page)]">x</p>',
])
def test_jsx_inherited_text_on_a_painted_background_is_not_evaluated(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                                     element: str) -> None:
    env, _ = _verify(_project(enterprise, tmp_path, {"src/a.tsx": _tsx(element)}))
    assert env["status"] == Status.PARTIAL.value and env["contrastDiagnostics"]["total"] == 1
