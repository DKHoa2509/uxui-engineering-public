#!/usr/bin/env python3
"""Run `testing/density-probe.js` in Chromium, Firefox and WebKit: the staged Reference consumers are clean, a page with known defects is
reported defect by defect, and layouts that only look like one are not. Prints one line per case; exit 1 when a case fails,
3 without a browser.
"""
from __future__ import annotations

import argparse
import re
import sys
from itertools import product
from pathlib import Path
from typing import Any
from urllib.parse import quote

from browser_smoke import open_fixture
from probe_page import Check, Engine, load, painted, run, sizes

PROBE = "testing/density-probe.js"
COLUMN = "Mật độ"
THEMES = ("light", "dark")
LISTS = ("unevenRows", "cutContent", "sameLook", "pushedOut")
SIGNS = (*LISTS, "notRun")
ROLES = {"secondary": ".second", "danger": ".danger"}
HEAD = """<!DOCTYPE html><meta name=viewport content="width=device-width, initial-scale=1"><style>
:root{--ds-component-button-primary-bg:#0b57d0} *{box-sizing:border-box} body{margin:0;font:14px/20px sans-serif;background:#fff}
button,.cta,select,input,textarea{font:inherit;height:36px;padding:0 12px;border:1px solid #6b7280;background:#fff;color:#111}
.main,.cta{background:#0b57d0;border-color:#0b57d0;color:#fff} .on{background:#dbeafe;border-color:#1d4ed8;color:#1e3a8a}
.danger{color:#b01a1a;border-color:#b01a1a} .quiet{border-color:transparent;background:none} .row{display:flex;align-items:center;gap:8px}
.line{display:flex;align-items:center;height:17px;font-size:12px;line-height:17px;overflow:hidden}
.ring{flex:none;width:18px;height:18px;border:1px solid #6b7280;border-radius:50%}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}</style>"""
DEFECTS = HEAD + """
<div class=row id=uneven><button style="height:32px">Open</button><button class=quiet aria-label=More>...</button></div>
<div class=row id=dated style="align-items:end"><div><label for=day style="display:block">Day</label><input id=day type=date style="height:44px"></div><button>Go</button></div>
<div class=line id=clip><span class=ring id=ring>H</span>Hoa</div>
<section id=alike><button class=on id=take>Take</button><button class=on id=assign aria-pressed=true>Assign</button>
<button class=second id=second>Back</button><button class=danger id=danger style="color:#111;border-color:#6b7280">Remove</button></section>
<div id=filters style="height:900px"><input></div><ul id=list><li style="height:60px">A</li><li style="height:60px">B</li></ul>"""
FINE = HEAD + """
<ul id=list><li style="height:60px">A</li><li style="height:60px">B</li></ul><div id=filters style="height:44px"><input></div>
<div class=row id=hero><a class=cta href=#a style="height:48px;display:inline-flex;align-items:center">Buy</a><a href=#b>Read more</a></div>
<div class=row id=field style="align-items:end"><div><label for=day style="display:block">Day</label><input id=day type=date></div><button>Go</button></div>
<div class=row id=card style="align-items:end"><div><h2>Plan</h2><p>One text</p><p>Two texts</p><button style="height:44px">Buy</button></div><button>Go</button></div>
<div class=row id=composer><textarea style="height:80px"></textarea><button class=main>Send</button></div>
<div class=row id=long style="width:220px"><button>Save</button><button style="width:90px;height:auto">Save and send to all</button></div>
<div class=row id=choice><input type=checkbox style="height:16px"><button>Apply</button></div>
<div id=stack><button style="height:32px">A</button><br><button style="height:44px">B</button></div>
<div class=line id=fits><span class=ring style="width:1.2em;height:1.2em">H</span>Hoa</div>
<div class=line id=wraps style="flex-wrap:wrap;align-items:flex-start;width:60px"><b style="flex:0 0 50px;height:17px;background:#ddd">a</b><b style="flex:0 0 50px;height:17px;background:#ddd">b</b></div>
<div id=crop style="height:20px;line-height:20px;overflow:hidden"><img alt="" style="height:60px;width:60px;background:#999"></div>
<p class=vh id=skip><button>Skip</button></p>
<section id=one><button class=main>Save</button><button class=second>Cancel</button></section>
<section id=two><button class=main>Pay</button><button class=on aria-pressed=true>Pin</button><button class=second>Copy</button></section>
<section id=ringed><button class=on>Take</button><button class=on aria-pressed=true style="outline:3px solid #000;outline-offset:-3px">Assign</button></section>
<section id=off><button class=second disabled>A</button><button class=danger disabled style="color:#111;border-color:#6b7280">B</button></section>
<section id=read><button class="quiet second">Open</button><button class="quiet danger" style="color:#111">Remove</button></section>"""
EXPECTED = {"unevenRows": ["uneven", "dated"], "cutContent": ["ring"], "sameLook": ["take", "second"], "pushedOut": ["filters"]}
OPTIONS = {"rows": "#list > li, #list tr", "filters": "#filters", "roles": ROLES}
BAR = "<div id=filters style='height:44px'><input></div>"
SPACE = "<div style='height:700px'></div>"  # more than the window of the test pages
LIST = "<ul id=list style='margin:0'><li style='height:60px'>A</li><li style='height:60px'>B</li></ul>"
WIDE = "<table id=list style='width:700px;border-collapse:collapse'><tr style='height:60px'><td>A<td>B<tr style='height:60px'><td>C<td>D</table>"
# Lists on a 375x667 page: rows seen whole, and whether the filters push them out.
ROW_PAGES = (
    ("a wide table that scrolls sideways", f"{BAR}<div style='overflow-x:auto'>{WIDE}</div>", 2, False),
    ("a row cut by its scroll box", f"{BAR}<div style='height:90px;overflow:auto'>{LIST}</div>", 1, False),
    ("a list folded to no width", f"<div style='width:0;overflow:hidden'><div style='width:200px'>{LIST}</div></div>", 0, False),
    ("filters above", f"<div id=filters style='height:700px'><input></div>{LIST}", 0, True),
    ("filters beside", f"<div style='display:flex'><div id=filters style='width:90px;height:200px'><input></div><div style='flex:1'>{SPACE}{LIST}</div></div>", 0, False),
    ("a banner between the filters and the list", f"{BAR}{SPACE}{LIST}", 0, False),
    ("filters below", f"{SPACE}{LIST}{BAR}", 0, False),
    ("filters hidden", f"<div hidden>{BAR}</div>{SPACE}{LIST}", 0, False),
    ("filters folded to no height", f"<div style='height:0;overflow:hidden'>{BAR}</div>{SPACE}{LIST}", 0, False),
    ("filters not in the page", f"{SPACE}{LIST}", 0, False),
    ("first row taller than the window", f"{BAR}<ul id=list><li style='height:900px'>A</li></ul>", 0, False),
)
# 400 of 667 px, in a frame wider than the window; the first row stands at 167.
SHARE = f"<div style='height:167px'></div><div style='overflow-x:auto'><div id=main style='width:900px;height:400px'>{LIST}</div></div>"
STATES = HEAD + """<button class=main id=ready>Send</button><button id=grey style="background:#d2d2d7;border-color:#d2d2d7">Send</button>
<button class=quiet id=bare>Send</button>"""
TOOLTIP = HEAD + """<button id=save style="position:absolute;top:20px;left:20px">Save</button>
<button id=next style="position:absolute;top:200px;left:20px;width:120px" aria-describedby=hint>More</button>
<div id=hint role=tooltip style="position:absolute;top:0;left:0;width:200px;height:80px;background:#111;color:#fff" hidden>Hint</div>
<script>{ const next = document.querySelector('#next'), hint = document.querySelector('#hint'); let pressed = '';
document.addEventListener('pointerdown', e => { pressed = e.clientX + ',' + e.clientY });
next.addEventListener('pointerover', e => { window.sent = true; if (!window.careful || pressed !== e.clientX + ',' + e.clientY) hint.hidden = false });
document.querySelector('#save').addEventListener('click', () => { document.querySelector('#save').style.top = '40px'; next.style.top = '20px' }); }
</script>"""
STRAY = "() => { try { return uxuiDensity.strayTooltips() } catch (error) { return error.message } }"
# Grounds of a page: its style, `data-theme`, and what the probe says (`looksDark`, whether the run counts).
GROUNDS = (
    ("nothing painted", "", "", False, True),
    ("a dark color-scheme and nothing painted", "html{color-scheme:dark}", "", True, True),
    ("dark, painted by a box in the page", "#app{min-height:100vh;background:#101418}", "dark", True, True),
    ("dark, half transparent over white", "body{background:#0002}", "dark", False, False),
    ("asked for dark and still light", "body{background:#fff}", "dark", False, False),
    ("dark over a gradient", "body{background:linear-gradient(#000,#111);min-height:100vh}", "dark", None, False),
)
GROUND_PAGE = "<!DOCTYPE html><html data-theme='%s'><style>body{margin:0} %s</style><div id=app><button style='margin-top:300px'>A</button></div>"
FIELD_PAGE = HEAD + """<input id=clear><p><input id=faint style="border-color:#ddd"></p>
<div style="border:1px solid #6b7280;width:200px"><input id=boxed style="border:0;width:100%"></div>
<p><input id=grey style="border:0;background:#767676"></p><p><input id=off disabled style="border-color:#ddd"></p>"""
PRIMARY_PAGE = "<!DOCTYPE html><section id=one><button class=go style='background:#0a0;color:#fff'>Go</button><button>No</button></section>"
SETTLE_MS = 300  # a browser sends the pointer event of a moved layout with one of the next frames


def _measure(page: Any, layer: str = "body", options: dict[str, Any] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = page.evaluate("([layer, options]) => uxuiDensity.measure(layer, options)", [layer, options or {}])
    return result


def _consumers(engine: Engine, fixtures: Path, check: Check) -> None:
    for name in ("enterprise", "marketing"):
        for size, theme in product(sizes(COLUMN), THEMES):
            ctx, page, _log = open_fixture(engine.browser(size.touch), fixtures / name, size.width, size.height, **engine.context(size.touch))
            page.locator("#theme").select_option(theme)
            page.wait_for_timeout(SETTLE_MS)  # the page may fade from one theme to the other
            load(page, PROBE)
            seen = {"body": _measure(page)}
            if name == "enterprise":
                page.locator("#dialog-open").click()
                seen["#modal"] = _measure(page, "#modal")
            for layer, result in seen.items():
                check(f"{name} {size.label} {theme} {layer}", result["numbers"]["controls"] > 0 and result["coarse"] is size.touch
                      and result["theme"] == theme and result["looksDark"] is (theme == "dark") and not result["toReview"]["fieldEdges"]
                      and not any(result[key] for key in SIGNS), result, show=True)
            ctx.close()


def _grounds(page: Any, check: Check) -> None:
    for title, style, theme, dark, counts in GROUNDS:
        # From an address: on `about:blank` Firefox paints the ground of the browser, not the one of the page.
        page.goto("data:text/html," + quote(GROUND_PAGE % (theme, style)))
        load(page, PROBE)
        found = _measure(page)
        check(f"ground: {title}", (found["looksDark"], found["notRun"] == []) == (dark, counts), found)
        if dark is not None:
            check(f"ground: {title}, as painted", found["ground"] == painted(page, 5, 5), [found["ground"], painted(page, 5, 5)])
    page.emulate_media(color_scheme="dark")
    page.set_content(GROUND_PAGE % ("", "body{background:#fff}"))
    load(page, PROBE)
    found = _measure(page)
    check("ground: the browser asks for dark, the page stays light", found["prefersDark"] and len(found["notRun"]) == 1, found)
    page.emulate_media(color_scheme="light")


def _not_measured(page: Any, check: Check) -> None:
    page.set_content(FINE)
    load(page, PROBE)
    found = _measure(page, "body", {"rows": ".none", "filters": "#filters"})
    numbers = found["numbers"]
    check("rows that match nothing are not a zero", (numbers["rowsMatched"], numbers["rowsWhole"], numbers["rowHighest"], found["pushedOut"])
          == (0, None, None, None) and len(found["notRun"]) == 1, found)
    check("filters without rows", _measure(page, "body", {"filters": "#filters"})["pushedOut"] is None, "")
    page.set_content(PRIMARY_PAGE)
    load(page, PROBE)
    found = [_measure(page, "body", options)["numbers"]["regions"][0]["primary"] for options in ({}, {"roles": {"primary": ".go"}})]
    check("the primary button is named, or not known", found[0] is None and len(found[1]) == 1, found)
    page.set_content(FIELD_PAGE)
    load(page, PROBE)
    edges = _measure(page)["toReview"]["fieldEdges"]
    check("fields without an edge are listed", [re.findall(r"#(\w+)", item)[0] for item in edges] == ["faint"], edges)


def _pages(page: Any, check: Check) -> None:
    for title, html, expected in (("defects are named", DEFECTS, EXPECTED),
                                  ("sound layouts are not", FINE, {key: [] for key in LISTS})):
        page.set_content(html)
        load(page, PROBE)
        before = page.content()
        found = _measure(page, "body", OPTIONS)
        ids = {key: [re.findall(r"#(\w+)", item)[0] for item in found[key]] for key in LISTS}
        check(title, ids == expected, found)
        check(f"{title}: the page is left as it was", page.content() == before, "")
        if html is FINE:
            numbers = found["numbers"]
            primary = {entry["region"]: len(entry["primary"]) for entry in numbers["regions"]}
            check("numbers", (numbers["rowsWhole"], numbers["rowHighest"], primary["section#one"], primary["section#two"])
                  == (2, 60, 1, 1), numbers)
    for title, html, rows, pushed in ROW_PAGES:
        page.set_content(HEAD + html)
        load(page, PROBE)
        found = _measure(page, "body", OPTIONS)
        check(f"rows: {title}", (found["numbers"]["rowsWhole"], len(found["pushedOut"])) == (rows, int(pushed)), found)
    page.set_content(HEAD + SHARE)
    load(page, PROBE)
    numbers = _measure(page, "body", {"rows": "#list > li", "main": "#main"})["numbers"]
    check("share of the window and place of the first row", (numbers["mainShare"], numbers["firstRowAt"], numbers["rowsWhole"])
          == (60, 167, 2), numbers)
    page.set_content(STATES)
    load(page, PROBE)
    states = page.evaluate("""() => { const [ready, grey, bare] = ['#ready', '#grey', '#bare'].map(uxuiDensity.look);
      return [[grey, ready], [ready, ready], [bare, ready]].map(([a, b]) => uxuiDensity.states(a, b).length) }""")
    check("two states of the primary button", states == [0, 1, 1], states)


def _tooltips(page: Any, check: Check) -> None:
    for careful in (False, True):
        title = f"tooltip, page {'knows' if careful else 'ignores'} a pointer at rest"
        page.set_content(TOOLTIP)
        load(page, PROBE)
        page.evaluate("careful => { window.careful = careful; window.sent = false }", careful)
        page.mouse.move(60, 45)
        page.evaluate("uxuiDensity.still()")
        page.mouse.down()
        page.mouse.up()
        page.wait_for_timeout(SETTLE_MS)
        stray = page.evaluate(STRAY)
        if "once more" in str(stray):  # an engine that sends nothing by itself
            print("NOTE", title, stray, flush=True)
            page.mouse.move(60, 45)
            page.wait_for_timeout(SETTLE_MS)
            stray = page.evaluate(STRAY)
        # Without this event the page had nothing to answer, and an empty list would prove nothing.
        check(f"{title}: the engine sent the event", page.evaluate("window.sent"), "no pointerover")
        check(title, stray == [] if careful else isinstance(stray, list) and len(stray) == 1 and "#hint" in stray[0] and "#save" in stray[0], stray)
        page.mouse.move(300, 600)
    page.evaluate("uxuiDensity.still()")
    page.mouse.move(200, 500)
    refused = page.evaluate(STRAY)
    check("tooltip, a pointer that moved is refused", "The pointer moved" in refused, refused)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, help="directory of the staged Reference consumers (default: only the test pages)")
    fixtures = parser.parse_args().fixtures

    def cases(engine: Engine, check: Check) -> None:
        if fixtures is not None:
            _consumers(engine, fixtures, check)
        page = engine.browser(False).new_page(viewport={"width": 375, "height": 667})
        _pages(page, check)
        _grounds(page, check)
        _not_measured(page, check)
        _tooltips(page, check)

    return run(cases)


if __name__ == "__main__":
    sys.exit(main())
