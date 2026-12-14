"""Story 8.6 (FR-28; AD-2, AD-17): `uxui mcp` checks where its own code really is before it reads a line.

A CLI whose real path lies inside the project root or its git root (outside a git-ignored directory with no tracked
file) is refused by the same rule as the Claude Code launcher: `CLI_NOT_RESOLVABLE` on stderr, exit 3 through
`kernel.exit_code`, no `initialize` answer, no tool served, nothing on stdout.
"""
from __future__ import annotations

from pathlib import Path
from typing import TextIO

from ..kernel import Status, exit_code, running_cli_location

CLI_NOT_RESOLVABLE = "CLI_NOT_RESOLVABLE"


def refuse_inside_project(project_root: Path, stderr: TextIO) -> int | None:
    """The exit code when the running CLI may not serve `project_root` (message on `stderr`), else None."""
    loc = running_cli_location(project_root)
    if not loc.refused:
        return None
    stderr.write(f"{CLI_NOT_RESOLVABLE}: this uxui CLI ({loc.real_path}) lies inside the project or its git root "
                 f"({project_root}); `uxui mcp` serves nothing. Install the CLI outside the repository "
                 "(uv tool install / pipx install).\n")
    stderr.flush()
    return exit_code(Status.NOT_RUN, CLI_NOT_RESOLVABLE)
