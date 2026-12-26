"""Plan alpha.13, 1d, 1f to 1i: what a file needs of the other files of its App scope, and names from data."""
from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import VERIFY_CHECKS, CheckContext, ElementFact, css_facts, html_facts, jsx_facts

USE = "@media (--phone) { .a { opacity: 1; } }\n"
STYLED = ".f select { border: 1px solid; }\n"


def _env(enterprise: Path, tmp_path: Path, files: dict[str, str]) -> dict[str, Any]:  # noqa: F811
    return _verify(_project(enterprise, tmp_path, files))[0]


def test_a_custom_media_is_read_where_it_is_declared(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env = _env(enterprise, tmp_path, {"src/a.css": USE, "src/m.css": "@custom-media --phone (width < 48rem);\n"})
    assert (env["status"], env["issues"], env["partialFiles"]) == ("PASS", [], [])


def test_a_wrong_width_is_told_once_at_its_declaration(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env = _env(enterprise, tmp_path, {"src/a.css": USE, "src/b.css": USE,
                                      "src/m.css": "@custom-media --phone (max-width: 700px);\n"})
    assert [(i["file"], i["line"]) for i in env["issues"]] == [("src/m.css", 1)]


def test_a_custom_media_nobody_declares_is_named(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    assert _env(enterprise, tmp_path, {"src/a.css": USE})["status"] == "PARTIAL"
    assert ["--phone" in d.message for d in css_facts(USE, "a.css").diagnostics] == [True]


@pytest.mark.parametrize(("reset", "found"), [
    ("select { appearance: none; }\n", 0),
    ("@layer base { select { appearance: none; } }\n", 0),
    (".btn { appearance: none; }\n", 1),
    ("@media (max-width: 48rem) { select { appearance: none; } }\n", 1),
])
def test_a_reset_in_another_file_counts(enterprise: Path, tmp_path: Path, reset: str, found: int) -> None:  # noqa: F811
    # The `app.css` of the Reference consumer has a reset of its own.
    env = _env(enterprise, tmp_path, {"src/app.css": ".x { opacity: 1; }\n", "src/f.css": STYLED, "src/z.css": reset})
    assert len([i for i in env["issues"] if i["checkId"] == "select-appearance"]) == found


@pytest.mark.parametrize(("css", "found"), [
    (STYLED + "@media (max-width: 48rem) { select { appearance: none; } }", 1),
    (STYLED + "@container (width < 48rem) { select { appearance: none; } }", 1),
    (STYLED + "@media screen { select { appearance: none; } }", 0),
    (STYLED + "@media (forced-colors: none) { select { appearance: none; } }", 0),
    (STYLED + "@supports (appearance: none) { select { appearance: none; } }", 0),
    ("@media (max-width: 48rem) { select { appearance: none; border: 1px solid; } }", 0),
])
def test_a_narrower_reset_does_not_count_outside(css: str, found: int) -> None:
    check = next(c for c in VERIFY_CHECKS if c.check_id == "select-appearance")
    source = css_facts(css, "a.css")
    assert len(check.run(source.of_kinds(check.fact_kinds), (), CheckContext(Path(), Path("a.css")))) == found


@pytest.mark.parametrize(("inside", "content"), [
    ("{label}", "data"), ("{t.close}", "data"), ('{t("close")}', "data"), ("{`${a}`}", "data"),
    ('{on ? "a" : "b"}', "named"), ("{on ? <b>x</b> : <i>y</i>}", "named"), ('{a + " x"}', "named"), ("Close {n}", "named"),
    ("{icon}", "unknown"), ("{children}", "unknown"), ("{items.map(f)}", "unknown"), ("{renderLabel()}", "unknown"),
    ('{on ? "a" : ""}', "unknown"), ("{on && <Dot />}", "unknown"), ("<X />", "unknown"), ("<X />{label}", "data"),
    ("{null}", "none"), ('{""}', "none"),
])
def test_what_names_a_button(inside: str, content: str) -> None:
    facts = jsx_facts(f"export const A = () => <button>{inside}</button>;\n", "a.tsx").facts
    assert [f.content for f in facts if isinstance(f, ElementFact) and f.tag == "button"] == [content]


@pytest.mark.parametrize(("text", "found"), [
    ("<button></button>", 1), ("<button hidden></button>", 0), ("<div hidden><button></button></div>", 0),
    ("<template><button></button></template>", 0), ('<button hidden="until-found"></button>', 1),
    ("<button>{{ label }}</button>", 0),
])
def test_an_empty_button_nobody_sees_is_a_note(text: str, found: int) -> None:
    source = html_facts(text, "a.html")
    assert _names(source, "a.html") == found


@pytest.mark.parametrize(("attributes", "found"), [("hidden", 0), ("hidden={true}", 0), ("hidden={x}", 1), ("", 1)])
def test_an_empty_button_in_jsx(attributes: str, found: int) -> None:
    assert _names(jsx_facts(f"export const A = () => <button {attributes} />;\n", "a.tsx"), "a.tsx") == found


def _names(source: Any, rel: str) -> int:
    check = next(c for c in VERIFY_CHECKS if c.check_id == "control-name")
    return len(check.run(source.of_kinds(check.fact_kinds), source.diagnostics, CheckContext(Path(), Path(rel))))


def test_names_from_data_are_counted_and_not_listed(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env = _env(enterprise, tmp_path, {"src/a.tsx": "export const A = () => <><button>{label}</button>\n<button>{icon}</button>"
                                                   "\n<button hidden /></>;\n"})
    assert env["consistencySignals"]["controlNamesFromData"] == [{"appScope": "default", "count": 1}]
    assert [i["lines"] for i in env["consistencySignals"]["controlNamesToReview"]] == [[2, 3]]


def test_verify_leaves_the_index_of_the_project_alone(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {})
    for args in (["init", "-q"], ["add", "."]):
        subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)
    index = repo / ".git" / "index"
    page = repo / "src" / "app.css"
    page.write_bytes(page.read_bytes())  # a new time, the same bytes: `git status` would refresh the index
    before = hashlib.sha256(index.read_bytes()).hexdigest()
    _verify(repo)
    assert hashlib.sha256(index.read_bytes()).hexdigest() == before
