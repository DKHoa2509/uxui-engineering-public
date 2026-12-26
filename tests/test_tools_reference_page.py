"""Plan alpha.13, 1b: the reference pages stay stricter than `html-document` is with a consumer's page."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from reference_page import reference_page_findings  # noqa: E402

MODES = {"brands": ["default"], "themes": ["light"], "densities": ["touch"]}


@pytest.mark.parametrize("consumer", ["enterprise", "marketing"])
def test_the_reference_pages_are_strict(consumer: str) -> None:
    root = ROOT / "consumers" / consumer
    modes = json.loads((root / "design.config.json").read_text(encoding="utf-8"))["modes"]
    assert reference_page_findings((root / "src/index.html").read_text(encoding="utf-8"), modes) == []


@pytest.mark.parametrize(("html", "found"), [
    ('<p onclick="a()">', "inline event handler"), ('<p style="color: red">', "inline CSS"), ("<style></style>", "inline CSS"),
    ("<script>a()</script>", "inline script"), ('<img src="https://example.com/a.png">', "external resource"),
    ('<p data-theme="light">', "incomplete mode"),
    ('<p data-brand="default" data-theme="neon" data-density="touch">', "undeclared mode data-theme=neon"),
])
def test_what_a_reference_page_must_not_hold(html: str, found: str) -> None:
    findings = reference_page_findings(html, MODES)
    assert findings and all(f.startswith("line 1: " + found) for f in findings)
