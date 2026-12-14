"""TP-01 regression (Story 1.7, FR-19, AD-3): a CLI installed without the Framework source runs every command.

`baseline-cli` proof: only `tests.ledger.cli` and alpha.1 commands and flags; no `uxui_cli` import.
`install_copy` lays out `uxui_cli` alone in a site-packages directory, as a wheel install does; the
CLI runs from an empty working directory with that directory first on its import path.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.ledger.cli import framework_root, install_copy, run_cli
from tests.ledger.constants import finding_marker

# The Skill catalog: one SKILL.md per Skill directory (the payload holds the same tree).
SKILL_GLOB = "skills/*/SKILL.md"
# Package verify fields compared with the checkout run of the same commit.
COUNT_FIELDS = ("rules", "contrastChecks")
# Every assertion on the installed CLI checks the finding; the checkout run is setup.
MARKER = finding_marker("TP-01")


def _json(proc: Any, marker: str = "") -> dict[str, Any]:
    assert proc.stdout.strip(), f"{marker} no JSON on stdout: {proc.stderr}"
    return json.loads(proc.stdout)


def test_TP_01_wheel_install_runs_commands(tmp_path: Path) -> None:
    site = install_copy(tmp_path / "install")
    cwd = tmp_path / "cwd"
    project = tmp_path / "consumer"
    cwd.mkdir()
    project.mkdir()

    checkout = run_cli("verify", "--package", "--json")
    assert checkout.returncode == 0, checkout.stdout + checkout.stderr
    expected = _json(checkout)["result"]

    package = run_cli("verify", "--package", "--json", code_root=site, cwd=cwd)
    envelope = _json(package, MARKER)
    assert package.returncode == 0, f"{MARKER} {envelope}"
    assert envelope["status"] == "PASS", f"{MARKER} {envelope['result']}"
    for field in COUNT_FIELDS:
        assert envelope["result"][field] == expected[field], f"{MARKER} {field}"

    init = run_cli("init", "--project", str(project), "--agents", "codex", "--dry-run", "--json", code_root=site, cwd=cwd)
    plan = _json(init, MARKER)
    assert init.returncode == 0, f"{MARKER} {plan}"
    assert "schema" not in json.dumps(plan.get("error", "")).lower(), f"{MARKER} {plan}"
    assert not (project / "design.config.json").exists(), f"{MARKER} --dry-run wrote design.config.json"

    catalog = len(list(framework_root().glob(SKILL_GLOB)))
    assert catalog > 0, "the Framework checkout has Skills"
    skills = run_cli("skills", "list", "--json", "--project", str(project), code_root=site, cwd=cwd)
    listed = _json(skills, MARKER)
    assert skills.returncode == 0, f"{MARKER} {listed}"
    assert listed["count"] == catalog, f"{MARKER} {listed['count']} != {catalog}"
    assert Path(listed["runtimeRoot"]).resolve().is_relative_to(site), f"{MARKER} {listed['runtimeRoot']}"
