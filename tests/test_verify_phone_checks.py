"""Feedback on alpha.10, points 3 to 6: what a phone shows, read from the source (`viewport-height` RSP-003,
`select-appearance` CMP-004, `control-name` A11Y-005, `hover-action` A11Y-002)."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

from uxui_cli.verify import VERIFY_CHECKS, CheckContext, css_facts, html_facts, jsx_facts

HEIGHT, SELECT, NAME, HOVER = PHONE = ("viewport-height", "select-appearance", "control-name", "hover-action")
ADAPTERS = {".css": css_facts, ".tsx": jsx_facts, ".html": html_facts}
FORCED = "@media (forced-colors: active) { select { appearance: auto; } }"
SHOWN = ".row:hover .actions { opacity: 1; }"
SHOWN_ON_FOCUS = ".row:hover .actions, .row:focus-within .actions { opacity: 1; }"
MAX_SECONDS = 5  # a quadratic reader needs minutes on these texts


def _found(text: str, suffix: str) -> list[str]:
    rel = "a" + suffix
    source = ADAPTERS[suffix](text, rel)
    return [issue["checkId"] for check in VERIFY_CHECKS if check.check_id in PHONE
            for issue in check.run(source.of_kinds(check.fact_kinds), source.diagnostics,
                                   CheckContext(Path(), Path(rel)))]


@pytest.mark.parametrize(("css", "found"), [
    (".a { height: 100vh; }", [HEIGHT]),
    (".a { height: 100vh; height: 100dvh; }", []),
    (".a { height: 100dvh; height: 100vh; }", [HEIGHT]),
    (".a { max-height: calc(100vh - 2rem); }", [HEIGHT]),
    (".a { max-height: min(40rem, 100svh); }", []),
    (".a { height: 100vh; } @supports (height: 100dvh) { .a { height: 100dvh; } }", []),
    ("@media print { .a { height: 100vh; } }", []),
    (".a { height: 1100vh; }", []),
])
def test_a_full_height_fits_the_visible_screen(css: str, found: list[str]) -> None:
    assert _found(css, ".css") == found


@pytest.mark.parametrize(("css", "found"), [
    ("select { border: 1px solid; }", [SELECT]),
    ("select { border: 1px solid; appearance: none; } " + FORCED, []),
    (".f select { border: 0; } select { -webkit-appearance: none; }", []),
    ("input, select { border: 1px solid; } .f select { appearance: none; }", [SELECT]),
    ("select[multiple] { border: 1px solid; }", []),
    ("select { color: red; }", []),
    ("button, input, select { border-radius: 0; background-color: transparent; }", []),  # a reset draws nothing
    ("select { border-radius: 8px; border: none; background: transparent; }", []),
    (":is(input, select) { background: var(--x); }", [SELECT]),
])
def test_a_styled_select_draws_itself(css: str, found: list[str]) -> None:
    assert _found(css, ".css") == found


@pytest.mark.parametrize(("css", "found"), [
    (".actions { opacity: 0; } " + SHOWN, [HOVER]),
    (".actions { opacity: 0; } " + SHOWN_ON_FOCUS, [HOVER]),  # a finger still finds nothing
    ("@media (hover: hover) { .actions { opacity: 0; } " + SHOWN_ON_FOCUS + " }", []),
    (".tooltip { opacity: 0; } .a:hover .tooltip { opacity: 1; }", []),  # no control: a review note
])
def test_an_action_does_not_wait_for_a_mouse(css: str, found: list[str]) -> None:
    assert _found(css, ".css") == found


@pytest.mark.parametrize(("jsx", "found"), [
    ('<div className="min-h-screen" />', [HEIGHT]),
    ('<div className="min-h-screen min-h-dvh" />', []),
    ("<div style={{ height: '100vh' }} />", [HEIGHT]),
    ('<button><svg /></button>', [NAME]),
    ('<button aria-label="Đóng"><svg /></button>', []),
    ('<button><CloseIcon /></button>', []),  # a component may render the name: a review note
    ('<a href="/x"><svg /></a>', [NAME]),
    ('<a><svg /></a>', []),
    ('<button className="opacity-0 group-hover:opacity-100">x</button>', [HOVER]),
    ('<button className="opacity-0 group-hover:opacity-100 focus-visible:opacity-100 pointer-coarse:opacity-100">x</button>',
     []),
    ('<div className="opacity-0 group-hover:opacity-100"><button>x</button></div>', [HOVER]),
    ('<span className="opacity-0 group-hover:opacity-100">x</span>', []),
])
def test_the_same_in_jsx(jsx: str, found: list[str]) -> None:
    assert _found(f"const a = {jsx};", ".tsx") == found


@pytest.mark.parametrize(("html", "found"), [
    ("<button><svg></svg></button>", [NAME]),
    ("<button>Lưu</button>", []),
    ('<button><img src="a.png" alt="Đóng"></button>', []),
    ('<button><span aria-hidden="true">×</span></button>', [NAME]),
])
def test_an_icon_button_has_a_name_in_html(html: str, found: list[str]) -> None:
    assert _found(html, ".html") == found


@pytest.mark.parametrize("css", [
    ".a{transition:opacity " + "0 " * 20_000 + "x}",
    "".join(f".r{i}{{opacity:0}}.p:hover .r{i}{{opacity:1}}" for i in range(3_000)),
    "@media " + "not " * 20_000 + "{.a{color:red}}",
], ids=["digits", "many-rules", "many-nots"])
def test_a_long_file_is_read_in_linear_time(css: str) -> None:
    start = time.monotonic()
    _found(css, ".css")
    assert time.monotonic() - start < MAX_SECONDS
