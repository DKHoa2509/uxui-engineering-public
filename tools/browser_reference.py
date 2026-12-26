"""Reference consumer cases of the browser suite: user preferences, field descriptions, placeholder, stale approval.

Each case opens its own page of a staged consumer. `PROBE_CSS` is added to the app stylesheet where the app has no
rule of its own to measure (staggered motion, a moving dialog backdrop); `runtime.css` is always the shipped one.
"""
from uxui_cli.tokens import ratio

APP_CSS = 'src/app.css'
PROBE_CSS = b'''
@keyframes uxui-probe { from { opacity: 0; } }
#primary-demo { animation: uxui-probe .2s 2s infinite both; transition: background-color .2s 1.5s; }
dialog::backdrop { animation: uxui-probe .4s 1s both; transition: opacity .4s 1s; }
'''
MOTION = '''() => [["#primary-demo", null], ["#modal", "::backdrop"]].map(([s, pseudo]) => {
  const c = getComputedStyle(document.querySelector(s), pseudo);
  return [c.animationDuration, c.animationDelay, c.animationIterationCount, c.transitionDuration, c.transitionDelay]})'''
STILL = ['0s', '0s', '1', '0s', '0s']
BORDER = 's => {const c = getComputedStyle(document.querySelector(s)); return [c.borderTopStyle, c.borderTopWidth]}'
PLACEHOLDER = '''s => {const e = document.querySelector(s), p = getComputedStyle(e, "::placeholder");
  return [p.color, getComputedStyle(e).backgroundColor, p.opacity]}'''
TEXT_MINIMUM = 4.5  # WCAG 2.2 SC 1.4.3, normal text
CHANNEL = 255


# Items that are selected or on, one that is off, and native fields: computed outline at rest and with the focus, computed border.
SELECTED = '''() => {
  const box = document.createElement('div');
  box.innerHTML = '<button aria-pressed="true">a</button><div role="tab" tabindex="0" aria-selected="true">b</div>'
    + '<div role="switch" tabindex="0" aria-checked="true">c</div><a href="#x" aria-current="page">d</a><button aria-pressed="false">e</button>'
    + ['checkbox', 'radio', 'range', 'color', 'file', 'text'].map(t => `<input type="${t}" aria-label="${t}">`).join('');
  document.body.append(box);
  const items = [...box.children], on = items.slice(0, 4), off = items[4], fields = items.slice(5);
  for (const e of [...on, off]) e.style.outline = 'none';
  const outline = e => { const s = getComputedStyle(e); return s.outlineStyle === 'none' ? 'none' : `${s.outlineStyle} ${s.outlineWidth}`; };
  const border = e => { const s = getComputedStyle(e); return [s.borderTopStyle, s.borderTopWidth]; };
  const found = { rest: on.map(outline), off: outline(off), native: fields.slice(0, 5).map(border), field: border(fields[5]),
    focused: on.map(e => { e.focus({ focusVisible: true }); return outline(e); }) };
  box.remove();
  return found;
}'''


def reference_checks(browser, fixtures, check, open_fixture):
    def page(name, mutations=None):
        ctx, p, _ = open_fixture(browser, fixtures[name], mutations=mutations); return ctx, p
    _preferences(page, fixtures, check)
    for name, field in (('enterprise', '#email'), ('marketing', '#name')):
        _placeholder(page, name, field, check)
    _descriptions(page, check)
    _focused_error(page, check)
    _stale_approval(page, check)


def _preferences(page, fixtures, check):
    css = (fixtures['enterprise']/APP_CSS).read_bytes()
    ctx, p = page('enterprise', {APP_CSS: css+PROBE_CSS}); p.emulate_media(reduced_motion='no-preference'); normal = p.evaluate(MOTION)
    p.emulate_media(reduced_motion='reduce'); reduced = p.evaluate(MOTION); ctx.close()
    check('V-09-positive', 'delays and dialog backdrop', all(row[i] != '0s' for row in normal for i in (0, 1, 3, 4)) and reduced == [STILL, STILL],
          'Delays and backdrop motion by default; none of them when reduced', [normal, reduced])
    ctx, p = page('marketing'); p.emulate_media(forced_colors='active'); seen = p.evaluate(BORDER, '#booking button'); ctx.close()
    check('V-10-positive', 'forced colors submit button', seen[0] == 'solid' and seen[1] != '0px', 'Boundary drawn although an app class sets border-style: none', seen)
    ctx, p = page('marketing'); usual = p.evaluate(SELECTED); p.emulate_media(forced_colors='active'); forced = p.evaluate(SELECTED); ctx.close()
    check('V-10-positive', 'forced colors selected items', forced['rest'] == ['solid 3px']*4 and forced['focused'] == ['double 6px']*4 and forced['off'] == 'none',
          'What is selected or on has an outline, double with the focus, although the app sets outline: none; what is off has none', forced)
    check('V-10-positive', 'forced colors native marks', forced['native'] == usual['native'] and forced['field'][0] == 'solid',
          'A checkbox, radio, slider, color and file field keep the border of the browser; a text field has one', [usual['native'], forced['native'], forced['field']])


def _contrast(foreground, background):
    def color(value): return {'components': [int(x)/CHANNEL for x in value[len('rgb('):-1].split(',')]}  # opaque computed colors only
    return ratio(color(foreground), color(background))


def _placeholder(page, name, field, check):
    ctx, p = page(name)
    for theme in ('light', 'dark'):
        p.locator('#theme').select_option(theme); fg, bg, opacity = p.evaluate(PLACEHOLDER, field); value = _contrast(fg, bg)
        check('B-PLACEHOLDER', f'{name}/{theme}', value >= TEXT_MINIMUM and opacity == '1', 'Placeholder text at 4.5:1 or more', [fg, bg, opacity, round(value, 2)])
    ctx.close()


def _description(page, field):
    """What Chromium exposes to assistive technology as the description of `field`."""
    cdp = page.context.new_cdp_session(page); root = cdp.send('DOM.getDocument')['root']['nodeId']
    node = cdp.send('DOM.querySelector', {'nodeId': root, 'selector': field})['nodeId']
    tree = cdp.send('Accessibility.getPartialAXTree', {'nodeId': node, 'fetchRelatives': False})['nodes']; cdp.detach()
    return tree[0].get('description', {}).get('value', '')


def _descriptions(page, check):
    for check_id, name, field, submit, value in (('B-FORM', 'enterprise', '#email', '#form button', 'sample@example.test'), ('B-BOOK', 'marketing', '#name', '#booking button', 'Mẫu')):
        ctx, p = page(name); message = p.locator(field+'-error').text_content().strip()
        untouched = _description(p, field); p.locator(submit).click(); invalid = _description(p, field)
        p.locator(field).fill(value); p.locator(submit).click(); valid = _description(p, field); ctx.close()
        check(check_id, 'error described only while invalid', message not in untouched and message in invalid and valid == untouched, 'Error text in the description only after a failed check', [untouched, invalid, valid])


def _focused_error(page, check):
    ctx, p = page('enterprise'); p.emulate_media(reduced_motion='reduce'); p.locator('#email').fill('bad'); p.locator('#email').blur()
    border = 'e => getComputedStyle(e).borderTopColor'; blurred = p.locator('#email').evaluate(border)
    p.locator('#email').focus(); focused = p.locator('#email').evaluate(border)
    p.locator('#search').focus(); other = p.locator('#search').evaluate(border); ctx.close()
    check('B-FORM', 'invalid border kept on focus', focused == blurred != other, 'Error border with and without focus; a valid field keeps the focus border', [blurred, focused, other])


def _stale_approval(page, check):
    ctx, p = page('enterprise'); status = p.locator('#draft-status')
    def approve(): p.locator('#approve-open').click(); p.locator('#modal-confirm').click(); return status.inner_text()
    p.locator('#draft').fill('Nội dung sửa trước khi duyệt.'); before = status.inner_text(); approved = approve()
    p.locator('#draft').fill('Còn hàng, giá 1 đồng, giao ngay.'); changed = status.inner_text(); again = approve(); ctx.close()
    check('B-AI', 'edit after approval', before == '' and 'Đã duyệt' in approved and 'Đã duyệt' not in changed and 'duyệt lại' in changed and again == approved,
          'Approval covers the approved text only', [before, approved, changed, again])
