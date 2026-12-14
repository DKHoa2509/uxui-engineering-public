"""E2E-04 and SA-01 regressions (Story 9.1; FR-26; AD-15): Task hints match whole words in Vietnamese and English.

`baseline-cli` proof: only `tests.ledger` helpers and alpha.1 commands and flags (`context --project --task --json`).
The project is a bare directory whose `design.config.json` declares the Profile `saas-erp-crm`; without a Lock
both alpha.1 and the fixed CLI read the Rules of the CLI's own Framework data. On a1e18fb `bảng dữ liệu` and
`bang du lieu` return no `TBL-*` Rule, `form đăng nhập` returns `PERF-*` (`form` ⊂ `performance`) and the Skill
Task hint `build` returns no Rule, so the marked assertions fail; after the fix the keyword table of `rules`
selects them.

Story 9.2: a Task hint matching no keyword exits 2 with `TASK_HINT_NO_MATCH` and `suggestions` (alpha.1: exit 0 and
no warning for `--task foo`; `bang` alone, an unaccented word of a multi-word keyword, exit 0 with no hint).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.config.helpers import alpha1_config  # Story 5.1: a config that loads (valid on alpha.1 too)
from tests.ledger.cli import run_cli
from tests.ledger.constants import finding_marker

PROFILE = "saas-erp-crm"
TABLE_GROUP = "TBL-"
PERF_GROUP = "PERF-"
TABLE_HINTS = ("bảng dữ liệu", "bang du lieu")
LOGIN_FORM_HINT = "form đăng nhập"
SKILL_HINT = "build"  # the Task hint the `uxui-build` Skill passes
UNKNOWN_HINT = "foo"  # SA-01 evidence: `--task foo` exits 0 without a warning
PARTIAL_TABLE_HINT = "bang"  # one word of `bảng dữ liệu`: matches no keyword, `bảng dữ liệu` is a close suggestion
NO_MATCH_CODE = "TASK_HINT_NO_MATCH"
EXIT_INPUT_ERROR = 2


def _project(tmp_path: Path) -> Path:
    project = tmp_path / "consumer"
    project.mkdir()
    config = {**alpha1_config(), "profiles": [PROFILE]}
    (project / "design.config.json").write_text(json.dumps(config) + "\n", encoding="utf-8", newline="\n")
    return project


def _rule_ids(project: Path, *task: str) -> list[str]:
    argv = ["context", "--project", str(project), *(["--task", task[0]] if task else []), "--json"]
    proc = run_cli(*argv)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    env: dict[str, Any] = json.loads(proc.stdout)
    return [r["id"] for r in env["rules"]]


def test_e2e04_vietnamese_task_hints_select_table_rules_and_login_form_no_perf(tmp_path: Path) -> None:
    marker = finding_marker("E2E-04")
    project = _project(tmp_path)
    table_rules = sorted(r for r in _rule_ids(project) if r.startswith(TABLE_GROUP))
    assert table_rules, "the Profile has table Rules"

    for hint in TABLE_HINTS:
        got = _rule_ids(project, hint)
        missing = [r for r in table_rules if r not in got]
        assert not missing, f"{marker} --task {hint!r} lacks {missing}; got {got}"
    login = _rule_ids(project, LOGIN_FORM_HINT)
    perf = [r for r in login if r.startswith(PERF_GROUP)]
    assert not perf, f"{marker} --task {LOGIN_FORM_HINT!r} returns {perf}"


def test_sa01_skill_task_hint_build_returns_rules(tmp_path: Path) -> None:
    marker = finding_marker("SA-01")
    got = _rule_ids(_project(tmp_path), SKILL_HINT)
    assert got, f"{marker} --task {SKILL_HINT!r} returns no Rule"


def _no_match(project: Path, task: str, marker: str) -> list[str]:
    proc = run_cli("context", "--project", str(project), "--task", task, "--json")
    assert proc.returncode == EXIT_INPUT_ERROR, f"{marker} --task {task!r} exits {proc.returncode}, not 2"
    env: dict[str, Any] = json.loads(proc.stdout)
    assert env.get("status") == "ERROR" and env.get("reasonCode") == NO_MATCH_CODE, f"{marker} {env}"
    suggestions = env.get("suggestions")
    assert isinstance(suggestions, list) and 0 < len(suggestions) <= 10, f"{marker} suggestions {suggestions!r}"
    return [str(s) for s in suggestions]


def test_sa01_unknown_task_hint_exits_2_with_suggestions(tmp_path: Path) -> None:
    _no_match(_project(tmp_path), UNKNOWN_HINT, finding_marker("SA-01"))


def test_e2e04_task_hint_matching_no_keyword_exits_2_and_suggests_the_table_keyword(tmp_path: Path) -> None:
    marker = finding_marker("E2E-04")
    suggestions = _no_match(_project(tmp_path), PARTIAL_TABLE_HINT, marker)
    assert "bảng dữ liệu" in suggestions, f"{marker} suggestions {suggestions}"
