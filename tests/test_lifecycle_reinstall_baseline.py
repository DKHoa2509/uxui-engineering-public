"""LC-04 regression (Story 2.10a; FR-4; AD-6, AD-20): `init` on an installed repo never downgrades it silently.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`--version`, `init` with
`--project`, `--agents`, `--artifact`, `--sha256`, `--apply`, `--json`). The repo is installed from the CLI's own
payload (version read with `uxui --version`), then `init` runs again with a fake alpha.1-format Release artifact of a
lower version (`tests/ledger/fake_release.py`). alpha.1 replaces the Runtime with the lower one (exit 0) and keeps
no Backup slot; from Story 2.10a it stops with `DOWNGRADE_REFUSED` (exit 4) and the repo is unchanged.
No `uxui_cli` import.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker
from tests.ledger.fake_release import build_fake_consumer_zip

# Prerelease `0` sorts below every other prerelease of the same `major.minor.patch` (SemVer 2.0 §11).
LOWEST_PRERELEASE = "0"
VERSION_LINE = re.compile(r"^uxui (?P<version>\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)$")


def _envelope(proc: subprocess.CompletedProcess[str]) -> dict[str, Any]:
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"stdout": proc.stdout, "stderr": proc.stderr}


def _cli_version() -> str:
    proc = run_cli("--version")
    match = VERSION_LINE.fullmatch(proc.stdout.strip())
    assert proc.returncode == 0 and match, proc.stdout + proc.stderr
    return match["version"]


def lower_version(version: str) -> str:
    """A SemVer lower than `version` with the same major (so only the downgrade check applies)."""
    return f"{version.split('-', 1)[0]}-{LOWEST_PRERELEASE}"


def repo_state(root: Path) -> dict[str, str]:
    """SHA-256 of every file under `root` (project-relative POSIX path), the Transaction directory included."""
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def test_LC_04_init_on_an_installed_repo_refuses_a_lower_runtime(tmp_path: Path) -> None:
    marker = finding_marker("LC-04")
    version = _cli_version()
    project = tmp_path / "consumer"
    project.mkdir()
    first = run_cli("init", "--project", project, "--agents", "claude", "--apply", "--json")
    assert first.returncode == 0, first.stdout + first.stderr  # fixture: installed from the CLI payload
    low_zip, low_sha = build_fake_consumer_zip(tmp_path / "low", lower_version(version))
    before = repo_state(project)
    # No `--agents` on the rerun (Story 2.12: the config is the source of Hosts; alpha.1 defaults to all three).
    proc = run_cli("init", "--project", project, "--artifact", low_zip, "--sha256", low_sha, "--apply", "--json")
    env = _envelope(proc)
    observed = (proc.returncode, env.get("reasonCode"))
    assert observed == (4, "DOWNGRADE_REFUSED"), f"{marker} {observed} {env}"
    assert repo_state(project) == before, f"{marker} the refused init changed the repo"
