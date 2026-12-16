"""Glass and visual preset cases of the browser suite (A6-V3): one neutral landing, with and without `clarity`.

The page (`tools/fixtures/glass-landing`) loads tokens, preset, app, runtime in that order; glass is only on the
navigation bar and one hero chip. The DOM is the same in every case: a case swaps the bytes of one stylesheet. Each
`negative` case breaks the page on purpose and passes when the fallback still holds or the probe sees the break.
"""
import shutil, tempfile
from pathlib import Path

from common import ROOT

FIXTURE = ROOT/'tools/fixtures/glass-landing'
TOKENS = 'vendor/rulebook/tokens'
TOKENS_CSS, RUNTIME_CSS, PRESET_CSS = (f'{TOKENS}/{n}' for n in ('tokens.css', 'runtime.css', 'presets/clarity/preset.css'))
APP_CSS, HTML = 'src/app.css', 'src/index.html'
GLASS_IDS = ['bar', 'chip']
NO_BLUR_SUPPORT = '@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px)))'
# Chromium supports backdrop blur, so the fallback is exercised with a condition that is false in every browser.
NEVER_SUPPORTED = '@supports not (uxui-no-such-property: 1)'
STRONG = b'\nhtml body #bar.bar[data-ds-glass], html body #chip.chip[data-ds-glass] { background: var(--ds-semantic-color-surface-glass); }\n'
DIACRITICS = 'Ệ Ẫ Ặ Ỹ: Mỗi việc một chỗ để cả đội cùng thấy'
# Every element whose background lets the page through, and what blurs it.
PROBE = '''() => [...document.querySelectorAll('body *')].map(e => {
  const s = getComputedStyle(e), c = s.backgroundColor, m = c.match(/[\\d.]+/g) || [];
  const a = c.includes('/') || c.startsWith('rgba') ? parseFloat(m[m.length - 1]) : 1;
  return {id: e.id || e.className || e.tagName, alpha: a, blur: s.backdropFilter || 'none', glass: e.hasAttribute('data-ds-glass'),
          border: s.borderBlockEndStyle, color: c};
}).filter(x => x.glass || (x.alpha > 0 && x.alpha < 1) || x.blur !== 'none')'''
OVERFLOW = '() => ({width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth})'
# Opaque, unblurred glass elements only, each drawn with a border.
def opaque(rows): return [r['id'] for r in rows] == GLASS_IDS and all(r['alpha'] == 1 and r['blur'] == 'none' for r in rows)
def translucent(rows): return [r['id'] for r in rows] == GLASS_IDS and all(0 < r['alpha'] < 1 and 'blur(' in r['blur'] for r in rows)


def stage(tokens, dest):
    """The fixture with the stylesheets of the Runtime under test."""
    root = Path(dest)/'glass'; shutil.copytree(FIXTURE, root)
    for rel in (TOKENS_CSS, RUNTIME_CSS, PRESET_CSS):
        target = root/rel; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(tokens)/Path(rel).relative_to(TOKENS), target)
    return root


def media(cdp, **features):
    """Emulated media features (Playwright has no option for `prefers-reduced-transparency`); none = back to normal.
    `cdp`: one session per page, since each session keeps its own emulation."""
    cdp.send('Emulation.setEmulatedMedia', {
        'features': [{'name': k.replace('_', '-'), 'value': v} for k, v in features.items()]})


def glass_checks(browser, tokens, shots, check, open_fixture):
    with tempfile.TemporaryDirectory(prefix='uxui-glass-') as tmp:
        root = stage(tokens, tmp); source = {rel: (root/rel).read_bytes() for rel in (APP_CSS, RUNTIME_CSS, PRESET_CSS)}
        _positive(browser, root, shots, check, open_fixture)
        _negative(browser, root, source, check, open_fixture)


def _theme(page, value): page.locator('#theme').select_option(value)


def _positive(browser, root, shots, check, open_fixture):
    looks = {}
    for preset, mutations in (('default', {PRESET_CSS: b''}), ('clarity', {})):
        ctx, p, log = open_fixture(browser, root, 1280, 800, mutations); cdp = ctx.new_cdp_session(p)
        _keyboard(p, preset, check)  # first: Tab starts at the top of a fresh page
        p.evaluate('() => {document.activeElement.blur(); scrollTo(0, 0)}')
        looks[preset] = p.evaluate('() => ["#cta", ".card"].map(s => {const c = getComputedStyle(document.querySelector(s)); return [c.backgroundColor, c.borderRadius]})')
        for theme in ('light', 'dark'):
            _theme(p, theme); rows = p.evaluate(PROBE)
            check('B-GLASS', f'{preset}/{theme} chrome only', translucent(rows), 'Blurred translucency on #bar and #chip only', rows)
            for w, h in ((1280, 800), (375, 812), (320, 812)):
                p.set_viewport_size({'width': w, 'height': h}); m = p.evaluate(OVERFLOW)
                check('B-GLASS', f'{preset}/{theme}/{w} reflow', m['scroll'] <= m['width']+1, 'No global overflow', m)
                if w != 320: p.screenshot(path=str(shots/f'glass-{preset}-{theme}-{w}.png'), full_page=True, animations='disabled')
            p.set_viewport_size({'width': 1280, 'height': 800})
            media(cdp, prefers_reduced_transparency='reduce'); rows = p.evaluate(PROBE)
            check('B-GLASS', f'{preset}/{theme} reduced transparency', opaque(rows), 'Opaque, no blur', rows); media(cdp)
        media(cdp, forced_colors='active'); rows = p.evaluate(PROBE); p.locator('#cta').focus()
        ring = p.evaluate('() => {const s = getComputedStyle(document.activeElement); return [document.activeElement.id, s.outlineStyle, s.outlineWidth]}')
        check('B-GLASS', f'{preset} forced colors', opaque(rows) and all(r['border'] == 'solid' for r in rows) and ring[:2] == ['cta', 'solid'], 'Opaque, bordered, visible focus', [rows, ring]); media(cdp)
        _text(p, preset, check)
        check('B-GLASS', f'{preset} network', not log['blocked'] and not log['errors'], 'No external network or page errors', log); ctx.close()
    check('B-GLASS', 'same DOM, preset changes the look', all(a != b for a, b in zip(looks['default'], looks['clarity'])), 'CTA and card differ', looks)


def _keyboard(page, preset, check):
    seen = []
    for _ in range(6):
        page.keyboard.press('Tab')
        seen.append(page.evaluate('() => {const e = document.activeElement, s = getComputedStyle(e); return [e.id || e.textContent.trim(), s.outlineStyle !== "none" && s.boxShadow !== "none"]}'))
    want = ['Bỏ qua điều hướng', 'Sổ Việc', 'Tính năng', 'Cách bắt đầu', 'theme', 'cta']
    page.keyboard.press('Enter')
    at = page.evaluate('() => {const r = document.querySelector("#steps-title").getBoundingClientRect(), b = document.querySelector("#bar").getBoundingClientRect(); return [location.hash, r.top >= b.bottom, r.bottom <= innerHeight]}')
    check('B-GLASS', f'{preset} keyboard', [s[0] for s in seen] == want and all(s[1] for s in seen) and at[1:] == [True, True], 'Order, ring, CTA target not under the bar', [seen, at])


def _text(page, preset, check):
    page.set_viewport_size({'width': 320, 'height': 812})
    page.evaluate('t => {document.documentElement.style.fontSize = "200%"; document.querySelector("#hero-title").textContent = t}', DIACRITICS)
    m = {**page.evaluate(OVERFLOW), **page.evaluate('''() => {const h = document.querySelector('#hero-title'), s = getComputedStyle(h), c = document.createElement('canvas').getContext('2d');
      c.font = `${s.fontWeight} ${s.fontSize} ${s.fontFamily}`; const ink = c.measureText('ỆẪẶỸ'), chain = []; for (let e = h; e; e = e.parentElement) chain.push(getComputedStyle(e).overflowY);
      return {ink: ink.actualBoundingBoxAscent + ink.actualBoundingBoxDescent, line: parseFloat(s.lineHeight), clipped: chain.slice(0, -2).some(v => v !== 'visible')}}''')}
    check('B-GLASS', f'{preset} text 200% diacritics 320px', m['scroll'] <= m['width']+1 and m['ink'] <= m['line'] and not m['clipped'], 'Marks fit the line, nothing clips, no overflow (root resize approximation)', m)


def _negative(browser, root, source, check, open_fixture):
    def probe(mutations, **features):
        ctx, p, _ = open_fixture(browser, root, 1280, 800, mutations)
        media(ctx.new_cdp_session(p), **features); rows = p.evaluate(PROBE); ctx.close(); return rows
    reduce = {'prefers_reduced_transparency': 'reduce'}; app, runtime = source[APP_CSS], source[RUNTIME_CSS]
    rows = probe({APP_CSS: app+STRONG}, **reduce)
    check('B-GLASS', 'negative stronger selector', opaque(rows), 'Fallback holds against an app selector', rows)
    rows = probe({RUNTIME_CSS: runtime+STRONG}, **reduce)
    check('B-GLASS', 'negative late CSS', opaque(rows), 'Fallback holds against CSS loaded after runtime.css', rows)
    text = runtime.decode('utf-8'); swapped = text.replace(NO_BLUR_SUPPORT, NEVER_SUPPORTED)
    rows = probe({RUNTIME_CSS: swapped.encode('utf-8'), APP_CSS: app+STRONG})
    check('B-GLASS', 'negative no blur support', swapped != text and all(r['alpha'] == 1 for r in rows), 'Opaque when the browser cannot blur (condition simulated)', rows)
    rows = probe({APP_CSS: app.replace(b' backdrop-filter:', b' -x-removed:')})
    check('B-GLASS', 'negative prefix-only output', not translucent(rows), 'Probe sees the lost unprefixed declaration', rows)
    rows = probe({APP_CSS: app+b'\n.card { background: var(--ds-semantic-color-surface-glass); }\n'})
    check('B-GLASS', 'negative glass leak without opt-in', not translucent(rows) and any(not r['glass'] for r in rows), 'Probe sees translucent cards without data-ds-glass', rows)
