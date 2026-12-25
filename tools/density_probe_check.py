#!/usr/bin/env python3
"""Run `testing/density-probe.md` in Chromium and WebKit: the staged Reference consumers are clean, a page with known defects is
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

from browser_smoke import open_fixture
from common import ROOT, read

ENGINES = ("chromium", "webkit")
PROBE = "testing/density-probe.md"
PHONES = ((375, 667), (375, 812))  # the sizes the guide names: phones with a touch screen, then the others
SIZES = (*PHONES, (1024, 768), (1440, 900))
TOUCH = {"has_touch": True, "is_mobile": True}
THEMES = ("light", "dark")
LISTS = ("unevenRows", "cutContent", "sameLook", "pushedOut")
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
SETTLE_MS = 300  # a browser sends the pointer event of a moved layout with one of the next frames


def probe_code() -> str:
    [code] = re.findall(r"```js\n(.*?)```", read(ROOT / PROBE), re.S)
    return f"() => {{ {code} }}"


def _measure(page: Any, layer: str = "body", options: dict[str, Any] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = page.evaluate("([layer, options]) => uxuiDensity.measure(layer, options)", [layer, options or {}])
    return result


def _consumers(browser: Any, fixtures: Path, code: str, check: Any) -> None:
    for name in ("enterprise", "marketing"):
        for (width, height), theme in product(SIZES, THEMES):
            phone = (width, height) in PHONES
            # `bypass_csp`: the fixture page forbids inline script, the probe is one.
            ctx, page, _log = open_fixture(browser, fixtures / name, width, height, bypass_csp=True, **(TOUCH if phone else {}))
            page.locator("#theme").select_option(theme)
            page.wait_for_timeout(SETTLE_MS)  # the page may fade from one theme to the other
            page.evaluate(code)
            seen = {"body": _measure(page)}
            if name == "enterprise":
                page.locator("#dialog-open").click()
                seen["#modal"] = _measure(page, "#modal")
            for layer, result in seen.items():
                check(f"{name} {width}x{height} {theme} {layer}", result["numbers"]["controls"] > 0
                      and (result["coarse"] or not phone) and not any(result[key] for key in LISTS), result)
            ctx.close()


def _pages(page: Any, code: str, check: Any) -> None:
    for title, html, expected in (("defects are named", DEFECTS, EXPECTED),
                                  ("sound layouts are not", FINE, {key: [] for key in LISTS})):
        page.set_content(html)
        page.evaluate(code)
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
        page.evaluate(code)
        found = _measure(page, "body", OPTIONS)
        check(f"rows: {title}", (found["numbers"]["rowsWhole"], len(found["pushedOut"])) == (rows, int(pushed)), found)
    page.set_content(HEAD + SHARE)
    page.evaluate(code)
    numbers = _measure(page, "body", {"rows": "#list > li", "main": "#main"})["numbers"]
    check("share of the window and place of the first row", (numbers["mainShare"], numbers["firstRowAt"], numbers["rowsWhole"])
          == (60, 167, 2), numbers)
    page.set_content(STATES)
    page.evaluate(code)
    states = page.evaluate("""() => { const [ready, grey, bare] = ['#ready', '#grey', '#bare'].map(uxuiDensity.look);
      return [[grey, ready], [ready, ready], [bare, ready]].map(([a, b]) => uxuiDensity.states(a, b).length) }""")
    check("two states of the primary button", states == [0, 1, 1], states)


def _tooltips(page: Any, code: str, check: Any) -> None:
    for careful in (False, True):
        page.set_content(TOOLTIP)
        page.evaluate(code)
        page.evaluate("careful => { window.careful = careful; window.sent = false }", careful)
        page.mouse.move(60, 45)
        page.evaluate("uxuiDensity.still()")
        page.mouse.down()
        page.mouse.up()
        page.wait_for_timeout(SETTLE_MS)
        stray = page.evaluate("uxuiDensity.strayTooltips()")
        title = f"tooltip, page {'knows' if careful else 'ignores'} a pointer at rest"
        # Without this event the page had nothing to answer, and an empty list would prove nothing.
        check(f"{title}: the engine sent the event", page.evaluate("window.sent"), "no pointerover")
        check(title, stray == [] if careful else len(stray) == 1 and "#hint" in stray[0] and "#save" in stray[0], stray)
        page.mouse.move(300, 600)
    page.evaluate("uxuiDensity.still()")
    page.mouse.move(200, 500)
    refused = page.evaluate("() => { try { return uxuiDensity.strayTooltips().join() } catch (error) { return error.message } }")
    check("tooltip, a pointer that moved is refused", "The pointer moved" in refused, refused)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixtures", type=Path, help="directory of the staged Reference consumers (default: only the test pages)")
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

            if fixtures is not None:
                _consumers(browser, fixtures, code, check)
            page = browser.new_page(viewport={"width": 375, "height": 667})
            _pages(page, code, check)
            _tooltips(page, code, check)
            browser.close()
    print(f"{len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
