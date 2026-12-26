"""Tests that start from an alpha.1 install or an old commit, both built here from this checkout (no git history).

- Story 8.7 AC 6 (line endings: `tests/test_managed_block_upgrade.py`): `update` replaces the alpha.1 Managed block and
  stops on one the user edited. Here the alpha.1 block is written with `hosts.legacy_managed_instruction_body` (the
  alpha.1 body the CLI keeps for recovery) into a repo the current CLI installed, and its hash recorded in the
  Ownership manifest.
- Story 8.4 AC 4 (`rollback`: `tests/test_skill_projection_migration.py`): `update` removes the alpha.1
  `.gemini/skills/` folder and stops on a Modified managed file in it. Here the alpha.1 folder is a copy of the Skill
  projection, listed in the Ownership manifest as alpha.1 did.
- SA-18 (shipped files: `tests/test_managed_block_complete.py`): the Vietnamese-letter scan fails on the file of the
  commit before the story and passes on the commit after. Here on a two-commit git repository built in `tmp_path`.
Lock and manifest are put in their alpha.1 form (`tests.lifecycle_parity.scenario.alpha1_format`).
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.generated.workspace import commit_all, git
from tests.ledger.cli import run_cli
from tests.lifecycle_parity.scenario import alpha1_format
from uxui_cli import hosts
from uxui_cli.lifecycle import merge_managed_block

LOCK_REL, MANIFEST_REL = ".uxui/lock.json", ".uxui/managed-files.json"
START_MARKER, END_MARKER = '<!-- uxui:managed:start id="uxui-core" -->', '<!-- uxui:managed:end id="uxui-core" -->'
ALPHA1_LAST_LINE = "- Do not edit generated files under `vendor/rulebook/` or `.uxui/lock.json` manually."
AGENTS, CLAUDE, GEMINI = ".agents/skills", ".claude/skills", ".gemini/skills"
BUILD_SKILL = "uxui-build/SKILL.md"
EXIT_CONFLICT = 4
# Old and new AGENTS.md of the synthetic two-commit history (SA-18): Vietnamese before the story, English after.
OLD_AGENTS_TEXT = "# Hướng dẫn\n\nĐọc `design.config.json` trước khi sửa giao diện.\n"
NEW_AGENTS_TEXT = "# Instructions\n\nRead `design.config.json` before UI edits.\n"


def _cli(cwd: Path, *args: str) -> tuple[int, dict[str, Any]]:
    r = run_cli(*args, "--json", cwd=cwd)
    return r.returncode, json.loads(r.stdout)


def _read(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def _install(base: Path, rel: dict, agents: str) -> Path:
    repo = _make_sample_web_repo(base / "fixture")
    (repo / "CLAUDE.md").write_text("# Team notes\n", encoding="utf-8", newline="\n")
    r1 = rel["r1"]
    code, env = _cli(base, "init", "--project", str(repo), "--agents", agents, "--artifact", str(r1["consumerZip"]),
                     "--sha256", r1["consumerZipSha256"], "--apply")
    assert code == 0, env
    return repo


def _to_alpha1_format(repo: Path) -> None:
    for rel in (LOCK_REL, MANIFEST_REL):
        _write(repo / rel, alpha1_format(_read(repo / rel)))


def _update(tmp_path: Path, repo: Path, rel: dict, *extra: str) -> tuple[int, dict[str, Any]]:
    r2 = rel["r2"]
    return _cli(tmp_path, "update", "--project", str(repo), "--to", r2["version"], "--artifact", str(r2["consumerZip"]),
                "--sha256", r2["consumerZipSha256"], *extra)


def _copy(tmp_path: Path, repo: Path) -> Path:
    dst = tmp_path / "web-app"
    shutil.copytree(repo, dst, symlinks=True)
    return dst


def _block(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    return text[text.index(START_MARKER):text.index(END_MARKER)]


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): ("<dir>" if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest())
            for p in sorted(root.rglob("*"))}


@pytest.fixture(scope="module")
def alpha1_block_repo(tmp_path_factory: pytest.TempPathFactory, two_releases: dict) -> Path:
    """Current install of r1 whose CLAUDE.md holds the alpha.1 Managed block, its hash in the manifest."""
    base = tmp_path_factory.mktemp("synthetic-block")
    repo = _install(base, two_releases, "claude")
    manifest = _read(repo / MANIFEST_REL)
    claude = repo / "CLAUDE.md"
    legacy = hosts.legacy_managed_instruction_body(two_releases["r1"]["version"], ["claude"], [])
    recorded = manifest["managedBlocks"]["CLAUDE.md"]["blockSha256"]
    out, block_sha = merge_managed_block(claude.read_bytes(), legacy, rel="CLAUDE.md", expected_prev_block_sha=recorded)
    claude.write_bytes(out)
    manifest["managedBlocks"]["CLAUDE.md"]["blockSha256"] = block_sha
    _write(repo / MANIFEST_REL, manifest)
    _to_alpha1_format(repo)
    block = _block(claude)
    assert block.rstrip("\n").endswith(ALPHA1_LAST_LINE) and len(block.strip("\n").split("\n")) == 8  # marker + 7
    return repo


def test_story_8_7_synthetic_update_replaces_the_alpha1_block_with_the_three_section_block(
    tmp_path: Path, alpha1_block_repo: Path, two_releases: dict
) -> None:
    repo = _copy(tmp_path, alpha1_block_repo)
    code, env = _update(tmp_path, repo, two_releases, "--apply")
    assert code == 0, env
    body = _block(repo / "CLAUDE.md")[len(START_MARKER):].strip("\n")
    assert hosts.managed_body_errors(body) == []
    assert (repo / "CLAUDE.md").read_text(encoding="utf-8").startswith("# Team notes\n")


def test_story_8_7_synthetic_update_stops_on_a_hand_edited_alpha1_block(
    tmp_path: Path, alpha1_block_repo: Path, two_releases: dict
) -> None:
    repo = _copy(tmp_path, alpha1_block_repo)
    claude = repo / "CLAUDE.md"
    claude.write_text(claude.read_text(encoding="utf-8").replace(ALPHA1_LAST_LINE, "- My own rule."), encoding="utf-8")
    before = hashlib.sha256(claude.read_bytes()).hexdigest()
    code, env = _update(tmp_path, repo, two_releases, "--apply")
    assert code == EXIT_CONFLICT and env["reasonCode"] == "MODIFIED_MANAGED_BLOCK", env
    assert hashlib.sha256(claude.read_bytes()).hexdigest() == before


@pytest.fixture(scope="module")
def alpha1_gemini_repo(tmp_path_factory: pytest.TempPathFactory, two_releases: dict) -> Path:
    """Current install of r1 for Claude Code and Gemini CLI plus the alpha.1 `.gemini/skills/` projection, managed."""
    base = tmp_path_factory.mktemp("synthetic-gemini")
    repo = _install(base, two_releases, "claude,gemini")
    manifest = _read(repo / MANIFEST_REL)
    for rel, meta in sorted(manifest["files"].items()):
        if rel.startswith(AGENTS + "/"):
            target = GEMINI + rel[len(AGENTS):]
            (repo / target).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(repo / rel, repo / target)
            manifest["files"][target] = dict(meta)
    _write(repo / MANIFEST_REL, manifest)
    _to_alpha1_format(repo)
    alpha1 = _read(repo / MANIFEST_REL)
    assert alpha1["schemaVersion"] == 1 and any(rel.startswith(GEMINI + "/") for rel in alpha1["files"])
    return repo


def test_story_8_4_synthetic_update_removes_the_alpha1_gemini_folder_and_leaves_a_consistent_repo(
    tmp_path: Path, alpha1_gemini_repo: Path, two_releases: dict
) -> None:
    repo = _copy(tmp_path, alpha1_gemini_repo)
    gemini_files = sorted(p.relative_to(repo).as_posix() for p in (repo / GEMINI).rglob("*") if p.is_file())
    code, plan = _update(tmp_path, repo, two_releases)
    assert code == 0, plan
    assert set(gemini_files) <= set(plan["filesDeleted"]) and ".gemini" in plan["directoriesToRemove"]
    code, env = _update(tmp_path, repo, two_releases, "--apply")
    assert code == 0, env
    assert env["transaction"]["state"] == "COMMITTED"
    assert not (repo / ".gemini").exists() and ".gemini/skills" in env["directoriesRemoved"]
    manifest = _read(repo / MANIFEST_REL)
    assert not [rel for rel in [*manifest["files"], *manifest["directories"]] if rel.startswith(".gemini")]
    assert (repo / AGENTS / BUILD_SKILL).is_file() and (repo / CLAUDE / BUILD_SKILL).is_file()
    _, status = _cli(tmp_path, "status", "--project", str(repo))
    assert status["pinMatch"] is True and status["managedDrift"]["modified"] == []
    assert status["managedDrift"]["missing"] == [] and status["incompleteTransaction"] is False


def test_story_8_4_synthetic_update_stops_on_a_modified_file_in_the_alpha1_gemini_folder(
    tmp_path: Path, alpha1_gemini_repo: Path, two_releases: dict
) -> None:
    repo = _copy(tmp_path, alpha1_gemini_repo)
    edited = repo / GEMINI / BUILD_SKILL
    edited.write_text(edited.read_text(encoding="utf-8") + "\nMy own note.\n", encoding="utf-8")
    before = _tree(repo)
    code, env = _update(tmp_path, repo, two_releases, "--apply")
    assert (code, env["reasonCode"]) == (EXIT_CONFLICT, "MODIFIED_MANAGED_FILE"), env
    assert f"{GEMINI}/{BUILD_SKILL}" in env["paths"]
    assert _tree(repo) == before


def test_sa18_synthetic_the_scan_fails_on_the_commit_before_the_story(tmp_path: Path) -> None:
    repo = tmp_path / "history"
    repo.mkdir()
    git(repo, "init", "-q")
    (repo / "AGENTS.md").write_text(OLD_AGENTS_TEXT, encoding="utf-8", newline="\n")
    commit_all(repo, "before the story")
    (repo / "AGENTS.md").write_text(NEW_AGENTS_TEXT, encoding="utf-8", newline="\n")
    commit_all(repo, "the story")
    old = git(repo, "show", "HEAD~1:AGENTS.md").stdout
    new = git(repo, "show", "HEAD:AGENTS.md").stdout
    assert hosts.vietnamese_letters(old), "the AGENTS.md before the story is Vietnamese: the scan must fail there"
    assert hosts.vietnamese_letters(new) == []
