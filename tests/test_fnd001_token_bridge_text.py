"""Story 7.1b (FR-51; AD-15, AD-16, AD-17, AD-22): approved bridged tokens are stated in the rulebook itself.

- AC 1: Rule `FND-001` (source `core/foundations.md` and `passWhen` in `governance/rule-metadata.json`, both built into
  `rule-index.json`) states the recognition condition and «repo dùng Token bridge nhận `NO_NEW_ISSUES`, không nhận
  `PASS`»; every Rule keeps its level (compared with the index before this story, `LEVELS_BEFORE`).
- AC 2: `AGENTS.md` sections 4 and 6 and the Managed block body of every Host combination (English only, NFR-7).
- AC 3: Skills `uxui-build` / `uxui-verify`, Workflow contract `invariants`, Gemini command `description`, MCP
  `initialize` `instructions`; the generated files are rebuilt (drift check), and a Reference consumer copy gets the
  new Skill text from `init --apply`.
- AC 5: `uxui context --full --json` on a Reference consumer copy returns the new `FND-001` text from its Runtime.
"""
from __future__ import annotations

import io
import itertools
import json
import shutil
import subprocess
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.story_parity.frontend_architecture import check_levels
from uxui_cli import mcp
from uxui_cli.cli import main
from uxui_cli.hosts import HOST_SKILL_DIRS, TOKEN_BRIDGE_SENTENCE, managed_instruction_body

ROOT = Path(__file__).resolve().parents[1]
# The last commit before this story (Story 7.1a): its `rule-index.json` gives every Rule's level before the change.
LEVELS_BEFORE = "49ad917"
GIT_TIMEOUT_SEC = 60
LEGACY_SENTENCE = ("Áp dụng cho repo cũ: token đã bridge và đã phê duyệt không sinh Issue; repo dùng Token bridge nhận "
                   "`NO_NEW_ISSUES`, không nhận `PASS`.")
CONDITION = ("có người sở hữu, người duyệt khác người sở hữu, ngày duyệt, và digest đã duyệt khớp nội dung hiện tại "
             "của Token bridge")
NOT_PASS = "NO_NEW_ISSUES and PARTIAL are not PASS"
BRIDGE_NOT_PASS = "a repo that uses a Token bridge gets NO_NEW_ISSUES (TOKEN_BRIDGE_ACTIVE), never PASS"
VERIFY_STATUSES = ("PASS", "NO_NEW_ISSUES", "N/A", "PARTIAL", "FAIL", "NOT_RUN", "BLOCKED", "ERROR")


def _fnd001(index: dict[str, Any]) -> dict[str, Any]:
    return next(r for r in index["rules"] if r["id"] == "FND-001")


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_story_7_1b_fnd001_text_and_pass_when() -> None:
    rule = _fnd001(json.loads(_read("rule-index.json")))
    assert rule["level"] == "MUST" and rule["file"] == "core/foundations.md"
    text = rule["requirement"]
    for part in (CONDITION, "vai trò semantic hoặc component cùng kiểu", "Sửa ánh xạ sau khi duyệt làm phê duyệt hết "
                 "hiệu lực", "primitive của Framework hay của repo vẫn vi phạm", "Token bridge không miễn accessibility",
                 "Token bridge chưa có ánh xạ nào không ảnh hưởng kết quả", LEGACY_SENTENCE,
                 "repo chỉ nhận `PASS` khi dùng token của Framework"):
        assert part in text, part
    when = rule["passWhen"]
    assert "approved Token bridge" in when and "is a valid token, not an unknown token" in when
    assert "at most NO_NEW_ISSUES (TOKEN_BRIDGE_ACTIVE), never PASS" in when


@pytest.mark.history_parity
def test_story_7_1b_every_rule_keeps_its_level() -> None:
    before = subprocess.run(["git", "show", f"{LEVELS_BEFORE}:rule-index.json"], cwd=ROOT, check=True,
                            capture_output=True, timeout=GIT_TIMEOUT_SEC).stdout
    levels = {r["id"]: r["level"] for r in json.loads(before)["rules"]}
    # Alpha.4 only adds ARC-001..005; preserve the entire historical map, including its exact ID set.
    check_levels(levels, json.loads(_read("rule-index.json"))["rules"])


def test_story_7_1b_agents_md_sections_4_and_6() -> None:
    lines = _read("AGENTS.md").splitlines()
    four = next(line for line in lines if line.startswith("4. "))
    six = next(line for line in lines if line.startswith("6. "))
    assert "approved Token bridge" in four and "rule `FND-001`" in four
    assert ("a repo that uses a Token bridge, approved or not, gets `NO_NEW_ISSUES` (`TOKEN_BRIDGE_ACTIVE`), never "
            "`PASS`; only Framework tokens give `PASS`") in four
    assert "`NO_NEW_ISSUES` and `PARTIAL` are not `PASS`" in six and "`conformanceGaps`" in six


@pytest.mark.parametrize("hosts", [list(c) for n in range(1, len(HOST_SKILL_DIRS) + 1)
                                   for c in itertools.combinations(sorted(HOST_SKILL_DIRS), n)])
def test_story_7_1b_managed_block_states_the_sentence_in_english(hosts: list[str]) -> None:
    body = managed_instruction_body("4.0.0", hosts, ["saas-erp-crm"])
    assert TOKEN_BRIDGE_SENTENCE in body and "only Framework tokens give `PASS`" in TOKEN_BRIDGE_SENTENCE
    assert "approved or not" in TOKEN_BRIDGE_SENTENCE and body.isascii()


def test_story_7_1b_skills_contract_gemini_and_mcp() -> None:
    build, verify = _read("skills/uxui-build/SKILL.md"), _read("skills/uxui-verify/SKILL.md")
    assert "tokens declared in an approved Token bridge" in build and "`--ds-primitive-*` or repo primitives" in build
    assert "a repo that uses a Token bridge gets `NO_NEW_ISSUES` (`TOKEN_BRIDGE_ACTIVE`), never `PASS`" in build
    assert "Report the verify status as given (" + ", ".join(VERIFY_STATUSES) + ";" in verify
    assert "never report `NO_NEW_ISSUES` or `PARTIAL` as `PASS`" in verify
    invariants = json.loads(_read("workflows/workflow-contracts.json"))["stateMachine"]["invariants"]
    assert any(NOT_PASS in i and BRIDGE_NOT_PASS in i for i in invariants)
    for toml in sorted((ROOT / "adapters/gemini/commands/uxui").glob("*.toml")):
        text = toml.read_text(encoding="utf-8")
        assert NOT_PASS in text and BRIDGE_NOT_PASS in text, toml.name


def test_story_7_1b_mcp_initialize_instructions(tmp_path: Path) -> None:
    srv = mcp.UxuiMcpServer(_make_sample_web_repo(tmp_path))
    init = srv.handle_request({"jsonrpc": "2.0", "id": 0, "method": "initialize",
                               "params": {"protocolVersion": "2024-11-05"}})
    assert init is not None
    text = init["result"]["instructions"]
    assert NOT_PASS in text and BRIDGE_NOT_PASS in text


def _cli(*argv: str) -> dict[str, Any]:
    out = io.StringIO()
    with redirect_stdout(out):
        code = main([*argv, "--json"])
    env: dict[str, Any] = json.loads(out.getvalue())
    assert code == 0, env
    return env


def test_story_7_1b_reference_consumer_gets_the_new_texts(tmp_path: Path) -> None:
    repo = tmp_path / "enterprise"
    shutil.copytree(ROOT / "consumers" / "enterprise", repo)
    _cli("init", "--project", str(repo), "--apply")
    for skill_dir in (".claude/skills", ".agents/skills"):
        build = (repo / skill_dir / "uxui-build" / "SKILL.md").read_text(encoding="utf-8")
        verify = (repo / skill_dir / "uxui-verify" / "SKILL.md").read_text(encoding="utf-8")
        assert "approved Token bridge" in build and "never report `NO_NEW_ISSUES` or `PARTIAL` as `PASS`" in verify
    env = _cli("context", "--project", str(repo), "--full")
    assert LEGACY_SENTENCE in next(r for r in env["rules"] if r["id"] == "FND-001")["requirement"]
