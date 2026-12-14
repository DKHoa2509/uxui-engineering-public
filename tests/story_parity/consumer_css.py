"""Reference consumer CSS as code before a story read it, for parity replays of pre-story code."""
from __future__ import annotations

import re
from pathlib import Path

SR_ONLY_TOKEN = "var(--ds-semantic-border-control-width)"  # `.sr-only` size before Story 6.9
_STRUCTURAL_PIXEL = re.compile(r"(width|height):( ?)1px;")


def before_story_6_9_css(project: Path) -> None:
    """Story 6.9 (audit CT-20) writes the consumers' `.sr-only` as structural `1px`, which pre-story code reports as a
    raw length: put back the border token, so both sides read the same Consumer file (no MCP change)."""
    css = project / "src" / "app.css"
    text = css.read_text(encoding="utf-8")
    css.write_text(_STRUCTURAL_PIXEL.sub(lambda m: f"{m[1]}:{m[2]}{SR_ONLY_TOKEN};", text), encoding="utf-8")
