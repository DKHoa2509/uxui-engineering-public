"""Plan alpha.13, 5c and 5d: a bar that stays without a `scroll-padding`, and word breaking for the whole page."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.test_verify_jsx_run import _project, _verify, enterprise  # noqa: F401  (module fixture)
from uxui_cli.verify import run_verify

STICKY = "stickyWithoutScrollPadding"
BAR = ".bar { position: sticky; top: 0; }\n"
PLAIN = ".x { opacity: 1; }\n"


def _notes(enterprise: Path, tmp_path: Path, files: dict[str, str]) -> dict[str, Any]:  # noqa: F811
    env = _verify(_project(enterprise, tmp_path, {"src/app.css": PLAIN, "src/index.html": "", **files}))[0]
    return env["consistencySignals"]


def _tsx(classes: str) -> str:
    return f"export const A = () => <div className=\"{classes}\" />;\n"


@pytest.mark.parametrize(("files", "count"), [
    ({"src/a.css": BAR}, 1),
    ({"src/a.css": BAR, "src/b.css": ".foot { position: fixed; inset: auto 0 0; }\n"}, 2),
    ({"src/a.css": ".foot { position: fixed; bottom: 0; width: 100%; }\n"}, 1),
    ({"src/A.tsx": _tsx("sticky top-0")}, 1),
    ({"src/A.tsx": _tsx("fixed inset-x-0 bottom-0")}, 1),
    ({"src/A.tsx": _tsx("md:sticky md:top-0")}, 1),
    # A padding anywhere in the App scope, for the block axis.
    ({"src/a.css": BAR, "src/b.css": "html { scroll-padding-top: var(--ds-semantic-size-control-height); }\n"}, 0),
    ({"src/a.css": BAR, "src/A.tsx": _tsx("scroll-pt-(--bar)")}, 0),
    ({"src/a.css": BAR, "src/b.css": ".row { scroll-padding-inline: 0; }\n"}, 1),
    # No bar: a layer over the window, a floating button, a sticky without an edge, a sticky first column.
    ({"src/a.css": ".veil { position: fixed; inset: 0; }\n"}, 0),
    ({"src/A.tsx": _tsx("fixed inset-0")}, 0),
    ({"src/a.css": ".fab { position: fixed; bottom: 0; right: 0; }\n"}, 0),
    ({"src/a.css": ".x { position: sticky; }\n"}, 0),
    ({"src/a.css": ".x { position: sticky; left: 0; }\n"}, 0),
])
def test_a_bar_without_a_scroll_padding_is_told_once(enterprise: Path, tmp_path: Path, files: dict[str, str],  # noqa: F811
                                                     count: int) -> None:
    assert [i["count"] for i in _notes(enterprise, tmp_path, files)[STICKY]] == ([count] if count else [])


def test_a_narrow_run_does_not_judge_what_it_did_not_read(enterprise: Path, tmp_path: Path) -> None:  # noqa: F811
    repo = _project(enterprise, tmp_path, {"src/app.css": PLAIN})
    (repo / "src/a.css").write_text(BAR, encoding="utf-8")
    assert run_verify(repo, scope="changed")[0]["consistencySignals"][STICKY] == []


@pytest.mark.parametrize(("files", "found"), [
    ({"src/a.css": "body { overflow-wrap: anywhere; }\n"}, True),
    ({"src/a.css": "*, *::before { word-break: break-all; }\n"}, True),
    ({"src/a.css": "html body { word-break: break-all; }\n"}, True),
    ({"src/a.css": "body { overflow-wrap: break-word; }\n"}, False),
    ({"src/a.css": "body .code { overflow-wrap: anywhere; }\n"}, False),
    ({"src/A.tsx": "export const A = () => <body className=\"break-all\" />;\n"}, True),
    ({"src/A.tsx": "export const A = () => <code className=\"break-all\" />;\n"}, False),
])
def test_word_breaks_for_the_whole_page_are_told(enterprise: Path, tmp_path: Path, files: dict[str, str],  # noqa: F811
                                                 found: bool) -> None:
    assert bool(_notes(enterprise, tmp_path, files)["wordBreakOnRoot"]) == found
