"""Consumer repo and fake Release artifacts for the Story 2.4 guard tests (FR-1, FR-9; AD-6, AD-8).

Calls the CLI only through `tests.ledger.cli.run_cli`; Release artifacts are fake alpha.1-format ZIPs
(`tests/ledger/fake_release.py`), with or without the extra Skill `uxui-new`.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.fake_release import FAKE_CONSUMER_ROOT, build_fake_consumer_zip

NEW_SKILL = "uxui-new"
NEW_SKILL_REL = f".claude/skills/{NEW_SKILL}/SKILL.md"
FIXTURE_SKILL_REL = ".claude/skills/uxui-fixture/SKILL.md"
CUSTOMER_BYTES = b"CUSTOMER OWNED SKILL\n"
INSTRUCTION_REL = "CLAUDE.md"
MARKER_START = '<!-- uxui:managed:start id="uxui-core" -->'
MARKER_END = '<!-- uxui:managed:end id="uxui-core" -->'
TX_DIR_REL = ".uxui/transactions"
# Hosts every scenario installs: one Host keeps the projection to `.claude/skills/` and `CLAUDE.md`.
HOSTS = "claude"
CONFIG_FILE = "design.config.json"


@dataclass(frozen=True)
class Release:
    version: str
    zip_path: Path
    sha256: str


def build_release(base: Path, version: str, *, new_skill: bool) -> Release:
    """Fake consumer artifact `version`; `new_skill` adds `skills/uxui-new/SKILL.md`."""
    src = FAKE_CONSUMER_ROOT
    if new_skill:
        src = base / f"src-{version}"
        shutil.copytree(FAKE_CONSUMER_ROOT, src)
        skill = src / "skills" / NEW_SKILL / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_bytes(f"---\nname: {NEW_SKILL}\ndescription: \"Added in {version}.\"\n---\nframework\n".encode("utf-8"))
    zip_path, sha = build_fake_consumer_zip(base / version, version, source=src)
    return Release(version, zip_path, sha)


def envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    assert proc.stdout.strip(), proc.stderr
    return json.loads(proc.stdout)


def _agents(project: Path) -> list[str]:
    """`--agents HOSTS` for a repo without a config; none once it exists (Story 2.12: `CONFIG_IS_SOURCE`)."""
    return [] if (project / CONFIG_FILE).exists() else ["--agents", HOSTS]


def init(project: Path, rel: Release, *, apply: bool = True) -> subprocess.CompletedProcess[str]:
    return run_cli("init", "--project", project, *_agents(project), "--artifact", rel.zip_path, "--sha256", rel.sha256,
                   *(["--apply"] if apply else []), "--json")


def install(project: Path, rel: Release) -> subprocess.CompletedProcess[str]:
    return run_cli("install", "--project", project, "--version", rel.version, *_agents(project),
                   "--artifact", rel.zip_path, "--sha256", rel.sha256, "--apply", "--json")


def update(project: Path, rel: Release, *, apply: bool = True) -> subprocess.CompletedProcess[str]:
    return run_cli("update", "--project", project, "--to", rel.version, "--artifact", rel.zip_path,
                   "--sha256", rel.sha256, "--apply" if apply else "--dry-run", "--json")


def rollback(project: Path, version: str, *, apply: bool = True) -> subprocess.CompletedProcess[str]:
    return run_cli("rollback", "--project", project, "--to", version, "--apply" if apply else "--dry-run", "--json")


def uninstall(project: Path, *, apply: bool = True) -> subprocess.CompletedProcess[str]:
    return run_cli("uninstall", "--project", project, "--apply" if apply else "--dry-run", "--json")


def ok(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    """Envelope of a setup step that must succeed."""
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return envelope(proc)


def tree_state(root: Path) -> dict[str, str]:
    """SHA-256 of every file under `root` plus every directory (value `dir`): any write shows up."""
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        out[rel] = "dir" if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def path_stats(root: Path) -> dict[str, tuple[int, int, int, str]]:
    """mtime, size, inode and content hash of every path (directories too) under `root` (Story 2.6a)."""
    out: dict[str, tuple[int, int, int, str]] = {}
    for p in [root, *sorted(root.rglob("*"))]:
        st = p.lstat()
        digest = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ""
        out[p.relative_to(root).as_posix()] = (st.st_mtime_ns, st.st_size, st.st_ino, digest)
    return out


def outside_transactions(state: dict[str, str]) -> dict[str, str]:
    """`tree_state` without `.uxui/transactions/` (the only place a refused Transaction may write)."""
    return {rel: v for rel, v in state.items() if not (rel == TX_DIR_REL or rel.startswith(TX_DIR_REL + "/"))}


def refused(proc: subprocess.CompletedProcess[str], code: str) -> dict[str, Any]:
    """Envelope of a run that must stop with exit 4 and Reason code `code`."""
    env = envelope(proc)
    assert (proc.returncode, env.get("status"), env.get("reasonCode")) == (4, "ERROR", code), env
    return env
