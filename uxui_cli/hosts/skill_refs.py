"""Story 8.10 (FR-33; AD-1, AD-15; SA-17, SA-20): what a Skill text points at must exist after install.

Pure checks over Skill texts (Skill name -> `SKILL.md` text). Every input from outside `hosts` is a parameter: the
paths of an installed Consumer repo, the `uxui` commands and flags (derived from the `cli` parser by a test) and the
Rule IDs of the installed Rulebook. `hosts` never imports `cli` or `lifecycle` (AD-1).

- `skill_path_errors`: a path written as a code span (`vendor/rulebook/patterns/x.md`) exists in the tree.
- `skill_command_errors`: `uxui <command> [<subcommand>] --flag` and a code span of bare flags use real ones.
- `skill_rule_errors`: a Rule ID, range (`RSP-001..004`) or family (`MED-*`) exists in the Rulebook.
- `skill_task_hint_errors`: `--task <value>` equals the Skill's `defaultTaskHint` (Workflow contract).
- `description_budget_errors`: the summed catalog `description` stays within `descriptionBudget`.
Each returns error strings that name the Skill (empty = pass).
"""
from __future__ import annotations

import re
from collections.abc import Collection, Iterator, Mapping
from typing import Any

from .workflow_contract import contract_description_budget, contract_skills

# `uxui` commands as the `cli` parser defines them: command path ("" = root, "skills list") -> its long flags.
CliCommandTable = Mapping[str, Collection[str]]

CLI_NAME = "uxui"
ROOT_COMMAND = ""
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
# A `uxui` call: the name as a word (not `uxui-banner`, `uxui_context`), then its tokens up to the span or line end.
CLI_CALL_RE = re.compile(r"(?<![\w/.-])uxui[ \t]+([^`\n()]+)")
FLAG_RE = re.compile(r"--[a-z][a-z0-9-]*")
TASK_RE = re.compile(r"--task(?:[ \t]+|=)([^\s`)]+)")
# Prose punctuation that may follow a token written outside a code span.
TRAILING_PUNCTUATION = ".,;:"
# A code span counts as a path when it has a folder separator or one of these file extensions.
PATH_EXTENSIONS = (".md", ".json", ".css", ".yml", ".yaml", ".toml", ".js", ".ts", ".html", ".svg")
PATH_SPAN_RE = re.compile(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*/?")
# Rulebook Rule IDs are `<FAMILY>-<NNN>` (rule-index.json); a Skill may also name a range or a whole family.
RULE_REF_RE = re.compile(r"(?<![\w-])([A-Z][A-Z0-9]{1,4})-(\*|\d{3})(?:\.\.(\d{3}))?(?![\w*])")
RULE_NUMBER_WIDTH = 3


def _spans(text: str) -> Iterator[str]:
    return (m.group(1).strip() for m in CODE_SPAN_RE.finditer(text))


def skill_path_refs(text: str) -> list[str]:
    """Paths a Skill text names as code spans, in order (duplicates kept once)."""
    refs: list[str] = []
    for span in _spans(text):
        if span.startswith(("-", "<", "/")) or not PATH_SPAN_RE.fullmatch(span):
            continue
        if ("/" in span or span.endswith(PATH_EXTENSIONS)) and span not in refs:
            refs.append(span)
    return refs


def _tree_entries(tree_paths: Collection[str]) -> set[str]:
    """Files of the tree and every folder above them (POSIX, relative, no trailing slash)."""
    entries: set[str] = set()
    for path in tree_paths:
        parts = path.strip("/").split("/")
        entries.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    return entries


def skill_path_errors(skill_texts: Mapping[str, str], tree_paths: Collection[str]) -> list[str]:
    """Paths named by a Skill that the installed Consumer repo (`tree_paths`, relative POSIX files) lacks."""
    entries = _tree_entries(tree_paths)
    return [f"{name}: path {ref!r} does not exist in the installed Consumer repo"
            for name, text in skill_texts.items() for ref in skill_path_refs(text) if ref.rstrip("/") not in entries]


def _tokens(raw: str) -> list[str]:
    return [t.rstrip(TRAILING_PUNCTUATION) for t in raw.split() if t.rstrip(TRAILING_PUNCTUATION)]


def _flag(token: str) -> str | None:
    flag = token.split("=", 1)[0]
    return flag if FLAG_RE.fullmatch(flag) else None


def _children(commands: CliCommandTable, path: list[str]) -> set[str]:
    """Names of the direct subcommands of the command at `path` (`[]` = root)."""
    prefix = " ".join(path)
    rests = (key if not prefix else key[len(prefix) + 1:] for key in commands
             if key != prefix and (not prefix or key.startswith(prefix + " ")))
    return {rest for rest in rests if rest and " " not in rest}


def _call_errors(name: str, tokens: list[str], commands: CliCommandTable) -> list[str]:
    errors: list[str] = []
    while tokens and _flag(tokens[0]):
        flag = _flag(tokens.pop(0))
        if flag not in commands.get(ROOT_COMMAND, ()):
            errors.append(f"{name}: `{CLI_NAME}` has no flag {flag!r}")
    path: list[str] = []
    while children := _children(commands, path):
        if not tokens or tokens[0].startswith("-"):
            return errors + [f"{name}: `{' '.join([CLI_NAME, *path])}` is named without a command"]
        token = tokens.pop(0)
        path.append(token)
        if token not in children:
            return errors + [f"{name}: `{' '.join([CLI_NAME, *path])}` is not a command of the CLI"]
    command = " ".join(path)
    for flag in filter(None, map(_flag, tokens)):
        if flag not in commands[command]:
            errors.append(f"{name}: `{CLI_NAME} {command}` has no flag {flag!r}")
    return errors


def skill_command_errors(skill_texts: Mapping[str, str], commands: CliCommandTable) -> list[str]:
    """`uxui` calls and bare-flag code spans whose command, subcommand or flag the CLI lacks."""
    known_flags = {flag for flags in commands.values() for flag in flags}
    errors: list[str] = []
    for name, text in skill_texts.items():
        for match in CLI_CALL_RE.finditer(text):
            errors.extend(_call_errors(name, _tokens(match.group(1)), commands))
        for span in _spans(text):
            if span.startswith("--") and _flag(span.split()[0]):
                errors.extend(f"{name}: no `{CLI_NAME}` command has the flag {flag!r}"
                              for flag in filter(None, map(_flag, span.split())) if flag not in known_flags)
    return errors


def skill_rule_errors(skill_texts: Mapping[str, str], rule_ids: Collection[str]) -> list[str]:
    """Rule IDs, ranges and families named by a Skill that the installed Rulebook (`rule_ids`) lacks."""
    ids = set(rule_ids)
    families = {rule_id.rsplit("-", 1)[0] for rule_id in ids}
    errors: list[str] = []
    for name, text in skill_texts.items():
        for match in RULE_REF_RE.finditer(text):
            family, first, last = match.groups()
            if first == "*":
                missing = [] if family in families else [f"{family}-*"]
            else:
                numbers = range(int(first), int(last or first) + 1)
                missing = [i for i in (f"{family}-{n:0{RULE_NUMBER_WIDTH}d}" for n in numbers) if i not in ids]
            errors.extend(f"{name}: Rule {ref!r} does not exist in the Rulebook" for ref in missing)
    return errors


def skill_task_hint_errors(skill_texts: Mapping[str, str], contract: Mapping[str, Any]) -> list[str]:
    """`--task <value>` in a Skill whose value is not that Skill's `defaultTaskHint` (Skills outside the contract
    are skipped: the catalog check reports them)."""
    entries = contract_skills(contract)
    errors: list[str] = []
    for name, text in skill_texts.items():
        if name not in entries:
            continue
        want = entries[name]["defaultTaskHint"]
        errors.extend(f"{name}: --task {value!r} is not the defaultTaskHint {want!r} of the Workflow contract"
                      for value in (v.rstrip(TRAILING_PUNCTUATION) for v in TASK_RE.findall(text)) if value != want)
    return errors


def description_budget_errors(contract: Mapping[str, Any]) -> list[str]:
    """The summed `description` characters of the catalog over the contract's `descriptionBudget`."""
    total = sum(len(skill["description"]) for skill in contract["skills"])
    budget = contract_description_budget(contract)
    if total <= budget:
        return []
    return [f"Skill catalog descriptions total {total} characters, over descriptionBudget {budget}"]
