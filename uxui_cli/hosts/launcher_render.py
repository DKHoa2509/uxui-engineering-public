"""Story 8.6 (FR-28; AD-2, AD-16): the files the Claude Code Host adapter gains: `bin/uxui`, `bin/uxui.cmd` and the
adapter README that states the resolution order and its known limit. Pure: returns text; `tools/build_adapters.py`
writes it and marks `LAUNCHER_EXECUTABLES` executable. No absolute path in any of them.
"""
from __future__ import annotations

from ..kernel import comment_marker_line
from .cli_resolution import CLI_RESOLUTION_ORDER, UXUI_BIN_ENV
from .launcher_posix import render_posix_launcher
from .launcher_text import CLI_NOT_RESOLVABLE, LAUNCHER_EXIT
from .launcher_windows import render_cmd_launcher
from .workflow_contract import WORKFLOW_CONTRACT_REL

# Paths under the plugin root (`adapters/claude/`). Claude Code adds a plugin's `bin/` to the PATH of its Bash tool
# (code.claude.com/docs/en/plugins-reference).
POSIX_LAUNCHER = "bin/uxui"
CMD_LAUNCHER = "bin/uxui.cmd"
CLAUDE_ADAPTER_README = "README.md"
LAUNCHER_EXECUTABLES = (POSIX_LAUNCHER, CMD_LAUNCHER)


def _readme(marker_line: str) -> str:
    steps = "\n".join(f"{i}. {s.description}" for i, s in enumerate(CLI_RESOLUTION_ORDER, 1))
    return f"""{marker_line}
# Claude Code Host adapter

The plugin ships the UXUI Engineering Skills (`skills/`) and a launcher in its command folder: `{POSIX_LAUNCHER}`
(POSIX `sh`) and `{CMD_LAUNCHER}` (Windows). Claude Code puts `bin/` on the PATH of its Bash tool, so the first step
of every Skill (`uxui …`) reaches the launcher, which starts the installed `uxui` CLI found in this order:

{steps}

The launcher resolves the real path of every candidate (symlinks included). A candidate inside the project root or
its git root is skipped and never started, so a repository cannot grant itself a CLI that prints `PASS`; the only
exception is a CLI under a directory that a tracked `.gitignore` ignores and under which no file is tracked (for
example `<project>/.venv/`). When no step gives a CLI, the launcher prints `{CLI_NOT_RESOLVABLE}` and the order on
stderr and exits with code {LAUNCHER_EXIT}. `uxui doctor` reports the same order, the step that resolved and the real
path of the CLI.

## Known limit

claude.ai and Cowork do not install plugins that carry a `bin/` folder, so the launcher is not there: an agent in
those Hosts relies on step 1 (`{UXUI_BIN_ENV}`) or step 2 (`uxui` on PATH) of the order.
"""


def launcher_files(generator: str) -> dict[str, str]:
    """`{path under adapters/claude/: text}` of the launchers and the adapter README."""
    source = WORKFLOW_CONTRACT_REL
    return {
        POSIX_LAUNCHER: render_posix_launcher(comment_marker_line(generator, "", source)),
        CMD_LAUNCHER: render_cmd_launcher(comment_marker_line(generator, ".cmd", source)),
        CLAUDE_ADAPTER_README: _readme(comment_marker_line(generator, ".md", source)),
    }
