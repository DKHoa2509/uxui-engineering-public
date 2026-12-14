"""Story 9.1 (FR-26; AD-4, AD-15, AD-22, AD-23): the Task hint keyword table of `rules` and its one matcher.

Audit IDs E2E-04 and SA-01 are proven through the CLI in `tests/test_task_hint_baseline.py`; these tests cover the
remaining acceptance criteria: the table travels in the Runtime with a schema version and a JSON Schema, `rules`
exports one matcher that `context` calls, normalization (NFC, lower case, Unicode words, unaccented key with
`đ` → `d`), adjacency of multi-word keywords, `nút`/`button` parity through the CLI, and no substring hits.
"""
from __future__ import annotations

import ast
import dataclasses
import inspect
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

import pytest

from tests.config.helpers import alpha1_config  # Story 5.1: a config that loads (valid on alpha.1 too)
from tests.ledger.cli import run_cli
from uxui_cli import rules
from uxui_cli.frameworkdata import open_bundled_runtime
from uxui_cli.kernel import UxuiError

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = (ROOT / "uxui_cli", ROOT / "tools")
RULES_SCHEMA = ROOT / "uxui_cli/rules/task-hints.schema.json"
# A target of the table: a Rule group prefix (`TBL-`) or a Rule ID (`FND-003`).
TARGET = re.compile(r"^[A-Z0-9]+-(?:\d{3})?$")
PROFILE = "saas-erp-crm"


def _table() -> rules.TaskHintTable:
    return rules.load_task_hints(open_bundled_runtime())


def _groups(task: str, table: rules.TaskHintTable | None = None) -> tuple[str, ...]:
    return rules.match_task_hint(task, table or _table()).groups


def _one_group_table(*keywords: str) -> rules.TaskHintTable:
    doc = {"schemaVersion": 1, "groups": [{"id": "g", "keywords": {"en": list(keywords), "vi": []}, "targets": ["TBL-"]}]}
    return rules.parse_task_hints(doc)


# AC 1: the table is a data file of `rules`, with a schema version and a JSON Schema, in the Runtime data.
def test_story_9_1_table_ships_in_the_runtime_with_schema_version_and_json_schema() -> None:
    runtime = open_bundled_runtime()
    assert runtime.has(rules.TASK_HINTS_FILE)
    doc = runtime.read_json(rules.TASK_HINTS_FILE)
    assert doc["schemaVersion"] == rules.TASK_HINTS_SCHEMA_VERSION
    assert rules.task_hints_errors(doc) == []
    assert (ROOT / rules.TASK_HINTS_FILE).read_bytes() == runtime.read_bytes(rules.TASK_HINTS_FILE)
    assert json.loads(RULES_SCHEMA.read_text(encoding="utf-8"))["properties"]["schemaVersion"] == {"const": 1}


def test_story_9_1_runtime_without_table_uses_the_cli_install_table() -> None:
    bundled = open_bundled_runtime()
    older = dataclasses.replace(bundled, files={k: v for k, v in bundled.files.items() if k != rules.TASK_HINTS_FILE})
    assert not older.has(rules.TASK_HINTS_FILE)
    assert rules.load_task_hints(older) == rules.load_task_hints(bundled)


@pytest.mark.parametrize(("doc_change", "needle"), [
    (lambda d: d["groups"][1]["keywords"]["en"].append(d["groups"][0]["keywords"]["en"][0]), "also in"),
    (lambda d: d["groups"][0]["targets"].append("tbl"), "targets"),
    (lambda d: d.update(schemaVersion=2), "schemaVersion"),
    (lambda d: d["groups"][1].update(id=d["groups"][0]["id"]), "duplicate id"),
])
def test_story_9_1_invalid_table_is_rejected(doc_change: Any, needle: str) -> None:
    doc = open_bundled_runtime().read_json(rules.TASK_HINTS_FILE)
    doc_change(doc)
    with pytest.raises(UxuiError) as err:
        rules.parse_task_hints(doc)
    assert needle in str(err.value)


# AC 2: one matcher in the barrel; `context` calls it; no keyword table or substring match outside `rules` data.
def test_story_9_1_rules_barrel_exports_exactly_one_task_hint_matcher() -> None:
    # Story 9.2: `require_task_hint_match` is the refusing wrapper of the one matcher, not a second matcher.
    functions = [n for n in rules.__all__ if inspect.isfunction(getattr(rules, n)) and "match" in n]
    assert functions == ["match_task_hint", "require_task_hint_match"]
    assert "match_task_hint(task, table)" in inspect.getsource(rules.require_task_hint_match)
    query = (ROOT / "uxui_cli/context/rule_query.py").read_text(encoding="utf-8")
    assert "from ..rules import TASK_HINT_NO_MATCH, load_task_hints, require_task_hint_match" in query


def _keyword_tables(tree: ast.AST) -> list[int]:
    """Lines of dict literals mapping strings to Rule targets (`{"form": ("FRM-", ...)}`)."""
    lines = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict) or not node.values:
            continue
        values = [v for v in node.values if isinstance(v, (ast.Tuple, ast.List))]
        consts = [e.value for v in values for e in v.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)]
        if len(values) == len(node.values) and consts and all(TARGET.match(c) for c in consts):
            lines.append(node.lineno)
    return lines


def test_story_9_1_no_keyword_table_or_substring_match_outside_rules_data() -> None:
    hits = []
    for base in SOURCE_DIRS:
        for path in sorted(base.rglob("*.py")):
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(ROOT).as_posix()
            if "TASK_RULE_HINTS" in text:
                hits.append(f"{rel}: TASK_RULE_HINTS")
            if re.search(r"\bin task_norm\b", text):
                hits.append(f"{rel}: substring match")
            hits +=[f"{rel}:{line}: keyword table" for line in _keyword_tables(ast.parse(text))]
    assert hits == []


# AC 3: normalization.
def test_story_9_1_normalization_nfc_lower_unicode_words_and_unaccented_key() -> None:
    decomposed = unicodedata.normalize("NFD", "Bảng Dữ-Liệu_Đơn,hàng")
    words = rules.normalize_task_hint(decomposed)
    assert [w.text for w in words] == ["bảng", "dữ", "liệu", "đơn", "hàng"]
    assert all(unicodedata.is_normalized("NFC", w.text) for w in words)
    assert [w.folded for w in words] == ["bang", "du", "lieu", "don", "hang"]
    assert rules.normalize_task_hint("  ") == ()


def test_story_9_1_multi_word_keyword_matches_only_adjacent_words_in_order() -> None:
    table = _one_group_table("data table")
    assert _groups("edit the Data Table now", table) == ("g",)
    assert _groups("table data", table) == ()
    assert _groups("data in a table", table) == ()
    assert _groups("datatable", table) == ()


def test_story_9_1_unaccented_hint_matches_accented_keyword_but_not_another_accent() -> None:
    table = _one_group_table("bảng dữ liệu")
    assert _groups("bang du lieu", table) == ("g",)
    assert _groups("BẢNG DỮ LIỆU", table) == ("g",)
    assert _groups("băng dữ liệu", table) == ()  # a different accented word is a different word


# AC 4: `nút` and `button` give the same non-empty Rule groups through `uxui context --json`.
def _cli_groups(project: Path, task: str) -> set[str]:
    proc = run_cli("context", "--project", project, "--task", task, "--json")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    return {r["id"].rsplit("-", 1)[0] for r in json.loads(proc.stdout)["rules"]}


def test_story_9_1_nut_and_button_return_the_same_rule_groups(tmp_path: Path) -> None:
    (tmp_path / "design.config.json").write_text(json.dumps({**alpha1_config(), "profiles": [PROFILE]}) + "\n", encoding="utf-8")
    nut, button = _cli_groups(tmp_path, "nút"), _cli_groups(tmp_path, "button")
    assert nut and nut == button


# AC 5: no substring hits.
@pytest.mark.parametrize(("task", "keyword"), [("maintain", "ai"), ("performance", "form"), ("blueprint", "print")])
def test_story_9_1_word_containing_a_keyword_does_not_match_its_group(task: str, keyword: str) -> None:
    table = _table()
    group = rules.match_task_hint(keyword, table).groups
    assert group and not set(group) & set(_groups(task, table))
