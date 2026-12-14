"""`init` seeds only the generated roots that exist in the repo (fix found measuring Story 6.10b).

verify refuses a `generatedRoots` entry that is not a directory (`MISSING_PATH`); the alpha.1 seed always wrote
`vendor`, so a config `init` drafted for a repo without `vendor/` stopped every verify that read it before the Runtime
was installed (a read-only review with `--config`). A repo with `vendor/` still gets it seeded and excluded
(`SCOPE_EXCLUDED` `generated-root`, never `PASS`). A missing `sourceRoots` entry stays `MISSING_PATH`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.cli import main
from uxui_cli.context import detect_stack, seed_config

CONFIG = "design.config.json"
GENERATED = "vendor"
GIT_TIMEOUT_SEC = 60
GIT_IDENTITY = ("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid")
# Directories of the governance files a fresh config names (`*Ref` paths): an external config reads them next to it.
GOVERNANCE_DIRS = ("governance", "testing")


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *GIT_IDENTITY, *args], cwd=repo, check=True, capture_output=True, timeout=GIT_TIMEOUT_SEC)


def _repo(path: Path, *, vendor: bool) -> Path:
    (path / "src").mkdir(parents=True)
    (path / "src" / "app.css").write_text(".a { color: var(--color-text); }\n", encoding="utf-8")
    if vendor:
        (path / GENERATED / "lib").mkdir(parents=True)
        (path / GENERATED / "lib" / "widget.css").write_text(".w { color: var(--x); }\n", encoding="utf-8")
    _git(path, "init", "-q")
    _git(path, "add", "-A")
    _git(path, "commit", "-q", "-m", "fixture")
    return path


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    code = main([*argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    return code, env


def _init(capsys: pytest.CaptureFixture[str], repo: Path, *flags: str) -> dict[str, Any]:
    code, env = _run(capsys, "init", "--project", str(repo), "--agents", "claude", *flags)
    assert code == 0, env
    return env


def _planned_config(env: dict[str, Any]) -> dict[str, Any]:
    lines = [ln[1:] for ln in env["configDiff"].splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    cfg: dict[str, Any] = json.loads("\n".join(lines))
    return cfg


def _reason_codes(env: dict[str, Any]) -> set[str]:
    return {str(c) for c in env.get("reasonCodes", ())} | {str(g["code"]) for g in env.get("conformanceGaps", ())}


def test_seed_lists_only_generated_roots_that_exist(tmp_path: Path) -> None:
    bare = _repo(tmp_path / "bare", vendor=False)
    assert seed_config(detect_stack(bare))["config"]["generatedRoots"] == []
    with_vendor = _repo(tmp_path / "vendored", vendor=True)
    assert seed_config(detect_stack(with_vendor))["config"]["generatedRoots"] == [GENERATED]
    no_ui = tmp_path / "no-ui"
    no_ui.mkdir()
    assert seed_config(detect_stack(no_ui))["config"] == {"platform": "no-ui", "generatedRoots": []}


def test_a_vendor_symlink_is_not_seeded(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", vendor=False)
    (tmp_path / "elsewhere").mkdir()
    (repo / GENERATED).symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    assert seed_config(detect_stack(repo))["config"]["generatedRoots"] == []


@pytest.mark.parametrize("profile", [None, "no-ui", "mobile-pos"])
def test_init_without_vendor_seeds_no_generated_root_whatever_the_profile(
        tmp_path: Path, capsys: pytest.CaptureFixture[str], profile: str | None) -> None:
    repo = _repo(tmp_path / "repo", vendor=False)
    flags = ("--profile", profile) if profile else ()
    assert _planned_config(_init(capsys, repo, "--dry-run", *flags))["generatedRoots"] == []


def test_init_without_vendor_then_verify_has_no_missing_path(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(tmp_path / "repo", vendor=False)
    # Build the same fixture twice: a live .git tree can lose transient maintenance locks during copytree.
    installed = _repo(tmp_path / "installed", vendor=False)
    _init(capsys, installed, "--apply")
    cfg = json.loads((installed / CONFIG).read_text(encoding="utf-8"))
    assert cfg["generatedRoots"] == []
    code, env = _run(capsys, "verify", "--project", str(installed), "--scope", "full")
    assert "MISSING_PATH" not in _reason_codes(env) and env["status"] not in ("ERROR", "BLOCKED"), env
    # The 6.10b case: the drafted config outside an uninstalled repo without `vendor/` (read-only review).
    review = tmp_path / "review"
    review.mkdir()
    shutil.copy2(installed / CONFIG, review / CONFIG)
    for name in GOVERNANCE_DIRS:
        shutil.copytree(installed / name, review / name)
    assert not (repo / GENERATED).exists()
    code, env = _run(capsys, "verify", "--project", str(repo), "--scope", "full", "--config", str(review / CONFIG))
    assert "MISSING_PATH" not in _reason_codes(env) and env["status"] not in ("ERROR", "BLOCKED", "PASS"), env
    assert env["exitCode"] == code


def test_init_with_vendor_seeds_and_excludes_it(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(tmp_path / "repo", vendor=True)
    _init(capsys, repo, "--apply")
    cfg = json.loads((repo / CONFIG).read_text(encoding="utf-8"))
    assert cfg["generatedRoots"] == [GENERATED]
    _, env = _run(capsys, "verify", "--project", str(repo), "--scope", "full")
    assert env["status"] != "PASS", env
    gap = next(g for g in env["conformanceGaps"] if g["code"] == "SCOPE_EXCLUDED")
    assert "generated-root" in json.dumps(gap), gap


def test_a_missing_source_root_stays_missing_path(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(tmp_path / "repo", vendor=False)
    _init(capsys, repo, "--apply")
    cfg = json.loads((repo / CONFIG).read_text(encoding="utf-8"))
    cfg["sourceRoots"] = ["app"]
    cfg.pop("scopes", None)
    (repo / CONFIG).write_text(json.dumps(cfg), encoding="utf-8")
    _, env = _run(capsys, "verify", "--project", str(repo), "--scope", "full")
    assert "MISSING_PATH" in _reason_codes(env), env
