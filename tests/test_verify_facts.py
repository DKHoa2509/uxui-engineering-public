"""Story 6.1 (FR-21, FR-22; AD-10, AD-11): the versioned facts schema and the CSS/HTML Source adapters that emit it.

- AC 1: five fact kinds, each with `file`, `line`, `column`, `snippet`; `class_token` with its raw string, resolved
  declarations, `alpha` (0–1) and `elementId` (same for the classes of one tag, different between tags); both
  adapters are pure functions of one file's text and never read the disk.
- AC 6: golden test of each adapter on a fixed CSS and HTML sample (`tests/verify_facts/golden.py` rewrites them).
"""
from __future__ import annotations

import ast
import copy
import dataclasses
import inspect
import json
from pathlib import Path
from typing import Any

import pytest

from tests.verify_facts.golden import SAMPLE_FILES, dumps, facts_of, golden_path
from uxui_cli.verify import (
    CSS_FACT_KINDS,
    FACT_KINDS,
    FACTS_JSON_SCHEMA,
    FACTS_SCHEMA_VERSION,
    HTML_FACT_KINDS,
    JSX_FACT_KINDS,
    ClassTokenFact,
    ElementFact,
    css_facts,
    fact_json,
    facts_document,
    facts_schema_errors,
    html_facts,
    jsx_facts,
)

ROOT = Path(__file__).resolve().parents[1]
ADAPTERS_DIR = ROOT / "uxui_cli" / "verify" / "adapters"
COMMON_FIELDS = ("file", "line", "column", "snippet")
# Names an adapter module would need to reach the disk.
DISK_NAMES = {"open", "read_text", "read_bytes", "Path", "pathlib", "os", "io", "load_json", "read_json"}


# --- AC 1: the schema ---------------------------------------------------------------------------------------------

def test_story_6_1_facts_schema_is_versioned_with_five_kinds() -> None:
    # Story 6.3: two diagnostic kinds of the JSX/TSX adapter; Story 6.4: `class_token.variants`, `unresolved-class`.
    # 7: more at-rules are read; classes outside a JSX attribute, variants configs, HTML class bindings.
    # 8 (alpha.11): what is inside a button or link, the parent of an element.
    # 9 (alpha.13): `element.keyboard`, `content` "data", template marks, Tailwind v4 at-rules.
    # 10 (alpha.13): `class_token.choice`, the condition or table index a class depends on.
    assert FACTS_SCHEMA_VERSION == 10
    assert FACT_KINDS == ("declaration", "class_token", "element", "at_rule", "custom_property")
    assert FACTS_JSON_SCHEMA["properties"]["schemaVersion"] == {"const": FACTS_SCHEMA_VERSION}
    fact = FACTS_JSON_SCHEMA["$defs"]["fact"]
    assert fact["properties"]["kind"] == {"enum": list(FACT_KINDS)}
    assert set(COMMON_FIELDS) <= set(fact["required"])
    assert CSS_FACT_KINDS | HTML_FACT_KINDS == set(FACT_KINDS)
    assert JSX_FACT_KINDS == {"declaration", "custom_property", "class_token", "element"}  # Story 6.3


@pytest.mark.parametrize("sample", SAMPLE_FILES)
def test_story_6_1_every_fact_carries_file_position_and_snippet(sample: str) -> None:
    doc = facts_of(sample)
    assert facts_schema_errors(doc) == []
    assert doc["facts"] and all(f["file"] == sample for f in doc["facts"])
    for f in doc["facts"]:
        assert all(f[k] not in (None, "") for k in COMMON_FIELDS), f
        assert f["line"] >= 1 and f["column"] >= 1


def test_story_6_1_schema_rejects_a_fact_without_snippet_or_unknown_kind() -> None:
    doc = facts_of("sample.css")
    no_snippet = copy.deepcopy(doc)
    del no_snippet["facts"][0]["snippet"]
    assert facts_schema_errors(no_snippet)
    unknown = copy.deepcopy(doc)
    unknown["facts"][0]["kind"] = "selector"
    assert facts_schema_errors(unknown)
    old = {**doc, "schemaVersion": FACTS_SCHEMA_VERSION + 1}
    assert facts_schema_errors(old)


def test_story_6_1_class_token_carries_raw_string_declarations_alpha_and_element_id() -> None:
    html = '<p class="a  b">x</p>\n<p\n  class="c">y</p><br class=d>\n'
    tokens = [f for f in html_facts(html, "x.html").facts if isinstance(f, ClassTokenFact)]
    assert [t.raw for t in tokens] == ["a", "b", "c", "d"]
    assert [(t.line, t.column) for t in tokens] == [(1, 11), (1, 14), (3, 10), (3, 28)]
    assert all(t.snippet == t.raw and t.declarations is None and t.alpha is None for t in tokens)
    # Two classes on one tag share `elementId`; classes of different tags do not.
    assert tokens[0].element_id == tokens[1].element_id
    assert len({tokens[1].element_id, tokens[2].element_id, tokens[3].element_id}) == 3
    resolved = ClassTokenFact("class_token", "x.html", 1, 1, "bg-black/50", "bg-black/50",
                              (("background-color", "rgb(0 0 0 / 0.5)"),), 0.5, 1)
    doc = {"schemaVersion": FACTS_SCHEMA_VERSION, "file": "x.html", "facts": [fact_json(resolved)],
           "diagnostics": []}
    assert facts_schema_errors(doc) == []
    assert doc["facts"][0]["alpha"] == 0.5
    assert doc["facts"][0]["declarations"] == [{"property": "background-color", "value": "rgb(0 0 0 / 0.5)"}]
    with pytest.raises(ValueError):
        dataclasses.replace(resolved, alpha=1.5)
    doc["facts"][0]["alpha"] = 2
    assert facts_schema_errors(doc)


def test_story_6_1_html_element_ids_follow_tags_and_schema_checks_element_id() -> None:
    facts = html_facts('<div class="x y"><span class="z"></span></div>', "a.html").facts
    by_kind = [(f.kind, f.element_id) for f in facts if isinstance(f, (ElementFact, ClassTokenFact))]
    assert by_kind == [("element", 1), ("class_token", 1), ("class_token", 1), ("element", 2), ("class_token", 2)]


# --- AC 1: pure adapters ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("adapter", [css_facts, html_facts, jsx_facts])
def test_story_6_1_adapter_takes_text_and_returns_facts(adapter: Any) -> None:
    # Story 6.4: the JSX adapter also takes the class-merge functions in force (keyword with the config default).
    params = inspect.signature(adapter).parameters
    assert list(params)[:2] == ["text", "file"]
    assert all(p.default is not inspect.Parameter.empty for p in list(params.values())[2:])
    out = adapter("", "empty")
    assert out.file == "empty" and out.facts == () and out.diagnostics == ()


def test_story_6_1_adapters_never_read_the_disk() -> None:
    files = sorted(ADAPTERS_DIR.glob("*.py"))
    assert {p.name for p in files} >= {"css.py", "html.py", "jsx.py", "jsx_parse.py", "jsx_css.py", "jsx_imports.py"}
    for path in files:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Name):
                assert node.id not in DISK_NAMES, f"{path.name}:{node.lineno} {node.id}"
            elif isinstance(node, ast.Attribute):
                assert node.attr not in DISK_NAMES, f"{path.name}:{node.lineno} {node.attr}"
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names = {a.name for a in node.names} | {getattr(node, "module", None) or ""}
                assert not names & DISK_NAMES, f"{path.name}:{node.lineno} imports {names & DISK_NAMES}"


def test_story_6_1_adapter_output_is_the_same_for_the_same_text() -> None:
    for sample in SAMPLE_FILES:
        assert facts_of(sample) == facts_of(sample)


# --- AC 6: golden facts -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("sample", SAMPLE_FILES)
def test_story_6_1_adapter_facts_match_tracked_golden(sample: str) -> None:
    golden = golden_path(sample)
    assert golden.is_file(), f"run `python -m tests.verify_facts.golden` to create {golden.name}"
    assert dumps(facts_of(sample)) == golden.read_text(encoding="utf-8")


def test_story_6_1_changed_adapter_output_fails_the_golden(monkeypatch: pytest.MonkeyPatch) -> None:
    golden = golden_path("sample.css").read_text(encoding="utf-8")
    monkeypatch.setattr("uxui_cli.verify.adapters.css.snippet_text", lambda text: text)  # an adapter change
    text = (golden_path("sample.css").parent / "sample.css").read_text(encoding="utf-8")
    assert dumps(facts_document(css_facts(text, "sample.css"))) != golden


def test_story_6_1_golden_files_are_valid_facts_documents() -> None:
    for sample in SAMPLE_FILES:
        doc = json.loads(golden_path(sample).read_text(encoding="utf-8"))
        assert facts_schema_errors(doc) == [] and doc["schemaVersion"] == FACTS_SCHEMA_VERSION
    css = json.loads(golden_path("sample.css").read_text(encoding="utf-8"))
    kinds = {f["kind"] for f in css["facts"]}
    assert kinds == {"declaration", "custom_property", "at_rule"} and css["diagnostics"]
    html = json.loads(golden_path("sample.html").read_text(encoding="utf-8"))
    assert {f["kind"] for f in html["facts"]} == {"element", "class_token"}
    jsx = json.loads(golden_path("sample.tsx").read_text(encoding="utf-8"))  # Story 6.3
    assert {f["kind"] for f in jsx["facts"]} == {"element", "class_token", "declaration", "custom_property"}
    assert {d["kind"] for d in jsx["diagnostics"]} == {"recovered-parse-error", "unanalyzed-expression",
                                                        "unresolved-class"}  # Story 6.4: `p-4`, `m-2`
