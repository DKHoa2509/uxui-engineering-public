"""TR-11 (Story 5.7; FR-55, FR-11; AD-5, AD-13): the README pre-commit hook snippet works when copied verbatim.

The snippet is the fenced block after the marker `<!-- uxui:pre-commit-hook -->` in `README.md`. A test copies it to
`.git/hooks/pre-commit` of a temporary consumer repo; `uxui` on `PATH` is a shim that runs `uxui_cli.main` of this
checkout. Not a `test_verify*` module: `git commit` starts the hook, which starts the CLI (exec guard scope).
Post-fix-only: alpha.1 had no `--scope staged` and no hook snippet.
"""
from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from tests.regression import build_fixtures

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
HOOK_MARKER = "<!-- uxui:pre-commit-hook -->"
FENCE = "```"
GIT_TIMEOUT_SEC = 120
RAW_COLOR_CSS = ".x { color: #ff0000; }\n"
CLEAN_CSS = ".y { display: block; }\n"
SHIM = '#!/bin/sh\nexec "{python}" -c "import sys; from uxui_cli.main import main; sys.exit(main(sys.argv[1:]))" "$@"\n'


def _snippet() -> str:
    text = README.read_text(encoding="utf-8")
    assert HOOK_MARKER in text, "README has no pre-commit hook snippet"
    after = text.split(HOOK_MARKER, 1)[1]
    block = after.split(FENCE, 2)[1]
    return block.split("\n", 1)[1]  # drop the info string (`sh`)


def _executable(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


@pytest.fixture()
def consumer(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    _dist, fixtures = build_fixtures(ROOT, tmp_path / "fixtures")
    repo = Path(shutil.copytree(fixtures / "enterprise", tmp_path / "repo"))
    home, bin_dir = tmp_path / "home", tmp_path / "bin"
    home.mkdir()
    bin_dir.mkdir()
    _executable(bin_dir / "uxui", SHIM.format(python=sys.executable))
    env = {"PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}", "HOME": str(home),
           "PYTHONPATH": str(ROOT), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
           "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
           "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid"}
    for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
        _git(repo, env, *args, check=True)
    _executable(repo / ".git" / "hooks" / "pre-commit", _snippet())
    return repo, env


def _git(repo: Path, env: dict[str, str], *args: str, check: bool = False) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=repo, env=env, check=check, capture_output=True, text=True,
                          timeout=GIT_TIMEOUT_SEC)


def test_tr11_hook_snippet_calls_only_uxui_and_needs_no_ci() -> None:
    commands = [ln.strip() for ln in _snippet().splitlines() if ln.strip() and not ln.strip().startswith("#")]
    assert commands and all(c.split()[0] == "uxui" for c in commands), commands
    assert any("verify" in c.split() and "--scope staged" in c for c in commands), commands
    assert not any(word in _snippet().lower() for word in ("github", "ci ", "workflow")), _snippet()


def test_tr11_pre_commit_hook_blocks_a_raw_colour_and_lets_a_clean_file_through(
        consumer: tuple[Path, dict[str, str]]) -> None:
    repo, env = consumer
    (repo / "src" / "raw.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
    _git(repo, env, "add", "src/raw.css", check=True)
    blocked = _git(repo, env, "commit", "-q", "-m", "raw colour")
    assert blocked.returncode != 0, blocked.stdout + blocked.stderr
    _git(repo, env, "rm", "-q", "--cached", "src/raw.css", check=True)
    (repo / "src" / "raw.css").unlink()
    (repo / "src" / "clean.css").write_text(CLEAN_CSS, encoding="utf-8")
    _git(repo, env, "add", "src/clean.css", check=True)
    passed = _git(repo, env, "commit", "-q", "-m", "clean")
    assert passed.returncode == 0, passed.stdout + passed.stderr
