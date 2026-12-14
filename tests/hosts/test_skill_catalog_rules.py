"""Story 8.10 AC 3-5 (FR-33; AD-15; audit SA-20): Task hints, description budget, and where each rule runs in CI.

AC 3: `--task <value>` in a Skill must be that Skill's `defaultTaskHint`. AC 4: the summed catalog `description`
stays within the root `descriptionBudget`; over it, the check prints the measured total and the budget. Both need only
the Workflow contract and `skills/`, so `check_skills` (`tools/validate_skills.py`) runs them. AC 5: the CI job runs
`tools/validate_skills.py` and the `tests/` suite (which holds `tests/hosts/`) as steps that fail it. Post-fix tests.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from tests.ci.workflows import WORKFLOW_DIR, load_workflow, run_text
from tests.generated import copy_tracked, run_python
from uxui_cli import hosts

ROOT = Path(__file__).resolve().parents[2]
CONTRACT_REL = "workflows/workflow-contracts.json"
CI_WORKFLOW = WORKFLOW_DIR / "verify.yml"
CI_JOB = "verify"
DEFAULT_BUDGET = 6000


def _contract() -> dict:
    return hosts.read_workflow_contract(ROOT)


def _texts() -> dict[str, str]:
    return hosts.read_canonical_skills(ROOT / "skills")


def test_story_8_10_sa20_every_task_value_in_the_skills_is_their_default_task_hint() -> None:
    contract = _contract()
    assert hosts.skill_task_hint_errors(_texts(), contract) == []
    for name, entry in hosts.contract_skills(contract).items():
        assert f"--task {entry['defaultTaskHint']} " in _texts()[name], name


@pytest.mark.parametrize("value", ["enterprise", "<task>", "uxui-banner"])
def test_story_8_10_sa20_task_value_other_than_the_default_task_hint_fails(value: str) -> None:
    contract, texts = _contract(), _texts()
    texts["uxui-banner"] = texts["uxui-banner"].replace("--task banner --json", f"--task {value} --json", 1)
    want = f"uxui-banner: --task {value!r} is not the defaultTaskHint 'banner' of the Workflow contract"
    assert hosts.skill_task_hint_errors(texts, contract) == [want]
    with pytest.raises(hosts.SkillCheckError, match=want.replace("<", ".").replace(">", ".")):
        hosts.check_skills(texts, contract)


def test_story_8_10_sa20_current_catalog_fits_the_description_budget() -> None:
    contract = _contract()
    total = sum(len(s["description"]) for s in contract["skills"])
    assert contract["descriptionBudget"] == DEFAULT_BUDGET and total <= DEFAULT_BUDGET, total
    assert hosts.description_budget_errors(contract) == []
    assert hosts.check_skills(_texts(), contract)["status"] == "PASS"


def test_story_8_10_sa20_catalog_over_the_budget_fails_with_total_and_budget() -> None:
    contract = copy.deepcopy(_contract())
    total = sum(len(s["description"]) for s in contract["skills"])
    contract["descriptionBudget"] = total - 1
    want = f"Skill catalog descriptions total {total} characters, over descriptionBudget {total - 1}"
    assert hosts.description_budget_errors(contract) == [want]
    with pytest.raises(hosts.SkillCheckError, match=want):
        hosts.check_skills(_texts(), contract)
    del contract["descriptionBudget"]
    assert hosts.description_budget_errors(contract) == []  # schema default 6000


def test_story_8_10_sa20_validate_skills_exits_non_zero_over_the_budget(tmp_path: Path) -> None:
    fw = copy_tracked(tmp_path / "fw")
    data = json.loads((fw / CONTRACT_REL).read_text(encoding="utf-8"))
    total = sum(len(s["description"]) for s in data["skills"])
    data["descriptionBudget"] = total - 1
    (fw / CONTRACT_REL).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    proc = run_python(fw, "tools/validate_skills.py")
    assert proc.returncode != 0, proc.stdout
    assert f"total {total} characters, over descriptionBudget {total - 1}" in proc.stdout + proc.stderr


def test_story_8_10_sa20_ci_job_runs_validate_skills_and_the_tests_holding_tests_hosts() -> None:
    job = load_workflow(CI_WORKFLOW)["jobs"][CI_JOB]
    steps = [str(step.get("run", "")) for step in job["steps"]]
    assert all("continue-on-error" not in step for step in job["steps"])
    assert any("python tools/validate_skills.py" in run for run in steps)
    tests_run = [run for run in steps if "python -m pytest" in run]
    assert tests_run and any(run.rstrip().endswith(" tests") for run in tests_run), tests_run
    assert "python tools/validate_skills.py" in run_text(job)
