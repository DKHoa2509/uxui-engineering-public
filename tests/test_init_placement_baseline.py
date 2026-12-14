"""TR-08, TR-18 and TR-19 regression (Story 5.6; FR-55; AD-6, AD-8, AD-9, AD-16): where `init` writes, and
what its plan says before it writes.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init --project --agents --artifact
--sha256 --dry-run --apply --json`). The Release artifact is an alpha.1-format ZIP of the consumer content of the
Framework under test (`tests/test_verify_changed_scope_baseline.py`), so it holds the real `uxui-verify` Skill.

On alpha.1: `plannedFiles` was a list of paths and no field said which action each path gets (TR-08; the action is in
the added field `plannedFileActions`, `plannedFiles` keeps its alpha.1 shape); nothing warned about a git-ignored target (TR-18);
`paths.root` was not a config key, so seeded files could not leave the repo root (TR-19). TR-17 is post-fix-only:
alpha.1 `init` already stopped on a Framework Skill name held by an Unmanaged file (proof run on a1e18fb).
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip
from tests.test_verify_changed_scope_baseline import VERSION, _release_source

AGENTS = "claude,codex"
ROOT = "docs/uxui"
SEEDED_NAMES = ("governance/exceptions.json", "testing/performance-budget.json", "testing/support-matrix.json")
LEGACY_REFS = ("performanceBudgetRef", "supportMatrixRef", "exceptionRegisterRef")
GITIGNORE = "AGENTS.md\nCLAUDE.md\n.claude/\n.agents/\n"
CONSEQUENCE = "file này không đi theo git và không được chia sẻ qua clone"
GIT_TIMEOUT_SEC = 60


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _artifact(tmp_path: Path) -> tuple[Path, str]:
    return build_fake_consumer_zip(tmp_path / "dist", VERSION, source=_release_source(tmp_path / "src"))


def _init(project: Path, artifact: tuple[Path, str], *flags: str) -> subprocess.CompletedProcess[str]:
    return run_cli("init", "--project", project, "--artifact", artifact[0], "--sha256", artifact[1], "--json", *flags)


def _actions(env: dict[str, Any]) -> dict[str, Any]:
    """`plannedFileActions` as path -> action (alpha.1 has no such field: empty)."""
    return {item.get("path"): item.get("action") for item in env.get("plannedFileActions") or []
            if isinstance(item, dict)}


def test_tr08_dry_run_says_which_files_are_created_and_which_get_a_merged_block(tmp_path: Path) -> None:
    artifact = _artifact(tmp_path)
    project = tmp_path / "web-app"
    project.mkdir()
    for name in ("AGENTS.md", "CLAUDE.md"):
        (project / name).write_text("# Team rules\n", encoding="utf-8")
    proc = _init(project, artifact, "--agents", AGENTS, "--dry-run")
    actions = _actions(_envelope(proc))
    observed = (proc.returncode, actions.get("AGENTS.md"), actions.get("CLAUDE.md"),
                actions.get("design.config.json"), bool(actions) and None not in actions.values())
    assert observed == (0, "merge-managed-block", "merge-managed-block", "create", True), (
        f"{finding_marker('TR-08')} {observed}")


def test_tr18_dry_run_warns_about_gitignored_targets(tmp_path: Path) -> None:
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    artifact = _artifact(tmp_path)
    project = tmp_path / "web-app"
    project.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=project, check=True, capture_output=True, timeout=GIT_TIMEOUT_SEC)
    (project / ".gitignore").write_text(GITIGNORE, encoding="utf-8")
    proc = _init(project, artifact, "--agents", AGENTS, "--dry-run")
    warned = sorted((w.get("path"), w.get("consequence")) for w in _envelope(proc).get("warnings") or []
                    if isinstance(w, dict) and w.get("code") == "TARGET_GITIGNORED")
    expected = [(p, CONSEQUENCE) for p in (".agents/skills", ".claude/skills", "AGENTS.md", "CLAUDE.md")]
    observed = (proc.returncode, warned)
    assert observed == (0, expected), f"{finding_marker('TR-18')} {observed}"


def test_tr19_paths_root_moves_seeded_files_under_the_chosen_directory(tmp_path: Path) -> None:
    artifact = _artifact(tmp_path)
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    seed = _init(scratch, artifact, "--agents", AGENTS, "--dry-run")
    assert seed.returncode == 0, seed.stdout + seed.stderr
    diff = _envelope(seed)["configDiff"]
    cfg = json.loads("\n".join(ln[1:] for ln in diff.splitlines() if ln.startswith("+") and not ln.startswith("+++")))
    for legacy in LEGACY_REFS:
        cfg.pop(legacy, None)
    cfg["paths"] = {"root": ROOT}
    project = tmp_path / "web-app"
    project.mkdir()
    (project / "design.config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    proc = _init(project, artifact, "--dry-run")
    actions = _actions(_envelope(proc))
    observed = (proc.returncode, sorted(p for p in actions if str(p).endswith(SEEDED_NAMES)))
    assert observed == (0, [f"{ROOT}/{n}" for n in SEEDED_NAMES]), f"{finding_marker('TR-19')} {observed}"
