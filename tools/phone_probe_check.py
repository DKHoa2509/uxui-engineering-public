#!/usr/bin/env python3
"""Run `testing/phone-probe.js` in Chromium, Firefox and WebKit: the staged Reference consumers are clean on a phone, and a page
with known defects is reported defect by defect. Prints one line per case; exit 1 when a case fails, 3 without a browser.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

from browser_smoke import open_fixture
from probe_page import Check, Engine, load, run, sizes

PROBE = "testing/phone-probe.js"
COLUMN = "Điện thoại"
KEYBOARD_COLUMN = "Bàn phím để lại"
CLEAN = ("small", "smallText", "covered", "hiddenModals", "overflow", "notRun")
VIEWPORT = '<!DOCTYPE html><meta name=viewport content="width=device-width, initial-scale=1">'
DEFECTS = VIEWPORT + """<style>
body{margin:0} button{width:60px;height:48px} .bar{position:fixed;inset:auto 0 0;height:80px;background:#fff}
.sheet{position:fixed;top:0;left:0;height:900px;overflow:hidden;background:#fff}</style>
<header><button>A</button><button style="display:block">B</button></header>
<button id=tiny style="width:30px;height:30px">x</button><input id=field style="font-size:14px;height:48px">
<div id=flip role=switch tabindex=0 style="width:36px;height:20px">On</div>
<div class=sheet hidden><button id=last style="margin-top:820px">OK</button></div>
<button id=under style="position:fixed;bottom:10px;left:10px">C</button><div class=bar></div>"""
# Every button here is too small, and none can be seen.
UNSEEN = VIEWPORT + """<style>button{width:30px;height:30px}</style>
<div style="clip-path:inset(50%)"><button>a</button></div><div style="position:absolute;clip:rect(0,0,0,0)"><button>b</button></div>
<div style="opacity:0"><button>c</button></div><div style="visibility:hidden"><button>d</button></div>
<div style="content-visibility:hidden"><button>e</button></div><details><summary style="height:48px">More</summary><button>f</button></details>
<button style="clip-path:circle(0)">g</button>"""
SEEN = VIEWPORT + """<style>button{width:30px;height:30px}</style><div style="clip-path:inset(1px round 4px)"><button id=a>a</button></div>
<div style="content-visibility:auto"><button id=b>b</button></div><div style="clip:rect(0,0,0,0)"><button id=c>c</button></div>"""
TEXTS = VIEWPORT + """<style>p{font:16px/24px monospace;width:60px} .any{overflow-wrap:anywhere}</style>
<p id=cut class=any>Settings</p><p id=shy>Sett&shy;ings</p><p id=mail class=any>someone@example.com</p><p id=two>one two six</p>
<p style="width:auto"><a id=alone href=#a>More</a></p><p style="width:auto">Read the <a id=inside href=#b>terms</a> first.</p>"""
TOOLS = VIEWPORT + """<style>#tools{display:flex;flex-wrap:wrap;width:250px} button{width:48px;height:48px;padding:0}
@media (pointer:coarse){button{width:60px}}</style><div id=tools class=tools>""" + "<button>A</button>" * 5 + "</div>"
COMPOSER = VIEWPORT + """<style>body{margin:0}
.app{position:fixed;inset:0 0 auto;height:100dvh;display:flex;flex-direction:column} .fill{flex:1}</style>
<div class=app><h1 id=title>T</h1><div class=fill></div><textarea id=field></textarea></div>"""
# A long form in an app: the field stands below what the keyboard leaves until the box around it is scrolled.
FORM = VIEWPORT + """<style>body{margin:0} .app{position:fixed;inset:0 0 auto;height:100dvh;overflow:%s}</style>
<div class=app><div style="height:550px"></div><input id=field><div style="height:600px"></div></div>"""
SHEET = VIEWPORT + """<style>body{margin:0} .app{position:fixed;inset:0 0 auto;height:100dvh;overflow:auto;background:#fff}
#bar{position:sticky;bottom:0;height:60px;background:#ddd}</style><div class=app id=sheet><div style="height:500px"></div>
<input id=field style="height:44px"><div style="height:300px"></div><button id=done>Save</button><div style="height:80px"></div><div id=bar></div></div>"""
FOLLOW = """slides => {const v = visualViewport, a = document.querySelector('.app');
  v.addEventListener('resize', () => {a.style.height = v.height + 'px'; if (slides) a.style.top = v.offsetTop + 'px'})}"""
PARTS = ["#title", "#field"]
# The dialog stands in a part that a low window hides: it is gone and still modal.
LOCKED = VIEWPORT + """<style>button{width:48px;height:48px} @media (max-height:450px){.tools{display:none}}</style><button id=page>A</button>
<div class=tools><dialog id=lost><button id=close>X</button></dialog></div><dialog id=kept><button>Y</button></dialog>"""
# Both look 24px; one takes the finger around it, the other has the same area under its neighbour.
REACH = VIEWPORT + """<style>body{margin:60px} button{width:24px;height:24px;padding:0;border:0;position:relative}
.wide::after{content:"";position:absolute;inset:-10px} #over{position:absolute;left:200px;top:60px}
#wall{position:absolute;left:226px;top:0;width:50px;height:200px;background:#ccc;z-index:1}</style>
<button id=wide class=wide>a</button><button id=over class=wide>b</button><div id=wall></div><div style="height:900px"></div>
<button id=low class=wide>c</button>"""
# An ordinary page that scrolls, with the field at `%d`px.
PAGE = VIEWPORT + """<style>body{margin:0}</style><div style="height:%dpx"></div><input id=field style="height:44px"><div style="height:%dpx"></div>"""


def _measure(page: Any, layer: str = "body", bars: str = "") -> dict[str, Any]:
    result: dict[str, Any] = page.evaluate("([layer, bars]) => uxuiPhone.measure(layer, 'header', bars)", [layer, bars])
    return result


def _ids(entries: list[str]) -> list[str]:
    return re.findall(r"#(\w+) «", " ".join(re.sub(r" under .*", "", entry) for entry in entries))


def _consumers(engine: Engine, fixtures: Path, check: Check) -> None:
    for name in ("enterprise", "marketing"):
        for size in sizes(COLUMN):
            ctx, page, _log = open_fixture(engine.browser(size.touch), fixtures / name, size.width, size.height, **engine.context(size.touch))
            load(page, PROBE)
            seen = {"body": _measure(page)}
            if name == "enterprise":
                page.locator("#dialog-open").click()
                seen["#modal"] = _measure(page, "#modal")
            for layer, result in seen.items():
                check(f"{name} {size.label} {layer}", result["coarse"] and result["controls"] > 0
                      and not any(result[key] for key in CLEAN) and not any(result["toReview"].values()), result, show=True)
            if name == "enterprise" and size.keyboard:
                lost = page.evaluate("height => uxuiPhone.layerInKeyboard('#modal', height, '#modal-note', ['#modal-choice', '#modal-cancel'])",
                                     size.keyboard)
                check(f"{name} {size.label} #modal with a keyboard that leaves {size.keyboard}", lost == [], lost, show=True)
            ctx.close()


def _defects(engine: Engine, check: Check) -> None:
    with engine.page(375, 400, True, DEFECTS) as page:
        load(page, PROBE)
        found = _measure(page)
        ids = {key: _ids(found[key]) for key in ("small", "smallText", "covered")}
        check("defects are named", (ids["small"], ids["smallText"], ids["covered"], found["rows"], found["bars"])
              == (["tiny", "flip"], ["field"], ["under"], 2, None), found)
        page.evaluate("document.querySelector('.sheet').hidden = false")
        sheet = _measure(page, ".sheet")
        check("last button of a layer taller than the screen", len(sheet["covered"]) == 1, sheet)
    with engine.page(375, 667, True, UNSEEN) as page:
        load(page, PROBE)
        found = _measure(page)
        check("controls that cannot be seen are left out", found["small"] == [] and found["controls"] == 1 and found["rows"] is None, found)
    with engine.page(375, 667, True, SEEN) as page:
        load(page, PROBE)
        found = _measure(page)
        check("controls that only look hidden are measured", _ids(found["small"]) == ["a", "b", "c"], found)
    with engine.page(375, 667, True, TEXTS) as page:
        load(page, PROBE)
        review = _measure(page)["toReview"]
        check("lone links and broken words are listed", _ids(review["standaloneLinks"]) == ["alone"]
              and "WCAG 2.5.8" in review["standaloneLinks"][0] and _ids(review["brokenWords"]) == ["cut"], review)
    with engine.page(375, 667, True, LOCKED) as page:
        load(page, PROBE)
        page.evaluate("document.querySelector('#lost').showModal()")
        check("a modal dialog that is drawn", _measure(page)["hiddenModals"] == [], _measure(page))
        page.set_viewport_size({"width": 844, "height": 390})
        found = _measure(page)
        check("a modal dialog hidden by a low window", _ids(found["hiddenModals"]) == ["lost"] and _ids(found["covered"]) == ["page"], found)
        page.evaluate("document.querySelector('#lost').close(); document.querySelector('#kept').show()")
        check("no modal dialog is open", _measure(page)["hiddenModals"] == [], _measure(page))
    with engine.page(375, 667, True, REACH) as page:
        load(page, PROBE)
        check("the area around a control counts", _ids(_measure(page)["small"]) == ["over"], _measure(page))
    for touch, rows in ((True, 2), (False, 1)):
        with engine.page(1024, 768, touch, TOOLS) as page:
            load(page, PROBE)
            found = _measure(page, bars=".tools")
            check(f"rows of a bar of buttons, touch {touch}", [bar["rows"] for bar in found["bars"]] == [rows], found)
            check(f"a run without touch says so, touch {touch}", (found["notRun"] == []) is touch, found["notRun"])
            nothing = _measure(page, bars=".none")
            check("bars that are not there", nothing["bars"] is None and any("bars" in item for item in nothing["notRun"]), nothing)


def _keyboards(engine: Engine, check: Check) -> None:
    for size in (s for s in sizes(KEYBOARD_COLUMN) if s.keyboard):
        slide = size.height - size.keyboard
        for follows in (False, True):
            title = f"{size.label}, page {'follows' if follows else 'ignores'} visualViewport"
            with engine.page(size.width, size.height, True, COMPOSER) as page:
                if follows:
                    page.evaluate(FOLLOW, True)
                load(page, PROBE)
                page.evaluate("([height, top]) => uxuiPhone.keyboard(height, top)", [size.keyboard, slide])
                lost = page.evaluate("parts => uxuiPhone.inKeyboardView(parts)", PARTS)
                check(f"keyboard {title}", lost == [] if follows else "#title" in lost, lost)
                page.evaluate("uxuiPhone.resetKeyboard()")
                after = page.evaluate("[visualViewport.height, visualViewport.offsetTop, Object.keys(visualViewport).length]")
                check(f"keyboard down again {title}", after == [size.height, 0, 0], after)
        for overflow in ("auto", "hidden"):
            with engine.page(size.width, size.height, True, FORM % overflow) as page:
                page.evaluate(FOLLOW, True)
                load(page, PROBE)
                page.evaluate("document.querySelector('#field').focus({ preventScroll: true })")
                page.evaluate("([height, top]) => uxuiPhone.keyboard(height, top)", [size.keyboard, slide])
                lost = page.evaluate("uxuiPhone.inKeyboardView(['#field'])")
                check(f"keyboard {size.label}, field in a box with overflow {overflow}", lost == ([] if overflow == "auto" else ["#field"]), lost)
        for above, below in ((40, 1500), (1500, 900), (1500, 0), (300, 0)):
            with engine.page(size.width, size.height, True, PAGE % (above, below)) as page:
                load(page, PROBE)
                page.evaluate("document.querySelector('#field').focus({ preventScroll: true })")
                page.evaluate("([height, top]) => uxuiPhone.keyboard(height, top)", [size.keyboard, slide])
                lost = page.evaluate("uxuiPhone.inKeyboardView(['#field'])")
                check(f"keyboard {size.label}, page that scrolls, field at {above} of {above + below}", lost == [], lost)
        for title, slides, places in (("follows", True, set()), ("ignores the slide", False, {slide}), ("ignores the keyboard", None, {0, slide})):
            with engine.page(size.width, size.height, True, SHEET) as page:
                if slides is not None:
                    page.evaluate(FOLLOW, slides)
                load(page, PROBE)
                lost = page.evaluate("height => uxuiPhone.layerInKeyboard('#sheet', height, '#field', ['#done'])", size.keyboard)
                check(f"sheet {size.label} {title}", {int(n) for n in re.findall(r"with (\d+) to", " ".join(lost))} == places
                      and (not places or "#sheet" in lost[0]), lost)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, required=True, help="directory of the staged Reference consumers")
    fixtures = parser.parse_args().fixtures

    def cases(engine: Engine, check: Check) -> None:
        _consumers(engine, fixtures, check)
        _defects(engine, check)
        _keyboards(engine, check)

    return run(cases)


if __name__ == "__main__":
    sys.exit(main())
