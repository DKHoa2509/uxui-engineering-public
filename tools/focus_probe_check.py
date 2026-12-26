#!/usr/bin/env python3
"""Run `testing/focus-probe.js` in Chromium, Firefox and WebKit: Tab and Shift+Tab through the staged Reference consumers report
nothing, and pages with known defects are named. Prints one line per case; exit 1 when a case fails, 3 without a browser.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from browser_smoke import open_fixture
from probe_page import Check, Engine, load, run, sizes

PROBE = "testing/focus-probe.js"
COLUMN = "Focus"
KEYS = ("Tab", "Shift+Tab")
MAX_PRESSES = 100  # more than the controls of any page here
HEAD = "<!DOCTYPE html><meta name=viewport content='width=device-width, initial-scale=1'><style>body{margin:0} button{display:block;height:30px}</style>"
# Thirty buttons of 30px under a bar of 80px: a browser that thinks the first rows are in sight does not scroll.
STICKY = HEAD + """<style>html{%s} #bar{position:sticky;top:0;height:80px;background:#ddd;z-index:1}</style><div id=bar>Bar</div>""" + "".join(
    f"<button id=b{n}>{n}</button>" for n in range(30))
LAYER = HEAD + """<button id=open aria-controls=menu>Open</button><div id=menu role=dialog aria-label=Menu
 style="position:absolute;top:30px;width:200px;height:45px;background:#eee"><button id=in>In</button></div><button id=next>Next</button>
<button id=end>End</button>"""
CLOSES = """() => { const menu = document.querySelector('#menu');
  menu.addEventListener('focusout', event => { if (!menu.contains(event.relatedTarget)) setTimeout(() => { menu.hidden = true; }, 100); }); }"""
SKIP = HEAD + """<style>.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}</style>
<button id=skip class=vh>Skip</button><button id=a>A</button>"""
TRAP = HEAD + """<button id=a>A</button><button id=b>B</button><button id=c>C</button>
<script>document.querySelector('#b').addEventListener('keydown', event => event.preventDefault())</script>"""


def _walk(page: Any) -> dict[str, Any]:
    page.evaluate("uxuiFocus.start()")
    for key in KEYS:
        for _ in range(MAX_PRESSES):
            page.keyboard.press(key)
            if page.evaluate("key => uxuiFocus.step(key)", key):
                break
    result: dict[str, Any] = page.evaluate("uxuiFocus.result()")
    return result


def _clean(result: dict[str, Any]) -> bool:
    review = result["toReview"]
    # Links that Tab passes over in WebKit were not measured; anything else that no press reached is a defect of these pages.
    return (min(result["stops"].values()) > 0 and not (result["hidden"] or result["leftOpen"] or result["notRun"] or review["notDrawn"])
            and all(item.startswith("a") for item in review["notReached"]))


def _consumers(engine: Engine, fixtures: Path, check: Check) -> None:
    for name in ("enterprise", "marketing"):
        for size in sizes(COLUMN):
            ctx, page, _log = open_fixture(engine.browser(size.touch), fixtures / name, size.width, size.height, **engine.context(size.touch))
            load(page, PROBE)
            result = _walk(page)
            check(f"{name} {size.label} body", _clean(result) and (engine.name == "webkit" or result["toReview"]["notReached"] == []), result, show=True)
            ctx.close()
            if name == "enterprise":  # on a fresh page: no focus left over from the walk above
                ctx, page, _log = open_fixture(engine.browser(size.touch), fixtures / name, size.width, size.height, **engine.context(size.touch))
                load(page, PROBE)
                page.locator("#dialog-open").click()
                result = _walk(page)
                inside = page.evaluate("document.querySelector('#modal').matches('dialog:modal') && document.activeElement.closest('#modal') !== null")
                check(f"{name} {size.label} #modal", inside and _clean(result), result, show=True)
                ctx.close()


def _pages(engine: Engine, check: Check) -> None:
    for title, style, sound in (("a bar over the focus", "", False), ("a bar and scroll-padding", "scroll-padding-top:90px", True)):
        with engine.page(375, 400, False, STICKY % style) as page:
            load(page, PROBE)
            result = _walk(page)
            hidden = result["hidden"]
            # In Firefox the walk back begins on the last element: one stop less.
            check(title, result["stops"] == {"Tab": 30, "Shift+Tab": 29 if engine.name == "firefox" else 30} and (hidden == [] if sound else
                  bool(hidden) and all(item.startswith("Shift+Tab: button#b") and "div#bar" in item for item in hidden)), result)
    for title, script, sound in (("a layer left open", "() => {}", False), ("a layer that closes", CLOSES, True)):
        with engine.page(375, 400, False, LAYER) as page:
            page.evaluate(script)
            load(page, PROBE)
            result = _walk(page)
            check(title, result["leftOpen"] == [] if sound else any("#menu" in i and "#next" in i for i in result["leftOpen"]), result)
    with engine.page(375, 400, False, SKIP) as page:
        load(page, PROBE)
        result = _walk(page)
        check("a skip link that never shows", any("#skip" in item for item in result["toReview"]["notDrawn"]) and result["hidden"] == [], result)
    with engine.page(375, 400, False, TRAP) as page:
        load(page, PROBE)
        page.evaluate("uxuiFocus.start()")
        page.keyboard.press("Tab")
        page.evaluate("uxuiFocus.step('Tab')")
        early = page.evaluate("uxuiFocus.result()")
        check("a walk that was not finished says so", len(early["notRun"]) == len(KEYS) and early["toReview"]["notReached"] is None, early)
        result = _walk(page)
        check("a control that no press reaches", any("#c" in item or "#a" in item for item in result["toReview"]["notReached"]), result)
    with engine.page(375, 400, False, HEAD + "<p>Text</p>") as page:
        load(page, PROBE)
        result = _walk(page)
        check("a page without a control is not a pass", len(result["notRun"]) == len(KEYS), result)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, required=True, help="directory of the staged Reference consumers")
    fixtures = parser.parse_args().fixtures

    def cases(engine: Engine, check: Check) -> None:
        _consumers(engine, fixtures, check)
        _pages(engine, check)

    return run(cases)


if __name__ == "__main__":
    sys.exit(main())
