"""Story 8.6 (FR-28): text both launchers share: the self-detection mark, the exit code, the stderr message."""
from __future__ import annotations

from ..kernel import reason
from .cli_resolution import UXUI_BIN_ENV, cli_resolution_text

CLI_NOT_RESOLVABLE = "CLI_NOT_RESOLVABLE"
# Every launcher file carries this word; a candidate holding it is another launcher and is never started (no loop).
LAUNCHER_MARK = "uxui-claude-plugin-launcher"
# The mark sits in the first lines of a launcher; only this many leading bytes are searched, so a CLI binary that
# bundles the Framework source (where the mark is a string constant) is not mistaken for a launcher.
LAUNCHER_MARK_SCAN_BYTES = 4096
# The launcher's own exit code: the value the Reason code declares (AD-2), not an Envelope, not `kernel.exit_code`.
def _launcher_exit() -> int:
    code = reason(CLI_NOT_RESOLVABLE).exit_code
    if code is None:
        raise ValueError(f"{CLI_NOT_RESOLVABLE} must declare an exit code (level run)")
    return code


LAUNCHER_EXIT = _launcher_exit()


def not_resolvable_message() -> str:
    """English stderr line when no step of the order gives a CLI outside the project."""
    return (f"{CLI_NOT_RESOLVABLE}: no uxui CLI outside this project was found. Tried in order: {cli_resolution_text()}. "
            f"A CLI inside the project or its git root is never started. Install the CLI outside the repository "
            f"(uv tool install / pipx install) or set {UXUI_BIN_ENV} to its path.")
