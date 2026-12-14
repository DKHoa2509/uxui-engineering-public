"""Story 5.8 (FR-24; AD-1, AD-5, AD-9, AD-17, AD-19; audit E2E-03): `doctor` reports a Source adapter that reads no
File UI of its App scope (`ADAPTER_UNUSABLE`) and a configured Host whose CLI is not on PATH (`HOST_NOT_AVAILABLE`).

PATH is a fixture directory holding only the Host CLIs a test wants present (executable stubs, never run: `doctor`
only probes them), so the results never depend on the machine.
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from uxui_cli import mcp
from uxui_cli.config import build_default_config
from uxui_cli.hosts import HOST_COMMANDS
from uxui_cli.kernel import Level, ReasonCode
from uxui_cli.main import main

TSX_FILES = ("src/app/page.tsx", "src/app/layout.tsx", "src/components/Button.tsx")
CSS_HTML = "css-html"
CONFIG_CODES = {"ADAPTER_UNUSABLE", "HOST_NOT_AVAILABLE"}
STUB_CLI = "#!/bin/sh\nexit 0\n"


def _repo(tmp_path: Path, *, files: tuple[str, ...] = TSX_FILES, hosts: list[str] | None = None,
          adapters: list[str] | None = None) -> Path:
    """A Next.js-like repo with one App scope `web` (`src`) and the given Source adapters and Hosts."""
    repo = tmp_path / "repo"
    for rel in files:
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text("export default function C() { return <main /> }\n", encoding="utf-8")
    (repo / "package.json").write_text(json.dumps({"dependencies": {"next": "^16.0.0", "react": "^19.2.3"}}),
                                       encoding="utf-8")
    scope = {"name": "web", "sourceRoots": ["src"], "adapters": adapters if adapters is not None else [CSS_HTML]}
    cfg = build_default_config(product="next-tsx", owner="Fixture Owner", hosts=hosts or ["claude"],
                               source_roots=["src"], adapters=scope["adapters"], scopes=[scope])
    (repo / "design.config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    return repo


def _path_with(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *commands: str) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    for cmd in commands:
        stub = bin_dir / cmd
        stub.write_text(STUB_CLI, encoding="utf-8")
        stub.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))


def _doctor(capsys: pytest.CaptureFixture[str], repo: Path, *argv: str) -> tuple[int, dict[str, Any]]:
    code = main(["doctor", "--project", str(repo), *argv, "--json"])
    return code, json.loads(capsys.readouterr().out)


def _config_findings(env: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in env["findings"] if f["code"] in CONFIG_CODES]


def test_ac_css_adapter_on_tsx_only_scope_is_adapter_unusable(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _path_with(monkeypatch, tmp_path, "claude")
    code, env = _doctor(capsys, _repo(tmp_path))
    found = _config_findings(env)
    assert [(f["code"], f["appScope"], f["adapter"], f["uncheckedUiFileCount"]) for f in found] == [
        ("ADAPTER_UNUSABLE", "web", CSS_HTML, len(TSX_FILES))], env["findings"]
    assert (env["status"], code) == ("ISSUES_FOUND", 1)  # alpha.1 status value and exit of doctor


def test_ac_configured_host_missing_on_path_is_host_not_available(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _path_with(monkeypatch, tmp_path, "claude")
    repo = _repo(tmp_path, files=("src/app.css",), hosts=["claude", "gemini"])
    code, env = _doctor(capsys, repo)
    assert [(f["code"], f["host"]) for f in _config_findings(env)] == [("HOST_NOT_AVAILABLE", "gemini")], env
    assert (env["status"], code) == ("ISSUES_FOUND", 1)


def test_host_without_cli_is_skipped_while_other_hosts_are_still_checked(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    """Stories 5.8/8.9: Antigravity has no CLI (command None), so no PATH check and no finding for it."""
    assert HOST_COMMANDS["antigravity"] is None
    _path_with(monkeypatch, tmp_path, "claude")
    repo = _repo(tmp_path, files=("src/app.css",), hosts=["claude", "gemini", "antigravity"])
    code, env = _doctor(capsys, repo)
    assert [(f["code"], f["host"]) for f in _config_findings(env)] == [("HOST_NOT_AVAILABLE", "gemini")], env
    assert (env["status"], code) == ("ISSUES_FOUND", 1)
    _, only_antigravity = _doctor(capsys, _repo(tmp_path / "ag", files=("src/app.css",), hosts=["antigravity"]))
    assert _config_findings(only_antigravity) == [], only_antigravity["findings"]


def test_ac_valid_config_with_usable_adapters_and_present_hosts_has_no_such_finding(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _path_with(monkeypatch, tmp_path, "claude", "gemini")
    repo = _repo(tmp_path, files=("src/app.css", "src/index.html", *TSX_FILES), hosts=["claude", "gemini"])
    _, env = _doctor(capsys, repo)
    assert _config_findings(env) == [], env["findings"]
    # An App scope seeded without a Source adapter (Story 5.3) enables none, so none is unusable.
    _, seeded = _doctor(capsys, _repo(tmp_path / "seeded", adapters=[]))
    assert _config_findings(seeded) == [], seeded["findings"]


def test_ac_kernel_enum_has_both_warning_codes_and_not_the_doctor_statuses() -> None:
    for name in CONFIG_CODES:
        assert ReasonCode[name].level is Level.WARNING
        assert ReasonCode[name].status is None and ReasonCode[name].exit_code is None
    assert "ISSUES_FOUND" not in ReasonCode.__members__ and "HEALTHY" not in ReasonCode.__members__


def test_ac_cli_and_mcp_doctor_return_the_same_findings_from_the_service(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _path_with(monkeypatch, tmp_path, "claude")
    repo = _repo(tmp_path, hosts=["claude", "gemini"]).resolve()
    _, cli_env = _doctor(capsys, repo)
    result, is_error = mcp.UxuiMcpServer(repo)._call_tool("uxui_doctor", {})
    assert not is_error
    mcp_env = result["structuredContent"] if "structuredContent" in result else result
    assert {f["code"] for f in cli_env["findings"]} >= CONFIG_CODES
    assert mcp_env["findings"] == cli_env["findings"]


def _tree(repo: Path) -> dict[str, str]:
    return {p.relative_to(repo).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(repo.rglob("*")) if p.is_file()}


def test_ac_doctor_with_a_config_outside_the_repo_writes_nothing(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    _path_with(monkeypatch, tmp_path, "claude")
    repo = _repo(tmp_path)
    external = tmp_path / "review" / "design.config.json"
    external.parent.mkdir()
    shutil.move(repo / "design.config.json", external)
    before = _tree(repo)
    code, env = _doctor(capsys, repo, "--config", str(external))
    assert _tree(repo) == before
    assert [f["code"] for f in _config_findings(env)] == ["ADAPTER_UNUSABLE"], env["findings"]
    assert code == 1
