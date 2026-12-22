"""Story 1.4 AC 1, 3, 4 (TP-08, DOC-04): case catalog, reconcile rules, launch flags and the CI job (FR-38, AD-25)."""
from __future__ import annotations

import importlib
import json
import re
import tomllib
from collections import Counter
from types import ModuleType

import jsonschema
import pytest
import yaml

from tests.regression import CATALOG_REL, ROOT, SUITE_SCRIPTS, load_catalog

TOOLS = ROOT / "tools"
SCHEMA = ROOT / "tools/regression-cases.schema.json"
WORKFLOW = ROOT / ".github/workflows/verify.yml"
JOB = "browser-and-negative"
NEGATIVE_FAMILIES = [f"V-{i:02}" for i in range(1, 21)]
# Story 1.4 AC: «mốc alpha.1: 112 check trình duyệt, 52 case trong 20 nhóm». Raising a count is a
# story decision recorded in the catalog; lowering it needs the epic plan to change first.
# Story 6.6 raises the negative count to 54 (V-04 unclosed bracket, media query width off the breakpoint tokens).
# A6-V3 and A6-T2 raise the browser count to 157 (34 glass and preset cases, 11 `color-mix` cases).
# The reference consumer cases (`tools/browser_reference.py`) raise it to 167.
AC_CASE_COUNTS = {"browser": 167, "negative": 54}


@pytest.fixture()
def tool(monkeypatch: pytest.MonkeyPatch):
    """A `tools/` module, imported the way the tools import each other (flat, from tools/)."""
    monkeypatch.syspath_prepend(str(TOOLS))
    return importlib.import_module


@pytest.fixture()
def mini_catalog(tmp_path):
    path = tmp_path / "cases.json"
    path.write_text(json.dumps({"suites": {"negative": {"script": "tools/mutation_tests.py", "keyFields": ["id", "name"], "expectedCount": 2, "cases": [
        {"id": "V-01", "name": "a", "needsBrowser": False},
        {"id": "V-08", "name": "b", "needsBrowser": True},
    ]}}}), encoding="utf-8")
    return path


def _row(id_: str, name: str, status: str = "PASS") -> dict:
    return {"id": id_, "name": name, "status": status, "observed": "x"}


def test_tp08_catalog_declares_needs_browser_for_every_case() -> None:
    catalog = load_catalog()
    jsonschema.validate(catalog, json.loads(SCHEMA.read_text(encoding="utf-8")))
    for name, suite in catalog["suites"].items():
        assert suite["script"] == SUITE_SCRIPTS[name]
        keys = [(c["id"], c["name"]) for c in suite["cases"]]
        assert len(keys) == len(set(keys)), f"{name}: duplicate case"
        assert all(isinstance(c["needsBrowser"], bool) for c in suite["cases"])
    assert all(c["needsBrowser"] for c in catalog["suites"]["browser"]["cases"])
    negative = catalog["suites"]["negative"]["cases"]
    assert list(dict.fromkeys(c["id"] for c in negative)) == NEGATIVE_FAMILIES
    flags = Counter(c["needsBrowser"] for c in negative)
    assert flags[True] and flags[False], "the negative suite has cases with and without a browser"


def test_tp08_catalog_is_canonical_json(tool) -> None:
    common = tool("common")
    assert (ROOT / CATALOG_REL).read_text(encoding="utf-8") == common.dump(load_catalog())


def test_tp08_catalog_header_states_ad25_rule() -> None:
    text = (ROOT / CATALOG_REL).read_text(encoding="utf-8")
    first_keys = re.findall(r'^  "([^"]+)":', text, re.M)
    assert first_keys[:2] == ["$schema", "rule"], "the AD-25 rule opens the catalog"
    rule = load_catalog()["rule"]
    assert rule.startswith("AD-25: ")
    for phrase in (JOB, "PR gate", "in the same story", "only source of the expected cases", "never PASS"):
        assert phrase in rule


def test_tp08_reconcile_reports_browser_cases_not_run_without_chromium(tool, mini_catalog) -> None:
    rc = tool("regression_catalog")
    r = rc.reconcile("negative", [_row("V-01", "a")], "no chromium", catalog=mini_catalog)
    assert r["status"] == "NOT_RUN"
    assert (r["declared"], r["ran"]) == (2, 1)
    by_id = {c["id"]: c for c in r["cases"]}
    assert by_id["V-01"]["status"] == "PASS"
    assert by_id["V-08"] == {"id": "V-08", "name": "b", "needsBrowser": True, "status": "NOT_RUN",
                             "reasonCode": "BROWSER_UNAVAILABLE", "observed": "no chromium"}


def test_tp08_reconcile_fails_on_missing_undeclared_duplicate_or_misflagged_case(tool, mini_catalog) -> None:
    rc = tool("regression_catalog")
    both = [_row("V-01", "a"), _row("V-08", "b")]
    assert rc.reconcile("negative", both, None, catalog=mini_catalog)["status"] == "PASS"
    missing = rc.reconcile("negative", both[:1], None, catalog=mini_catalog)
    assert missing["status"] == "FAIL" and missing["cases"][1]["observed"] == rc.NOT_EXECUTED
    extra = rc.reconcile("negative", [*both, _row("V-02", "z")], None, catalog=mini_catalog)
    assert extra["status"] == "FAIL" and extra["cases"][-1]["observed"] == rc.NOT_DECLARED
    twice = rc.reconcile("negative", [*both, _row("V-01", "a")], None, catalog=mini_catalog)
    assert twice["status"] == "FAIL" and twice["ran"] == 3
    # A case declared needsBrowser cannot have run when Chromium did not launch: the flag is wrong.
    misflagged = rc.reconcile("negative", both, "no chromium", catalog=mini_catalog)
    assert misflagged["status"] == "FAIL" and misflagged["cases"][1]["observed"] == rc.RAN_WITHOUT_BROWSER
    assert rc.reconcile("negative", [_row("V-01", "a", "FAIL")], "no chromium", catalog=mini_catalog)["status"] == "FAIL"


def test_tp08_launch_with_chromium_path_without_container_var_has_no_no_sandbox(tool) -> None:
    bs: ModuleType = tool("browser_smoke")
    opts = bs.launch_options({bs.CHROMIUM_PATH_ENV: "/opt/chromium/chrome"})
    assert opts["executable_path"] == "/opt/chromium/chrome"
    assert "--no-sandbox" not in opts.get("args", [])
    assert opts["chromium_sandbox"] is True, "Playwright adds --no-sandbox itself unless the sandbox is on"
    assert "args" not in bs.launch_options({}) and bs.launch_options({})["chromium_sandbox"] is True
    assert bs.launch_options({bs.CONTAINER_NO_SANDBOX_ENV: "true"})["chromium_sandbox"] is True, "only exactly '1'"


def test_tp08_launch_adds_no_sandbox_only_with_explicit_container_var(tool) -> None:
    bs = tool("browser_smoke")
    opts = bs.launch_options({bs.CHROMIUM_PATH_ENV: "/c", bs.CONTAINER_NO_SANDBOX_ENV: "1"})
    assert opts["args"] == ["--no-sandbox"] and opts["chromium_sandbox"] is False
    source = (TOOLS / "browser_smoke.py").read_text(encoding="utf-8")
    assert source.count("--no-sandbox") == 1 and "shutil.which" not in source


def _job() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"][JOB]


def test_tp08_doc04_ci_job_runs_both_suites_on_every_pr() -> None:
    wf = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    assert "pull_request" in wf[True], "verify.yml runs on every pull request"  # PyYAML reads `on:` as True
    job = _job()
    assert job["runs-on"] == "ubuntu-24.04" and "strategy" not in job and "if" not in job
    runs = "\n".join(s.get("run", "") for s in job["steps"])
    assert "python tools/release.py" in runs
    assert 'python tools/run_suite.py --dist "$RUNNER_TEMP/dist/consumer"' in runs
    assert "python -m playwright install --with-deps --only-shell chromium" in runs
    assert "python -m pip install --require-hashes --only-binary :all: -r tools/locks/browser.txt" in runs
    locked = {line.split()[0] for line in (ROOT / "tools/locks/browser.txt").read_text(encoding="utf-8").splitlines()
              if line and not line[0].isspace()}
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    for pin in pyproject["project"]["optional-dependencies"]["browser"]:
        assert pin in locked, f"CI installs {pin} as pinned in pyproject.toml"
    cache = next(s for s in job["steps"] if str(s.get("uses", "")).startswith("actions/cache@"))
    assert "PLAYWRIGHT_VERSION" in cache["with"]["key"] and cache["with"]["path"] == "~/.cache/ms-playwright"


def test_tp08_ci_job_has_no_way_to_skip_or_tolerate_a_case() -> None:
    job = _job()
    text = yaml.safe_dump(job)
    assert "continue-on-error" not in text
    assert "CHROMIUM_PATH" not in text and "NO_SANDBOX" not in text
    assert all(not s.get("if") or s.get("uses", "").startswith("actions/upload-artifact@") for s in job["steps"])
    for script in ("tools/run_suite.py", *SUITE_SCRIPTS.values()):
        source = (ROOT / script).read_text(encoding="utf-8")
        assert not re.search(r"add_argument\('--(skip|allow|only|ignore|xfail)", source), script


def test_tp08_catalog_case_counts_are_pinned_to_the_story_1_4_baseline() -> None:
    # Epic 1 review M6: deleting a case from the catalog and its script must not shrink the suite silently.
    suites = load_catalog()["suites"]
    assert {name: suite["expectedCount"] for name, suite in suites.items()} == AC_CASE_COUNTS
    assert {name: len(suite["cases"]) for name, suite in suites.items()} == AC_CASE_COUNTS


def test_tp08_reconcile_fails_when_a_case_is_deleted_from_catalog_and_run(tool, mini_catalog) -> None:
    rc = tool("regression_catalog")
    data = json.loads(mini_catalog.read_text(encoding="utf-8"))
    data["suites"]["negative"]["cases"].pop()  # the case is gone from the catalog and from the run
    mini_catalog.write_text(json.dumps(data), encoding="utf-8")
    r = rc.reconcile("negative", [_row("V-01", "a")], None, catalog=mini_catalog)
    assert r["status"] == "FAIL"
    assert (r["cases"][-1]["id"], r["cases"][-1]["name"]) == rc.COUNT_ROW
    assert "expectedCount is 2" in r["cases"][-1]["observed"]
