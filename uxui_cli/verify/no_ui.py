"""The report of a project declared `platform: no-ui` (review H-3; Stories 5.4, 6.9b; PRD §3).

`no-ui` is valid only for a project without File UI, counted by `config`; a `.js`/`.mjs`/`.cjs` file holding JSX is UI code too.
Template files that write HTML (alpha.13) do not refuse it: a service that only sends mail has them. They are not checked, so
the `N/A` report says how many there are and where to start (`warnings`).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..kernel import InvalidError, ReasonCode, warning_entry
from .consumer_config import CONFIG_INVALID
from .run_selection import RunSelection
from .sweep import Candidates, holds_jsx

UI_FILES_FOUND = "uiFilesFound"
NO_UI_WITH_FILE_UI_MESSAGE = "no-ui must not have File UI: "
_TEMPLATES_MESSAGE = ("{count} template file(s) write HTML and are not checked (first: {first}); if this project has a UI, set "
                      "`platform` and `sourceRoots` in design.config.json")


def no_ui_report(root: Path, run: RunSelection, candidates: Candidates) -> dict[str, Any]:
    """The `N/A` report; raises `CONFIG_INVALID` when the project has File UI (module text)."""
    found = ([rel for rel in run.ui_files if rel not in run.templates]
             or [rel for rel in candidates.owner if holds_jsx(root, run.disk_name(rel))][:1])
    if found:
        raise InvalidError(NO_UI_WITH_FILE_UI_MESSAGE + found[0], reason_code=CONFIG_INVALID, fields={UI_FILES_FOUND: found})
    templates = [rel for rel in run.ui_files if rel in run.templates]
    warnings = [{**warning_entry(ReasonCode.SCOPE_EXCLUDED, len(templates)),
                 "message": _TEMPLATES_MESSAGE.format(count=len(templates), first=templates[0])}] if templates else []
    return {"status": "N/A", "reason": "No UI declared; not an application compliance claim", "files": [], "issues": [],
            "acceptedRisks": [], "warnings": warnings}
