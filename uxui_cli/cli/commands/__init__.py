"""Command handlers of the `uxui` CLI, one module per domain. A handler takes the parsed `args` and `as_json`,
prints its Envelope and returns the exit code. `COMMAND_HANDLERS` maps `command_key(args)` to the handler.
"""
from __future__ import annotations

import argparse
from collections.abc import Callable

from .baseline import baseline_cmd
from .context import context_cmd, doctor_cmd, rules_cmd, skills_list_cmd, status_cmd
from .lifecycle import check_update_cmd, init_cmd, install_cmd, repair_cmd, rollback_cmd, uninstall_cmd, update_cmd
from .mcp import mcp_serve_cmd
from .release import release_build_cmd
from .tokens import tokens_export_cmd
from .verify import verify_cmd

Handler = Callable[[argparse.Namespace, bool], int]

# Commands with a nested sub-command: command -> argparse `dest` of the sub-command.
SUBCOMMAND_DESTS: dict[str, str] = {"skills": "skills_cmd", "release": "release_cmd", "mcp": "mcp_cmd",
                                     "tokens": "tokens_cmd"}

COMMAND_HANDLERS: dict[str, Handler] = {
    "init": init_cmd,
    "install": install_cmd,
    "status": status_cmd,
    "doctor": doctor_cmd,
    "context": context_cmd,
    "check-update": check_update_cmd,
    "update": update_cmd,
    "rollback": rollback_cmd,
    "repair": repair_cmd,
    "uninstall": uninstall_cmd,
    "verify": verify_cmd,
    "rules": rules_cmd,
    "skills list": skills_list_cmd,
    "release build": release_build_cmd,
    "tokens export": tokens_export_cmd,  # Story 6.8
    "baseline": baseline_cmd,  # Story 7.4
    "mcp serve": mcp_serve_cmd,
}


def command_key(args: argparse.Namespace) -> str:
    """`COMMAND_HANDLERS` key of parsed `args`: the command, plus its sub-command when it has one."""
    dest = SUBCOMMAND_DESTS.get(args.command)
    return f"{args.command} {getattr(args, dest)}" if dest else args.command
