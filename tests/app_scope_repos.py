"""Multi-App-scope verify fixtures for Story 5.4 (FR-53; AD-5, AD-9).

Built from the staged Reference consumer `enterprise` (git root, approved config, Lock of its Runtime, as
`tests/test_verify_pass_guarantee.py`): App scope `web` reads `src/`, `admin` reads `admin/` (a copy of `src/`), and
`legacy` (`inScope: false`) declares `legacy/`. Every App scope holds a CSS and an HTML file, so `--scope full` never
stops on `REQUIRED_ADAPTER_EMPTY`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.regression import build_fixtures
from uxui_cli.config import convert_config
from uxui_cli.frameworkdata import build_init_lock, installed_runtime_digest, lock_file, manifest_sha256, write_lock
from uxui_cli.main import main

ROOT = Path(__file__).resolve().parents[1]
RAW_COLOR_CSS = ".x { color: #ff0000; }\n"
WEB, ADMIN, LEGACY = "web", "admin", "legacy"


def enterprise_fixture(tmp_path_factory: pytest.TempPathFactory) -> Path:
    _dist, fixtures = build_fixtures(ROOT, tmp_path_factory.mktemp("app-scopes"))
    return fixtures / "enterprise"


def read_config(repo: Path) -> dict[str, Any]:
    cfg: dict[str, Any] = json.loads((repo / "design.config.json").read_text(encoding="utf-8"))
    return cfg


def write_config(repo: Path, cfg: dict[str, Any]) -> None:
    (repo / "design.config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def release_repo(enterprise: Path, dest: Path) -> Path:
    """A copy of `enterprise` that `verify --release` certifies: git root, approved config, Lock of its Runtime."""
    repo = Path(shutil.copytree(enterprise, dest))
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
    write_config(repo, {**read_config(repo), "status": "approved"})
    vendor = repo / "vendor" / "rulebook"
    version = json.loads((vendor / "MANIFEST.json").read_text(encoding="utf-8"))["version"]
    write_lock(lock_file(repo), build_init_lock(version, hosts=[], asset_name="verify-fixture", asset_sha256=None,
                                                manifest_sha256=manifest_sha256(vendor),
                                                runtime_digest=installed_runtime_digest(vendor)))
    return repo


def app_scope_repo(enterprise: Path, dest: Path, *, legacy: bool = True, legacy_files: bool = True,
                   web_profiles: tuple[str, ...] = ()) -> Path:
    """`web` (`src/`) and `admin` (`admin/`) in scope, clean; with `legacy`, App scope `legacy` `inScope: false`."""
    repo = release_repo(enterprise, dest)
    shutil.copytree(repo / "src", repo / ADMIN)
    scopes: list[dict[str, Any]] = [{"name": WEB, "sourceRoots": ["src"], "profiles": list(web_profiles)},
                                    {"name": ADMIN, "sourceRoots": [ADMIN]}]
    if legacy:
        scopes.append({"name": LEGACY, "sourceRoots": [LEGACY], "inScope": False})
        if legacy_files:
            (repo / LEGACY).mkdir()
            (repo / LEGACY / "old.css").write_text(RAW_COLOR_CSS, encoding="utf-8")
            (repo / LEGACY / "old.html").write_text("<!doctype html><title>x</title>\n", encoding="utf-8")
    cfg = convert_config(read_config(repo))[0]
    write_config(repo, {**cfg, "profiles": [], "scopes": scopes})
    return repo


def add_issue(repo: Path, app_dir: str) -> str:
    """A raw color (FND-001 Issue) in `<app_dir>/bad.css`; returns its project path."""
    rel = f"{app_dir}/bad.css"
    (repo / rel).write_text(RAW_COLOR_CSS, encoding="utf-8")
    return rel


def git_commit_all(repo: Path) -> None:
    for argv in (["git", "add", "-A"], ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                         "commit", "-q", "-m", "fixture"]):
        subprocess.run(argv, cwd=repo, check=True, capture_output=True)


def verify(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["verify", "--project", str(repo), *argv, "--json"])
    env: dict[str, Any] = json.loads(capsys.readouterr().out)
    assert env["exitCode"] == code
    return code, env


def scope_excluded(env: dict[str, Any]) -> list[dict[str, Any]]:
    return [g for g in env["conformanceGaps"] if g["code"] == "SCOPE_EXCLUDED"]


# Story 9.4: the 9 UI apps of the target monorepo (`research/target-repo.md` 2.2).
MONOREPO_APPS = ("app-01", "app-02", "app-03", "app-04", "app-05", "app-06", "app-07", "app-08",
                 "app-09")


def monorepo_app_scope_repo(enterprise: Path, dest: Path, *, profiles: tuple[str, ...] = ()) -> Path:
    """`release_repo` turned into a pnpm-style monorepo: one workspace `apps/<name>` (React, `src/` a copy of the
    enterprise `src/`) and one App scope `<name>` reading `apps/<name>/src` per name of `MONOREPO_APPS`."""
    repo = release_repo(enterprise, dest)
    (repo / "package.json").write_text(json.dumps({"name": "mono", "private": True, "workspaces": ["apps/*"]}) + "\n",
                                       encoding="utf-8")
    scopes: list[dict[str, Any]] = []
    for name in MONOREPO_APPS:
        app = repo / "apps" / name
        shutil.copytree(repo / "src", app / "src")
        (app / "package.json").write_text(json.dumps({"name": name, "dependencies": {"react": "19.2.3"}}) + "\n",
                                          encoding="utf-8")
        scopes.append({"name": name, "sourceRoots": [f"apps/{name}/src"]})
    shutil.rmtree(repo / "src")
    cfg = convert_config(read_config(repo))[0]
    roots = [r for s in scopes for r in s["sourceRoots"]]
    write_config(repo, {**cfg, "profiles": list(profiles), "sourceRoots": roots, "scopes": scopes})
    return repo
