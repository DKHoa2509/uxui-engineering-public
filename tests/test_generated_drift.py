"""Story 1.3 AC 2-3 (TP-06): the CI drift check fails when a generated file is edited by hand (FR-38, AD-15)."""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import pytest

from tests.generated import CATALOG_REL, ROOT, commit_all, copy_tracked, git, init_repo, is_git_checkout, run_drift_check

pytestmark = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework")
WORKFLOW = ROOT / ".github/workflows/verify.yml"
SKILL_REL = "adapters/claude/skills/uxui-audit/SKILL.md"
DRIFT_COMMAND = "python tools/check_generated_drift.py"


@pytest.fixture(scope="module")
def base_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Scratch git repo holding the current tracked Framework files, committed once."""
    return init_repo(copy_tracked(tmp_path_factory.mktemp("drift") / "base"), "framework snapshot")


@pytest.fixture()
def repo(base_repo: Path, tmp_path: Path) -> Path:
    dest = tmp_path / "pr"
    git(tmp_path, "clone", "-q", "--no-local", str(base_repo), str(dest))
    return dest


def _hand_edit(repo: Path, rel: str) -> None:
    p = repo / rel
    lines = p.read_bytes().decode("utf-8").split("\n")
    lines[len(lines) // 2] += " hand edit"
    p.write_bytes("\n".join(lines).encode("utf-8"))
    commit_all(repo, f"hand-edit {rel}")


def test_tp06_drift_check_passes_on_a_commit_without_drift(repo: Path) -> None:
    r = run_drift_check(repo)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.startswith("OK:")
    assert git(repo, "status", "--porcelain").stdout == ""


def test_tp06_hand_edited_rule_index_fails_the_drift_check(repo: Path) -> None:
    _hand_edit(repo, "rule-index.json")
    r = run_drift_check(repo)
    assert r.returncode == 1, r.stdout + r.stderr
    assert re.search(r"^DRIFT rule-index\.json:", r.stdout, re.M), r.stdout


def test_tp06_hand_edited_adapter_skill_fails_the_drift_check(repo: Path) -> None:
    _hand_edit(repo, SKILL_REL)
    r = run_drift_check(repo)
    assert r.returncode == 1, r.stdout + r.stderr
    assert re.search(rf"^DRIFT {re.escape(SKILL_REL)}:", r.stdout, re.M), r.stdout


def test_tp06_generator_output_missing_from_git_fails_as_untracked(repo: Path) -> None:
    # A generator writes files that are neither in the catalog nor in git.
    shutil.rmtree(repo / "adapters/gemini/commands")
    catalog_path = repo / CATALOG_REL
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    catalog["files"] = {k: v for k, v in catalog["files"].items() if not k.startswith("adapters/gemini/commands/")}
    catalog_path.write_text(json.dumps(catalog, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    commit_all(repo, "drop generated gemini commands")
    r = run_drift_check(repo)
    assert r.returncode == 1, r.stdout + r.stderr
    assert re.search(r"^UNTRACKED adapters/gemini/commands/uxui/audit\.toml:", r.stdout, re.M), r.stdout


def test_story_1_3_drift_check_refuses_a_dirty_tree(repo: Path) -> None:
    (repo / "scratch.txt").write_text("x\n", encoding="utf-8")
    r = run_drift_check(repo)
    assert r.returncode == 2
    assert "not clean" in r.stderr and "scratch.txt" in r.stderr


def test_story_1_3_ci_runs_the_drift_check_on_every_pr() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    step = re.search(r"- name: generated-drift.*?(?=\n      - |\Z)", text, re.S)
    assert step, "verify.yml has no `generated-drift` step"
    assert DRIFT_COMMAND in step.group(0)
    # The step sits in the `verify` job, which runs for `pull_request` events.
    assert re.search(r"^on:\n  pull_request:", text, re.M)
    assert text.index("\n  verify:") < text.index("generated-drift") < text.index("\n  browser-and-negative:")
