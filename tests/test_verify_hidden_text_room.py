"""Check `hidden-text-room` (RSP-001): visually hidden text that still takes its width in a scroll container."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from uxui_cli.verify import VERIFY_CHECKS, CheckContext, css_facts

CHECK_ID = "hidden-text-room"
RUNTIME_CSS = (Path(__file__).resolve().parents[1] / "tokens" / "runtime.css").read_text(encoding="utf-8")
HIDE = "position: absolute; clip-path: inset(50%);"
FULL = HIDE + " width: 1px; overflow: hidden;"
MAX_SECONDS = 5  # a quadratic reader needs minutes on this text


def _lines(css: str) -> list[int]:
    [check] = [c for c in VERIFY_CHECKS if c.check_id == CHECK_ID]
    source = css_facts(css, "a.css")
    issues = check.run(source.of_kinds(check.fact_kinds), source.diagnostics, CheckContext(Path(), Path("a.css")))
    assert all((i["checkId"], i["ruleId"]) == (CHECK_ID, "RSP-001") for i in issues)
    return [i["line"] for i in issues]


@pytest.mark.parametrize("css", [
    f".vh {{ {HIDE} }}",
    f".vh {{ {HIDE} width: 1px; }}",
    f".vh {{ {HIDE} overflow: hidden; }}",
    f".vh {{ {HIDE} width: auto; overflow: hidden; }}",
    f".vh {{ {HIDE} width: 1px; overflow: visible; }}",
    ".vh { position: absolute; clip-path: inset(50% 50%); }",
    ".vh { clip-path: inset(100%); } .vh { position: absolute; }",
    f".skip:not(:focus) {{ {HIDE} }} .skip:focus {{ width: 1px; overflow: hidden; }}",  # only while it is shown
    f".vh {{ {HIDE} }} .card .vh {{ width: 1px; overflow: hidden; }}",  # only inside a card
    f"@media (width < 40rem) {{ .label {{ {HIDE} }} }}",
])
def test_hidden_text_that_keeps_its_width_is_an_issue(css: str) -> None:
    assert _lines(css) == [1]


@pytest.mark.parametrize("css", [
    f".vh {{ {FULL} }}",
    f".vh {{ {HIDE} inline-size: 1px; overflow: clip; }}",
    f".vh {{ {HIDE} max-width: 1px; contain: paint; }}",
    f".vh {{ {HIDE} }} .vh, .other {{ width: 1px; overflow: hidden; }}",
    f"span {{ overflow: hidden; }} .vh {{ width: 1px; }} .card span.vh {{ {HIDE} }}",
    f".skip {{ width: 1px; overflow: hidden; }} .skip:not(:focus) {{ {HIDE} }}",
    ".a { clip-path: inset(50%); }",  # in the flow: it keeps its place on purpose
    ".a { position: absolute; clip-path: inset(10%); }",  # a crop, still seen
    ".a { position: absolute; clip-path: circle(50%); }",
    f".cover {{ {HIDE} inset: 0; }}",  # as wide as its container, not as its text
    f".cover {{ {HIDE} left: 0; right: 0; }}",
    f".reveal {{ {HIDE} transition: clip-path 1s; }} .reveal.open {{ clip-path: inset(0); }}",
    f".reveal {{ {HIDE} animation: open 1s; }}",
    f"@keyframes open {{ from {{ {HIDE} }} to {{ clip-path: inset(0); }} }}",
])
def test_other_uses_are_no_issue(css: str) -> None:
    assert _lines(css) == []


def test_one_issue_per_selector() -> None:
    assert _lines(f".vh {{ {HIDE} }}\n@media print {{ .vh {{ {HIDE} }} }}") == [1]


def test_the_pattern_of_the_runtime_is_whole() -> None:
    assert "[data-ds-visually-hidden]" in RUNTIME_CSS and _lines(RUNTIME_CSS) == []


def test_a_long_file_is_read_in_linear_time() -> None:
    css = "".join(f".r{i}{{{HIDE}}}.r{i}{{width:1px}}" for i in range(3_000))
    start = time.monotonic()
    assert len(_lines(css)) == 3_000
    assert time.monotonic() - start < MAX_SECONDS
