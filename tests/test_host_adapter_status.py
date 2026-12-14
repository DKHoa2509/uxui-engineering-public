"""Story 8.9 AC 4 (FR-29; AD-15; audit SA-05, DOC-02): the Host adapter status result file and its JSON Schema.

`tools/host_adapter_status.py` turns the install probe result (tools/host_install_probe.py) and the Gemini CLI spec
check into `docs/status/host-adapters.json` (format: `tools/host-adapter-status.schema.json`, read by Story 10.3):
check name, status, reproduce command, OS, Python version, `GITHUB_RUN_ID`. `PASS` only for a real install in a CI
run; Gemini CLI `SCHEMA_ONLY`; no run `NOT_RUN`. `--validate` fails on a `PASS` without its install run.
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from uxui_cli.hosts import contract_skill_names, read_workflow_contract

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "host_adapter_status.py"
SCHEMA = ROOT / "tools" / "host-adapter-status.schema.json"
COMMITTED = ROOT / "docs" / "status" / "host-adapters.json"
SKILL_COUNT = len(contract_skill_names(read_workflow_contract(ROOT)))
RUN_ID = "4242424242"
REQUIRED_FIELDS = {"check", "status", "reproduce", "os", "python", "runId"}


def _probe_host(host: str, status: str, skills: int | None = SKILL_COUNT, reason: str | None = None) -> dict[str, Any]:
    return {"host": host, "status": status, "cliVersion": "1.2.3", "skillCount": skills, "reason": reason}


def _run(tmp: Path, *args: str, run_id: str | None = None) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k != "GITHUB_RUN_ID"}
    if run_id:
        env["GITHUB_RUN_ID"] = run_id
    return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, encoding="utf-8", env=env,
                          cwd=str(tmp), timeout=120)


def _write(tmp: Path, probe_hosts: list[dict[str, Any]] | None, run_id: str | None = None
           ) -> tuple[subprocess.CompletedProcess[str], dict[str, dict[str, Any]]]:
    args = ["--out", str(tmp / "status.json")]
    if probe_hosts is not None:
        (tmp / "probe.json").write_text(json.dumps({"hosts": probe_hosts}), encoding="utf-8")
        args += ["--install", str(tmp / "probe.json")]
    proc = _run(tmp, *args, run_id=run_id)
    out = tmp / "status.json"
    doc = json.loads(out.read_text(encoding="utf-8")) if out.is_file() else {"checks": []}
    return proc, {c["host"]: c for c in doc["checks"]}


def _check(tmp: Path, doc: dict[str, Any]) -> subprocess.CompletedProcess[str]:
    path = tmp / "check.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return _run(tmp, "--validate", str(path))


def test_story_8_9_committed_status_file_matches_the_tracked_schema() -> None:
    doc = json.loads(COMMITTED.read_text(encoding="utf-8"))
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    assert list(Draft202012Validator(schema).iter_errors(doc)) == []
    checks = {c["host"]: c for c in doc["checks"]}
    assert sorted(checks) == ["claude", "codex", "gemini"] and "antigravity" not in checks
    assert all(REQUIRED_FIELDS <= set(c) for c in checks.values())
    assert checks["gemini"]["status"] == "SCHEMA_ONLY" and checks["gemini"]["schemaCheck"] == {"errors": []}
    assert doc["contractSkillCount"] == SKILL_COUNT
    assert _run(ROOT, "--validate", str(COMMITTED)).returncode == 0


def test_story_8_9_ci_install_pass_records_pass_with_the_run_id(tmp_path: Path) -> None:
    proc, checks = _write(tmp_path, [_probe_host("claude", "PASS"), _probe_host("codex", "PASS")], run_id=RUN_ID)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    for host in ("claude", "codex"):
        c = checks[host]
        assert (c["status"], c["runId"], c["installRun"]["status"]) == ("PASS", RUN_ID, "PASS"), c
        assert c["check"] == f"host-adapter-install:{host}" and "host_install_probe.py" in c["reproduce"]
        assert c["os"] and c["python"].count(".") >= 2
    assert checks["gemini"]["status"] == "SCHEMA_ONLY"


def test_story_8_9_local_install_or_no_run_is_not_run_and_probe_fail_is_fail(tmp_path: Path) -> None:
    proc, checks = _write(tmp_path, [_probe_host("claude", "PASS")])
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert checks["claude"]["status"] == "NOT_RUN" and "GITHUB_RUN_ID" in checks["claude"]["reason"]
    assert checks["claude"]["runId"] is None and checks["claude"]["installRun"]["status"] == "PASS"
    assert (checks["codex"]["status"], checks["codex"]["installRun"]) == ("NOT_RUN", None)
    proc, checks = _write(tmp_path, None, run_id=RUN_ID)
    assert {checks[h]["status"] for h in ("claude", "codex")} == {"NOT_RUN"}
    proc, checks = _write(tmp_path, [_probe_host("claude", "FAIL", 17, "list-skills: 17 Skills"),
                                     _probe_host("codex", "NOT_RUN", None, "marketplace-add: network error")],
                          run_id=RUN_ID)
    assert proc.returncode == 1
    assert (checks["claude"]["status"], checks["claude"]["reason"]) == ("FAIL", "list-skills: 17 Skills")
    assert (checks["codex"]["status"], checks["codex"]["reason"]) == ("NOT_RUN", "marketplace-add: network error")


@pytest.mark.parametrize("breakage", ["no-install-run", "install-run-failed", "short-skill-count", "no-run-id",
                                      "gemini-pass"])
def test_story_8_9_check_fails_when_a_host_is_pass_without_a_real_install_run(tmp_path: Path, breakage: str) -> None:
    _, _ = _write(tmp_path, [_probe_host("claude", "PASS"), _probe_host("codex", "PASS")], run_id=RUN_ID)
    good = json.loads((tmp_path / "status.json").read_text(encoding="utf-8"))
    assert _check(tmp_path, good).returncode == 0
    doc = copy.deepcopy(good)
    claude = next(c for c in doc["checks"] if c["host"] == "claude")
    if breakage == "no-install-run":
        claude["installRun"] = None
    elif breakage == "install-run-failed":
        claude["installRun"]["status"] = "FAIL"
    elif breakage == "short-skill-count":
        claude["installRun"]["skillCount"] = SKILL_COUNT - 1
    elif breakage == "no-run-id":
        claude["runId"] = None
    else:
        next(c for c in doc["checks"] if c["host"] == "gemini")["status"] = "PASS"
    proc = _check(tmp_path, doc)
    assert proc.returncode == 1 and proc.stdout.strip(), proc.stdout + proc.stderr
