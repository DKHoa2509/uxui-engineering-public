"""CLI helper contract (AD-19): interpreter + entry point, never PATH; call log; clone option; scan."""
from __future__ import annotations

import json
from pathlib import Path

from tests.ledger.cli import clone_framework, framework_root, is_usage_rejected, run_cli, start_cli
from tests.ledger.cli_scan import scan_source, scan_tree
from tests.ledger.constants import ENV_CALL_LOG

TESTS_DIR = Path(__file__).resolve().parent


def _records(log: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_helper_runs_cli_from_clone_with_call_log(tmp_path: Path) -> None:
    clone = clone_framework(tmp_path / "framework-clone")
    assert (clone / "uxui_cli/main.py").is_file()
    log = tmp_path / "calls.jsonl"
    proc = run_cli("--version", code_root=clone, env={ENV_CALL_LOG: str(log)})
    assert proc.returncode == 0 and proc.stdout.startswith("uxui ")
    (record,) = _records(log)
    assert record["args"] == ["--version"] and record["returncode"] == 0 and record["usageRejected"] is False
    assert Path(str(record["module"])).resolve().is_relative_to(clone)
    assert str(record["test"]).endswith("::test_helper_runs_cli_from_clone_with_call_log")


def test_helper_logs_argparse_rejection(tmp_path: Path) -> None:
    log = tmp_path / "calls.jsonl"
    proc = run_cli("init", "--flag-that-does-not-exist", env={ENV_CALL_LOG: str(log)})
    assert proc.returncode == 2
    (record,) = _records(log)
    assert record["usageRejected"] is True
    assert Path(str(record["module"])).resolve().is_relative_to(framework_root())


def test_story_2_6a_started_cli_logs_like_run_cli(tmp_path: Path) -> None:
    log = tmp_path / "calls.jsonl"
    child = start_cli("--version", env={ENV_CALL_LOG: str(log)})
    proc = child.wait()
    assert proc.returncode == 0 and proc.stdout.startswith("uxui ")
    (record,) = _records(log)
    assert record["args"] == ["--version"] and record["usageRejected"] is False
    assert Path(str(record["module"])).resolve().is_relative_to(framework_root())
    assert str(record["test"]).endswith("::test_story_2_6a_started_cli_logs_like_run_cli")


def test_usage_rejection_needs_exit_two_and_usage_line() -> None:
    assert is_usage_rejected(2, "usage: uxui [-h]\nuxui: error: unrecognized arguments")
    assert not is_usage_rejected(2, "ERROR [INVALID_INPUT]: bad")
    assert not is_usage_rejected(1, "usage: uxui")


def test_helper_child_starts_outside_the_checkout() -> None:
    probe = run_cli("init", "--project", ".", "--dry-run", "--json")
    assert probe.returncode == 0, probe.stdout + probe.stderr
    project_root = Path(json.loads(probe.stdout)["projectRoot"]).resolve()
    assert not project_root.is_relative_to(TESTS_DIR.parent.resolve())


def test_tests_never_use_path_lookup_or_bare_uxui_argv() -> None:
    assert scan_tree(TESTS_DIR) == []


def test_scan_flags_path_lookup_and_uxui_argv() -> None:
    bad = (
        "import shutil, subprocess, os\n"
        "shutil.which('uxui')\n"
        "subprocess.run(['uxui', '--version'])\n"
        "subprocess.check_output(('uxui', 'status'))\n"
        "subprocess.Popen(args=['uxui'])\n"
        "os.system('uxui verify')\n"
        "from subprocess import run\n"
        "run(['uxui'])\n"
    )
    assert len(scan_source(bad, "bad.py")) == 6
    good = "import subprocess, sys\nsubprocess.run([sys.executable, '-m', 'pytest'])\nsubprocess.run(['git', 'uxui'])\n"
    assert scan_source(good, "good.py") == []
