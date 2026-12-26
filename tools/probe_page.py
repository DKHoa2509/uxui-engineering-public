"""What the three probe checks share: the engines, the sizes of `testing/test-matrix.md`, how a probe is loaded, one line per case.

Exit codes of a check: 0 all cases pass, 1 a case fails, 3 without a browser (`NOT_RUN`, never a pass).
"""
from __future__ import annotations

import json
import re
import struct
import zlib
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import Any, NamedTuple

from common import ROOT, read, require

ENGINES = ("chromium", "firefox", "webkit")
MATRIX = "testing/test-matrix.md"
BASE = "testing/probe-base.js"
TOUCH_WORD, MOUSE_WORD, RUN_MARK = "cảm ứng", "chuột", "x"
# Playwright has no `is_mobile` for Firefox, and `has_touch` leaves its media queries alone: these two values
# (1 = coarse, no hover) make `(pointer: coarse)` match.
FIREFOX_TOUCH = {"ui.primaryPointerCapabilities": 1, "ui.allPointerCapabilities": 1}
PNG_HEADER_BYTES = 8
Check = Callable[..., None]


class Size(NamedTuple):
    width: int
    height: int
    touch: bool
    keyboard: int | None  # height the keyboard of a phone leaves

    @property
    def label(self) -> str:
        return f"{self.width}x{self.height} {'touch' if self.touch else 'mouse'}"


def sizes(column: str) -> list[Size]:
    """The sizes the matrix marks in `column` (its heading); the last column gives the height a keyboard leaves."""
    rows = [[cell.strip() for cell in line.strip("| \n").split("|")] for line in read(ROOT / MATRIX).splitlines()
            if re.match(r"\| (Cỡ|\d+×\d+) \|", line)]
    head, *body = rows
    at, out = head.index(column), []
    for row in body:
        require(len(row) == len(head) and row[1] in (TOUCH_WORD, MOUSE_WORD), f"{MATRIX}: row not read: {row}")
        width, height = (int(n) for n in row[0].split("×"))
        if row[at] not in ("–", ""):
            out.append(Size(width, height, row[1] == TOUCH_WORD, int(row[-1]) if row[-1].isdigit() else None))
    require(bool(out), f"{MATRIX}: no size for {column}")
    return out


class Engine:
    """One engine; Firefox needs a browser of its own for touch, because the pointer is a start-up setting there."""

    def __init__(self, playwright: Any, name: str) -> None:
        self.name, self._launch, self._browsers = name, getattr(playwright, name).launch, {}

    def browser(self, touch: bool) -> Any:
        key = touch and self.name == "firefox"
        if key not in self._browsers:
            self._browsers[key] = self._launch(**({"firefox_user_prefs": FIREFOX_TOUCH} if key else {}))
        return self._browsers[key]

    def context(self, touch: bool) -> dict[str, Any]:
        if not touch:
            return {}
        return {"has_touch": True} if self.name == "firefox" else {"has_touch": True, "is_mobile": True}

    @contextmanager
    def page(self, width: int, height: int, touch: bool, html: str) -> Iterator[Any]:
        ctx = self.browser(touch).new_context(viewport={"width": width, "height": height}, **self.context(touch))
        page = ctx.new_page()
        page.set_content(html)
        try:
            yield page
        finally:
            ctx.close()

    def close(self) -> None:
        for browser in self._browsers.values():
            browser.close()


def load(page: Any, probe: str) -> None:
    """As the guides say: the files as they are, through `evaluate`, which the policy of the page does not stop."""
    for rel in (BASE, probe):
        page.evaluate(read(ROOT / rel))


def painted(page: Any, x: int, y: int) -> str:
    """`r,g,b` of one pixel of a screenshot, to compare with what a probe says is painted there."""
    data, at, body = page.screenshot(clip={"x": x, "y": y, "width": 1, "height": 1}), PNG_HEADER_BYTES, b""
    while at < len(data):
        length, kind = struct.unpack(">I4s", data[at:at + 8])
        body += data[at + 8:at + 8 + length] if kind == b"IDAT" else b""
        at += length + 12
    return ",".join(str(v) for v in zlib.decompress(body)[1:4])  # the first byte is the filter of the line


def run(cases: Callable[[Engine, Check], None]) -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        print("NOT_RUN", error)
        return 3
    failed: list[str] = []
    with sync_playwright() as playwright:
        for name in ENGINES:
            engine = Engine(playwright, name)

            def check(title: str, ok: bool, seen: Any, show: bool = False, engine_name: str = name) -> None:
                text = json.dumps(seen, ensure_ascii=False) if show or not ok else ""
                print("PASS" if ok else "FAIL", engine_name, title, text, flush=True)
                if not ok:
                    failed.append(f"{engine_name} {title}")

            cases(engine, check)
            engine.close()
    print(f"{len(failed)} failed")
    return 1 if failed else 0
