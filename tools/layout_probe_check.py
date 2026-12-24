#!/usr/bin/env python3
"""Run `testing/layout-probe.md` in Chromium and WebKit: the staged Reference consumers are clean, a page with known defects is
reported defect by defect, and layouts that only look like one are not. Prints one line per case; exit 1 when a case fails,
3 without a browser.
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
PROBE = "testing/layout-probe.md"
SIZES = ((375, 667), (768, 1024), (1024, 768), (1440, 900))  # the sizes the guide names
LISTS = ("wrapped", "unevenGrids", "emptyStatus", "unheardStatus")
HEAD = """<!DOCTYPE html><meta name=viewport content="width=device-width, initial-scale=1"><style>
*{box-sizing:border-box} body{margin:0;font:16px sans-serif;width:1000px} button{width:90px;height:40px;padding:0;border:0}
.row{display:flex;flex-wrap:wrap;gap:8px} .line{display:grid;grid-template-columns:1fr 200px} table{width:900px;table-layout:fixed}
.cards{display:grid;gap:10px} .cards>div{height:100px} .stack{display:grid;gap:16px}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}</style>"""
THREE = "<button>A</button><button>B</button><button>C</button>"
SIX = "<div>x</div>" * 6
LONG = "<span style='display:block;height:20px;width:100%;overflow:hidden'>" + "word " * 60 + "</span>"
DEFECTS = HEAD + f"""
<div class=line><p>Name</p><div class=row id=squeezed>{THREE}</div></div>
<table><tr><td>Name</td><td id=cell style="width:200px">{THREE.replace('<button', '<button style="display:inline-block"')}</td></tr></table>
<div class=row id=search style="width:400px"><input style="width:100%;height:40px"><button>Go</button></div>
<div class=cards id=orphans style="grid-template-columns:repeat(4,1fr)">{SIX}</div>
<div class=stack><p>a</p><p id=gap role=status></p><p>b</p></div>
<div><p id=tall role=status style="min-height:24px;margin:0"></p></div>
<div><p id=gone role=status style="display:none"></p>text</div>"""
FINE = HEAD + f"""
<div class=line><div>{LONG}</div><div class=row id=full>{THREE}</div></div>
<div class=row id=oneline>{THREE}</div>
<div class=row id=toomany style="width:300px">{THREE * 2}</div>
<div class=cards id=even style="grid-template-columns:repeat(3,1fr)">{SIX}</div>
<div class=cards id=wide style="grid-template-columns:repeat(2,1fr)">{"<div>x</div>" * 2}<div style="grid-column:1/-1">x</div></div>
<div class=cards id=days style="grid-template-columns:repeat(4,1fr)">{THREE * 2}</div>
<div class=stack style="position:relative"><p>a</p><p id=hiddenStatus role=status class=vh></p><p>b</p></div>
<div><p id=flat role=status style="margin:0"></p>text</div>
<div class=stack><p>a</p><p id=busy role=status><span style="display:block;width:20px;height:20px"></span></p></div>
<div hidden><p id=closed role=status></p></div>
<div><p id=alert role=alert hidden></p>text</div>"""
EXPECTED = {"wrapped": ["squeezed", "cell", "search"], "unevenGrids": ["orphans"], "emptyStatus": ["gap", "tall"],
            "unheardStatus": ["gone"]}


def probe_code() -> str:
    [code] = re.findall(r"```js\n(.*?)```", read(ROOT / PROBE), re.S)
    return f"() => {{ {code} }}"


def _measure(page: Any, layer: str = "body") -> dict[str, Any]:
    result: dict[str, Any] = page.evaluate("layer => uxuiLayout.measure(layer)", layer)
    return result


def _consumers(browser: Any, fixtures: Path, code: str, check: Any) -> None:
    for name in ("enterprise", "marketing"):
        for width, height in SIZES:
            # `bypass_csp`: the fixture page forbids inline script, the probe is one.
            ctx, page, _log = open_fixture(browser, fixtures / name, width, height, bypass_csp=True)
            page.evaluate(code)
            seen = {"body": _measure(page)}
            if name == "enterprise":
                page.locator("#dialog-open").click()
                seen["#modal"] = _measure(page, "#modal")
            for layer, result in seen.items():
                check(f"{name} {width}x{height} {layer}", not any(result[key] for key in LISTS), result)
            ctx.close()


def _pages(browser: Any, code: str, check: Any) -> None:
    ctx = browser.new_context(viewport={"width": 1024, "height": 768})
    page = ctx.new_page()
    for title, html, expected in (("defects are named", DEFECTS, EXPECTED),
                                  ("sound layouts are not", FINE, {key: [] for key in LISTS})):
        page.set_content(html)
        page.evaluate(code)
        before = page.content()
        found = _measure(page)
        ids = {key: re.findall(r"#(\w+)[. ]", " ".join(re.sub(r"«.*?»", "", item) for item in found[key])) for key in LISTS}
        check(title, ids == expected and all(len(found[key]) == len(expected[key]) for key in LISTS), found)
        check(f"{title}: the page is left as it was", page.content() == before, "")
    ctx.close()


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
            _pages(browser, code, check)
            browser.close()
    print(f"{len(failed)} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
