"""SA-02 regression (Story 8.6, FR-28): a Consumer repo can reach the `uxui` CLI, and `doctor` says when it cannot.

alpha.1 Skills called a bare `uxui` that nothing put on PATH, and `doctor` never said so. Now `doctor` reports
`CLI_NOT_RESOLVABLE` with the three steps it tried, and the Claude Code plugin ships `bin/uxui`, a launcher that starts
the CLI found by the same order.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`doctor --project --json`); no
`uxui_cli` import. The launcher is a file of the Framework tree (`framework_root()`), started by its path.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.cli_resolution_fixtures import (ARGS_CLI, SYSTEM_BIN_DIRS, args_output, cli_findings, doctor_json, env_for,
                                           git_only_bin, launcher_path, new_project, run_launcher, write_exec)
from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker

MARKER = finding_marker("SA-02")
STEPS = ["env", "path", "user-bin"]
NOT_RESOLVABLE_EXIT = 3
posix_only = pytest.mark.skipif(os.name == "nt", reason="POSIX launcher and sh fake CLIs")


@posix_only
def test_sa02_doctor_reports_cli_not_resolvable_with_the_three_steps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UXUI_BIN", raising=False)
    project = new_project(tmp_path / "consumer")
    home = tmp_path / "home"
    home.mkdir()
    proc = run_cli("doctor", "--project", project, "--json", env=env_for(home, [git_only_bin(tmp_path)]))
    doc = doctor_json(proc.stdout)
    found = cli_findings(doc)
    assert found, f"{MARKER} doctor has no CLI_NOT_RESOLVABLE finding although no step resolves: {doc.get('findings')}"
    tried = [t.get("step") for f in found for t in f.get("tried", [])]
    assert tried == STEPS, f"{MARKER} CLI_NOT_RESOLVABLE does not list the three steps tried: {found}"
    assert doc["status"] == "ISSUES_FOUND", f"{MARKER} {doc['status']}"


@posix_only
def test_sa02_claude_plugin_launcher_starts_the_cli_outside_the_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("UXUI_BIN", raising=False)
    project = new_project(tmp_path / "consumer")
    home = tmp_path / "home"
    home.mkdir()
    fake = write_exec(tmp_path / "install" / "bin" / "fake-uxui", ARGS_CLI)
    proc = run_cli("doctor", "--project", project, "--json",
                   env=env_for(home, [git_only_bin(tmp_path)], UXUI_BIN=str(fake)))
    doc = doctor_json(proc.stdout)
    assert cli_findings(doc) == [], f"{MARKER} CLI_NOT_RESOLVABLE although UXUI_BIN names a CLI outside: {doc}"
    resolved = (doc.get("cliResolution") or {}).get("resolved") or {}
    assert resolved.get("realPath") == str(fake.resolve()), f"{MARKER} doctor does not name the resolved CLI: {doc}"
    launcher = launcher_path()
    assert launcher.is_file() and os.access(launcher, os.X_OK), f"{MARKER} the Claude Code plugin has no bin/uxui launcher"
    args = ["verify", "--json", "two words"]
    ran = run_launcher(launcher, args, cwd=project, env=env_for(home, list(SYSTEM_BIN_DIRS), UXUI_BIN=str(fake)))
    assert (ran.returncode, ran.stdout) == (0, args_output(args)), f"{MARKER} launcher did not pass the arguments: {ran}"
    none = run_launcher(launcher, ["doctor"], cwd=project, env=env_for(home, list(SYSTEM_BIN_DIRS)))
    assert none.returncode == NOT_RESOLVABLE_EXIT and "CLI_NOT_RESOLVABLE" in none.stderr and none.stdout == "", \
        f"{MARKER} launcher without a CLI: {none}"
