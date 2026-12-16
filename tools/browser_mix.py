"""`color-mix(in srgb, …)` of the per-use contrast Checks against the colors Chromium computes (A6-T2)."""
import re

from uxui_cli.tokens import Rgba
from uxui_cli.verify import read_color

COLORS = {'--a': ((0.1, 0.4, 0.8), 1.0), '--b': ((0.95, 0.6, 0.2), 1.0), '--c': ((0.2, 0.7, 0.3), 0.5)}
INPUTS = (('default', 'var(--a)', 'var(--b)'), ('first 30%', 'var(--a) 30%', 'var(--b)'), ('second 30%', 'var(--a)', 'var(--b) 30%'),
          ('percentage first', '30% var(--a)', 'var(--b)'), ('sum 40%', 'var(--a) 25%', 'var(--b) 15%'), ('sum 100%', 'var(--a) 25%', 'var(--b) 75%'),
          ('sum 160%', 'var(--a) 100%', 'var(--b) 60%'), ('alpha', 'var(--c)', 'var(--b)'), ('transparent', 'var(--a) 30%', 'transparent'))
INVALID = ('var(--a) 0%, var(--b) 0%', 'var(--a) 101%, var(--b)')
CHANNEL = 255
TOLERANCE = 1  # one unit of an 8-bit channel


def mix_checks(browser, check):
    ctx = browser.new_context(offline=True); page = ctx.new_page()
    page.set_content('<!doctype html><div id="x"></div>')
    for name, ((r, g, b), a) in COLORS.items():
        page.evaluate('([n, v]) => document.documentElement.style.setProperty(n, v)', [name, f'color(srgb {r} {g} {b} / {a})'])
    def computed(value):
        return page.evaluate('v => {const e = document.querySelector("#x"); e.style.color = "rgb(1, 2, 3)"; e.style.color = v; return getComputedStyle(e).color}', value)
    def value_of(token):
        (r, g, b), a = COLORS[token]; return Rgba(r, g, b, a)
    for name, first, second in INPUTS:
        value = f'color-mix(in srgb, {first}, {second})'; raw = computed(value); n = [float(x) for x in re.findall(r'[\d.]+(?:e-?\d+)?', raw)]
        c = read_color(value).paint.color(value_of); want = [n[0], n[1], n[2], n[3] if len(n) > 3 else 1.0]; got = [c.r, c.g, c.b, c.a]
        ok = raw.startswith('color(srgb') and all(abs(x-y)*CHANNEL <= TOLERANCE for x, y in zip(want, got))
        check('B-MIX', name, ok, raw, got)
    for inner in INVALID:
        value = f'color-mix(in srgb, {inner})'
        check('B-MIX', f'invalid {inner}', read_color(value).paint is None, 'Never evaluated (Chromium value recorded)', [computed(value), read_color(value).cause])
    ctx.close()
