"""Story 8.4 AC 4, 5 (FR-31, FR-2; AD-6, AD-8, AD-16, AD-25; SA-13): leaving `.gemini/skills/` and `rollback`.

The alpha.1 repo is built by the CLI at `PRE_MOVE_COMMIT` (`tests.lifecycle_parity`) from the fixture Release r1; the
current CLI then updates it to r2. `update --apply` deletes the alpha.1 `.gemini/skills/` through the Transaction and
removes the folders it leaves empty; a Modified managed file there stops it (exit 4, nothing written). `rollback`
projects the Skills of the Runtime it restores, never those bundled with the CLI install.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.generated.workspace import is_git_checkout
from tests.ledger.cli import run_cli
from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_fake_consumer_zip
from tests.lifecycle_parity import pre_move_code_root

pytestmark = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
ROOT = Path(__file__).resolve().parents[1]
MANIFEST_REL = ".uxui/managed-files.json"
LOCK_REL = ".uxui/lock.json"
AGENTS, CLAUDE, GEMINI = ".agents/skills", ".claude/skills", ".gemini/skills"
BUILD_SKILL = "uxui-build/SKILL.md"
EXIT_CONFLICT = 4
VERSION_A, VERSION_B = "4.0.0-alpha.1", "4.0.0-alpha.2"


def _cli(cwd: Path, *args: str, code_root: Path | None = None) -> tuple[int, dict[str, Any]]:
    r = run_cli(*args, "--json", cwd=cwd, code_root=code_root)
    return r.returncode, json.loads(r.stdout)


def _release(rel: dict, key: str) -> tuple[str, str, str]:
    return str(rel[key]["consumerZip"]), rel[key]["consumerZipSha256"], rel[key]["version"]


def _tree(root: Path) -> dict[str, str]:
    return {p.relative_to(root).as_posix(): ("<dir>" if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest())
            for p in sorted(root.rglob("*"))}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def alpha1_gemini_repo(tmp_path_factory: pytest.TempPathFactory, two_releases: dict) -> Path:
    """Repo installed by the alpha.1 CLI for Claude Code and Gemini CLI: Skills in `.claude/` and `.gemini/`."""
    base = tmp_path_factory.mktemp("alpha1-gemini")
    repo = _make_sample_web_repo(base / "fixture")
    z1, s1, _ = _release(two_releases, "r1")
    code, env = _cli(base, "init", "--project", str(repo), "--agents", "claude,gemini", "--artifact", z1,
                     "--sha256", s1, "--apply", code_root=pre_move_code_root(base / "alpha1-cli"))
    assert code == 0, env
    manifest = json.loads((repo / MANIFEST_REL).read_text(encoding="utf-8"))
    assert manifest["schemaVersion"] == 1 and any(rel.startswith(GEMINI + "/") for rel in manifest["files"])
    return repo


def _update(tmp_path: Path, repo: Path, rel: dict, *extra: str) -> tuple[int, dict[str, Any]]:
    z2, s2, v2 = _release(rel, "r2")
    return _cli(tmp_path, "update", "--project", str(repo), "--to", v2, "--artifact", z2, "--sha256", s2, *extra)


@pytest.mark.history_parity
def test_story_8_4_update_removes_the_alpha1_gemini_folder_and_leaves_a_consistent_repo(
    tmp_path: Path, alpha1_gemini_repo: Path, two_releases: dict
) -> None:
    repo = tmp_path / "web-app"
    shutil.copytree(alpha1_gemini_repo, repo, symlinks=True)
    gemini_files = sorted(p.relative_to(repo).as_posix() for p in (repo / GEMINI).rglob("*") if p.is_file())
    code, plan = _update(tmp_path, repo, two_releases)
    assert code == 0, plan
    assert set(gemini_files) <= set(plan["filesDeleted"]) and ".gemini" in plan["directoriesToRemove"]
    code, env = _update(tmp_path, repo, two_releases, "--apply")
    assert code == 0, env
    assert env["transaction"]["state"] == "COMMITTED"
    assert not (repo / ".gemini").exists() and ".gemini/skills" in env["directoriesRemoved"]
    manifest = json.loads((repo / MANIFEST_REL).read_text(encoding="utf-8"))
    assert not [rel for rel in [*manifest["files"], *manifest["directories"]] if rel.startswith(".gemini")]
    assert (repo / AGENTS / BUILD_SKILL).is_file() and (repo / CLAUDE / BUILD_SKILL).is_file()
    _, status = _cli(tmp_path, "status", "--project", str(repo))
    assert status["pinMatch"] is True and status["managedDrift"]["modified"] == []
    assert status["managedDrift"]["missing"] == [] and status["incompleteTransaction"] is False


@pytest.mark.history_parity
def test_story_8_4_update_stops_on_a_modified_file_in_the_alpha1_gemini_folder(
    tmp_path: Path, alpha1_gemini_repo: Path, two_releases: dict
) -> None:
    repo = tmp_path / "web-app"
    shutil.copytree(alpha1_gemini_repo, repo, symlinks=True)
    edited = repo / GEMINI / BUILD_SKILL
    edited.write_text(edited.read_text(encoding="utf-8") + "\nMy own note.\n", encoding="utf-8")
    before = _tree(repo)
    code, env = _update(tmp_path, repo, two_releases, "--apply")
    assert (code, env["reasonCode"]) == (EXIT_CONFLICT, "MODIFIED_MANAGED_FILE"), env
    assert f"{GEMINI}/{BUILD_SKILL}" in env["paths"]
    assert _tree(repo) == before


def _runtime_with_build_skill(tmp_path: Path, version: str, text: str) -> tuple[Path, str]:
    """Fake Release whose Runtime ships `uxui-build` with `text` (A and B differ from each other and the CLI's)."""
    source = tmp_path / f"src-{version}"
    shutil.copytree(FAKE_CONSUMER_ROOT, source)
    (source / "skills/uxui-build").mkdir(parents=True)
    (source / "skills/uxui-build/SKILL.md").write_text(f"---\nname: uxui-build\n---\n{text}\n", encoding="utf-8")
    return build_fake_consumer_zip(tmp_path / f"zip-{version}", version, source=source)


def test_story_8_4_rollback_projects_the_skills_of_the_restored_runtime(tmp_path: Path) -> None:
    repo = _make_sample_web_repo(tmp_path / "fixture")
    za, sa = _runtime_with_build_skill(tmp_path, VERSION_A, "Runtime A")
    zb, sb = _runtime_with_build_skill(tmp_path, VERSION_B, "Runtime B")
    assert _cli(tmp_path, "init", "--project", str(repo), "--agents", "claude,codex", "--artifact", str(za),
                "--sha256", sa, "--apply")[0] == 0
    runtime_a = _sha(repo / "vendor/rulebook/skills" / BUILD_SKILL)
    assert _cli(tmp_path, "update", "--project", str(repo), "--to", VERSION_B, "--artifact", str(zb),
                "--sha256", sb, "--apply")[0] == 0
    bundled = _sha(ROOT / "skills" / BUILD_SKILL)
    assert len({runtime_a, _sha(repo / CLAUDE / BUILD_SKILL), bundled}) == 3  # A, B and the CLI install differ
    code, env = _cli(tmp_path, "rollback", "--project", str(repo), "--to", VERSION_A, "--apply")
    assert code == 0, env
    vendor_skills = repo / "vendor/rulebook/skills"
    manifest = json.loads((repo / MANIFEST_REL).read_text(encoding="utf-8"))
    projected = [rel for rel in manifest["files"] if rel.startswith((AGENTS, CLAUDE))]
    assert projected
    for rel in projected:
        sub = rel.split("/", 2)[2]
        assert _sha(repo / rel) == _sha(vendor_skills / sub) == manifest["files"][rel]["sha256"], rel
    assert _sha(repo / CLAUDE / BUILD_SKILL) == _sha(repo / AGENTS / BUILD_SKILL) == runtime_a
