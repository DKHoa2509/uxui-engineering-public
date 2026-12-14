"""Story 5.6 (FR-55; AD-6, AD-7, AD-8, AD-9, AD-16): seeded files follow `paths`, the plan says what each write is.

Post-fix tests (`fixTests` of TR-08, TR-18, TR-19; tests of TR-20, post-fix-only): they call `uxui_cli` in process.
The `baseline-cli` side lives in `tests/test_init_placement_baseline.py`.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.cli import main
from uxui_cli.lifecycle import write_seeded_drafts

ROOT = "docs/uxui"
SEEDED_NAMES = ("governance/exceptions.json", "testing/performance-budget.json", "testing/support-matrix.json")
ACTIONS = {"create", "merge-managed-block", "replace-managed", "skip-seeded"}
GIT_TIMEOUT_SEC = 60
GITIGNORED_CONSEQUENCE = "file này không đi theo git và không được chia sẻ qua clone"  # AC wording (TR-18)
TEAM_TEXT = "# Team rules\n\nKeep this.\n"


def _run(capsys: pytest.CaptureFixture[str], repo: Path, *flags: str) -> tuple[int, dict[str, Any]]:
    code = main(["init", "--project", str(repo), "--json", *flags])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    return code, env


def _default_config(capsys: pytest.CaptureFixture[str], scratch: Path) -> dict[str, Any]:
    scratch.mkdir(parents=True)
    code, env = _run(capsys, scratch, "--agents", "claude,codex", "--dry-run")
    assert code == 0, env
    lines = [ln[1:] for ln in env["configDiff"].splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    cfg: dict[str, Any] = json.loads("\n".join(lines))
    return cfg


def _repo_with_config(capsys: pytest.CaptureFixture[str], tmp_path: Path, paths: dict[str, str]) -> Path:
    cfg = _default_config(capsys, tmp_path / "scratch")
    for legacy in ("performanceBudgetRef", "supportMatrixRef", "exceptionRegisterRef"):
        cfg.pop(legacy, None)
    cfg["paths"] = paths
    repo = tmp_path / "web-app"
    repo.mkdir()
    (repo / "design.config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return repo


def _actions(env: dict[str, Any]) -> dict[str, str]:
    return {e["path"]: e["action"] for e in env["plannedFileActions"]}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, timeout=GIT_TIMEOUT_SEC)


def test_ac_tr19_paths_root_places_seeded_files_and_baseline_under_it(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo_with_config(capsys, tmp_path, {"root": ROOT})
    code, env = _run(capsys, repo, "--dry-run")
    assert code == 0, env
    actions = _actions(env)
    for name in SEEDED_NAMES:
        assert actions[f"{ROOT}/{name}"] == "create"
        assert name not in actions  # nothing at the repo root
    assert env["paths"]["baseline"] == f"{ROOT}/governance/uxui-baseline.json"
    assert env["paths"]["tokenBridge"] == f"{ROOT}/governance/token-bridge.json"
    created = env["planOperations"]["create"]
    assert any(p.startswith("vendor/rulebook/") for p in created)  # AD-8: Runtime stays put
    assert {".uxui/lock.json", ".uxui/managed-files.json"} <= set(created)
    assert actions["design.config.json"] == "skip-seeded"
    assert not (repo / ROOT).exists() and not (repo / ".uxui").exists()  # dry-run: 0 bytes


def test_ac_tr19_apply_drafts_declared_paths_outside_the_journal_and_records_them_seeded(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo_with_config(capsys, tmp_path, {"root": ROOT})
    kept = repo / ROOT / "testing/support-matrix.json"
    kept.parent.mkdir(parents=True)
    kept.write_text('{"mine": true}\n', encoding="utf-8")
    code, env = _run(capsys, repo, "--dry-run")
    assert _actions(env)[f"{ROOT}/testing/support-matrix.json"] == "skip-seeded"
    code, env = _run(capsys, repo, "--apply")
    assert code == 0, env
    # Story 7.1a: the Token bridge is drafted under `paths.root` too.
    assert env["seededDrafts"] == {"created": [f"{ROOT}/governance/exceptions.json",
                                               f"{ROOT}/governance/token-bridge.json",
                                               f"{ROOT}/testing/performance-budget.json"], "kept": [], "errors": []}
    assert kept.read_text(encoding="utf-8") == '{"mine": true}\n'
    assert json.loads((repo / ROOT / "governance/exceptions.json").read_text(encoding="utf-8")) == []
    manifest = json.loads((repo / ".uxui/managed-files.json").read_text(encoding="utf-8"))
    assert {f"{ROOT}/{n}" for n in SEEDED_NAMES} <= set(manifest["seeded"])
    assert f"{ROOT}/governance" in manifest["directories"] and ROOT not in manifest["directories"]  # docs/uxui existed
    assert not (repo / "governance").exists() and not (repo / "testing").exists()
    code, env = _run(capsys, repo, "--apply")  # rerun: nothing to draft, nothing written
    assert code == 0 and env["transaction"] is None, env


def test_ac_tr19_recovery_never_touches_a_repo_declared_seeded_path(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo_with_config(capsys, tmp_path, {"root": ROOT})
    assert _run(capsys, repo, "--apply")[0] == 0
    user_file = repo / ROOT / "governance/exceptions.json"
    user_file.write_text('[{"id": "mine"}]\n', encoding="utf-8")
    journal = {"schemaVersion": 2, "txId": "abcdef012345", "kind": "init", "state": "FILES_WRITTEN",
               "startedAt": "2026-12-13T00:00:00Z", "createdFiles": [f"{ROOT}/governance/exceptions.json"],
               "createdHashes": {f"{ROOT}/governance/exceptions.json": _sha(user_file)}, "replacedFiles": [],
               "createdDirectories": [], "runtime": {"action": "none", "hadPrior": True}}
    (repo / ".uxui/transactions/active.json").write_text(json.dumps(journal), encoding="utf-8")
    code, env = _run(capsys, repo, "--apply")
    assert (code, env["reasonCode"]) == (4, "UNTRUSTED_JOURNAL"), env
    assert user_file.read_text(encoding="utf-8") == '[{"id": "mine"}]\n'


def test_ac_tr19_declared_path_inside_the_framework_zone_is_not_drafted(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo_with_config(capsys, tmp_path, {"exceptions": ".claude/skills/exceptions.json"})
    code, env = _run(capsys, repo, "--dry-run")
    assert code == 0, env
    actions = _actions(env)
    assert ".claude/skills/exceptions.json" not in actions
    assert actions["testing/performance-budget.json"] == "create"  # default path: in the Transaction, as before


def test_ac_tr19_declared_path_outside_the_project_stops_before_any_write(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo_with_config(capsys, tmp_path, {"supportMatrix": "../outside.json"})
    code, env = _run(capsys, repo, "--apply")
    assert (code, env["reasonCode"]) == (4, "PATH_TRAVERSAL"), env
    assert not (repo / ".uxui").exists() and not (tmp_path / "outside.json").exists()


def test_ac_seeded_draft_never_overwrites_a_file_that_appeared(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/a.json").write_text("mine\n", encoding="utf-8")
    report = write_seeded_drafts(tmp_path, {"docs/a.json": b"[]\n", "docs/b/c.json": b"[]\n"})
    assert report == {"created": ["docs/b/c.json"], "kept": ["docs/a.json"], "errors": []}
    assert (tmp_path / "docs/a.json").read_text(encoding="utf-8") == "mine\n"


def test_ac_tr08_planned_files_carry_an_action_and_instruction_files_merge(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = tmp_path / "web-app"
    repo.mkdir()
    for name in ("AGENTS.md", "CLAUDE.md"):
        (repo / name).write_text(TEAM_TEXT, encoding="utf-8")
    code, env = _run(capsys, repo, "--agents", "claude,codex", "--dry-run")
    assert code == 0, env
    assert {e["action"] for e in env["plannedFileActions"]} <= ACTIONS
    actions = _actions(env)
    assert (actions["AGENTS.md"], actions["CLAUDE.md"]) == ("merge-managed-block", "merge-managed-block")
    assert actions["design.config.json"] == "create"
    assert all(a == "create" for p, a in actions.items() if p.startswith(".claude/skills/"))
    assert [e["path"] for e in env["plannedFileActions"]] == sorted(actions)
    assert env["plannedFiles"] == sorted(p for p, a in actions.items() if a != "skip-seeded")


def test_story_5_6_follow_up_planned_files_keeps_its_alpha1_type(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """AD-5, AD-22: `plannedFiles` stays the alpha.1 list of path strings (sorted); actions are an added field."""
    repo = _repo_with_config(capsys, tmp_path, {})
    code, env = _run(capsys, repo, "--dry-run")
    assert code == 0, env
    planned = env["plannedFiles"]
    assert isinstance(planned, list) and planned and all(isinstance(p, str) for p in planned)
    assert planned == sorted(set(planned))
    assert "design.config.json" not in planned  # an existing config is `skip-seeded`: never written
    assert _actions(env)["design.config.json"] == "skip-seeded"
    assert list(env).index("plannedFileActions") > list(env).index("paths")


def test_ac_tr18_gitignored_targets_warn_through_git_and_keep_the_exit_code(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    repo = tmp_path / "web-app"
    repo.mkdir()
    code_plain, _ = _run(capsys, repo, "--agents", "claude,codex", "--dry-run")
    _git(repo, "init", "-q")
    (repo / ".gitignore").write_text("AGENTS.md\nCLAUDE.md\n.claude/\n.agents/\n", encoding="utf-8")
    code, env = _run(capsys, repo, "--agents", "claude,codex", "--dry-run")
    assert code == code_plain == 0, env
    warned = {w["path"]: w for w in env["warnings"] if w["code"] == "TARGET_GITIGNORED"}
    assert sorted(warned) == [".agents/skills", ".claude/skills", "AGENTS.md", "CLAUDE.md"]
    assert all(w["consequence"] == GITIGNORED_CONSEQUENCE for w in warned.values())
    assert warned[".claude/skills"]["count"] == sum(1 for p in env["plannedFiles"]
                                                    if p.startswith(".claude/skills/"))
    assert "design.config.json" not in warned


def test_ac_tr18_outside_git_there_is_no_gitignored_warning(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = tmp_path / "web-app"
    repo.mkdir()
    (repo / ".gitignore").write_text("AGENTS.md\n.claude/\n", encoding="utf-8")  # not a work tree: git decides nothing
    code, env = _run(capsys, repo, "--agents", "claude,codex", "--dry-run")
    assert code == 0, env
    assert not [w for w in env.get("warnings", []) if w["code"] == "TARGET_GITIGNORED"]


PROJECT_FILES = {".mcp.json": '{"mcpServers": {}}\n', ".codex/config.toml": "[mcp_servers]\n",
                 ".claude/settings.local.json": '{"enabledMcpjsonServers": []}\n',
                 ".githooks/pre-commit": "#!/bin/sh\nexit 0\n", ".gitignore": "node_modules/\n",
                 "package.json": '{"name": "web-app"}\n', "pnpm-lock.yaml": "lockfileVersion: '9.0'\n"}


def test_ac_tr20_init_apply_leaves_mcp_hooks_and_package_files_byte_identical(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = tmp_path / "web-app"
    for rel, text in PROJECT_FILES.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    before = {rel: _sha(repo / rel) for rel in PROJECT_FILES}
    code, env = _run(capsys, repo, "--agents", "claude,codex", "--apply")
    assert code == 0, env
    assert {rel: _sha(repo / rel) for rel in PROJECT_FILES} == before


def test_ac_tr17_init_stops_on_an_unmanaged_uxui_skill_and_leaves_other_skills_alone(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = tmp_path / "web-app"
    others = {".claude/skills/bmad-ux/SKILL.md": "bmad\n", ".agents/skills/supabase/SKILL.md": "supabase\n"}
    for rel, text in others.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    collide = repo / ".claude/skills/uxui-verify/SKILL.md"
    collide.parent.mkdir(parents=True)
    collide.write_text("team verify skill\n", encoding="utf-8")
    code, env = _run(capsys, repo, "--agents", "claude,codex", "--apply")
    assert (code, env["reasonCode"], env["paths"]) == (4, "UNMANAGED_COLLISION", [".claude/skills/uxui-verify/SKILL.md"])
    assert not (repo / ".uxui").exists() and not (repo / "design.config.json").exists()  # 0 bytes written
    collide.unlink()
    code, env = _run(capsys, repo, "--agents", "claude,codex", "--apply")
    assert code == 0, env
    assert {rel: (repo / rel).read_text(encoding="utf-8") for rel in others} == others
