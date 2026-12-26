"""Exact frontend-architecture delta since public alpha.3, checked and projected back to that shape.

The additions are verified before new output is projected to the old one. Never discard a prefix or reorder existing
data. `tests/test_frontend_architecture_parity.py` compares the projection with hashes of the alpha.3 checkout.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from uxui_cli.rules import floor_first

from .mcp_session import CALLS, URIS
from .versions import code_version, mask_versions

ROOT = Path(__file__).resolve().parents[2]
ARC_IDS = tuple(f"ARC-{n:03d}" for n in range(1, 7))
OLD_COUNT = 127
# alpha.8: four Rules name the WCAG criteria they already asked for (all four had none), nothing else in them changed.
WCAG_ADDED = {
    "CMP-003": ["1.4.1"], "CMP-004": ["3.3.2", "4.1.2"], "FND-003": ["1.4.11"],
    "FRM-001": ["1.4.1", "3.3.1", "3.3.2", "3.3.3"],
}
# alpha.11 (feedback on alpha.10): eight new Rules; seven older ones say more. After it: four new Rules
# (visible density), CNT-002 and eight older ones say more. alpha.13: no new Rule, more text and the WCAG criteria that had
# no Rule. The file has every changed field as it was before.
ALPHA11_RULES = {"CMP-008": "SHOULD", "CNT-005": "SHOULD", "FND-008": "SHOULD", "FND-009": "SHOULD", "NAV-004": "SHOULD",
                 "RSP-006": "MUST", "RSP-007": "SHOULD", "RSP-008": "SHOULD",
                 "CMP-009": "SHOULD", "ENT-005": "SHOULD", "INT-006": "SHOULD", "RSP-012": "SHOULD"}
BEFORE_ALPHA11 = json.loads((Path(__file__).parent / "rules-before-alpha11.json").read_text(encoding="utf-8"))
ADDED_IDS = (*ARC_IDS, *ALPHA11_RULES)
ARC_FILE = "core/frontend-architecture.md"
OLD_TRIGGER = "- **Activate when:** Request to audit existing UI quality, accessibility, tokens, or UX consistency."
OLD_DESCRIPTION = (
    "Audit an existing screen, feature or repository for UX/UI issues with evidence-backed findings and a "
    "prioritized remediation plan. Use when the user asks for a UX/UI audit of existing UI. Do not use to "
    "modify application code, review a single diff or audit backend code."
)
# alpha.13: the first step and the verify line of every Skill (one `context` command, a full run read as a summary).
AUDIT_LINES = {
    "1. Run `uxui doctor --json` and": "1. Run `uxui context --json`, `uxui doctor --json`, and `uxui verify --scope full --json`.",
    "- Run `uxui verify` once,": "- Run `uxui verify --scope changed --json` (or `--scope full --release --json` for release gates).",
}
BOOK_DATE, OLD_BOOK_DATE = "**Phiên bản:** 27/12/2026", "**Phiên bản:** 07/12/2026"
RULEBOOK_ROW = ("| [Frontend architecture](core/frontend-architecture.md) | Cấu trúc, chiều import, "
                "ranh giới module và nguồn UI dùng chung |\n")
# alpha.8 (docs/adr/0001-status-text-on-page-and-rows.md): 12 more status text pairs. alpha.11: 13 optional pairs
# (app chrome, error text: docs/adr/0002-app-chrome-and-error-text.md). Next: 44 optional pairs (selection edge,
# status icons: docs/adr/0003-selection-edge-status-icon-control-box.md).
OLD_PAIR_COUNT, PAIR_COUNT = 91, 160
# alpha.8: step 3 tells an application repository apart from the Framework's own source.
OLD_THEME_STEP = ("3. Thay brand/theme qua [tokens](tokens/README.md), chạy build/verify; "
                  "không sửa generated CSS.\n")
THEME_STEP_START = "3. Repo ứng dụng dùng [tokens](tokens/README.md) có sẵn"


def check_levels(historical: dict[str, str], rows: list[dict[str, Any]]) -> None:
    """Retain every pre-7.1b ID and level, plus the declared advisory ARC Rules."""
    assert not set(ADDED_IDS).intersection(historical)
    assert len(rows) == len(historical) + len(ADDED_IDS)
    assert {r["id"]: r["level"] for r in rows if r["id"] not in ADDED_IDS} == historical
    assert {r["id"]: r["level"] for r in rows if r["id"] in ALPHA11_RULES} == ALPHA11_RULES
    assert [(r["id"], r["level"]) for r in rows if r["id"] in ARC_IDS] == [(i, "SHOULD") for i in ARC_IDS]


def without_added_wcag(rule_id: str, row: dict[str, Any]) -> dict[str, Any]:
    """`row` before alpha.8 mapped the Rule to WCAG; the mapping must be exactly the declared one."""
    if rule_id not in WCAG_ADDED:
        return row
    assert row["wcag"] == WCAG_ADDED[rule_id]
    return {**row, "wcag": []}


def previous_metadata(data: dict[str, Any]) -> dict[str, Any]:
    """Keep the old FND-001 text mapping aligned; no other metadata entry may disappear."""
    assert len(data) == OLD_COUNT + len(ADDED_IDS)
    result = {rule_id: row for rule_id, row in data.items() if rule_id not in ALPHA11_RULES}
    for rule_id in ARC_IDS:
        row = result.pop(rule_id)
        assert row["method"] == "manual" and row["wcag"] == []
    before = {rule_id: {k: v for k, v in old.items() if k in result[rule_id]} for rule_id, old in BEFORE_ALPHA11.items()}
    return {rule_id: without_added_wcag(rule_id, {**row, **before.get(rule_id, {})}) for rule_id, row in result.items()}


def previous_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Only the complete canonical ARC additions in their published order."""
    canonical = json.loads((ROOT / "rule-index.json").read_text(encoding="utf-8"))["rules"]
    additions = [r for r in canonical if r["id"] in ARC_IDS]
    assert tuple(r["id"] for r in additions) == ARC_IDS
    for r in additions:
        assert (r["level"], r["file"], r["method"]) == ("SHOULD", ARC_FILE, "manual")
        assert (r["profiles"], r["platforms"], r["wcag"]) == (["all"], ["web"], [])
    assert [r for r in rows if r["id"] in ARC_IDS] == additions
    by_id = {r["id"]: r for r in canonical}
    assert all(r == by_id[r["id"]] for r in rows if r["id"] in ALPHA11_RULES or r["id"] in BEFORE_ALPHA11)
    return [without_added_wcag(r["id"], {**r, **BEFORE_ALPHA11.get(r["id"], {})}) for r in rows
            if r["id"] not in ADDED_IDS]


def previous_total(env: dict[str, Any]) -> dict[str, Any]:
    """The existing single-ID and task-filtered queries retain totalRules even after hint masking."""
    assert env["totalRules"] == OLD_COUNT + len(ADDED_IDS)
    return {**env, "totalRules": OLD_COUNT}


def previous_order(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Rows of `previous_rows`, floor first as before alpha.8: a WCAG mapping puts a Rule in the floor."""
    canonical = json.loads((ROOT / "rule-index.json").read_text(encoding="utf-8"))["rules"]
    at = {r["id"]: i for i, r in enumerate(canonical)}
    return [dict(r) for r in floor_first(sorted(rows, key=lambda r: at[r["id"]]))]


def previous_context(env: dict[str, Any]) -> dict[str, Any]:
    """Full, unfiltered context on each Reference consumer. IDs, counts and ordering still matter."""
    rows = env["rules"]
    summary = env["applicableRulesSummary"]
    assert summary["total"] == OLD_COUNT + len(ADDED_IDS)
    assert summary["matched"] == len(rows)
    assert summary["shouldIds"] == [r["id"] for r in rows if r["level"] == "SHOULD"]
    assert summary["mustIds"] == [r["id"] for r in rows if r["level"] == "MUST"]
    old = previous_order(previous_rows(rows))
    summary = {**summary, "total": OLD_COUNT, "matched": len(old),
               "mustIds": [r["id"] for r in old if r["level"] == "MUST"],
               "shouldIds": [r["id"] for r in old if r["level"] == "SHOULD"]}
    return {**env, "rules": old, "applicableRulesSummary": summary}


def previous_tokens(env: dict[str, Any]) -> dict[str, Any]:
    """`uxui_tokens` with the pair count of the contrast contract before alpha.8."""
    assert env["contrastPairCount"] == PAIR_COUNT
    return {**env, "contrastPairCount": OLD_PAIR_COUNT}


def previous_book(text: str) -> str:
    assert text.count(RULEBOOK_ROW) == 1 and text.count(BOOK_DATE) == 1
    text = text.replace(BOOK_DATE, OLD_BOOK_DATE)
    step, = [line for line in text.splitlines(keepends=True) if line.startswith(THEME_STEP_START)]
    return text.replace(RULEBOOK_ROW, "").replace(step, OLD_THEME_STEP)


def previous_audit(text: str) -> str:
    """Restore only the explicitly expanded activation, description and steps of uxui-audit."""
    source = (ROOT / "skills/uxui-audit/SKILL.md").read_text(encoding="utf-8")
    assert text == mask_versions(source, (code_version(ROOT),))
    lines = text.split("\n")
    assert "frontend architecture" in lines[2] and lines[2].startswith("description: ")
    lines[2] = f'description: "{OLD_DESCRIPTION}"'
    trigger, = [s for s in lines if s.startswith("- **Activate when:** ")]
    assert "frontend architecture" in trigger
    lines[lines.index(trigger)] = OLD_TRIGGER
    for now, before in AUDIT_LINES.items():
        at, = [i for i, line in enumerate(lines) if line.startswith(now)]
        lines[at] = before
    start, = [i for i, line in enumerate(lines) if line.startswith("4. For web UI in scope,")]
    assert "ARC-001 through ARC-006" in lines[start] and ARC_FILE in lines[start]
    assert lines[start + 1].startswith("5. Visual Cross-Route Audit")
    assert lines[start + 2].startswith("6. Map actual route")
    assert lines[start + 3].startswith("7. Label each observation")
    assert lines[start + 4].startswith("8. Landing or marketing page")  # A6-V1
    assert lines[start + 5].startswith("9. Deliver a prioritized")
    lines[start:start + 6] = ["4." + lines[start + 5][2:]]
    return "\n".join(lines)


def project_mcp_delta(messages: dict[Any, Any]) -> None:
    """Project only the uninitialized, version-normalized *post* replay, before other text views."""
    def call(name: str) -> dict[str, Any]:
        msg = messages[10 + [n for n, _ in CALLS].index(name)]
        return msg["result"]["content"][0]["text"]

    def resource(uri: str) -> dict[str, Any]:
        item = messages[30 + URIS.index(uri)]["result"]["contents"][0]
        assert item["uri"] == uri
        return item

    query = call("uxui_rules")
    query["parsedText"] = previous_total(query["parsedText"])
    tokens = call("uxui_tokens")
    tokens["parsedText"] = previous_tokens(tokens["parsedText"])
    idx = resource("uxui://rule-index")["text"]["parsedText"]
    idx["rules"] = previous_rows(idx["rules"])
    book = resource("uxui://rulebook")
    book["text"] = previous_book(book["text"])
    skill = call("uxui_skill_read")["parsedText"]
    assert skill["skillName"] == "uxui-audit"
    new = skill["content"]
    skill["content"] = previous_audit(new)
    prompt = messages[40]["result"]["messages"][0]["content"]
    assert prompt["text"].count(new) == 1
    prompt["text"] = prompt["text"].replace(new, skill["content"])
