"""Audit 2026-12-22 items 23 and 24 (A11Y-001; FR-57): `declaration-contrast` does not decide text on an image or a
gradient, and it checks a rule only in the themes its selector applies in, never the rule of a disabled component."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.contrast_fixtures import TOKEN_DIR
from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from tests.token_bridge_fixtures import bridged_project, full_bridge_doc
from uxui_cli.tokens import contrast_ratio, framework_colors
from uxui_cli.verify import DECLARATION_CONTRAST_CHECK_ID, MAX_COLOR_VALUE_LENGTH

DS = "--ds-semantic-color-"
TEXT, PAGE, DIVIDER = f"var({DS}text-primary)", f"var({DS}bg-page)", f"var({DS}border-divider)"
# 7.7:1 in the dark theme, 1.3:1 in the light one.
DARK_ONLY = f"color: var({DS}action-danger-active); background-color: var({DS}action-disabled-fg);"
GRADIENT = f"linear-gradient({PAGE}, {PAGE})"
IMAGE = "image-or-gradient"


def _run(enterprise: Path, tmp_path: Path, css: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:  # noqa: F811
    env, _ = _verify(_project(enterprise, tmp_path, {"src/x.css": css}))
    return [i for i in env["issues"] if i["checkId"] == DECLARATION_CONTRAST_CHECK_ID], env


def _causes(env: dict[str, Any]) -> list[str]:
    return [i["cause"] for i in env["contrastDiagnostics"]["items"]]


# --- item 23 ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("body", [
    f"color: {PAGE}; background-color: {TEXT}; background-image: {GRADIENT};",
    f"color: {PAGE}; background-image: {GRADIENT}; background-color: {TEXT};",
    f"color: {TEXT}; background-image: url(hero.png);",
    f"color: {PAGE}; background: {GRADIENT}; background-color: {TEXT};",  # the image of the shorthand stays
    f"color: {PAGE}; background: {TEXT}; background-image: {GRADIENT};",
    f"color: {PAGE}; background-image: {GRADIENT} !important; background: {TEXT};",
])
def test_text_on_an_image_is_not_evaluated_and_never_pass(enterprise: Path, tmp_path: Path, body: str  # noqa: F811
                                                          ) -> None:
    issues, env = _run(enterprise, tmp_path, f".a {{ {body} }}\n")
    assert issues == [] and _causes(env) == [IMAGE] and env["status"] == "PARTIAL"


@pytest.mark.parametrize("body", [
    f"color: {TEXT}; background-color: {PAGE}; background-image: none;",
    f"color: {TEXT}; background-image: {GRADIENT}; background: {PAGE};",  # the shorthand resets the image
    f"color: {TEXT}; background-color: {PAGE}; background-image: {GRADIENT}; background-image: initial;",
    f"background-image: {GRADIENT};",  # decoration: no text color, no pair
    f"background-image: linear-gradient({', '.join([PAGE] * (MAX_COLOR_VALUE_LENGTH // len(PAGE) + 1))});",
])
def test_no_image_behind_the_text_is_evaluated_as_before(enterprise: Path, tmp_path: Path, body: str  # noqa: F811
                                                         ) -> None:
    issues, env = _run(enterprise, tmp_path, f".a {{ {body} }}\n")
    assert issues == [] and _causes(env) == [] and env["status"] == "PASS", env["reasonCodes"]


def test_an_unknown_image_value_is_not_evaluated(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    issues, env = _run(enterprise, tmp_path, f".a {{ color: {TEXT}; background-image: inherit; }}\n")
    assert issues == [] and _causes(env) == ["unsupported-expression"] and env["status"] == "PARTIAL"


def test_low_contrast_without_an_image_is_still_an_issue(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    issues, _ = _run(enterprise, tmp_path, f".a {{ color: {PAGE}; background-image: none; background-color: {PAGE}; }}\n")
    assert [i["themes"] for i in issues] == [["dark", "light"]]


# --- item 24 ----------------------------------------------------------------------------------------------------------

def test_the_fixture_pair_is_low_in_the_light_theme_only() -> None:
    colors = framework_colors(TOKEN_DIR)
    ratios = {t: contrast_ratio(c[f"{DS}action-danger-active"][1], c[f"{DS}action-disabled-fg"][1])
              for t, c in colors.items()}
    assert ratios["dark"] > 4.5 > ratios["light"]


@pytest.mark.parametrize("selector", [
    '[data-theme="dark"] .a', "[data-theme=dark] > .a", ".a[data-theme='dark']", ':root[data-theme="dark"] .a .b',
    ':is([data-theme="dark"]) .a', ':where([data-theme="dark"], [data-theme="dark"] *) .a',
    '[data-theme="dark"] .a, [data-theme="dark"] .b', '[data-theme="light"] [data-theme="dark"] .a',
    '[data-theme="dark"] .a + .b',
])
def test_a_rule_of_one_theme_is_checked_in_that_theme(enterprise: Path, tmp_path: Path, selector: str  # noqa: F811
                                                      ) -> None:
    issues, env = _run(enterprise, tmp_path, f"{selector} {{ {DARK_ONLY} }}\n")
    assert issues == [] and env["status"] == "PASS", env["issues"]


def test_a_nested_rule_of_one_theme_is_checked_in_that_theme(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    issues, _ = _run(enterprise, tmp_path, f'.a {{ [data-theme="dark"] & {{ {DARK_ONLY} }} }}\n')
    assert issues == []


@pytest.mark.parametrize("selector", [
    ".a", '[data-theme="light"] .a', '[data-theme="dark"] .a, .b', ':not([data-theme="dark"]) .a', ":root .a",
    '[data-theme="dark"] + .a', '[data-theme="dark"] ~ .a .b', ':is([data-theme="dark"], .x) .a',
    '[data-theme="sepia"] .a', ':has([data-theme="dark"]) .a', '[data-theme="dark"] [data-theme="light"] .a',
    '[data-theme^="dark"] .a',
])
def test_a_rule_that_applies_in_the_light_theme_is_still_an_issue(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                                  selector: str) -> None:
    issues, _ = _run(enterprise, tmp_path, f"{selector} {{ {DARK_ONLY} }}\n")
    assert [i["themes"] for i in issues] == [["light"]]


@pytest.mark.parametrize("selector", [".a:disabled", ".a[disabled]", '.a[aria-disabled="true"]', "fieldset:disabled .a",
                                      ".a:disabled, .b[disabled]", ":is(.a, .b):disabled", ".a:is(:disabled, [disabled])"])
def test_the_rule_of_a_disabled_component_is_no_pair(enterprise: Path, tmp_path: Path, selector: str  # noqa: F811
                                                     ) -> None:
    issues, env = _run(enterprise, tmp_path, f"{selector} {{ color: {DIVIDER}; }}\n")
    assert issues == [] and _causes(env) == []


@pytest.mark.parametrize("selector", [".a", ".a:not(:disabled)", ".a:disabled, .b", '.a[aria-disabled="false"]',
                                      ".a:disabled + .b", ".a:enabled", ".disabled", ".a:is(:disabled, .b)"])
def test_the_rule_of_an_active_component_is_still_an_issue(enterprise: Path, tmp_path: Path, selector: str  # noqa: F811
                                                           ) -> None:
    issues, _ = _run(enterprise, tmp_path, f"{selector} {{ color: {DIVIDER}; }}\n")
    assert len(issues) == 1


BRIDGED_LOW = {"light": ":root", "dark": ".dark"}


@pytest.mark.parametrize(("selector", "themes", "want"), [
    (".a", BRIDGED_LOW, ["dark", "light"]),
    (".dark .a", BRIDGED_LOW, ["dark"]),
    ('[data-theme="dark"] .a', BRIDGED_LOW, ["dark"]),
    # `.dark` is also around the print theme's element: a rule under it applies there too.
    (".dark .a", {**BRIDGED_LOW, "print": ".dark .print-surface"}, ["dark", "print"]),
    (".dark .print-surface .a", {**BRIDGED_LOW, "print": ".dark .print-surface"}, ["print"]),
    ('[data-app="x"].dark .a', {"light": '[data-app="x"]', "dark": '[data-app="x"].dark'}, ["dark"]),
    ('[data-app="x"] .a', {"light": '[data-app="x"]', "dark": '[data-app="x"].dark'}, ["dark", "light"]),
])
def test_the_selectors_of_a_token_bridge_name_its_themes(enterprise: Path, tmp_path: Path, selector: str,  # noqa: F811
                                                         themes: dict[str, str], want: list[str]) -> None:
    css = f"{selector} {{ color: var(--background); background-color: var(--background); }}\n"
    env, _ = _verify(bridged_project(enterprise, tmp_path, {"src/x.css": css}, full_bridge_doc(themes=themes)))
    [issue] = [i for i in env["issues"] if i["checkId"] == DECLARATION_CONTRAST_CHECK_ID and i["file"] == "src/x.css"]
    assert issue["themes"] == want
