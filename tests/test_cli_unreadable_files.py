"""A project file that cannot be read is named, and `doctor` still reports the rest (AD-5; `kernel.load_json`,
`context.project_status(problems=...)`, `frameworkdata.lock_api_problem`)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from uxui_cli.main import main

CONFIG, LOCK, MANIFEST = "design.config.json", ".uxui/lock.json", ".uxui/managed-files.json"


@pytest.fixture()
def project(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> Path:
    root = tmp_path / "project"
    (root / "src").mkdir(parents=True)
    (root / ".git").mkdir()
    assert main(["init", "--project", str(root), "--agents", "claude", "--apply", "--json"]) == 0
    capsys.readouterr()
    return root


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, dict[str, Any]]:
    code = main([*argv, "--json"])
    return code, json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("command", ["status", "context", "rules"])
@pytest.mark.parametrize("data", [b'{"a": 1,, }', b'{"a": 1, "a": 2}', '{"a": "é"}'.encode("utf-16")],
                         ids=["syntax", "duplicate-key", "utf-16"])
def test_error_names_the_unreadable_lock(project: Path, capsys: pytest.CaptureFixture[str], command: str, data: bytes) -> None:
    (project / LOCK).write_bytes(data)
    code, env = _run(capsys, command, "--project", str(project))
    assert code == 2 and env["reasonCode"] in ("INVALID_JSON", "DUPLICATE_JSON_KEY"), env
    assert LOCK in env["error"] and env["paths"] == [LOCK], env


@pytest.mark.parametrize("rel", [CONFIG, MANIFEST])
def test_status_names_the_unreadable_file(project: Path, capsys: pytest.CaptureFixture[str], rel: str) -> None:
    (project / rel).write_bytes(b"{")
    code, env = _run(capsys, "status", "--project", str(project))
    assert (code, env["reasonCode"], env["paths"]) == (2, "INVALID_JSON", [rel]), env


def test_doctor_reports_every_unreadable_file_and_goes_on(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for rel in (CONFIG, LOCK, MANIFEST):
        (project / rel).write_bytes(b"{")
    (project / ".uxui/transactions/active.json").write_bytes(b"{")
    code, env = _run(capsys, "doctor", "--project", str(project))
    assert code == 1 and env["status"] == "ISSUES_FOUND", env
    broken = [f["paths"] for f in env["findings"] if f["code"] == "INVALID_JSON"]
    assert sorted(broken) == sorted([[CONFIG], [LOCK], [MANIFEST]])
    codes = [f["code"] for f in env["findings"]]
    assert "INCOMPLETE_TRANSACTION" in codes and "UNINITIALIZED" not in codes
    assert "cliResolution" in env and "hosts" in env


def test_doctor_with_a_broken_config_still_checks_the_pin(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (project / CONFIG).write_bytes(b"{")
    (project / "vendor/rulebook/rule-index.json").write_bytes(b"{}")
    _, env = _run(capsys, "doctor", "--project", str(project))
    assert {"INVALID_JSON", "PIN_MISMATCH"} <= {f["code"] for f in env["findings"]}


@pytest.mark.parametrize("value", ["abc", None, [1], 1.5, True, 99])
def test_lock_api_version_that_is_not_a_supported_number(project: Path, capsys: pytest.CaptureFixture[str], value: Any) -> None:
    lock = json.loads((project / LOCK).read_text(encoding="utf-8"))
    (project / LOCK).write_text(json.dumps({**lock, "runtimeApiVersion": value}), encoding="utf-8")
    code, env = _run(capsys, "context", "--project", str(project))
    assert (code, env["reasonCode"]) == (4, "API_INCOMPATIBLE"), env
    code, env = _run(capsys, "doctor", "--project", str(project))
    assert code == 1 and "API_INCOMPATIBLE" in {f["code"] for f in env["findings"]}, env


@pytest.mark.parametrize("command", ["status", "context", "rules"])
def test_lock_that_is_not_an_object(project: Path, capsys: pytest.CaptureFixture[str], command: str) -> None:
    (project / LOCK).write_text("[]", encoding="utf-8")
    code, env = _run(capsys, command, "--project", str(project))
    assert (code, env["reasonCode"]) == (4, "PIN_MISMATCH") and LOCK in env["error"], env


def test_doctor_with_a_lock_that_is_not_an_object(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (project / LOCK).write_text("[]", encoding="utf-8")
    code, env = _run(capsys, "doctor", "--project", str(project))
    assert code == 1 and [f["paths"] for f in env["findings"] if f["code"] == "PIN_MISMATCH"] == [[LOCK]], env


@pytest.mark.parametrize("text", ["[]", '{"files": []}', '{"files": {}, "managedBlocks": 3}'])
def test_ownership_manifest_of_another_shape(project: Path, capsys: pytest.CaptureFixture[str], text: str) -> None:
    (project / MANIFEST).write_text(text, encoding="utf-8")
    code, env = _run(capsys, "status", "--project", str(project))
    assert (code, env["reasonCode"], env["paths"]) == (4, "MALFORMED_MANIFEST", [MANIFEST]), env


def test_control_readable_files_give_no_such_finding(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, env = _run(capsys, "status", "--project", str(project))
    assert code == 0 and env["pinMatch"] is True
    _, env = _run(capsys, "doctor", "--project", str(project))
    assert not {"INVALID_JSON", "PIN_MISMATCH", "API_INCOMPATIBLE", "MALFORMED_MANIFEST"} & {f["code"] for f in env["findings"]}
