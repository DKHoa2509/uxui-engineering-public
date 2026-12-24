"""Audit 2026-12-22, items 7 and 8: a remote URL in any form a CSS value writes it, and a raw length in every CSS length
unit (AD-11), `100vh` and `100dvh` excepted by default."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from tests.test_verify_structural_values import _issues
from uxui_cli.config import CSS_LENGTH_UNITS

REMOTE = "Remote/active CSS URL outside offline adapter"
RAW_LENGTH = "Raw design length"
FULL_HEIGHT = "100vh is taller than the visible screen of a phone"  # RSP-003, alpha.11


def _remote(css: str) -> list[dict[str, Any]]:
    return [i for i in _issues(css) if i["message"] == REMOTE]


@pytest.mark.parametrize("value", [
    "url(https://x.test/a.png)", 'url("https://x.test/a.png")', "url('//x.test/a.png')", 'URL("HTTPS://x.test/a.png")',
    'src("https://x.test/a.png")', 'image-set("https://x.test/a.png" 1x)',
    '-webkit-image-set(url("https://x.test/a.png") 1x)',
])
def test_a_remote_url_is_an_issue_in_every_form(value: str) -> None:
    assert len(_remote(f".a {{ background-image: {value}; }}")) == 1


@pytest.mark.parametrize("value", ['url("./a.png")', "url(a.png)", 'url("data:image/png;base64,AA==")',
                                   'image-set("a.png" 1x)', 'url("#mask")'])
def test_a_local_or_data_url_is_no_issue(value: str) -> None:
    assert _remote(f".a {{ background-image: {value}; }}") == []


def test_text_that_looks_like_a_url_is_no_issue() -> None:
    assert _remote('.a::after { content: "https://x.test"; }') == []


@pytest.mark.parametrize("unit", sorted(CSS_LENGTH_UNITS))
def test_every_css_length_unit_is_a_raw_length(unit: str) -> None:
    assert [i["literal"] for i in _issues(f".a {{ width: 33{unit}; }}")] == [f"33{unit}"]


@pytest.mark.parametrize(("value", "raw"), [
    ("100vh", False), ("100dvh", False), ("0vw", False), ("100%", False), ("1fr", False),
    ("100vw", True), ("100svh", False), ("100lvh", True), ("99vh", True),
])
def test_only_full_viewport_height_is_structural(value: str, raw: bool) -> None:
    assert bool(_issues(f".a {{ height: {value}; }}")) is raw


def test_jsx_styles_and_tailwind_classes(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    lines = ('<p style={{ backgroundImage: \'url("https://x.test/a.png")\' }}>a</p>',
             "<p style={{ width: '33vw' }}>b</p>",
             "<p style={{ height: '100vh' }}>c</p>", '<p className="h-[100dvh]">d</p>', '<p className="w-[33vw]">e</p>',
             '<p className="h-screen min-h-dvh w-screen max-w-prose">f</p>')
    code = "export const A = () => (<>\n" + "\n".join(lines) + "\n</>);\n"
    env, _ = _verify(_project(enterprise, tmp_path, {"src/a.tsx": code}))
    found = {(i["line"], i["message"].split(";")[0]) for i in env["issues"] if i["file"] == "src/a.tsx"}
    assert found == {(2, REMOTE), (3, RAW_LENGTH), (4, FULL_HEIGHT), (6, RAW_LENGTH), (7, FULL_HEIGHT)}
