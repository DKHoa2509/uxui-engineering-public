"""Story 1.9a AC 2 (FR-17, FR-20, AD-18, AD-19; audit TP-11): the release workflow's version input goes
through env only, is checked for SemVer first, must equal VERSION (and the tag), the SM-1 gate runs before
the build, and the build runs on a clean checkout."""
from __future__ import annotations

import importlib
import re
import subprocess
import sys

import pytest
import yaml

from tests.ci import RELEASE_WORKFLOW, ROOT, load_workflow, run_input_expressions, run_text, upstream_jobs, workflow_files
from tests.ledger.gate import releases_passed

TOOL = ROOT / "tools/check_release_input.py"
TOOL_TIMEOUT_SEC = 60  # one interpreter start plus the uxui_cli.kernel import
INPUT_ENV = "RELEASE_VERSION"
BASH_PATTERN_RE = re.compile(r"^SEMVER_RE='(?P<pattern>[^']+)'$", re.MULTILINE)
VALID = ["4.0.0-alpha.1", "1.2.3", "10.20.30", "1.0.0-rc.1+build.5", "1.0.0-x-y.0a"]
INVALID = ["4.0.0-alpha.01", "4.0", "v4.0.0", "01.0.0", "4.0.0-", "4.0.0 ; rm -rf x", "$(id)", "", "4.0.0\n::stop-commands::x"]


@pytest.fixture(scope="module")
def wf() -> dict:
    return load_workflow(RELEASE_WORKFLOW)


@pytest.fixture(scope="module")
def kernel_version() -> str:
    code = "from uxui_cli.kernel import VERSION; print(VERSION)"
    return subprocess.run([sys.executable, "-c", code], capture_output=True, encoding="utf-8", check=True, timeout=TOOL_TIMEOUT_SEC).stdout.strip()


def _tool(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(TOOL), *args], cwd=str(ROOT), capture_output=True, encoding="utf-8", timeout=TOOL_TIMEOUT_SEC)


def test_tp11_no_run_step_interpolates_an_input_in_any_workflow() -> None:
    errors = [e for p in workflow_files() for e in run_input_expressions(load_workflow(p), p.name)]
    assert not errors, "\n".join(errors)
    assert "${{" not in run_text({"steps": [s for j in load_workflow(RELEASE_WORKFLOW)["jobs"].values() for s in j["steps"]]})


def test_tp11_input_check_flags_an_input_expression_in_run() -> None:
    sample = {"jobs": {"j": {"steps": [{"run": 'uxui release build --version "${{ inputs.release_version }}"'},
                                       {"run": "echo ${{ github.event.inputs.release_version }}"},
                                       {"run": 'echo "$RELEASE_VERSION"', "env": {"X": "${{ inputs.release_version }}"}}]}}}
    assert len(run_input_expressions(sample, "s")) == 2


def test_tp11_release_input_reaches_steps_only_as_env_variable(wf: dict) -> None:
    trigger = wf[True] if True in wf else wf["on"]  # PyYAML reads the key `on` as boolean True
    assert trigger["workflow_dispatch"]["inputs"]["release_version"]["required"] is True
    assert wf["env"][INPUT_ENV] == "${{ inputs.release_version }}"
    text = RELEASE_WORKFLOW.read_text(encoding="utf-8")
    assert text.count("inputs.release_version") == 1, "the input is read once, into env"


def test_tp11_first_step_refuses_a_non_semver_input_before_anything_else(wf: dict, tool_module) -> None:
    jobs = wf["jobs"]
    first = next(iter(jobs))
    assert not jobs[first].get("needs")
    assert all(first in upstream_jobs(jobs, name) for name in jobs if name != first), "every job waits for the input check"
    step = jobs[first]["steps"][0]
    assert "uses" not in step and step.get("shell") == "bash"
    script = step["run"]
    match = BASH_PATTERN_RE.search(script)
    assert match and match.group("pattern") == tool_module.SEMVER_PATTERN
    assert f'[[ ! "${INPUT_ENV}" =~ $SEMVER_RE ]]' in script and "exit 1" in script
    assert f"echo \"${INPUT_ENV}" not in script and f"echo ${INPUT_ENV}" not in script, "the raw input is never printed"


@pytest.fixture(scope="module")
def tool_module():
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        return importlib.import_module("check_release_input")
    finally:
        sys.path.remove(str(ROOT / "tools"))


@pytest.mark.parametrize("value", VALID)
def test_story_1_9a_semver_pattern_accepts_semver(tool_module, value: str) -> None:
    assert tool_module.SEMVER_RE.fullmatch(value)


@pytest.mark.parametrize("value", INVALID)
def test_story_1_9a_semver_pattern_refuses_non_semver(tool_module, value: str) -> None:
    assert not tool_module.SEMVER_RE.fullmatch(value)


def test_tp11_input_check_passes_on_version_and_v_tag(kernel_version: str) -> None:
    assert _tool(f"--version={kernel_version}", "--ref-type=branch", "--ref-name=main").returncode == 0
    assert _tool(f"--version={kernel_version}", "--ref-type=tag", f"--ref-name=v{kernel_version}").returncode == 0


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--version=9.9.9"], "differs from VERSION"),
        (["--version={v}", "--ref-type=tag", "--ref-name=v9.9.9"], "tag differs"),
        (["--version={v}", "--ref-type=tag", "--ref-name={v}"], "tag differs"),
        (["--version=4.0.0-alpha.1 ::set-output name=x::y"], "not a SemVer"),
        (["--version=v{v}"], "not a SemVer"),
    ],
    ids=["input-differs", "tag-differs", "tag-without-v", "workflow-command-text", "v-prefixed-input"],
)
def test_tp11_tp04_input_check_fails_when_input_or_tag_differs_from_version(kernel_version: str, args: list[str], message: str) -> None:
    proc = _tool(*(a.format(v=kernel_version) for a in args))
    assert proc.returncode == 1 and message in proc.stderr
    assert "::set-output" not in proc.stdout + proc.stderr, "the raw input is never echoed"


def test_tp11_check_input_job_runs_the_version_and_tag_check(wf: dict) -> None:
    script = run_text(wf["jobs"]["check-input"])
    assert 'python tools/check_release_input.py --version="$RELEASE_VERSION" --ref-type="$GITHUB_REF_TYPE" --ref-name="$GITHUB_REF_NAME"' in script


def test_tp11_sm1_gate_runs_on_this_commit_before_the_build(wf: dict) -> None:
    jobs = wf["jobs"]
    gate = run_text(jobs["sm1-gate"])
    # History gate: the baseline proof and the `history_parity` tests need the private history; they run outside this
    # public workflow before each public release, so the gate here leaves only those listed tests to it.
    assert '-p tests.ledger.outcome_plugin -m "not history_parity" tests' in gate and "tests.ledger.proof" not in gate
    assert re.search(r'python -m tests\.ledger\.gate\s+--version="\$RELEASE_VERSION"\s+--pr-outcomes "\$RUNNER_TEMP/pr-outcomes\.json"'
                     r'\s+--history-parity-ids tests/history_parity_ids\.txt', gate)
    assert "sm1-gate" in upstream_jobs(jobs, "build")
    # Build, upload a run artifact and sign its provenance: no publish job, tag or GitHub release.
    assert set(jobs) == {"check-input", "sm1-gate", "build", "attest"}
    assert not re.search(r"\b(gh release|git tag|git push|twine|npm publish)\b", RELEASE_WORKFLOW.read_text(encoding="utf-8"))
    assert "continue-on-error" not in yaml.safe_dump(jobs["sm1-gate"])


def test_audit81_the_wheel_of_the_uploaded_bundle_is_installed_and_run_before_the_upload(wf: dict) -> None:
    steps = wf["jobs"]["build"]["steps"]
    smoke = next(i for i, s in enumerate(steps) if "check_wheel.py smoke" in str(s.get("run", "")))
    upload = next(i for i, s in enumerate(steps) if "upload-artifact" in str(s.get("uses", "")))
    script = steps[smoke]["run"]
    assert 'WHEEL="$(ls "$RUNNER_TEMP"/build-a/*.whl)"' in script and '--no-deps --no-index "$WHEEL"' in script
    assert steps[upload]["with"]["path"].rstrip("/").endswith("/build-a"), "the smoke test covers the uploaded file"
    assert smoke < upload


def test_audit82_only_the_attest_job_may_write_and_it_runs_no_repository_code(wf: dict) -> None:
    assert wf["permissions"] == {"contents": "read"}
    jobs = wf["jobs"]
    assert [n for n, j in jobs.items() if "permissions" in j] == ["attest"]
    attest = jobs["attest"]
    assert attest["permissions"] == {"id-token": "write", "attestations": "write"}
    assert attest["needs"] == "build"
    assert [str(s.get("uses", "")).split("@")[0] for s in attest["steps"]] == [
        "actions/download-artifact", "", "actions/attest-build-provenance"]
    assert run_text(attest).strip() == "sha256sum --" "check --strict SHA256SUMS.txt"
    upload = next(s for s in jobs["build"]["steps"] if "upload-artifact" in str(s.get("uses", "")))
    download = attest["steps"][0]["with"]
    assert download["name"] == upload["with"]["name"]
    assert attest["steps"][2]["with"]["subject-path"] == f"{download['path']}/*", "every file of the bundle"


def test_tp11_rehearsal_at_alpha_1_passes_no_milestone_and_release_version_passes_r1_only() -> None:
    assert releases_passed("4.0.0-alpha.1") == []
    assert releases_passed("4.0.0-alpha.2") == ["R1"]


def test_tp11_build_runs_on_a_fresh_clean_checkout_and_writes_outside_it(wf: dict) -> None:
    build = wf["jobs"]["build"]
    script = run_text(build)
    assert "pytest" not in script and "build_runtime_payload" not in script, "nothing runs in the build checkout before the build"
    assert script.index("git status --porcelain --untracked-files=all") < script.index("uxui release build")
    builds = re.findall(r'uxui release build --version="\$RELEASE_VERSION" (?:--wheel "\$WHEEL_[AB]" )?--out "\$RUNNER_TEMP/[\w-]+" --json', script)
    assert len(builds) == 2 and script.count("uxui release build") == 2
    assert "--allow-dirty" not in RELEASE_WORKFLOW.read_text(encoding="utf-8")
    assert re.search(r'diff -u "\$RUNNER_TEMP/build-a/SHA256SUMS\.txt" "\$RUNNER_TEMP/build-b/SHA256SUMS\.txt"', script)
