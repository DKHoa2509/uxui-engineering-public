"""Refactor `cli` split: `uxui` behaves the same before and after `uxui_cli/main.py` became the `cli` package.

Pure move (no story): `main.py` (354 lines) was split into `uxui_cli/cli/` (parser, output, run, one handler
module per domain); `uxui_cli/main.py` keeps `main(argv)` for the console script and the ledger CLI prelude.
Each side is a clone (`tests.story_parity.code_root_at`, own `_data` payload) and runs through
`tests.ledger.cli.run_cli`: the side before the split (`PRE_SPLIT_COMMIT`, the merge commit it starts from) and
the split commit itself (`SPLIT_COMMIT`; Story 2.9 pinned it: a later story that changes a Framework data file or a
command's output on purpose would otherwise break a parity test about a pure move). Compared, after the `story_parity` normalization (time, run id, `commitSha`, `environment.os`,
absolute paths of the clone and of the run directory): the exit code, stdout and stderr of `--help` of every
command and sub-command, `--version`, usage errors, and JSON commands on a fresh sample Consumer repo.
`verify --package` is left out: it counts the Markdown files of its own tree, and the split adds
`uxui_cli/cli/CLAUDE.md`. Flags added to `verify` after the split (`LATER_VERIFY_FLAGS`, Story 3.5 `--base`) are
taken out of this checkout's help and usage text, whitespace collapsed on both sides, before the comparison.
The Runtime payload changed after the split (Story 3.5: `verify.gitTimeoutSeconds` in the config schema v2), so
SHA-256 digests of the Runtime in `init` output are replaced by `DIGEST` on both sides. Verify Envelope fields
added or changed after the split (`LATER_VERIFY_FIELDS`: Story 3.4b `conformanceGaps`, `reasonCodes`; Story 3.5
`projectRoot`, now relative to the git root) are left out of both sides. Commands whose result a later story
changed on purpose (`CHANGED_SINCE_SPLIT`) are run on both sides but not compared.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import pytest

from tests.conftest import _make_sample_web_repo
from tests.generated.workspace import is_git_checkout
from tests.ledger.cli import run_cli
from tests.story_parity import code_root_at, parse
from uxui_cli.cli import build_parser

ROOT = Path(__file__).resolve().parents[1]
# Merge of Stories 3.4a, 4.2 and 4.3 into feat/r1: the last commit with the whole CLI in `uxui_cli/main.py`.
PRE_SPLIT_COMMIT = "c3cd79eb4af6d6f142ac50396806070c8059e64c"
# The commit that split `uxui_cli/main.py` into `uxui_cli/cli/` (refactor(cli), no story).
SPLIT_COMMIT = "2a0a8a9e1835dad62caff35ecc09b0d4c19ca20a"
PROJECT = "{p}"

# Help and usage text of `verify` flags added after the split: (usage token, option line with its help).
LATER_VERIFY_FLAGS: list[tuple[str, str]] = [
    ("[--base BASE]", "--base BASE"),  # Story 3.5
    ("[--redact-paths]", "--redact-paths Every path of the Envelope relative to the project root (no absolute path, "
     "cwd or home)"),  # Story 3.6
    ("[--format {json,sarif}]", "--format {json,sarif} json: the Envelope (as --json); sarif: a SARIF 2.1.0 log "
     "carrying the run status"),  # Story 3.7
]

# Story 3.5 resolves `--scope staged` through git: the run reaches the config (MISSING_CONFIG), no longer INVALID_SCOPE.
CHANGED_SINCE_SPLIT = {("verify", "--project", PROJECT, "--scope", "staged", "--json")}
LATER_VERIFY_FIELDS = ("conformanceGaps", "reasonCodes", "projectRoot")
LATER_VERIFY_FIELDS += ("filesByAdapter", "checksRun", "checksDisabled", "checksNotApplicable",  # Story 3.6
                        "baselinedIssueCount", "bridgedTokenUsageCount", "rulesNotStaticallyChecked")
LATER_VERIFY_FIELDS += ("contrastPairsEvaluated", "contrastPairsNotEvaluated", "contrastIssueCount",  # Story 7.3a
                        "tokenContrast")
SHA256_HEX = re.compile(r"\b[0-9a-f]{64}\b")
DIGEST = "<sha256>"
DIGEST_COMMANDS = {"init"}  # commands whose output carries digests of the Runtime payload

needs_git = pytest.mark.skipif(not is_git_checkout(), reason="needs a git checkout of the Framework with its history")


def _command_paths(parser: argparse.ArgumentParser, prefix: tuple[str, ...] = ()) -> list[tuple[str, ...]]:
    """Every command path of `parser` (`()`, `("init",)`, ..., `("skills", "list")`)."""
    out = [prefix]
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for name, sub in action.choices.items():
                out += _command_paths(sub, (*prefix, name))
    return out


HELP_COMMANDS = [[*path, "--help"] for path in _command_paths(build_parser())]
OTHER_COMMANDS: list[list[str]] = [
    ["--version"],
    [],
    ["bogus"],
    ["verify", "--scope", "everything", "--json"],
    ["status", "--project", PROJECT, "--json"],
    ["status", "--project", PROJECT],
    ["doctor", "--project", PROJECT, "--json"],
    ["context", "--project", PROJECT, "--task", "accessibility form", "--json"],
    ["rules", "--project", PROJECT, "--level", "MUST", "--task", "tokens", "--json"],
    ["rules", "--project", PROJECT, "--id", "no-such-rule", "--json"],
    ["skills", "list", "--project", PROJECT, "--json"],
    ["check-update", "--project", PROJECT, "--json"],
    ["init", "--project", PROJECT, "--agents", "claude,codex", "--dry-run", "--json"],
    ["uninstall", "--project", PROJECT, "--dry-run", "--json"],
    ["repair", "--project", PROJECT, "--json"],
    ["rollback", "--project", PROJECT, "--to", "4.0.0-alpha.1", "--json"],
    ["verify", "--project", PROJECT, "--json"],
    ["verify", "--project", PROJECT, "--scope", "staged", "--json"],
    ["verify", "--project", PROJECT + "/missing", "--json"],
    ["verify", "--project", PROJECT + "/missing"],
]


@pytest.fixture(scope="module")
def pre_code(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return code_root_at(PRE_SPLIT_COMMIT, tmp_path_factory.mktemp("code-pre-cli-split"), payload=True)


@pytest.fixture(scope="module")
def split_code(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return code_root_at(SPLIT_COMMIT, tmp_path_factory.mktemp("code-cli-split"), payload=True)


def _run_side(code: Path, run_root: Path, commands: list[list[str]]) -> list[dict[str, Any]]:
    project = _make_sample_web_repo(run_root)
    out = []
    for argv in commands:
        proc = run_cli(*[a.replace(PROJECT, str(project)) for a in argv], cwd=run_root, code_root=code,
                       env={"PYTHONDONTWRITEBYTECODE": "1"})
        out.append({"argv": argv, "exit": proc.returncode, "stdout": parse(proc.stdout, code, run_root),
                    "stderr": parse(proc.stderr, code, run_root)})
    return out


def _collapse(value: Any, *, drop_later: bool) -> Any:
    if isinstance(value, dict):
        return {k: _collapse(v, drop_later=drop_later) for k, v in value.items()}
    if isinstance(value, list):
        return [_collapse(v, drop_later=drop_later) for v in value]
    if not isinstance(value, str):
        return value
    text = " ".join(value.split())
    if drop_later:
        for usage, option in LATER_VERIFY_FLAGS:
            text = text.replace(" " + usage, "")
            text = re.sub(r"(^| )" + re.escape(option) + r"(?= |$)", "", text)
    return text


def _digests_out(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _digests_out(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_digests_out(v) for v in value]
    return SHA256_HEX.sub(DIGEST, value) if isinstance(value, str) else value


def _comparable(record: dict[str, Any], *, after: bool) -> dict[str, Any]:
    if DIGEST_COMMANDS & set(record["argv"][:1]):
        return {**record, "stdout": _digests_out(record["stdout"])}
    if "verify" not in record["argv"]:
        return record
    stdout = record["stdout"]
    if isinstance(stdout, dict):
        stdout = {k: v for k, v in stdout.items() if k not in LATER_VERIFY_FIELDS}
    return {**record, "stdout": _collapse(stdout, drop_later=after),
            "stderr": _collapse(record["stderr"], drop_later=after)}


def test_cli_split_main_stays_the_entry_point() -> None:
    import uxui_cli.cli as cli
    import uxui_cli.main as entry

    assert entry.main is cli.main and entry.build_parser is cli.build_parser
    paths = _command_paths(build_parser())
    groups = {p[0] for p in paths if len(p) == 2}  # `skills`, `release`, `mcp`: only their sub-commands run
    assert set(cli.COMMAND_HANDLERS) == {" ".join(p) for p in paths if p and p not in {(g,) for g in groups}}
    assert len(HELP_COMMANDS) == 1 + 17 + 4  # `uxui`, its commands (Story 7.4: `baseline`), the four sub-commands


def test_cli_split_every_python_file_is_at_most_300_lines() -> None:
    files = [ROOT / "uxui_cli/main.py", *sorted((ROOT / "uxui_cli/cli").rglob("*.py"))]
    assert {p.relative_to(ROOT).as_posix(): n for p in files
            if (n := len(p.read_text(encoding="utf-8").splitlines())) > 300} == {}


@needs_git
@pytest.mark.parametrize("group", ["help", "commands"])
@pytest.mark.history_parity
def test_cli_split_same_output_before_and_after(pre_code: Path, split_code: Path, tmp_path: Path, group: str) -> None:
    commands = HELP_COMMANDS if group == "help" else OTHER_COMMANDS
    before = _run_side(pre_code, tmp_path / "pre", commands)
    after = _run_side(split_code, tmp_path / "post", commands)
    for b, a in zip(before, after, strict=True):
        if tuple(a["argv"]) in CHANGED_SINCE_SPLIT:
            continue
        assert _comparable(a, after=True) == _comparable(b, after=False), a["argv"]
    assert {r["exit"] for r in after} != {0} or group == "help"
