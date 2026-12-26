"""Story 1.9a AC 1, 3, 4 (FR-20, AD-18; audit MV-13, TP-10, TP-12): SHA-pinned actions, Dependabot,
job hardening of every workflow and Consumer CI template, and the pytest pin."""
from __future__ import annotations

import os
import re
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml

from tests.ci import (
    DEPENDABOT,
    ROOT,
    hardening_errors,
    load_workflow,
    run_input_expressions,
    tag_tuple,
    uses_pins,
    workflow_files,
)

TEMPLATE = ROOT / "templates/ci/uxui-verify.yml"
# Story 1.9a AC: the lowest release tag each action may be pinned to (Dependabot may move them up).
MIN_TAGS = {"actions/checkout": "v7.0.1", "actions/setup-python": "v7.1.0"}
# PYSEC-2026-1845 is fixed in pytest 9.0.3 (audit TP-12, PRD FR-18 note).
PYTEST_MIN = (9, 0, 3)
LOCK_REF_RE = re.compile(r"-r (tools/locks/[\w.-]+\.txt)")
PYTEST_PIN_RE = re.compile(r"\bpytest==(\d+\.\d+\.\d+)\b")
SHA_A, SHA_B = "a" * 40, "b" * 40


def _label(path) -> str:
    return path.relative_to(ROOT).as_posix()


def test_mv13_tp10_workflow_files_include_every_workflow_and_the_consumer_template() -> None:
    labels = {_label(p) for p in workflow_files()}
    assert {".github/workflows/verify.yml", ".github/workflows/release.yml", "templates/ci/uxui-verify.yml"} <= labels


def test_mv13_tp10_every_uses_line_is_pinned_to_a_commit_sha_with_tag_comment() -> None:
    errors: list[str] = []
    found = 0
    for path in workflow_files():
        pins, errs = uses_pins(path.read_text(encoding="utf-8"), _label(path))
        errors += errs
        found += len(pins)
    assert not errors, "\n".join(errors)
    assert found, "no uses: line found"


@pytest.mark.parametrize(
    "line",
    [
        "      - uses: actions/checkout@v4",
        f"      - uses: actions/checkout@{SHA_A}",
        f"      - uses: actions/checkout@{SHA_A[:12]} # v7.0.1",
        f"      - uses: actions/checkout@{SHA_A} # latest",
        "        uses: actions/cache@main # v6.1.0",
        f"      - uses: actions/checkout@{SHA_A.upper()} # v7.0.1",
    ],
    ids=["tag", "no-comment", "short-sha", "comment-not-a-tag", "branch", "uppercase-sha"],
)
def test_mv13_tp10_pin_check_fails_on_tag_branch_short_sha_or_missing_tag_comment(line: str) -> None:
    pins, errors = uses_pins(f"steps:\n{line}\n", "sample.yml")
    assert not pins and len(errors) == 1


def test_tp10_pin_check_accepts_sha_with_tag_comment() -> None:
    pins, errors = uses_pins(f"      - uses: actions/checkout@{SHA_A} # v7.0.1\n        uses: actions/cache@{SHA_B} # v6.1.0\n", "s")
    assert not errors and pins == [("actions/checkout", SHA_A, "v7.0.1"), ("actions/cache", SHA_B, "v6.1.0")]


def test_mv13_tp10_pins_reach_story_tags_and_agree_across_workflows_and_template() -> None:
    by_action: dict[str, set[tuple[str, str]]] = {}
    for path in workflow_files():
        for action, sha, tag in uses_pins(path.read_text(encoding="utf-8"), _label(path))[0]:
            by_action.setdefault(action, set()).add((sha, tag))
    for action, minimum in MIN_TAGS.items():
        assert action in by_action, f"{action} not used"
        assert all(tag_tuple(tag) >= tag_tuple(minimum) for _, tag in by_action[action]), (action, by_action[action])
    split = {a: pins for a, pins in by_action.items() if len(pins) != 1}
    assert not split, f"one action pinned to several commits (copy Dependabot bumps into templates/ci): {split}"
    template_actions = {a for a, _, _ in uses_pins(TEMPLATE.read_text(encoding="utf-8"), "t")[0]}
    assert template_actions >= set(MIN_TAGS)


def test_tp10_dependabot_updates_github_actions() -> None:
    config = yaml.safe_load(DEPENDABOT.read_text(encoding="utf-8"))
    assert config["version"] == 2
    actions = [u for u in config["updates"] if u["package-ecosystem"] == "github-actions"]
    assert len(actions) == 1 and actions[0]["directory"] == "/" and actions[0]["schedule"]["interval"]


def test_tp10_every_job_has_timeout_checkout_drops_credentials_workflow_has_concurrency() -> None:
    errors: list[str] = []
    for path in workflow_files():
        errors += hardening_errors(load_workflow(path), _label(path))
    assert not errors, "\n".join(errors)


def test_tp10_hardening_check_reports_missing_concurrency_timeout_and_credentials() -> None:
    wf = {
        "jobs": {
            "a": {"steps": [{"uses": f"actions/checkout@{SHA_A}"}]},
            "b": {"timeout-minutes": 5, "steps": [{"uses": f"actions/checkout@{SHA_A}", "with": {"persist-credentials": "false"}}]},
            "c": {"timeout-minutes": 5, "steps": [{"uses": f"actions/checkout@{SHA_A}", "with": {"persist-credentials": False}}]},
        }
    }
    errors = hardening_errors(wf, "s")
    assert errors == [
        "s: workflow has no concurrency group",
        "s: job a has no timeout-minutes",
        "s: job a checks out without persist-credentials: false",
        "s: job b checks out without persist-credentials: false",
    ]
    wf["concurrency"] = {"group": "g"}
    assert "s: workflow has no concurrency group" not in hardening_errors(wf, "s")


def test_pull_requests_run_every_os() -> None:
    """The repository is public, so runners are free: only a manual run's `os` input may limit the OS matrix."""
    jobs = load_workflow(ROOT / ".github/workflows/verify.yml")["jobs"]
    for name, job in jobs.items():
        runs_on = str(job["runs-on"])
        if "matrix.os" in runs_on:
            expr = str(job["strategy"]["matrix"]["os"])
            assert "pull_request" not in expr, name
            assert expr.endswith("""|| '["ubuntu-latest", "macos-latest", "windows-latest"]') }}"""), name
        else:
            assert runs_on.startswith("ubuntu-"), name


def test_every_os_runs_every_test_file(tmp_path: Path) -> None:
    """Linux and macOS run the suite whole; Windows runs it in parts, and each test file is in exactly one of them."""
    job = load_workflow(ROOT / ".github/workflows/verify.yml")["jobs"]["verify"]
    matrix, steps = job["strategy"]["matrix"], {s.get("if"): s for s in job["steps"] if "pytest" in str(s.get("run"))}
    parts, excluded = matrix["part"], {(e["os"], e["part"]) for e in matrix["exclude"]}
    assert excluded == {(name, part) for name in ("ubuntu-latest", "macos-latest") for part in parts[1:]}
    whole, windows = steps.pop("matrix.os != 'windows-latest'"), steps.pop("matrix.os == 'windows-latest'")
    assert not steps and whole["run"].endswith(" tests"), steps
    assert parts == list(range(1, int(windows["env"]["PARTS"]) + 1)) and f"of {len(parts)}'" in job["name"]
    if os.name == "nt":
        return  # the choice below is the same on every OS; this runner's `bash` may be another one than the job's
    choose = windows["run"].splitlines()[0]
    chosen: list[str] = []
    for part in parts:
        env = {**os.environ, "PARTS": windows["env"]["PARTS"], "PART": str(part), "RUNNER_TEMP": str(tmp_path)}
        subprocess.run(["bash", "-eo", "pipefail", "-c", choose], cwd=ROOT, env=env, check=True)
        chosen += (tmp_path / "part.txt").read_text(encoding="utf-8").split()
    assert sorted(chosen) == sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").rglob("test_*.py"))


def _pytest_pins() -> dict[str, list[str]]:
    """pytest versions each workflow installs, written in the workflow or in a lock file it installs from."""
    pins = {}
    for path in workflow_files():
        text = path.read_text(encoding="utf-8")
        locks = "".join((ROOT / rel).read_text(encoding="utf-8") for rel in sorted(set(LOCK_REF_RE.findall(text))))
        found = PYTEST_PIN_RE.findall(text + locks)
        if found:
            pins[_label(path)] = found
    return pins


def test_tp12_pytest_pinned_at_or_above_9_0_3_in_pyproject_and_every_ci_install() -> None:
    dev = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]["dev"]
    pinned = [PYTEST_PIN_RE.search(d) for d in dev if d.startswith("pytest")]
    assert len(pinned) == 1 and pinned[0], dev
    version = pinned[0].group(1)
    assert tag_tuple(version) >= PYTEST_MIN
    ci = _pytest_pins()
    assert ".github/workflows/verify.yml" in ci and ".github/workflows/release.yml" in ci
    assert {v for found in ci.values() for v in found} == {version}, ci


def test_tp11_injection_check_flags_untrusted_expressions_beyond_inputs() -> None:
    # Epic 1 review L7: event fields, head_ref and step/job outputs are as untrusted as inputs.
    flagged = [
        'echo "${{ github.head_ref }}"',
        'echo "${{ github.event.pull_request.title }}"',
        "git checkout ${{ github.event.pull_request.head.ref }}",
        "echo ${{ steps.meta.outputs.version }}",
        "echo ${{ needs.check-input.outputs.version }}",
    ]
    trusted = [
        'echo "${{ runner.temp }}/x"',
        "echo ${{ github.event_name }}",
        "echo ${{ matrix.os }} ${{ github.sha }}",
        'echo "$VERSION"',
    ]
    sample = {"jobs": {"j": {"steps": [{"run": r} for r in flagged + trusted]}}}
    errors = run_input_expressions(sample, "s")
    assert [int(e.split(" step ")[1].split(" ")[0]) for e in errors] == list(range(len(flagged)))
    as_env = {"jobs": {"j": {"steps": [{"run": 'echo "$TITLE"', "env": {"TITLE": "${{ github.event.pull_request.title }}"}}]}}}
    assert run_input_expressions(as_env, "s") == []


def test_sm1_verify_job_uploads_its_pr_outcomes_file_as_an_artifact() -> None:
    """SM-1 evidence: the `verify` job keeps the outcomes file the gate read, one artifact per matrix entry."""
    steps = load_workflow(ROOT / ".github/workflows/verify.yml")["jobs"]["verify"]["steps"]
    outcomes = "${{ runner.temp }}/pr-outcomes.json"
    tests = next(i for i, s in enumerate(steps) if s.get("env", {}).get("UXUI_LEDGER_OUTCOMES") == outcomes)
    uploads = [(i, s) for i, s in enumerate(steps) if str(s.get("uses", "")).startswith("actions/upload-artifact@")]
    assert len(uploads) == 1, uploads
    index, upload = uploads[0]
    assert index > tests and upload["if"] == "always()"
    assert upload["with"]["path"] == outcomes
    assert "matrix.os" in upload["with"]["name"] and "matrix.python-version" in upload["with"]["name"]
