"""LC-11 and LC-14 regressions (Story 2.12; FR-8, FR-9; AD-8, AD-9): `design.config.json` is the one source of
Hosts and Channel, and a config that is not a JSON object is `CONFIG_INVALID` (exit 2), never exit 5.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`init`, `install`, `update`,
`status` with `--project`, `--agents`, `--channel`, `--version`, `--to`, `--artifact`, `--sha256`, `--apply`,
`--json`); Release artifacts are fake alpha.1-format ZIPs (`tests/ledger/fake_release.py`). No `uxui_cli` import.
- LC-11: alpha.1 `install --agents claude,gemini` on a repo whose config lists `claude` projects gemini without
  saving it in the config (exit 0); the next `update` deletes it again. Removing a Host from the config leaves its
  Managed block behind. `update --channel` is taken and never saved.
- LC-14 (config part): a config holding a JSON array, string, number or null crashes alpha.1 (exit 5).
"""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip

R1_VERSION = "4.0.0-alpha.1"
R2_VERSION = "4.0.0-alpha.2"
CONFIG_REL = "design.config.json"
LOCK_REL = ".uxui/lock.json"
MANIFEST_REL = ".uxui/managed-files.json"
GEMINI_FILE = "GEMINI.md"
GEMINI_SKILL_DIRS = (".gemini/skills", ".agents/skills")
MANAGED_MARKER = "uxui:managed"
EXIT_INVALID = 2
# LC-14: config bodies that are valid JSON but not an object.
NOT_OBJECT_CONFIGS = {"array": "[]\n", "string": "\"x\"\n", "number": "1\n", "null": "null\n"}


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}
    return out if isinstance(out, dict) else {"stdout": proc.stdout}


def _ok(proc: subprocess.CompletedProcess[str]) -> None:
    assert proc.returncode == 0, proc.stdout + proc.stderr


def _tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _installed(tmp_path: Path, agents: str) -> tuple[Path, Path, str]:
    r1_zip, r1_sha = build_fake_consumer_zip(tmp_path / "r1", R1_VERSION)
    project = tmp_path / "consumer"
    project.mkdir()
    _ok(run_cli("init", "--project", project, "--agents", agents, "--artifact", r1_zip, "--sha256", r1_sha,
                "--apply", "--json"))
    return project, r1_zip, r1_sha


def test_LC_11_install_with_other_agents_on_an_existing_config_is_config_is_source(tmp_path: Path) -> None:
    project, r1_zip, r1_sha = _installed(tmp_path, "claude")
    before = _tree(project)
    proc = run_cli("install", "--project", project, "--version", R1_VERSION, "--agents", "claude,gemini",
                   "--artifact", r1_zip, "--sha256", r1_sha, "--apply", "--json")
    env = _envelope(proc)
    assert (proc.returncode, env.get("reasonCode")) == (EXIT_INVALID, "CONFIG_IS_SOURCE"), \
        finding_marker("LC-11") + json.dumps(env)[:400]
    assert _tree(project) == before, finding_marker("LC-11") + " install --agents changed the repo"


def test_LC_11_update_removes_the_block_and_projection_of_a_host_dropped_from_config(tmp_path: Path) -> None:
    project, _r1_zip, _r1_sha = _installed(tmp_path, "claude,gemini")
    assert MANAGED_MARKER in (project / GEMINI_FILE).read_text(encoding="utf-8")
    # Gemini CLI's Projection: `.gemini/skills` on alpha.1, the shared `.agents/skills` since Story 8.4 (AD-16).
    gemini_skill_dirs = [d for d in GEMINI_SKILL_DIRS if (project / d).is_dir()]
    assert any(f for d in gemini_skill_dirs for f in (project / d).rglob("*.md"))
    cfg_path = project / CONFIG_REL
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg["agentIntegration"]["hosts"] = ["claude"]
    cfg_path.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    r2_zip, r2_sha = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
    _ok(run_cli("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha,
                "--apply", "--json"))
    gemini = project / GEMINI_FILE
    assert not gemini.exists() or MANAGED_MARKER not in gemini.read_text(encoding="utf-8"), \
        finding_marker("LC-11") + " the dropped Host keeps its Managed block"
    assert not [p for d in gemini_skill_dirs for p in (project / d).rglob("*") if p.is_file()], finding_marker("LC-11")
    lock = json.loads((project / LOCK_REL).read_text(encoding="utf-8"))
    assert sorted(lock["adapters"]) == ["claude"], finding_marker("LC-11") + json.dumps(lock["adapters"])
    manifest = json.loads((project / MANIFEST_REL).read_text(encoding="utf-8"))
    kept = [rel for rel in [*manifest.get("files", {}), *manifest.get("managedBlocks", {})]
            if rel.startswith((".gemini/", ".agents/")) or rel == GEMINI_FILE]
    assert not kept, finding_marker("LC-11") + json.dumps(kept)
    assert cfg_path.read_text(encoding="utf-8") == json.dumps(cfg, indent=2) + "\n", finding_marker("LC-11")


def test_LC_11_update_channel_flag_is_config_is_source(tmp_path: Path) -> None:
    project, _r1_zip, _r1_sha = _installed(tmp_path, "claude")
    before = _tree(project)
    r2_zip, r2_sha = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
    proc = run_cli("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha,
                   "--channel", "preview", "--apply", "--json")
    env = _envelope(proc)
    assert (proc.returncode, env.get("reasonCode")) == (EXIT_INVALID, "CONFIG_IS_SOURCE"), \
        finding_marker("LC-11") + json.dumps(env)[:400]
    assert _tree(project) == before, finding_marker("LC-11") + " update --channel changed the repo"


@pytest.mark.parametrize("command", ["status", "update"])
@pytest.mark.parametrize("kind", sorted(NOT_OBJECT_CONFIGS))
def test_LC_14_config_that_is_not_an_object_is_config_invalid_exit_2(tmp_path: Path, kind: str, command: str) -> None:
    project, _r1_zip, _r1_sha = _installed(tmp_path, "claude")
    (project / CONFIG_REL).write_text(NOT_OBJECT_CONFIGS[kind], encoding="utf-8")
    before = _tree(project)
    if command == "status":
        proc = run_cli("status", "--project", project, "--json")
    else:
        r2_zip, r2_sha = build_fake_consumer_zip(tmp_path / "r2", R2_VERSION)
        proc = run_cli("update", "--project", project, "--to", R2_VERSION, "--artifact", r2_zip, "--sha256", r2_sha,
                       "--apply", "--json")
    env = _envelope(proc)
    assert (proc.returncode, env.get("reasonCode"), env.get("status")) == (EXIT_INVALID, "CONFIG_INVALID", "ERROR"), \
        finding_marker("LC-14") + json.dumps(env)[:400]
    assert _tree(project) == before, finding_marker("LC-14") + " a refused run changed the repo"
