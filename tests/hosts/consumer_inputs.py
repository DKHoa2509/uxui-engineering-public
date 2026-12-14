"""Inputs of the Skill reference checks that live outside `hosts` (Story 8.10; FR-33, AD-1, AD-19).

- `install_every_host`: a Consumer repo built by `init --apply` for every Host, through the CLI child started with
  the running interpreter (`tests.ledger.cli.run_cli`, AD-19).
- `tree_paths`, `installed_skill_texts`, `rule_ids`: what that tree holds.
- `cli_command_table`: command path -> long flags, walked from the `cli` parser.
`hosts` gets these as parameters; it never imports `cli` or `lifecycle`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tests.ledger.cli import run_cli
from uxui_cli import hosts
from uxui_cli.cli import build_parser

# Rule index of the Runtime installed in a Consumer repo.
RULE_INDEX_REL = "vendor/rulebook/rule-index.json"
SKILL_FILE = "SKILL.md"
# Output tail shown when `init` fails (keeps the assertion message readable).
FAILURE_TAIL_CHARS = 800


def install_every_host(project: Path) -> None:
    """`uxui init --apply` for every Host `hosts` knows, into `project` (created when missing)."""
    project.mkdir(parents=True, exist_ok=True)
    every_host = ",".join(sorted(hosts.HOST_SKILL_DIRS))
    proc = run_cli("init", "--project", project, "--agents", every_host, "--apply", "--json")
    assert proc.returncode == 0, proc.stdout[-FAILURE_TAIL_CHARS:] + proc.stderr[-FAILURE_TAIL_CHARS:]


def tree_paths(project: Path) -> list[str]:
    """Every file of the tree, relative POSIX paths, sorted."""
    return sorted(p.relative_to(project).as_posix() for p in project.rglob("*") if p.is_file())


def installed_skill_texts(project: Path) -> dict[str, dict[str, str]]:
    """Skill directory of the tree -> {Skill name -> SKILL.md text}, for each Host Skill directory present."""
    return {rel: hosts.read_canonical_skills(project / rel)
            for rel in hosts.ALL_SKILL_DIRS if (project / rel).is_dir()}


def rule_ids(project: Path) -> set[str]:
    """Rule IDs of the installed Rulebook."""
    index = json.loads((project / RULE_INDEX_REL).read_text(encoding="utf-8"))
    return {rule["id"] for rule in index["rules"]}


def cli_command_table(parser: argparse.ArgumentParser | None = None) -> dict[str, frozenset[str]]:
    """Command path ("" = root, "skills list") -> long flags of that command, from the `cli` parser."""
    table: dict[str, frozenset[str]] = {}

    def walk(node: argparse.ArgumentParser, path: tuple[str, ...]) -> None:
        flags: set[str] = set()
        children: dict[str, argparse.ArgumentParser] = {}
        for action in node._actions:
            if isinstance(action, argparse._SubParsersAction):
                children.update(action.choices)
            else:
                flags.update(o for o in action.option_strings if o.startswith("--"))
        table[" ".join(path)] = frozenset(flags)
        for name, child in children.items():
            walk(child, (*path, name))

    walk(parser or build_parser(), ())
    return table
