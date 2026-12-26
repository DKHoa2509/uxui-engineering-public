"""Feedback on alpha.10, points 5 to 7, 9 to 11: `consistencySignals` lists what a person must look at, and `browserChecks`
what only a browser measures. None of it is an Issue or changes the status."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)

CSS = """.row { color: var(--ds-semantic-color-text-primary); }
.row:hover { text-decoration: underline; }
@media (hover: hover) { .row:hover { text-decoration: none; } }
.btn { background: var(--ds-semantic-color-bg-inverse); }
.btn[aria-pressed] { background: var(--ds-semantic-color-bg-inverse); }
@media not (prefers-reduced-motion: reduce) { .row { text-align: start; } }
@media not print { .row { text-align: end; } }
.tip { opacity: 0; }
@media (hover: hover) { .row:hover .tip { opacity: 1; } }
"""
TSX = """export const A = () => (<>
  <button><CloseIcon /></button>
  <svg><path d="M0 0h1v1z" /></svg>
</>);
"""
ICON = 'export const Close = () => <svg><path d="M0 0h1v1z" /></svg>;\n'


def _lines(env: dict[str, Any], note: str) -> dict[str, list[int]]:
    return {i["file"]: i["lines"] for i in env["consistencySignals"][note] if i["file"] != "src/app.css"}


def test_notes_name_file_and_line_and_change_no_status(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/x.css": CSS, "src/a.tsx": TSX, "src/icons/close.tsx": ICON})
    config = repo / "design.config.json"
    icon_set = {"name": "Lucide", "version": "1.0.0", "license": "ISC", "paths": ["src/icons"]}
    config.write_text(json.dumps({**json.loads(config.read_text(encoding="utf-8")), "iconSet": icon_set}, indent=2) + "\n",
                      encoding="utf-8")
    env, _ = _verify(repo)
    assert env["issues"] == [] and env["status"] == "PASS", env["reasonCodes"]
    assert _lines(env, "hoverOutsideMedia") == {"src/x.css": [2]}
    assert _lines(env, "primaryButtonBackgrounds") == {"src/x.css": [4]}
    assert _lines(env, "negatedMediaQueries") == {"src/x.css": [6]}
    assert list(_lines(env, "hoverOnlyParts")) == ["src/x.css"]
    assert _lines(env, "controlNamesToReview") == {"src/a.tsx": [2]}
    assert _lines(env, "handDrawnIcons") == {"src/a.tsx": [3]}  # the declared icon folder is left out


def test_browser_checks_are_not_run_in_every_envelope(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    env, _ = _verify(_project(enterprise, tmp_path, {}))
    assert env["status"] == "PASS"
    browser_rules = ("RSP-003", "A11Y-003", "A11Y-004", "CMP-007", "CMP-009", "RSP-012", "RSP-006", "RSP-007")
    assert env["browserChecks"] == [{"ruleId": r, "status": "NOT_RUN"} for r in browser_rules]
