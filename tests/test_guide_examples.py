"""Audit 2026-12-22 items 87-92 and 100: what the guides tell a user to write, run or expect is what the code does.

Examples are read out of the shipped documents and given to the real loaders, so a changed contract fails here.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import date
from importlib import resources
from pathlib import Path

import pytest

from uxui_cli.kernel import CONFORMANCE_GAP_CODES, VERSION, Status, exit_code, load_json, pep440_version
from uxui_cli.rules import mandatory_floor
from uxui_cli.tokens import approval_problems, bridge_digest, framework_roles, token_bridge_errors
from uxui_cli.verify import RegisterContext, check_rules, load_register

ROOT = Path(__file__).resolve().parents[1]
JSON_BLOCK_RE = re.compile(r"```json\n(.*?)```", re.DOTALL)
CRITERION_RE = re.compile(r"(?<![\d.])[1-4]\.\d\.\d{1,2}(?![\d.])")
STATUS_ROW_RE = re.compile(r"^\| `([A-Z_/]+)` \| .* \| ([^|]+) \| ([^|]+) \|$", re.MULTILINE)
EXAMPLE_FILES = {"default": ["src/app.css", "src/index.html", "src/legacy/cart.css"]}


def _text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _example(rel: str) -> object:
    (block,) = JSON_BLOCK_RE.findall(_text(rel))
    return json.loads(block)


def test_audit87_exception_examples_load_in_both_forms_and_name_every_field() -> None:
    entries = _example("governance/exceptions.md")
    first_expiry = min(date.fromisoformat(e["expires"]) for e in entries)
    ctx = RegisterContext(load_json(ROOT / "rule-index.json"), check_rules(), first_expiry, EXAMPLE_FILES,
                          lambda path: path == "src/app.css")
    register = load_register(entries, ctx)
    assert [e.legacy for e in register.live] == [False, True] and register.expired == ()


def test_audit87_exception_template_uses_the_field_name_of_the_register() -> None:
    assert "reviewer" in _text("templates/exception.md") and "approver" not in _text("templates/exception.md")


def test_audit88_token_bridge_example_is_valid_and_the_page_names_every_field() -> None:
    rel = "governance/token-bridge.md"
    doc = _example(rel)
    roles = framework_roles(ROOT / "tokens")
    assert token_bridge_errors(doc, roles=roles, app_scopes=["default"], project_paths=["src/styles/tokens.css"]) == []
    schema = json.loads(resources.files("uxui_cli.tokens").joinpath("token-bridge.schema.json").read_text(encoding="utf-8"))
    missing = [name for name in schema["properties"] if f"`{name}`" not in _text(rel)]
    assert missing == []
    assert approval_problems(doc, bridge_digest(doc)) == ("approval-stale",), "the example is not approved as copied"
    assert approval_problems({**doc, "approvedDigest": bridge_digest(doc)}, bridge_digest(doc)) == ()


@pytest.mark.parametrize("rel", ["core/foundations.md", "tokens/README.md", "RULEBOOK.md"])
def test_audit88_the_token_pages_lead_to_the_bridge_guide(rel: str) -> None:
    assert "governance/token-bridge.md)" in _text(rel)


def _rule_texts() -> Iterator[tuple[str, str]]:
    for rule in load_json(ROOT / "rule-index.json")["rules"]:
        yield rule["id"], rule["file"]


def test_audit89_a_rule_that_cites_a_criterion_declares_it() -> None:
    metadata = load_json(ROOT / "governance/rule-metadata.json")
    errors = []
    for rule_id, rel in _rule_texts():
        body = _text(rel).split(f"### {rule_id} ", 1)[1].split("\n### ", 1)[0]
        errors += [f"{rule_id}: {c}" for c in CRITERION_RE.findall(body) if c not in metadata[rule_id]["wcag"]]
    assert errors == []


def test_audit89_rules_that_restate_a_criterion_are_in_the_mandatory_floor() -> None:
    assert {"CMP-003", "CMP-004", "FRM-001", "FND-003"} <= mandatory_floor(load_json(ROOT / "rule-index.json"))


def _exits(cell: str) -> set[int]:
    return {int(n) for n in re.findall(r"\b\d\b", cell.split("(", 1)[0])}


def test_audit91_readme_status_table_matches_the_exit_codes() -> None:
    rows = {name: (_exits(plain), _exits(release)) for name, plain, release in STATUS_ROW_RE.findall(_text("README.md"))}
    assert set(rows) == {s.value for s in Status}
    for status in (s for s in Status if s is not Status.ERROR):
        assert rows[status.value] == ({exit_code(status)}, {exit_code(status, release=True)}), status
    invalid, internal = exit_code(Status.ERROR, "CONFIG_INVALID"), exit_code(Status.ERROR)
    assert rows["ERROR"] == ({invalid, internal}, {invalid, internal})
    assert exit_code(Status.NO_NEW_ISSUES, "EXCEPTIONS_ACTIVE", release=True) == 0, "the footnote of NO_NEW_ISSUES"
    assert CONFORMANCE_GAP_CODES[-1] == "EXCEPTIONS_ACTIVE"


def test_audit90_upgrade_text_names_no_older_release() -> None:
    guide, readme = _text("docs/upgrade.md"), _text("README.md")
    assert f"TARGET={VERSION}\n" in guide
    assert "docs/upgrade.md" in readme and "docs/upgrade-alpha4.md" not in readme
    found = set(re.findall(r"4\.0\.0-alpha\.\d+|4\.0\.0a\d+", guide + readme))
    assert found <= {VERSION, pep440_version(VERSION)}


def test_audit92_design_contract_describes_app_scopes() -> None:
    text = _text("DESIGN.md")
    assert "`scopes[]`" in text and "--app-scope" in text
    assert "separate configs" not in text and "this RC" not in text


def test_audit100_security_policy_uses_private_reporting_and_owners_cover_release_paths() -> None:
    policy, owners = _text("SECURITY.md"), _text(".github/CODEOWNERS")
    assert "/security/advisories/new" in policy
    assert not re.search(r"[\w.+-]+@[\w-]+\.\w+", policy), "no personal address"
    rules = [line.split() for line in owners.splitlines() if line and not line.startswith("#")]
    paths = {r[0] for r in rules}
    assert {"*", "/.github/", "/uxui_cli/", "/tools/", "/templates/ci/"} <= paths
    assert all(len(r) == 2 and r[1].startswith("@") for r in rules)
    assert [p for p in paths - {"*"} if not (ROOT / p.strip("/")).exists()] == []
