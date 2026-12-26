"""alpha.13 items 3a and 3b: files and strings that write HTML and no Source adapter reads are never clean by omission.

Each case runs a copy of the staged Reference consumer `enterprise` in process (`tests/app_scope_repos.py`).
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import (enterprise_fixture, git_commit_all, read_config, release_repo, scope_excluded, verify,
                                   write_config)
from uxui_cli.config import convert_config

UNSUPPORTED = "UNSUPPORTED_SOURCE_FILE"
UNANALYZED = "CLASS_EXPRESSION_UNANALYZED"
PAGE = "<?php get_header(); ?>\n<main><p>x</p></main>\n"
CONTROLLER = "<?php\nclass PostController { public $x = '<div>'; }\n"
NO_UI = {"platform": "no-ui", "profiles": [], "sourceRoots": [], "adapters": [],
         "accessibility": {"target": "not-applicable", "scope": ["no-ui-backend-only"]}}


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def _repo(enterprise: Path, tmp_path: Path, files: dict[str, str]) -> Path:
    repo = release_repo(enterprise, tmp_path / "r")
    _write(repo, files)
    return repo


def _write(repo: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")


def _unsupported(env: dict[str, Any]) -> list[str]:
    return [u["file"] for u in env["unsupportedFiles"]]


def test_a_template_with_html_makes_the_run_partial_and_release_refuses(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path, {"src/page.php": PAGE, "src/PostController.php": CONTROLLER,
                                        "src/nginx.conf.erb": "listen <%= port %>;\n", "src/nav.pug": "nav\n"})
    code, env = verify(capsys, repo)
    assert (code, env["status"], env["reasonCode"]) == (0, "PARTIAL", UNSUPPORTED), env
    assert _unsupported(env) == ["src/nav.pug", "src/page.php"] and env["conformanceGaps"] == []
    code, env = verify(capsys, repo, "--release")
    assert (code, env["certifiesFullRepo"]) == (3, False)


def test_templates_without_html_change_nothing(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path, {"src/PostController.php": CONTROLLER, "etc/nginx.conf.erb": "listen <%= port %>;\n",
                                        "gen/Service.ftl": "/** <p>doc</p> */ class ${name} {}\n"})
    code, env = verify(capsys, repo, "--release")
    assert (code, env["status"], env["uncoveredUiFileCount"]) == (0, "PASS", 0), env


def test_a_template_outside_the_source_roots_is_the_scope_gap(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = verify(capsys, _repo(enterprise, tmp_path, {"views/show.html.erb": "<p><%= x %></p>\n"}))
    assert (code, env["status"], _unsupported(env)) == (0, "NO_NEW_ISSUES", []), env
    assert scope_excluded(env) == [{"code": "SCOPE_EXCLUDED", "count": 1, "detail": "outside-source-roots"}]


@pytest.mark.parametrize("scope", ["changed", "staged"])
def test_a_changed_template_is_in_the_scope_file_and_a_changed_controller_is_not(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], scope: str) -> None:
    repo = _repo(enterprise, tmp_path, {"src/PostController.php": CONTROLLER})
    git_commit_all(repo)
    _write(repo, {"src/PostController.php": CONTROLLER + "// edit\n"})
    _git_add(repo, scope)
    _code, env = verify(capsys, repo, "--scope", scope)
    assert (env["status"], env["reasonCode"]) == ("N/A", "NO_CHANGED_FILES"), env
    _write(repo, {"src/page.php": PAGE})
    _git_add(repo, scope)
    _code, env = verify(capsys, repo, "--scope", scope)
    assert (env["changedFiles"], _unsupported(env)) == (["src/page.php"], ["src/page.php"]), env
    assert env["status"] != "PASS" and env["changedFilesOutsideAppScope"] == 0


def _git_add(repo: Path, scope: str) -> None:
    if scope == "staged":
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)


def test_a_staged_run_judges_the_text_of_the_index(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path, {"src/page.php": CONTROLLER})
    git_commit_all(repo)
    _write(repo, {"src/page.php": PAGE})
    _git_add(repo, "staged")
    _write(repo, {"src/page.php": CONTROLLER})  # the work tree holds no HTML any more; the commit will
    _code, env = verify(capsys, repo, "--scope", "staged")
    assert _unsupported(env) == ["src/page.php"], env


def test_no_ui_with_mail_templates_stays_not_applicable_and_says_so(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path, {"mail/welcome.hbs": "<p>Hi {{ name }}</p>\n"})
    for path in sorted((repo / "src").iterdir()):
        path.unlink()
    write_config(repo, {**read_config(repo), **NO_UI})
    code, env = verify(capsys, repo)
    assert (code, env["status"]) == (0, "N/A"), env
    (warning,) = env["warnings"]
    assert (warning["code"], warning["count"]) == ("SCOPE_EXCLUDED", 1) and "mail/welcome.hbs" in warning["message"]


# --- 3b: HTML in strings, Angular bindings ------------------------------------------------------------------------------

LIT = "import { LitElement, html } from 'lit';\nclass A extends LitElement { render() { return html`<p>x</p>`; } }\n"
COMPONENT = "@Component({ selector: 'app-a', template: `<div [ngClass]=\"c\"></div>` })\nexport class A {}\n"


def _partial(env: dict[str, Any]) -> dict[str, list[str]]:
    return {p["file"]: p.get("notRead", []) for p in env["partialFiles"]}


@pytest.mark.parametrize("adapters", [["css-html", "jsx"], ["css-html"]])
@pytest.mark.parametrize("workers", [1, 2])
def test_html_in_strings_is_partial_and_named_whatever_the_adapters(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], adapters: list[str], workers: int) -> None:
    repo = _repo(enterprise, tmp_path, {"src/a.ts": LIT, "src/b.component.ts": COMPONENT, "src/plain.ts": "export const x = 1;\n",
                                        "src/b.component.spec.ts": COMPONENT})
    cfg = convert_config(read_config(repo))[0]  # `verify` is a key of schema 2
    write_config(repo, {**cfg, "adapters": adapters, "verify": {"workers": workers}})
    for _ in range(2):  # a warm verify cache says the same
        code, env = verify(capsys, repo)
        assert (code, env["status"], env["reasonCode"], env["issues"]) == (0, "PARTIAL", UNANALYZED, []), env
        assert _partial(env) == {"src/a.ts": ["HTML in a template string tagged `html`"],
                                 "src/b.component.ts": ["HTML in the string of `template:`"]}


def test_angular_bindings_in_a_page_are_named(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    page = '<div [ngClass]="c" [style.color]="d" (click)="go()">x</div>\n'
    _code, env = verify(capsys, _repo(enterprise, tmp_path, {"src/a.component.html": page}))
    assert _partial(env) == {"src/a.component.html": ["Angular binding [ngClass]", "Angular binding [style.x]",
                                                      "Angular binding (click)"]}


def test_other_partial_files_keep_their_shape_and_other_strings_are_not_markup(
        enterprise: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(enterprise, tmp_path, {"src/a.jsx": "export const A = (p) => <p className={p.c}>x</p>;\n",
                                        "src/b.ts": "export const q = sql`<div>`; const o = { template: './a.html' };\n",
                                        "src/c.html": '<p *ngIf="a" [title]="t">x</p>\n'})
    write_config(repo, {**convert_config(read_config(repo))[0], "adapters": ["css-html", "jsx"]})
    _code, env = verify(capsys, repo)
    (entry,) = env["partialFiles"]
    assert entry["file"] == "src/a.jsx" and "notRead" not in entry, env["partialFiles"]
