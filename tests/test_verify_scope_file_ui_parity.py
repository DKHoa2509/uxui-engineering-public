"""`--scope changed` and `--scope staged` select the same File UI for the same change (PRD §3 File UI; AD-13; FR-22).

PRD §3: a file in the Framework test/story globs is File UI when a file outside the globs imports it, directly or
through a `tsconfig` `paths` alias; the definition does not depend on the run. A staged run reads the import graph's
inputs from the index (AD-13): it used to read ahead only the sources and the files named `tsconfig.json` /
`jsconfig.json`, so an alias declared in a relative `extends` target (`tsconfig.base.json`) was lost and the staged
run left out a test/story file the changed run checked. With the whole change staged and the work tree equal to the
index, both runs must check the same files. This module's name starts with `test_verify`: `exec_guard` allows `git`.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.scope_git_repos import commit_all, git
from tests.sweep_repos import sweep_repo, verify, write
from tests.test_verify_jsx_run import enterprise  # noqa: F401  (module fixture)

RAW = "export const Page = () => <div style={{ color: '#123456' }} />;\n"
FILES = {
    "tsconfig.base.json": json.dumps({"compilerOptions": {"baseUrl": ".", "paths": {"@/*": ["src/*"]}}}),
    "tsconfig.json": json.dumps({"extends": "./tsconfig.base.json"}),
    "src/App.tsx": "import { Page } from '@/__tests__/Page';\nexport const App = () => <Page />;\n",
    "src/__tests__/Page.tsx": RAW,
    "src/__tests__/Only.test.tsx": RAW,
}
EDITS = {
    "src/App.tsx": FILES["src/App.tsx"] + "export const More = () => <b style={{ color: '#111111' }} />;\n",
    "src/__tests__/Page.tsx": RAW + "export const Two = () => <i style={{ color: '#222222' }} />;\n",
    "src/__tests__/Only.test.tsx": RAW + "export const Three = () => <i style={{ color: '#333333' }} />;\n",
}
# Reached through the alias of the `extends` target: File UI. `Only.test.tsx` is imported by no file: not File UI.
EXPECTED_CHECKED = ["src/App.tsx", "src/__tests__/Page.tsx"]


@pytest.mark.parametrize("alias_in", ["extends-target", "tsconfig"])
def test_changed_and_staged_select_the_same_file_ui(enterprise: Path, tmp_path: Path,  # noqa: F811
                                                    alias_in: str) -> None:
    files = dict(FILES)
    if alias_in == "tsconfig":  # control: the alias in `tsconfig.json` itself already worked in both scopes
        files["tsconfig.json"], files["tsconfig.base.json"] = files["tsconfig.base.json"], "{}"
    project = sweep_repo(enterprise, tmp_path / "repo", files)
    git(project, "init", "-q")
    base = commit_all(project)
    write(project, EDITS)
    git(project, "add", *EDITS)
    changed = verify(project, scope="changed", base=base)[0]
    staged = verify(project, scope="staged")[0]
    assert changed["checkedFiles"] == staged["checkedFiles"] == EXPECTED_CHECKED
    assert {i["file"] for i in changed["issues"]} == {i["file"] for i in staged["issues"]}
    assert changed["status"] != "PASS" and staged["status"] != "PASS"  # a narrow run is never PASS (AD-13)
