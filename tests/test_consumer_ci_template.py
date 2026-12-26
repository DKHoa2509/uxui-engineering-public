"""Story 1.9b AC 3 (FR-20, AD-18): the Consumer CI template downloads the wheel asset of one pinned release
with `gh release download` and the job's own read-only token (the Framework repository is public: no secret), checks
its SHA-256 against the value the Consumer pinned, and only then runs `pip install` on that file. The steps run in
bash with `gh` and `pip` stubbed
(`tests/ci/consumer_template.py`); nothing touches the network."""
from __future__ import annotations

import hashlib
import re
import shutil
import zipfile
from pathlib import Path

import pytest

from tests.ci import ROOT, hardening_errors, load_workflow, uses_pins
from tests.ci.consumer_lint import consumer_template_errors
from tests.ci.consumer_template import INSTALL_STEP, run_template
from uxui_cli.frameworkdata import framework_file
from uxui_cli.kernel import pep440_version

TEMPLATE_REL = "templates/ci/uxui-verify.yml"
TEMPLATE = ROOT / TEMPLATE_REL
PINNED_VERSION = "4.0.0-alpha.2"
REPO = "example-org/uxui-engineering"
WHEEL_NAME = f"uxui_engineering-{pep440_version(PINNED_VERSION)}-py3-none-any.whl"
OTHER_VERSION_WHEEL = f"uxui_engineering-{pep440_version('4.0.0-alpha.1')}-py3-none-any.whl"
SHA256_RE = re.compile(r"\b[0-9a-f]{64}\b")
PIN_STEP = "Pinned Framework version, wheel SHA-256 and repository are filled in"
CHECK_STEP = "Wheel is the pinned file and its SHA-256 equals the pinned value"
LOCK_STEP = "Read the locked dependencies out of the checked wheel"
LOCK_IN_WHEEL = "uxui_cli/frameworkdata/runtime-requirements.txt"
LOCK_TEXT = f"demo==1.0 --hash=sha256:{'c' * 64}\n"
DOWNLOAD_STEP = "Download the wheel asset of the pinned release (read-only token)"


@pytest.fixture(scope="module")
def wf() -> dict:
    return load_workflow(TEMPLATE)


@pytest.fixture()
def wheel(tmp_path: Path) -> Path:
    path = tmp_path / "asset" / WHEEL_NAME
    path.parent.mkdir()
    with zipfile.ZipFile(path, "w") as zf:  # a stand-in wheel, never installed
        zf.writestr(LOCK_IN_WHEEL, LOCK_TEXT)
    return path


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _pins(sha: str, version: str = PINNED_VERSION, repo: str = REPO) -> dict[str, str]:
    return {"UXUI_VERSION": version, "UXUI_WHEEL_SHA256": sha, "UXUI_FRAMEWORK_REPO": repo}


def test_story_1_9b_wrong_hash_stops_at_the_check_and_no_pip_install_runs(wf: dict, wheel: Path, tmp_path: Path) -> None:
    wrong = hashlib.sha256(b"another wheel").hexdigest()
    run = run_template(wf, tmp_path / "job", env=_pins(wrong), asset=wheel, asset_name=WHEEL_NAME)
    assert run.failed_step == CHECK_STEP and run.exit_code != 0
    assert "not installing" in run.stderr
    assert INSTALL_STEP not in run.steps_run and run.pip_calls == []


def test_story_1_9b_right_hash_reaches_the_install_of_that_file(wf: dict, wheel: Path, tmp_path: Path) -> None:
    run = run_template(wf, tmp_path / "job", env=_pins(_sha(wheel)), asset=wheel, asset_name=WHEEL_NAME)
    assert run.failed_step is None, run.stderr
    assert run.steps_run[-1] == INSTALL_STEP
    # The template joins `$RUNNER_TEMP` (a native path) and `/uxui-wheel` with a slash, as bash does on every runner.
    wheel_dir = f"{tmp_path / 'job' / 'runner-temp'}/uxui-wheel"
    lock = f"{tmp_path / 'job' / 'runner-temp'}/uxui-requirements.txt"
    assert run.pip_calls == [  # isolated: no checkout file on sys.path (review H-7); hash-locked (TP-12)
        f"-I -m pip install --require-hashes --only-binary :all: -r {lock}",
        f"-I -m pip install --no-deps --no-index {wheel_dir}/{WHEEL_NAME}",
    ]
    assert Path(lock).read_text(encoding="utf-8") == LOCK_TEXT
    assert run.gh_calls == [f"release download v{PINNED_VERSION} --repo {REPO} --pattern {WHEEL_NAME} --dir {wheel_dir}"]


def test_tp12_wheel_without_locked_dependencies_stops_before_any_install(wf: dict, wheel: Path, tmp_path: Path) -> None:
    with zipfile.ZipFile(wheel, "w") as zf:
        zf.writestr("uxui_cli/__init__.py", "")
    run = run_template(wf, tmp_path / "job", env=_pins(_sha(wheel)), asset=wheel, asset_name=WHEEL_NAME)
    assert run.failed_step == LOCK_STEP and "lists no locked dependencies" in run.stderr
    assert run.pip_calls == []


VALID_SHA = "a" * 64


@pytest.mark.parametrize(
    ("env", "message"),
    [
        (_pins(""), "UXUI_WHEEL_SHA256 is missing"),
        ({}, "UXUI_VERSION is missing or still a placeholder"),  # the template's own placeholder values
        (_pins("0" * 63), "UXUI_WHEEL_SHA256 is missing"),
        (_pins("A" * 64), "UXUI_WHEEL_SHA256 is missing"),
        (_pins(VALID_SHA, repo="REPLACE_WITH_OWNER/REPO"), "UXUI_FRAMEWORK_REPO is missing"),
        (_pins(VALID_SHA, version="latest"), "UXUI_VERSION is missing"),
    ],
    ids=["hash-missing", "placeholders", "hash-short", "hash-uppercase", "repo-placeholder", "version-not-pinned"],
)
def test_story_1_9b_missing_or_placeholder_pins_stop_before_download_and_install(wf: dict, wheel: Path, tmp_path: Path, env: dict, message: str) -> None:
    run = run_template(wf, tmp_path / "job", env=env, asset=wheel, asset_name=WHEEL_NAME)
    assert run.failed_step == PIN_STEP and message in run.stderr
    assert run.gh_calls == [] and run.pip_calls == []


def test_story_1_9b_wheel_of_another_version_stops_before_install(wf: dict, wheel: Path, tmp_path: Path) -> None:
    other = wheel.with_name(OTHER_VERSION_WHEEL)
    shutil.copyfile(wheel, other)
    run = run_template(wf, tmp_path / "job", env=_pins(_sha(other)), asset=other, asset_name=OTHER_VERSION_WHEEL)
    assert run.failed_step == CHECK_STEP and f"expected exactly {WHEEL_NAME}" in run.stderr
    assert run.pip_calls == []


def test_story_1_9b_failed_download_stops_before_install(wf: dict, tmp_path: Path) -> None:
    run = run_template(wf, tmp_path / "job", env=_pins(VALID_SHA), asset=None)
    assert run.failed_step == DOWNLOAD_STEP and run.pip_calls == []


@pytest.mark.parametrize("version", ["4.0.0", "4.0.0-alpha.2", "4.0.0-alpha.10", "4.1.0-beta.3", "5.0.0-rc.1"])
def test_story_1_9b_wheel_file_name_follows_the_pep440_version_of_the_wheel_build(wf: dict, tmp_path: Path, version: str) -> None:
    run = run_template(wf, tmp_path / "job", env=_pins(VALID_SHA, version=version), asset=None, stop_after=PIN_STEP)
    assert run.failed_step is None, run.stderr
    assert run.github_env["UXUI_WHEEL_FILE"] == f"uxui_engineering-{pep440_version(version)}-py3-none-any.whl"


def test_story_1_9b_only_the_download_step_gets_the_read_only_token_and_pip_runs_after_the_check(wf: dict) -> None:
    assert wf["permissions"] == {"contents": "read"}
    steps = next(iter(wf["jobs"].values()))["steps"]
    names = [s.get("name") for s in steps]
    with_token = [s.get("name") for s in steps if "token" in str(s.get("env", "")).lower()]
    assert with_token == [DOWNLOAD_STEP]
    assert steps[names.index(DOWNLOAD_STEP)]["env"] == {"GH_TOKEN": "${{ github.token }}"}
    assert "secrets." not in TEMPLATE.read_text(encoding="utf-8")  # a fork's or Dependabot's pull request has none
    assert "gh release download" in steps[names.index(DOWNLOAD_STEP)]["run"]
    pip_steps = [i for i, s in enumerate(steps) if "pip install" in str(s.get("run", ""))]
    assert pip_steps == [names.index(INSTALL_STEP)] and names.index(CHECK_STEP) < pip_steps[0]


def test_story_1_9b_template_and_its_shipped_copy_hold_no_wheel_hash(wf: dict) -> None:
    source = TEMPLATE.read_text(encoding="utf-8")
    assert framework_file(TEMPLATE_REL).read_text(encoding="utf-8") == source, "the Runtime ships this template"
    assert not SHA256_RE.search(source), "a template never carries the hash of a wheel"
    env = next(iter(wf["jobs"].values()))["env"]
    assert all(str(env[k]).startswith("REPLACE_WITH") for k in ("UXUI_VERSION", "UXUI_WHEEL_SHA256"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"git clone https://github.com/{env['UXUI_FRAMEWORK_REPO']}.git\n" in readme, "the public Framework repository"


def test_story_1_9b_story_1_9a_hardening_still_holds_on_the_template(wf: dict) -> None:
    pins, errors = uses_pins(TEMPLATE.read_text(encoding="utf-8"), TEMPLATE_REL)
    assert pins and not errors
    assert hardening_errors(wf, TEMPLATE_REL) == []


# --- Story 3.2 AC 5 (FR-10; audit TP-13, TP-10): the template runs the installed CLI, never vendor/ code -----

CHECKOUT_PIN = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1"
NEUTRAL_DIR = "        working-directory: ${{ runner.temp }}\n"
VERIFY_RUN = "        run: uxui verify --project \"$GITHUB_WORKSPACE\" --json\n"
VERIFY_STEP = "      - name: Verify the repository with the installed uxui CLI\n        shell: bash\n" + NEUTRAL_DIR + VERIFY_RUN
LOCKED_LINE = "          python -I -m pip install --require-hashes --only-binary :all: -r \"$RUNNER_TEMP/uxui-requirements.txt\"\n"
WHEEL_INSTALL_RUN = 'python -I -m pip install --no-deps --no-index "$RUNNER_TEMP/uxui-wheel/$UXUI_WHEEL_FILE"'
INSTALL_RUN = "        run: |\n" + LOCKED_LINE + "          " + WHEEL_INSTALL_RUN + "\n"
LINT_MUTATIONS = {
    "vendor-script": (VERIFY_RUN, "        run: python vendor/rulebook/tools/verify.py --mode consumer --root .\n"),
    "vendor-requirements": (VERIFY_STEP, "      - run: python -m pip install -r vendor/rulebook/tools/requirements.txt\n" + VERIFY_STEP),
    "vendor-import": (VERIFY_RUN, "        run: python -c \"import sys; sys.path.insert(0, 'vendor/rulebook/tools'); import verify\"\n"),
    "requirements": (VERIFY_STEP, "      - run: python -m pip install -r requirements.txt\n" + VERIFY_STEP),
    "no-uxui-verify": (VERIFY_RUN, "        run: uxui status --json\n"),
    "no-hash-check": ("hashlib.sha256(open(sys.argv[1], \"rb\").read()).hexdigest()", "open(sys.argv[1], \"rb\").read(64).hex()"),
    "uses-tag": (CHECKOUT_PIN, "actions/checkout@v4"),
    "uses-no-tag-comment": (CHECKOUT_PIN, CHECKOUT_PIN.split(" #", 1)[0]),
    "credentials": ("          persist-credentials: false\n", "          fetch-depth: 1\n"),
    "timeout": ("    timeout-minutes: 15\n", ""),
    # Review H-7 (AD-2): a `pip.py`, `sitecustomize.py` or `uxui_cli/` the checked PR adds is never imported.
    "pip-from-checkout": (NEUTRAL_DIR + INSTALL_RUN, INSTALL_RUN.replace("python -I -m", "python -m")),
    "uxui-from-checkout": (NEUTRAL_DIR + VERIFY_RUN, VERIFY_RUN),
    "python-not-isolated": ("python -I -c 'import hashlib", "python -c 'import hashlib"),
    # TP-12: pip never picks a version or a file by itself.
    "lock-without-hashes": ("--require-hashes ", ""),
    "lock-from-checkout": ("-r \"$RUNNER_TEMP/uxui-requirements.txt\"", "-r requirements.txt"),
    "source-builds-allowed": ("--only-binary :all: ", ""),
    "wheel-resolves-dependencies": ("--no-deps --no-index ", ""),
    "wheel-may-use-the-index": ("--no-deps --no-index ", "--no-deps "),
}
# TP-13: the CLI (verifier code and its Trust catalog) never comes from the pull request's own work tree.
WORK_TREE_INSTALLS = {
    "wheel-and-work-tree": WHEEL_INSTALL_RUN + " .",
    "editable": "python -I -m pip install -e .",
    "repo-path": "python -I -m pip install ./dist/uxui_engineering.whl",
}


def test_tp13_tp10_consumer_template_installs_the_checked_wheel_then_runs_uxui_verify() -> None:
    assert consumer_template_errors(TEMPLATE.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("mutation", sorted(LINT_MUTATIONS))
def test_tp13_tp10_consumer_template_lint_fails_on_each_missing_guard(mutation: str) -> None:
    text = TEMPLATE.read_text(encoding="utf-8")
    old, new = LINT_MUTATIONS[mutation]
    assert text.count(old) == 1, f"mutation {mutation!r} no longer matches the template"
    assert consumer_template_errors(text.replace(old, new)) != []


@pytest.mark.parametrize("mutation", sorted(WORK_TREE_INSTALLS))
def test_tp13_consumer_template_lint_fails_when_the_cli_comes_from_the_work_tree(mutation: str) -> None:
    text = TEMPLATE.read_text(encoding="utf-8")
    assert text.count(WHEEL_INSTALL_RUN) == 1, "the install step of the template changed"
    errors = consumer_template_errors(text.replace(WHEEL_INSTALL_RUN, WORK_TREE_INSTALLS[mutation]))
    assert any("TP-13" in e for e in errors), errors
