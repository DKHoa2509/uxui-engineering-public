"""Feedback on alpha.10, points 15 and 18 and section D: custom properties built only from tokens, the background behind a
text, the class name `top`."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)

DS = "--ds-semantic-color-"
TEXT, PAGE, INVERSE = f"var({DS}text-primary)", f"var({DS}bg-page)", f"var({DS}bg-inverse)"
ASSUMED = "assumed: this file shows no background behind the text"


def _issues(enterprise: Path, tmp_path: Path, files: dict[str, str]) -> list[dict[str, Any]]:  # noqa: F811
    return list(_verify(_project(enterprise, tmp_path, files))[0]["issues"])


@pytest.mark.parametrize("css", [
    f":root {{ --row: {TEXT}; }} .a {{ color: var(--row); }}",
    f":root {{ --row: color-mix(in srgb, {TEXT} 8%, transparent); }} .a {{ background-color: var(--row); }}",
    f":root {{ --a: {TEXT}; --b: var(--a); }} .a {{ color: var(--b); }}",
], ids=["alias", "color-mix", "chain"])
def test_a_property_built_only_from_tokens_is_a_token(enterprise: Path, tmp_path: Path, css: str) -> None:  # noqa: F811
    assert _issues(enterprise, tmp_path, {"src/x.css": css + "\n"}) == []


def test_a_derived_token_is_known_in_the_other_files_of_the_app(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    assert _issues(enterprise, tmp_path, {"src/t.css": f":root {{ --row: {TEXT}; }}\n",
                                          "src/x.css": ".a { color: var(--row); }\n"}) == []


@pytest.mark.parametrize("css", [
    f":root {{ --row: {TEXT}; }} [data-theme=dark] {{ --row: #fff; }} .a {{ color: var(--row); }}",
    ":root { --a: var(--b); --b: var(--a); } .a { color: var(--a); }",
    f":root {{ --row: var({DS}no-such-token); }} .a {{ color: var(--row); }}",
    ".a { color: var(--nowhere); }",
], ids=["raw-in-one-theme", "cycle", "unknown-token", "undefined"])
def test_one_raw_or_unknown_part_keeps_the_name_unknown(enterprise: Path, tmp_path: Path, css: str) -> None:  # noqa: F811
    issues = _issues(enterprise, tmp_path, {"src/x.css": css + "\n"})
    assert any("Unknown token" in i["message"] for i in issues), issues


def _contrast(issues: list[dict[str, Any]]) -> list[str]:
    return [i["message"] for i in issues if i["ruleId"] == "A11Y-001"]


def test_a_text_is_measured_on_the_background_of_its_parent_rule(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    css = f".nav {{ background-color: {INVERSE}; }}\n.nav a {{ color: {TEXT}; }}\n"
    messages = _contrast(_issues(enterprise, tmp_path, {"src/x.css": css}))
    assert messages and all(ASSUMED not in m and "(line 1)" in m for m in messages), messages


def test_an_assumed_background_is_said(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    messages = _contrast(_issues(enterprise, tmp_path, {"src/x.css": f".a {{ color: {PAGE}; }}\n"}))
    assert messages and all(ASSUMED in m for m in messages), messages


def test_a_text_on_its_parent_background_that_passes_is_no_issue(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    inverse_text = f"var({DS}text-inverse)"
    css = f".nav {{ background-color: {INVERSE}; }}\n.nav a {{ color: {inverse_text}; }}\n"
    assert _contrast(_issues(enterprise, tmp_path, {"src/x.css": css})) == []


def _card(first: str, second: str) -> dict[str, str]:
    """Two rules paint the card a text stands on: the text is too weak on the background of the first one only."""
    return {"src/x.css": f"{first} {{ background-color: {INVERSE}; }}\n{second} {{ background-color: {PAGE}; }}\n"
                         f".page .card a {{ color: {TEXT}; }}\n"}


@pytest.mark.parametrize(("first", "second"), [(":where(.page) .card", ".card"), (".card", ".card")])
def test_the_later_of_two_equal_parent_backgrounds_counts(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                          first: str, second: str) -> None:
    """`:where()` adds no weight, as in a browser."""
    assert _contrast(_issues(enterprise, tmp_path, _card(first, second))) == []


@pytest.mark.parametrize(("first", "second"), [(".page .card", ".card"), (":is(#main, .card)", ".page .card")])
def test_the_more_specific_of_two_parent_backgrounds_counts(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                            first: str, second: str) -> None:
    """`:is()` weighs as much as its most specific argument, here an id."""
    messages = _contrast(_issues(enterprise, tmp_path, _card(first, second)))
    assert messages and all("(line 1)" in m for m in messages), messages


def test_top_is_a_class_name_of_the_repo(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = _verify(_project(enterprise, tmp_path, {"src/a.tsx": 'export const A = () => <div className="top">a</div>;\n'}))
    assert env["unresolvedTailwindClasses"] in (0, [], {}) and env["status"] == "PASS", env["reasonCodes"]
