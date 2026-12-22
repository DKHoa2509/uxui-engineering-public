"""A UTF-8 byte order mark (files written on Windows) is no character of a source: each reader of `verify` drops it.

A `tsconfig.json` with one keeps its aliases, a CSS file with one is parsed and still makes the App scope Tailwind v4,
and positions are those of the text without it. Files are read from disk or, for `--scope staged`, from the index.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.scope_git_repos import commit_all, git
from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import run_verify

BOM = "\ufeff"
TSCONFIG = json.dumps({"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"]}}})
STORY = "export const Page = () => <div style={{ color: '#123456' }} />;\n"
APP = "import { Page } from '@/Page.stories';\nexport const App = Page;\n"
TAILWIND_CSS = "@import \"tailwindcss\";\n.x { color: #123456; }\n"


def _run(repo: Path, staged: bool) -> dict[str, Any]:
    if not staged:
        return _verify(repo)[0]
    git(repo, "init", "-q")
    commit_all(repo)
    for rel in ("src/App.tsx", "src/Page.stories.tsx", "src/tw.css"):
        path = repo / rel
        if path.is_file():
            path.write_bytes(path.read_bytes() + b"\n")
    git(repo, "add", "-A")
    return run_verify(repo, scope="staged")[0]


@pytest.mark.parametrize("staged", [False, True], ids=["disk", "index"])
@pytest.mark.parametrize("bom", ["", BOM], ids=["plain", "bom"])
def test_tsconfig_keeps_its_aliases(enterprise: Path, tmp_path: Path, bom: str, staged: bool) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"tsconfig.json": bom + TSCONFIG, "src/App.tsx": APP,
                                           "src/Page.stories.tsx": STORY})
    assert {i["file"] for i in _run(repo, staged)["issues"]} == {"src/Page.stories.tsx"}


@pytest.mark.parametrize("staged", [False, True], ids=["disk", "index"])
@pytest.mark.parametrize("bom", ["", BOM], ids=["plain", "bom"])
def test_css_is_parsed_and_read_as_tailwind_v4(enterprise: Path, tmp_path: Path, bom: str,  # noqa: F811
                                               staged: bool) -> None:
    repo = _project(enterprise, tmp_path, {"src/tw.css": bom + TAILWIND_CSS,
                                           "src/App.tsx": "export const A = () => <p className=\"rounded-xs\" />;\n"})
    env = _run(repo, staged)
    assert env["unresolvedTailwindClasses"] == []  # `rounded-xs` is a v4 name
    assert [(i["line"], i["column"]) for i in env["issues"] if i["file"] == "src/tw.css"] == [(2, 13)]


@pytest.mark.parametrize("rel", ["src/a.css", "src/a.vue", "src/a.html"])
def test_first_line_positions_leave_the_mark_out(enterprise: Path, tmp_path: Path, rel: str) -> None:  # noqa: F811
    text = ".x{color:#123456}" if rel.endswith(".css") else "<style>.x{color:#123456}</style>"
    env = _run(_project(enterprise, tmp_path, {rel: BOM + text}), False)
    found = {(i["line"], i["column"]) for i in env["issues"] if i["file"] == rel and i.get("literal") == "#123456"}
    assert found == {(1, text.index("#") + 1)}
