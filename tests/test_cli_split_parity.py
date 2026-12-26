"""Refactor `cli` split: `uxui_cli/main.py` stays the entry point of the `cli` package, and every command has a help.

`main.py` was split into `uxui_cli/cli/` (parser, output, run, one handler module per domain); `uxui_cli/main.py` keeps
`main(argv)` for the console script and the ledger CLI prelude. Output of the commands is tested per command
(`tests/test_v4_cli.py`, `tests/test_cli_input_errors.py`); here `--help` of every command and sub-command.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pytest

from uxui_cli.cli import build_parser, main

ROOT = Path(__file__).resolve().parents[1]


def _command_paths(parser: argparse.ArgumentParser, prefix: tuple[str, ...] = ()) -> list[tuple[str, ...]]:
    """Every command path of `parser` (`()`, `("init",)`, ..., `("skills", "list")`)."""
    out = [prefix]
    for action in parser._actions:
        if isinstance(action, argparse._SubParsersAction):
            for name, sub in action.choices.items():
                out += _command_paths(sub, (*prefix, name))
    return out


HELP_COMMANDS = [[*path, "--help"] for path in _command_paths(build_parser())]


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


@pytest.mark.parametrize("argv", HELP_COMMANDS, ids=" ".join)
def test_cli_split_every_command_prints_its_help_and_exits_0(argv: list[str], capsys: pytest.CaptureFixture[str]) -> None:
    code = main(argv)
    shown = capsys.readouterr()
    assert code == 0 and shown.err == ""
    usage = " ".join(shown.out.split())
    assert usage.startswith(" ".join(["usage: uxui", *argv[:-1]]) + " [-h]"), shown.out
    assert "-h, --help" in shown.out
