"""Input errors of the `uxui` command line (AD-5): a missing `--project`, an unknown Profile or Rule ID, usage errors
with `--json`, `check-update --catalog`, and UTF-8 output on a console with another code page."""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pytest

from tests.ledger.cli import run_cli
from uxui_cli import mcp
from uxui_cli.main import main

# A Windows console code page; it cannot encode the Vietnamese and Chinese text below.
CP1252 = {"PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
PRODUCT = "Đơn hàng 订单"


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    code = main([*argv, "--json"])
    return code, json.loads(capsys.readouterr().out)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    return root


# --- a missing --project -----------------------------------------------------------------------------

@pytest.mark.parametrize("command", [["status"], ["doctor"], ["context"], ["rules"], ["skills", "list"], ["check-update"],
                                     ["verify"], ["baseline"]], ids=" ".join)
def test_missing_project_is_refused_not_replaced_by_a_repo_above(repo: Path, capsys: pytest.CaptureFixture[str],
                                                                command: list[str]) -> None:
    code, env = _run(capsys, *command, "--project", str(repo / "typo"))
    assert (code, env["reasonCode"]) == (2, "MISSING_PATH"), env
    assert "typo" in env["error"]


def test_missing_project_of_the_mcp_server(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["mcp", "serve", "--project", str(repo / "typo")]) == 2
    out = capsys.readouterr()
    assert out.out == "" and "MISSING_PATH" in out.err


def test_missing_project_with_redacted_paths_shows_no_path(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _run(capsys, "verify", "--redact-paths", "--project", str(repo / "typo"))
    assert (code, env["reasonCode"], env["conformanceGaps"]) == (2, "MISSING_PATH", [])
    assert str(repo) not in json.dumps(env, ensure_ascii=False) and "typo" not in env["error"]


def test_control_a_directory_below_the_repo_root_still_finds_it(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "packages/web").mkdir(parents=True)
    code, env = _run(capsys, "status", "--project", str(repo / "packages/web"))
    assert code == 0 and Path(env["projectRoot"]) == repo.resolve()


# --- unknown Profile / Rule ID -----------------------------------------------------------------------

@pytest.mark.parametrize("flag,value,suggested", [("--profile", "sass-erp-crm", "saas-erp-crm"), ("--id", "FND-01", "FND-001")])
def test_unknown_rule_filter_is_an_error_with_suggestions(repo: Path, capsys: pytest.CaptureFixture[str], flag: str,
                                                         value: str, suggested: str) -> None:
    code, env = _run(capsys, "rules", "--project", str(repo), flag, value)
    assert (code, env["reasonCode"]) == (2, "INVALID_ARGUMENTS"), env
    assert suggested in env["suggestions"] and suggested in env["error"]


def test_unknown_rule_filter_with_nothing_close(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _run(capsys, "rules", "--project", str(repo), "--profile", "zzzzzzzzzz")
    assert (code, env["reasonCode"], env["suggestions"]) == (2, "INVALID_ARGUMENTS", [])


def test_unknown_rule_filter_over_mcp_is_a_tool_error(repo: Path) -> None:
    server = mcp.UxuiMcpServer(repo)
    server.handle_request({"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {}})
    reply = server.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                   "params": {"name": "uxui_rules", "arguments": {"ruleId": "NOPE-1"}}})
    assert reply is not None and reply["result"]["isError"] is True, reply
    assert json.loads(reply["result"]["content"][0]["text"])["reasonCode"] == "INVALID_ARGUMENTS"


@pytest.mark.parametrize("argv", [["--id", "fnd-001"], ["--profile", "all"], ["--profile", "ecommerce"]])
def test_control_known_rule_filters(repo: Path, capsys: pytest.CaptureFixture[str], argv: list[str]) -> None:
    code, env = _run(capsys, "rules", "--project", str(repo), *argv)
    assert code == 0 and env["matchedCount"] > 0


# --- usage errors with a JSON format ----------------------------------------------------------------

@pytest.mark.parametrize("argv", [["verify", "--scope", "everything", "--json"], ["bogus", "--json"], ["--json"],
                                  ["verify", "--scope", "everything", "--format", "json"],
                                  ["verify", "--scope", "everything", "--format=json"], ["skills", "--json"]], ids=" ".join)
def test_usage_error_with_json_prints_an_envelope(capsys: pytest.CaptureFixture[str], argv: list[str]) -> None:
    code = main(argv)
    out = capsys.readouterr()
    env = json.loads(out.out)
    assert (code, env["status"], env["reasonCode"], env["exitCode"]) == (2, "ERROR", "INVALID_INPUT", 2)
    assert "usage:" in out.err


def test_usage_error_with_sarif_prints_a_sarif_log(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["verify", "--scope", "everything", "--format", "sarif"]) == 2
    assert json.loads(capsys.readouterr().out)["version"] == "2.1.0"


@pytest.mark.parametrize("argv,code", [(["verify", "--scope", "everything"], 2), ([], 2), (["--version"], 0),
                                       (["verify", "--help"], 0)])
def test_control_text_usage_help_and_version_are_unchanged(capsys: pytest.CaptureFixture[str], argv: list[str], code: int) -> None:
    assert main(argv) == code
    out = capsys.readouterr()
    assert (out.out == "") is (code == 2) and ("usage:" in out.err) is (code == 2)


# --- check-update --catalog -------------------------------------------------------------------------

def _catalog(tmp_path: Path, doc: Any) -> Path:
    path = tmp_path / "release-manifest.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def test_check_update_catalog_missing(repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _run(capsys, "check-update", "--project", str(repo), "--catalog", str(tmp_path / "none.json"))
    assert (code, env["reasonCode"]) == (2, "MISSING_PATH"), env


@pytest.mark.parametrize("doc", [[], {}, {"version": 4, "channel": "preview"}, {"version": "latest", "channel": "preview"},
                                 {"version": "9.0.0"}, {"version": "9.0.0", "channel": "nightly"},
                                 {"version": "9.0.0", "channel": "stable", "product": "another-product"}])
def test_check_update_catalog_invalid(repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str], doc: Any) -> None:
    code, env = _run(capsys, "check-update", "--project", str(repo), "--catalog", str(_catalog(tmp_path, doc)))
    assert code == 2 and env["reasonCode"] in ("INVALID_INPUT", "INVALID_SEMVER"), env


@pytest.mark.parametrize("version,channel,matches,available", [
    ("99.0.0", "stable", True, True), ("0.1.0", "stable", True, False), ("99.0.0-beta.1", "preview", False, False)])
def test_check_update_compares_version_and_channel(repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                   version: str, channel: str, matches: bool, available: bool) -> None:
    assert main(["init", "--project", str(repo), "--agents", "claude", "--apply", "--json"]) == 0
    capsys.readouterr()
    code, env = _run(capsys, "check-update", "--project", str(repo), "--catalog",
                     str(_catalog(tmp_path, {"version": version, "channel": channel})))
    assert code == 0 and (env["channelMatches"], env["updateAvailable"]) == (matches, available), env
    assert ("message" in env) is (not matches)


def test_check_update_without_an_installed_runtime_or_a_catalog(repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    doc = {"version": "99.0.0", "channel": "stable"}
    _, env = _run(capsys, "check-update", "--project", str(repo), "--catalog", str(_catalog(tmp_path, doc)))
    assert env["installedVersion"] is None and env["updateAvailable"] is None
    code, env = _run(capsys, "check-update", "--project", str(repo))
    assert code == 0 and env["status"] == "OFFLINE_NO_CATALOG" and "updateAvailable" not in env


# --- UTF-8 output -----------------------------------------------------------------------------------

def _utf8_project(tmp_path: Path) -> Path:
    root = tmp_path / "utf8"
    root.mkdir()
    (root / ".git").mkdir()
    proc = run_cli("init", "--project", str(root), "--agents", "claude", "--product", PRODUCT, "--apply", "--json",
                   env={"PYTHONUTF8": "1"})
    assert proc.returncode == 0, proc.stderr
    return root


@pytest.mark.parametrize("as_json", [True, False])
def test_cli_output_is_utf8_on_a_cp1252_console(tmp_path: Path, as_json: bool) -> None:
    proc = run_cli("context", "--project", str(_utf8_project(tmp_path)), *(["--json"] if as_json else []), env=CP1252)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert PRODUCT in proc.stdout


def test_mcp_output_is_utf8_on_a_cp1252_console(tmp_path: Path) -> None:
    lines = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
             {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "uxui_context", "arguments": {}}}]
    proc = run_cli("mcp", "serve", "--project", str(_utf8_project(tmp_path)), env=CP1252,
                   input_text="".join(json.dumps(m) + "\n" for m in lines))
    assert proc.returncode == 0, proc.stderr
    reply = json.loads(proc.stdout.splitlines()[1])
    assert "result" in reply and PRODUCT in reply["result"]["content"][0]["text"]


def test_control_a_replaced_stdout_is_left_alone(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    out = io.StringIO()
    monkeypatch.setattr("sys.stdout", out)
    assert main(["status", "--project", str(repo), "--json"]) == 0
    assert json.loads(out.getvalue())["initialized"] is False
