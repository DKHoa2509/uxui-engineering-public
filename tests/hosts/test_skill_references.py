"""Story 8.10 AC 1, 2 (FR-33; AD-1, AD-15, AD-19; audit SA-17, SA-20): Skill paths and `uxui` commands exist.

AC 1: the paths of a Consumer repo built by `init --apply` for every Host (CLI child on the running interpreter) go to
the `hosts` path check; it fails naming the Skill and the path, and passes on the current catalog. AC 2: the command
table walked from the `cli` parser goes to the `hosts` command check; `uxui verfy` fails it. Post-fix tests.
"""
from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest

from tests.architecture import TEMP_EDGES, collect_edges
from tests.hosts import cli_command_table, install_every_host, installed_skill_texts, rule_ids, tree_paths
from uxui_cli import hosts
from uxui_cli.cli import build_parser

ROOT = Path(__file__).resolve().parents[2]
VENDOR_PATTERNS = "vendor/rulebook/patterns/"
# Packages the Skill check must never reach (AD-1: `hosts` sits below `cli` and `lifecycle`).
FORBIDDEN_FROM_SKILL_CHECK = ("uxui_cli/cli/", "uxui_cli/main.py", "uxui_cli/lifecycle/")
# A code span that is a whole command line (with a flag), so an agent runs it as written.
COMMAND_SPAN_RE = re.compile(r"`(uxui [^`\n]*--[^`\n]*)`")
SKILL_CHECK_SOURCES = ("uxui_cli/hosts/", "tools/validate_skills.py")


@pytest.fixture(scope="module")
def consumer(tmp_path_factory: pytest.TempPathFactory) -> Path:
    project = tmp_path_factory.mktemp("story_8_10") / "consumer"
    install_every_host(project)
    return project


def _canonical() -> dict[str, str]:
    return hosts.read_canonical_skills(ROOT / "skills")


def _fixture_skill(step: str) -> dict[str, str]:
    return {"uxui-fixture": f"---\nname: uxui-fixture\n---\n## Workflow Steps\n1. {step}\n"}


def test_story_8_10_sa17_every_skill_path_exists_in_the_consumer_repo_of_every_host(consumer: Path) -> None:
    paths = tree_paths(consumer)
    assert hosts.skill_path_errors(_canonical(), paths) == []
    installed = installed_skill_texts(consumer)
    assert set(installed) == {hosts.HOST_SKILL_DIRS[h] for h in hosts.HOST_SKILL_DIRS}, sorted(installed)
    for rel, texts in installed.items():
        assert sorted(texts) == sorted(hosts.contract_skill_names(hosts.read_workflow_contract(ROOT))), rel
        assert hosts.skill_path_errors(texts, paths) == [], rel


def test_story_8_10_sa17_path_check_names_the_skill_and_the_missing_path(consumer: Path) -> None:
    texts = _fixture_skill("Consult `patterns/data-table.md` and `vendor/rulebook/patterns/dashboard.md`.")
    assert hosts.skill_path_errors(texts, tree_paths(consumer)) == [
        "uxui-fixture: path 'patterns/data-table.md' does not exist in the installed Consumer repo"]
    assert hosts.skill_path_errors(_fixture_skill("Never treat `archive/` as normative."), tree_paths(consumer))


def test_story_8_10_sa17_enterprise_points_to_vendor_rulebook_patterns_like_banner() -> None:
    texts = _canonical()
    for name in ("uxui-enterprise", "uxui-banner"):
        refs = [r for r in hosts.skill_path_refs(texts[name]) if "patterns/" in r]
        assert refs and all(r.startswith(VENDOR_PATTERNS) for r in refs), (name, refs)


def test_story_8_10_sa17_path_refs_are_code_spans_with_a_folder_or_a_file_extension() -> None:
    text = "`vendor/rulebook/` `design.config.json` `RSP-001..004` `4.1.3` `--ds-semantic-*` `uxui verify` `<picture>`"
    assert hosts.skill_path_refs(text) == ["vendor/rulebook/", "design.config.json"]


def test_story_8_10_sa20_every_uxui_command_and_flag_in_the_skills_exists() -> None:
    assert hosts.skill_command_errors(_canonical(), cli_command_table()) == []


@pytest.mark.parametrize(("step", "error"), [
    ("Run `uxui verfy --json`.", "uxui-fixture: `uxui verfy` is not a command of the CLI"),
    ("Run `uxui skills lst --json`.", "uxui-fixture: `uxui skills lst` is not a command of the CLI"),
    ("Run `uxui skills --json`.", "uxui-fixture: `uxui skills` is named without a command"),
    ("Run `uxui verify --scope changed --jsn`.", "uxui-fixture: `uxui verify` has no flag '--jsn'"),
    ("Run `uxui status --scope full`.", "uxui-fixture: `uxui status` has no flag '--scope'"),
    ("Pass `--scope full --fast`.", "uxui-fixture: no `uxui` command has the flag '--fast'"),
    ("Then run uxui verfy, and report.", "uxui-fixture: `uxui verfy` is not a command of the CLI"),
], ids=["verfy", "subcommand", "no-subcommand", "flag", "flag-of-other-command", "bare-flag", "prose"])
def test_story_8_10_sa20_command_check_fails_on_a_missing_command_subcommand_or_flag(step: str, error: str) -> None:
    assert hosts.skill_command_errors(_fixture_skill(step), cli_command_table()) == [error]


def test_story_8_10_sa20_command_check_ignores_values_skill_names_and_css_properties() -> None:
    step = ("Run `uxui update --to <ver> --dry-run --json`, `uxui skills list --json`; use `uxui-banner`, "
            "`uxui_context` and `--ds-semantic-*` tokens.")
    assert hosts.skill_command_errors(_fixture_skill(step), cli_command_table()) == []


def _unparsable_commands(texts: dict[str, str]) -> list[str]:
    """Command lines of the Skills the real CLI parser refuses (a required option is missing, a choice is wrong)."""
    errors = []
    for name, text in texts.items():
        for command in COMMAND_SPAN_RE.findall(text):
            try:
                build_parser().parse_args(shlex.split(command)[1:])
            except SystemExit:
                errors.append(f"{name}: {command}")
    return errors


def test_audit84_every_command_line_in_the_skills_is_complete() -> None:
    assert COMMAND_SPAN_RE.findall(_canonical()["uxui-migrate"]), "the update preview is checked"
    assert _unparsable_commands(_canonical()) == []


def test_audit84_a_command_line_without_a_required_option_is_found() -> None:
    step = "Run `uxui update --to <ver> --dry-run --json`; `uxui update` alone is only a name."
    assert _unparsable_commands(_fixture_skill(step)) == ["uxui-fixture: uxui update --to <ver> --dry-run --json"]


def test_audit85_skills_name_the_stacks_static_verify_reads() -> None:
    texts = _canonical()
    assert "`jsx`" in texts["uxui-help"] and "JSX/TSX/Vue" not in texts["uxui-help"]
    assert "unsupported JSX/TSX" not in texts["uxui-setup"]
    for rel in ("adapters/README.md", "docs/compatibility.md"):
        for line in (ROOT / rel).read_text(encoding="utf-8").splitlines():
            assert not ("UNSUPPORTED" in line and re.search(r"JSX/TSX\s*[,/]\s*Vue", line)), (rel, line)


def test_audit86_tokens_skill_gives_a_consumer_repo_a_path_outside_vendor() -> None:
    text = _canonical()["uxui-tokens"]
    assert "`governance/token-bridge.json`" in text and "never any file under `vendor/rulebook/`" in text
    assert "In the Framework source repository only: change the JSON source tokens" in text


def test_story_8_10_sa20_command_table_comes_from_the_cli_parser() -> None:
    table = cli_command_table()
    assert {"verify", "context", "skills", "skills list", "mcp serve", "release build"} <= set(table)
    assert {"--scope", "--json", "--release"} <= set(table["verify"]) and "--task" in table["context"]


def test_story_8_10_sa20_hosts_and_validate_skills_import_neither_cli_nor_lifecycle() -> None:
    edges = [e for e in collect_edges(ROOT) if e.src.startswith(SKILL_CHECK_SOURCES)]
    assert edges, "no import edge collected from hosts or tools/validate_skills.py"
    bad = [e for e in edges if e.tgt.startswith(FORBIDDEN_FROM_SKILL_CHECK)]
    assert bad == [] and TEMP_EDGES == (), (bad, TEMP_EDGES)


def test_story_8_10_banner_names_rule_families_of_the_installed_rulebook(consumer: Path) -> None:
    ids = rule_ids(consumer)
    assert hosts.skill_rule_errors(_canonical(), ids) == []
    banner = _canonical()["uxui-banner"]
    assert "`MED-*`" in banner and "`LND-*`" in banner and "MBN-" not in banner
    assert hosts.skill_rule_errors(_fixture_skill("Read (`MBN-*`) and `RSP-098..099`."), ids) == [
        "uxui-fixture: Rule 'MBN-*' does not exist in the Rulebook",
        "uxui-fixture: Rule 'RSP-098' does not exist in the Rulebook",
        "uxui-fixture: Rule 'RSP-099' does not exist in the Rulebook"]
