"""Story 8.8 AC 3-4 (FR-29): the Host install probe's statuses, Skill count check, pre-check and isolation.

Runs `tools/host_install_probe.py` against fake Claude Code and Codex CLIs (tests/host_install_fakes.py). The
real CLIs run in `.github/workflows/host-install.yml` (Linux) and were run by hand on macOS for Story 8.8.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from tests.host_install_fakes import CLAUDE_VERSION, CODEX_VERSION, calls, run_probe, write_fake
from uxui_cli.hosts import contract_skill_names, read_workflow_contract

ROOT = Path(__file__).resolve().parents[1]
SKILLS = sorted(contract_skill_names(read_workflow_contract(ROOT)))
STEPS = ["version", "marketplace-add", "install", "list-skills"]
posix_only = pytest.mark.skipif(os.name == "nt", reason="fake CLIs are POSIX scripts with a shebang")


# Every fake CLI step is a new Python process, which can need over a second to start on a busy machine: the limit must
# stop only the step that hangs.
PREFLIGHT_SEC = 10
HANG_SEC = 60


def _hosts(doc: dict) -> dict[str, dict]:
    return {h["host"]: h for h in doc["hosts"]}


@posix_only
def test_story_8_8_both_hosts_pass_when_every_step_runs_and_skill_lists_match(tmp_path: Path) -> None:
    log = tmp_path / "calls.jsonl"
    clis = {"claude": write_fake(tmp_path / "bin/claude", "claude", log, SKILLS),
            "codex": write_fake(tmp_path / "bin/codex", "codex", log, SKILLS)}
    proc, doc = run_probe(tmp_path, clis, f"--expect-version=claude={CLAUDE_VERSION}",
                          f"--expect-version=codex={CODEX_VERSION}")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert doc["contractSkillCount"] == len(SKILLS)
    for host, version in (("claude", CLAUDE_VERSION), ("codex", CODEX_VERSION)):
        h = _hosts(doc)[host]
        assert (h["status"], h["cliVersion"], h["skillCount"], h["skills"]) == ("PASS", version, len(SKILLS), SKILLS), h
        assert [s["name"] for s in h["steps"]] == STEPS and {s["outcome"] for s in h["steps"]} == {"ok"}


@posix_only
@pytest.mark.parametrize("host", ["claude", "codex"])
def test_story_8_8_skill_count_other_than_the_contract_fails_with_exit_1(tmp_path: Path, host: str) -> None:
    log = tmp_path / "calls.jsonl"
    proc, doc = run_probe(tmp_path, {host: write_fake(tmp_path / f"bin/{host}", host, log, SKILLS[:-1])})
    assert proc.returncode == 1, proc.stdout + proc.stderr
    h = _hosts(doc)[host]
    assert h["status"] == "FAIL" and h["skillCount"] == len(SKILLS) - 1 and SKILLS[-1] in h["reason"], h


@posix_only
def test_story_8_8_version_other_than_the_pin_fails(tmp_path: Path) -> None:
    log = tmp_path / "calls.jsonl"
    proc, doc = run_probe(tmp_path, {"claude": write_fake(tmp_path / "bin/claude", "claude", log, SKILLS)},
                          "--expect-version=claude=0.0.1")
    h = _hosts(doc)["claude"]
    assert proc.returncode == 1 and h["status"] == "FAIL" and "pinned 0.0.1" in h["reason"], h
    assert [c["argv"] for c in calls(log)] == [["--version"]]


@posix_only
@pytest.mark.parametrize(
    ("step", "behavior", "reason"),
    [
        ("version", {"rc": 1, "err": "Not logged in. Please run `claude login`.\n"}, "login or credential required"),
        ("marketplace-add", {"rc": 1, "err": "getaddrinfo ENOTFOUND registry.npmjs.org\n"}, "network error"),
        ("marketplace-add", {"sleep": HANG_SEC}, f"no exit within {PREFLIGHT_SEC}s with stdin closed"),
    ],
)
def test_story_8_8_precheck_login_network_or_timeout_is_not_run_and_stops_the_host(
        tmp_path: Path, step: str, behavior: dict, reason: str) -> None:
    log = tmp_path / "calls.jsonl"
    clis = {"claude": write_fake(tmp_path / "bin/claude", "claude", log, SKILLS, {step: behavior}),
            "codex": write_fake(tmp_path / "bin/codex", "codex", log, SKILLS)}
    proc, doc = run_probe(tmp_path, clis, f"--preflight-timeout-sec={PREFLIGHT_SEC}")
    assert proc.returncode == 0, proc.stdout + proc.stderr  # NOT_RUN is not a failure; the result file says it
    h = _hosts(doc)["claude"]
    assert h["status"] == "NOT_RUN" and h["reason"].startswith(f"{step}: {reason}"), h
    later = STEPS[STEPS.index(step) + 1:]
    assert [s["outcome"] for s in h["steps"] if s["name"] in later] == ["skipped"] * len(later)
    claude_calls = [c["argv"] for c in calls(log) if "/claude/home" in c["home"]]
    assert not any(a[:2] in (["plugin", "install"], ["plugin", "details"]) for a in claude_calls), claude_calls
    assert _hosts(doc)["codex"]["status"] == "PASS"


@posix_only
def test_story_8_8_adapter_schema_error_is_fail_not_not_run(tmp_path: Path) -> None:
    log = tmp_path / "calls.jsonl"
    err = "Error: invalid marketplace file: missing field `authentication` at line 8 column 5\n"
    proc, doc = run_probe(tmp_path, {"codex": write_fake(tmp_path / "bin/codex", "codex", log, SKILLS,
                                                         {"marketplace-add": {"rc": 1, "err": err}})})
    h = _hosts(doc)["codex"]
    assert proc.returncode == 1 and h["status"] == "FAIL" and h["reason"] == "marketplace-add: exit 1", h


@posix_only
def test_story_8_8_missing_cli_is_not_run(tmp_path: Path) -> None:
    proc, doc = run_probe(tmp_path, {"codex": tmp_path / "bin/no-such-codex"})
    h = _hosts(doc)["codex"]
    assert proc.returncode == 0 and h["status"] == "NOT_RUN" and "CLI not found" in h["reason"], h


@posix_only
def test_story_8_8_hosts_run_with_temp_homes_closed_stdin_and_no_credentials(tmp_path: Path) -> None:
    log = tmp_path / "calls.jsonl"
    clis = {"claude": write_fake(tmp_path / "bin/claude", "claude", log, SKILLS),
            "codex": write_fake(tmp_path / "bin/codex", "codex", log, SKILLS)}
    env = dict(os.environ, OPENAI_API_KEY="sk-test-not-real", ANTHROPIC_API_KEY="test-not-real",
               CLAUDE_CONFIG_DIR=str(tmp_path / "real-profile"), CODEX_HOME=str(tmp_path / "real-codex"))
    proc, doc = run_probe(tmp_path, clis, env=env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    work = (tmp_path / "work").resolve()
    for c in calls(log):
        assert not {"OPENAI_API_KEY", "ANTHROPIC_API_KEY"} & set(c["envKeys"]), c
        assert Path(c["home"]).is_relative_to(work) and Path(c["codexHome"]).is_relative_to(work), c
        assert Path(c["claudeConfigDir"]).is_relative_to(Path(c["home"])), c
    assert all(not c["stdinIsTty"] for c in calls(log) if c["argv"] != ["app-server"])
    assert doc["parentAuthEnv"] == ["ANTHROPIC_API_KEY", "OPENAI_API_KEY"]  # names only
    assert "sk-test-not-real" not in (tmp_path / "result.json").read_text(encoding="utf-8")
