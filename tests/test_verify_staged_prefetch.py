"""AD-13 (perf): a `staged` run asks git for the project's CSS files together, not one process a file."""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.app_scope_repos import enterprise_fixture
from tests.submodule_repos import commit, git
from tests.sweep_repos import sweep_repo, verify, write
from uxui_cli.verify import staged_index_view

CSS_FILES = 60
MAX_CAT_FILE_CALLS = 15  # whatever the number of files; one a file would be over CSS_FILES


@pytest.fixture(scope="module")
def enterprise(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return enterprise_fixture(tmp_path_factory)


def test_staged_run_reads_css_files_in_batches(enterprise: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo",
                      {f"src/many/c{i}.css": f".c{i} {{ margin: 0; }}\n" for i in range(CSS_FILES)}, release=True)
    write(repo, {f"packages/p{i}/package.json": f'{{"name": "p{i}"}}\n' for i in range(CSS_FILES)})
    commit(repo, "base")
    write(repo, {"src/many/c0.css": ".c0 { color: #ff0000; }\n"})
    git(repo, "add", "-A")
    calls: list[list[str]] = []
    run = subprocess.run

    def counting(argv: Any, *args: Any, **kw: Any) -> Any:
        if "cat-file" in argv:
            calls.append(list(argv))
        return run(argv, *args, **kw)
    monkeypatch.setattr(subprocess, "run", counting)
    env, code = verify(repo, scope="staged")
    assert (code, env["changedFiles"]) == (1, ["src/many/c0.css"]), env
    assert 0 < len(calls) <= MAX_CAT_FILE_CALLS, len(calls)


def test_prefetched_content_is_the_index_content(enterprise: Path, tmp_path: Path) -> None:
    repo = sweep_repo(enterprise, tmp_path / "repo", {"src/a.css": "/* a */\n", "src/b.css": "/* b */\n"}, release=True)
    commit(repo, "base")
    write(repo, {"src/a.css": "/* work tree */\n"})
    view = staged_index_view(repo, 60)
    view.prefetch(["src/a.css", "src/b.css", "src/a.css", "missing.css"])
    assert (view.read_text("src/a.css"), view.read_text("src/b.css")) == ("/* a */\n", "/* b */\n")
