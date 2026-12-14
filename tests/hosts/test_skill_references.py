"""Story 8.10 AC 1, 2 (FR-33; AD-1, AD-15, AD-19; audit SA-17, SA-20): Skill paths and `uxui` commands exist.

AC 1: the paths of a Consumer repo built by `init --apply` for every Host (CLI child on the running interpreter) go to
the `hosts` path check; it fails naming the Skill and the path, and passes on the current catalog. AC 2: the command
table walked from the `cli` parser goes to the `hosts` command check; `uxui verfy` fails it. Post-fix tests.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.architecture import TEMP_EDGES, collect_edges
from tests.hosts import cli_command_table, install_every_host, installed_skill_texts, rule_ids, tree_paths
from uxui_cli import hosts

ROOT = Path(__file__).resolve().parents[2]
VENDOR_PATTERNS = "vendor/rulebook/patterns/"
# Packages the Skill check must never reach (AD-1: `hosts` sits below `cli` and `lifecycle`).
FORBIDDEN_FROM_SKILL_CHECK = ("uxui_cli/cli/", "uxui_cli/main.py", "uxui_cli/lifecycle/")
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
    assert hosts.skill_rule_errors(_fixture_skill("Read (`MBN-*`) and `RSP-004..006`."), ids) == [
        "uxui-fixture: Rule 'MBN-*' does not exist in the Rulebook",
        "uxui-fixture: Rule 'RSP-006' does not exist in the Rulebook"]
