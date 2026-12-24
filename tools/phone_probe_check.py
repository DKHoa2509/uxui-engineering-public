#!/usr/bin/env python3
"""Run `testing/phone-probe.md` in Chromium and WebKit: the staged Reference consumers are clean on a phone, and a page with
known defects is reported defect by defect. Prints one line per case; exit 1 when a case fails, 3 without a browser.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

from browser_smoke import open_fixture
from common import ROOT, read

ENGINES = ("chromium", "webkit")
PROBE = "testing/phone-probe.md"
PHONES = ((320, 640), (375, 667), (844, 390), (375, 400))  # the sizes the guide names
# `bypass_csp`: the fixture page forbids inline script, the probe is one.
TOUCH = {"has_touch": True, "is_mobile": True, "bypass_csp": True}
CLEAN = ("small", "smallText", "covered", "overflow")
DEFECTS = """<!DOCTYPE html><meta name=viewport content="width=device-width, initial-scale=1"><style>
body{margin:0} button{width:60px;height:48px} .bar{position:fixed;inset:auto 0 0;height:80px;background:#fff}
.sheet{position:fixed;top:0;left:0;height:900px;overflow:hidden;background:#fff}</style>
<header><button>A</button><button style="display:block">B</button></header>
<button id=tiny style="width:30px;height:30px">x</button><input id=field style="font-size:14px;height:48px">
<div class=sheet hidden><button id=last style="margin-top:820px">OK</button></div>
<button id=under style="position:fixed;bottom:10px;left:10px">C</button><div class=bar></div>"""
COMPOSER = """<!DOCTYPE html><meta name=viewport content="width=device-width, initial-scale=1"><style>body{margin:0}
.app{position:fixed;inset:0 0 auto;height:100dvh;display:flex;flex-direction:column} .fill{flex:1}</style>
<div class=app><h1 id=title>T</h1><div class=fill></div><textarea id=field></textarea></div>"""
FOLLOW = """() => {const v = visualViewport, a = document.querySelector('.app');
  v.addEventListener('resize', () => {a.style.height = v.height + 'px'; a.style.top = v.offsetTop + 'px'})}"""
KEYBOARD = (331, 336)  # what is left of a 375x667 window, and how far Safari slides the page
PARTS = ["#title", "#field"]


def probe_code() -> str:
    [code] = re.findall(r"```js\n(.*?)```", read(ROOT / PROBE), re.S)
    return f"() => {{ {code} }}"


def _measure(page: Any, layer: str = "body") -> dict[str, Any]:
    result: dict[str, Any] = page.evaluate("layer => uxuiPhone.measure(layer)", layer)
    return result


def _consumers(browser: Any, fixtures: Path, code: str, check: Any) -> None:
    for name in ("enterprise", "marketing"):
        for width, height in PHONES:
            ctx, page, _log = open_fixture(browser, fixtures / name, width, height, **TOUCH)
            page.evaluate(code)
            seen = {"body": _measure(page)}
            if name == "enterprise":
                page.locator("#dialog-open").click()
                seen["#modal"] = _measure(page, "#modal")
            for layer, result in seen.items():
                check(f"{name} {width}x{height} {layer}", result["coarse"] and result["controls"] > 0
                      and not any(result[key] for key in CLEAN), result)
            ctx.close()


def _defects(browser: Any, code: str, check: Any) -> None:
    ctx = browser.new_context(viewport={"width": 375, "height": 400}, **TOUCH)
    page = ctx.new_page()
    page.set_content(DEFECTS)
    page.evaluate(code)
    found = _measure(page)
    ids = {key: re.findall(r"#(\w+) «", " ".join(re.sub(r" under .*", "", item) for item in found[key])) for key in CLEAN}
    check("defects are named", (ids["small"], ids["smallText"], ids["covered"], found["rows"])
          == (["tiny"], ["field"], ["under"], 2), found)
    page.evaluate("document.querySelector('.sheet').hidden = false")
    sheet = _measure(page, ".sheet")
    check("last button of a layer taller than the screen", len(sheet["covered"]) == 1, sheet)
    ctx.close()
    for follows in (False, True):
        ctx = browser.new_context(viewport={"width": 375, "height": 667}, **TOUCH)
        page = ctx.new_page()
        page.set_content(COMPOSER)
        if follows:
            page.evaluate(FOLLOW)
        page.evaluate(code)
        page.evaluate("([height, top]) => uxuiPhone.keyboard(height, top)", list(KEYBOARD))
        lost = page.evaluate("parts => uxuiPhone.inKeyboardView(parts)", PARTS)
        check(f"keyboard, page {'follows' if follows else 'ignores'} visualViewport",
              lost == [] if follows else "#title" in lost, lost)
        ctx.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, required=True, help="directory of the staged Reference consumers")
    fixtures = parser.parse_args().fixtures
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as error:
        print("NOT_RUN", error)
        return 3
    failed: list[str] = []
    code = probe_code()
    with sync_playwright() as playwright:
        for engine in ENGINES:
            browser = getattr(playwright, engine).launch()

            def check(name: str, ok: bool, seen: Any, engine: str = engine) -> None:
                print("PASS" if ok else "FAIL", engine, name, "" if ok else seen, flush=True)
                if not ok:
                    failed.append(f"{engine} {name}")

            _consumers(browser, fixtures, code, check)
            _defects(browser, code, check)
            browser.close()
    print(f"{len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
