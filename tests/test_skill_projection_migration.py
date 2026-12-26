"""Story 8.4 AC 5 (FR-31, FR-2; AD-6, AD-8, AD-16; SA-13): `rollback` projects the Skills of the Runtime it restores.

Never those bundled with the CLI install. `update` leaving `.gemini/skills/` (AC 4): `tests/test_alpha1_install_synthetic.py`.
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

pytestmark = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
ROOT = Path(__file__).resolve().parents[1]
MANIFEST_REL = ".uxui/managed-files.json"
AGENTS, CLAUDE = ".agents/skills", ".claude/skills"
BUILD_SKILL = "uxui-build/SKILL.md"
VERSION_A, VERSION_B = "4.0.0-alpha.1", "4.0.0-alpha.2"


def _cli(cwd: Path, *args: str) -> tuple[int, dict[str, Any]]:
    r = run_cli(*args, "--json", cwd=cwd)
    return r.returncode, json.loads(r.stdout)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
