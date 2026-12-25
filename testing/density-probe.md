# Density probe

A source file does not show how much of the work a window holds, or whether two buttons end up alike. `uxui verify` lists these Rules
as `NOT_RUN` in `browserChecks`; this probe measures them on the rendered page: CMP-007 (one height in a row), CMP-009 (roles and
states of buttons), RSP-012 (room for the open object). It also helps with FND-005 (cut content), NAV-003 (filters), A11Y-006 (stray
tooltips) and ENT-005 (visible rows).

## How to run it

1. Render the page in Chromium **and** WebKit at 375×667, 375×812, 1024×768, 1440×900 and the window your users have, in light and
   dark, with real data: the row that carries every sign it can have. The phone sizes need a touch screen (Playwright:
   `hasTouch: true, isMobile: true`), so that `(pointer: coarse)` matches; with `coarse: false` they say nothing about a phone.
   Leave the page at its top, wait until nothing moves and keep the pointer off the page.
2. Paste the block below in the page (`page.addScriptTag({ content })` or the console), then call
   `uxuiDensity.measure('body', { rows: '<row>', main: '<content>', filters: '<filter bar>', roles: { secondary: '<selector>', danger: '<selector>' } })`.
   Every option can be left out; what needs it is then not measured. A filter bar that is folded or not in the page is no defect. Call it again for each layer: `uxuiDensity.measure('dialog[open]')`.
3. Primary button: `const off = uxuiDensity.look('<button>')` while it is off, fill the form, `const ready = uxuiDensity.look('<button>')`,
   then `uxuiDensity.states(off, ready)`.
4. Tooltips: move the pointer to a control whose press changes the layout, call `uxuiDensity.still()`, press and release **without
   moving**, wait for the delay of the tooltip, then `uxuiDensity.strayTooltips()`. It needs `role="tooltip"`.

| List | What it holds | When an entry is fine |
|---|---|---|
| `unevenRows` | Controls of one line side by side with different heights, also a field with its label beside a button | One is larger on purpose, as in a media player |
| `cutContent` | A box or icon that loses part of its top or bottom in a one-line frame | The frame is moving (ticker, opening panel) |
| `sameLook` | Two buttons of different role, or one on and one not, painted alike in one region | The difference is an icon or a word: say so |
| `pushedOut` | Filters straight above the list push its first row out of the first screen: without their height the row would be whole. Filters beside the list, or a banner that pushes it, are not named | The list waits for a first search |
| `states()` | The button off and ready look the same, or off has no shape | Never for the primary button |
| `strayTooltips()` | A tooltip that opened although the pointer did not move, and what it covers | Never |

`numbers` are not defects. Compare `rowsWhole`, `rowHighest`, `firstRowAt` and `mainShare` (percent of the window height) with the target
of the product. `regions` counts buttons with a ground or an edge, and the primary ones: none is right where people only read or pick,
two or more in one task group need a reason.

A size, engine, theme or layer that was not run is `NOT_RUN`. The probe changes nothing in the page. What it does not list can still be
wrong: look at the page as well.

## Code

```js
window.uxuiDensity = (() => {
  const CONTROLS = 'button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button]';
  const OWN_HEIGHT = 'textarea, input[type=checkbox], input[type=radio], input[type=range], input[type=color], input[type=file], input[type=image]';
  const REGION = 'dialog, [role=dialog], [role=toolbar], [role=group], fieldset, form, section, article, aside, header, footer, nav, main, tr, li';
  const PAINTED_ELSEWHERE = 'nav *, [role=tab], [role=option], [role=menuitem], [role=row], [role=gridcell], [role=treeitem]'; // on = a line, a weight
  const ON = '[aria-pressed=true], [aria-selected=true], [aria-checked=true], [aria-current]:not([aria-current=false])';
  const OFF = ':disabled, [aria-disabled=true]';
  const UNEVEN = 1; // CSS px two heights may differ, for rounding
  const CUT = 0.4; // CSS px a part may pass the edge, for subpixel places
  const ONE_LINE = 1.75; // line heights: a lower box holds one line
  const SEEN = 1.1; // contrast ratio below which a ground is not told from what is around it
  const WRAPPED = 1.5; // line heights: taller words stand on two lines or more
  const FIELD = 3; // line heights a label and a help text add to the control of a field; more is a card or a column
  const STEP = 4; // CSS px between two samples down the window
  const px = value => parseFloat(value) || 0;
  const css = e => getComputedStyle(e);
  const box = e => e.getBoundingClientRect();
  const round = value => Math.round(value * 10) / 10;
  const text = e => (e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40);
  const name = e => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${[...e.classList].slice(0, 2).map(c => '.' + c).join('')} «${text(e)}»`;
  const drawn = e => { const { width, height } = box(e); return width > 1 && height > 1 && css(e).visibility === 'visible' && css(e).opacity !== '0'; };

  // Colours: the browser reads every notation (hex, oklch, color-mix) by painting one pixel. Never added to the page.
  const pen = Object.assign(document.createElement('canvas'), { width: 1, height: 1 }).getContext('2d', { willReadFrequently: true });
  const known = new Map();
  const colour = value => {
    if (known.has(value)) return known.get(value);
    const read = mark => { pen.fillStyle = mark; pen.fillStyle = value; return pen.fillStyle; };
    let seen = null; // a value the browser does not know leaves the mark
    if (value && read('#010203') === read('#040506')) {
      pen.clearRect(0, 0, 1, 1); pen.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = pen.getImageData(0, 0, 1, 1).data;
      seen = [r, g, b, a / 255];
    }
    known.set(value, seen);
    return seen;
  };
  const over = (top, under) => top ? [0, 1, 2].map(i => Math.round(top[i] * top[3] + under[i] * (1 - top[3]))) : under;
  const linear = v => v / 255 <= 0.04045 ? v / 255 / 12.92 : ((v / 255 + 0.055) / 1.055) ** 2.4;
  const light = rgb => { const [r, g, b] = rgb.map(linear); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const contrast = (a, b) => { const [x, y] = [light(a), light(b)]; return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  /** What lies under an element: the grounds of its ancestors, one over the other. */
  const behind = e => {
    const grounds = [];
    for (let up = e.parentElement; up; up = up.parentElement) grounds.unshift(colour(css(up).backgroundColor));
    return grounds.reduce((under, top) => over(top, under), [255, 255, 255]);
  };
  /** Ground, edge, text and opacity of a control as they are now, and whether its shape can be seen. */
  const paint = e => {
    const s = css(e), around = behind(e), ground = over(colour(s.backgroundColor), around);
    const edges = ['Top', 'Right', 'Bottom', 'Left'].map(side => px(s[`border${side}Width`]) && s[`border${side}Style`] !== 'none'
      ? over(colour(s[`border${side}Color`]), ground) : null);
    const image = s.backgroundImage === 'none' ? '' : s.backgroundImage, shadow = s.boxShadow === 'none' ? '' : s.boxShadow;
    const shape = Boolean(image || shadow) || contrast(ground, around) >= SEEN || edges.every(edge => edge && contrast(edge, around) >= SEEN);
    return { ground: ground.join(), edge: edges.map(edge => edge ? edge.join() : '-').join(' '), text: over(colour(s.color), ground).join(),
      image, shadow, opacity: s.opacity, weight: s.fontWeight, shape };
  };
  const same = (a, b) => Object.keys(a).every(key => a[key] === b[key]);
  const token = (e, property) => { const seen = colour(css(e).getPropertyValue(property).trim()); return seen && over(seen, behind(e)).join(); };
  const button = e => e.matches('button, [role=button], input[type=submit], input[type=button], a[href]') && !e.matches(PAINTED_ELSEWHERE);
  /** The role the caller names, else what the page itself says: on (ARIA), or the ground of the primary button token. */
  const role = (e, look, roles) => {
    if (e.matches(ON)) return 'selected';
    const said = Object.keys(roles).find(key => e.matches(roles[key]));
    if (said) return said;
    return look.ground === token(e, '--ds-component-button-primary-bg') ? 'primary' : '';
  };

  /** Controls side by side: the only part of a wrapper counts for the wrapper, and so does the one control of a field. */
  const inside = e => {
    while (!e.matches(CONTROLS) && e.children.length === 1) e = e.children[0];
    if (e.matches(CONTROLS) || e.matches(REGION)) return e;
    const own = [...e.querySelectorAll(CONTROLS)].filter(drawn); // a field: the label, its one control, perhaps a help text
    return own.length === 1 && box(e).height - box(own[0]).height <= FIELD * lineOf(e) && !paint(e).shape ? own[0] : e;
  };
  const lineOf = e => px(css(e).lineHeight) || 1.2 * px(css(e).fontSize);
  const oneLine = e => {
    if (e.matches('input, select')) return true;
    const words = document.createRange(); words.selectNodeContents(e);
    return words.getBoundingClientRect().height < WRAPPED * lineOf(e);
  };
  // A link in plain text, or a button drawn as one, has no box to line up.
  const compared = e => e.matches(CONTROLS) && !e.matches(OWN_HEIGHT) && drawn(e) && oneLine(e)
    && (paint(e).shape || (e.matches('button, [role=button]') && box(e).height > lineOf(e) + 4));
  function unevenRows(root) {
    const found = [];
    for (const row of [root, ...root.querySelectorAll('*')]) {
      if (row.children.length < 2 || row.closest('svg')) continue;
      const lines = [];
      for (const control of new Set([...row.children].map(inside).filter(compared))) {
        const { top, bottom } = box(control), middle = (top + bottom) / 2;
        const line = lines.find(l => middle > l.top && middle < l.bottom);
        if (line) line.controls.push(control); else lines.push({ top, bottom, controls: [control] });
      }
      for (const { controls } of lines) {
        const heights = controls.map(c => box(c).height);
        if (Math.max(...heights) - Math.min(...heights) > UNEVEN) found.push(`${name(row)}: ${controls.map((c, i) => `${name(c)} ${round(heights[i])}`).join(', ')}`);
      }
    }
    return found;
  }

  function cutContent(root) {
    const found = [];
    for (const line of root.querySelectorAll('*')) {
      const s = css(line);
      if (!/hidden|clip/.test(s.overflowY) || line.closest('svg') || !drawn(line) || line.clientHeight < 3 || line.clientWidth < 3) continue;
      if (s.clipPath !== 'none' || line.clientHeight > ONE_LINE * lineOf(line)) continue;
      const top = box(line).top + line.clientTop, bottom = top + line.clientHeight, left = box(line).left, right = box(line).right;
      for (const part of line.querySelectorAll('*')) {
        const p = css(part), at = box(part);
        if (!drawn(part) || part.parentElement.closest('svg') || /absolute|fixed/.test(p.position) || part.matches('img, video, picture, canvas')) continue;
        if (!part.matches('svg') && (p.display === 'inline' || !paint(part).shape)) continue; // the box of plain text is not what is seen
        if (at.right <= left || at.left >= right || at.bottom <= top + CUT || at.top >= bottom - CUT) continue; // out of sight whole
        const lost = Math.max(top - at.top, at.bottom - bottom);
        if (lost > CUT) found.push(`${name(part)} ${round(at.height)} high, ${round(lost)} cut by ${name(line)} ${round(line.clientHeight)}`);
      }
    }
    return found;
  }

  const looks = (root, roles) => [...root.querySelectorAll(CONTROLS)].filter(e => button(e) && drawn(e))
    .map(e => { const look = paint(e); return { e, look, off: e.matches(OFF), role: role(e, look, roles), region: e.closest(REGION) || root }; });
  function sameLook(controls) {
    const found = [], shaped = controls.filter(c => c.look.shape && !c.off);
    shaped.forEach((a, i) => {
      for (const b of shaped.slice(i + 1)) {
        const told = a.role !== b.role && (a.role && b.role || [a.role, b.role].includes('selected'));
        if (told && a.region === b.region && same(a.look, b.look)) found.push(`${name(a.e)} ${a.role || 'not on'} = ${name(b.e)} ${b.role || 'not on'}`);
      }
    });
    return found;
  }
  function regions(controls) {
    const seen = new Map();
    for (const { e, look, off, role: said, region } of controls) {
      const entry = seen.get(region) || { region: name(region).replace(/ «.*/, ''), controls: 0, shaped: 0, primary: [] };
      entry.controls += 1; entry.shaped += look.shape ? 1 : 0;
      if (said === 'primary' && !off) entry.primary.push(name(e));
      seen.set(region, entry);
    }
    return [...seen.values()].filter(entry => entry.shaped);
  }

  /** The part of the box that the frames around it (scroll boxes, folded panels) let through; the window is left out. */
  const shown = e => {
    let { left, top, right, bottom } = box(e), { position } = css(e);
    for (let up = e.parentElement; up && up !== document.body && position !== 'fixed'; up = up.parentElement) {
      const s = css(up);
      if (position === 'absolute' && s.position === 'static') continue; // not its containing block: does not clip it
      position = s.position;
      if (/^(inline|contents)$/.test(s.display)) continue; // no box to clip with
      const frame = box(up), x = frame.left + up.clientLeft, y = frame.top + up.clientTop;
      if (s.overflowX !== 'visible') { left = Math.max(left, x); right = Math.min(right, x + up.clientWidth); }
      if (s.overflowY !== 'visible') { top = Math.max(top, y); bottom = Math.min(bottom, y + up.clientHeight); }
    }
    return { left, top, right, bottom };
  };
  /** Middle of the part that can be seen from left to right; null when none can. */
  const middle = ({ left, right }) => {
    const from = Math.max(left, 0), to = Math.min(right, innerWidth);
    return to - from > 1 ? (from + to) / 2 : null;
  };
  /** Whole in the window and in its scroll box from top to bottom, and not under something else. */
  const whole = e => {
    const { top, bottom } = box(e), part = shown(e), x = middle(part);
    if (x === null || top < Math.max(part.top, 0) - CUT || bottom > Math.min(part.bottom, innerHeight) + CUT) return false;
    return [top + 2, (top + bottom) / 2, bottom - 2].every(y => e.contains(document.elementFromPoint(x, y)));
  };
  /** Part of the window height where the element itself is on top, down the middle of what is seen of it. */
  const share = e => {
    const x = middle(shown(e));
    if (x === null) return 0;
    let mine = 0, all = 0;
    for (let y = STEP / 2; y < innerHeight; y += STEP) { all += 1; if (e.contains(document.elementFromPoint(x, y))) mine += 1; }
    return Math.round(100 * mine / all);
  };
  const find = selector => {
    const e = document.querySelector(selector);
    if (!e) throw new Error(`No element for ${selector}`);
    return e;
  };

  /** Filters that stand above the list and push its first row out: without their height it would be whole. Folded or absent: none. */
  function pushedOut(bar, first) {
    if (!bar || !first || !drawn(bar) || bar.checkVisibility?.() === false) return [];
    const { left, top, right, bottom } = shown(bar), row = box(first), seen = shown(first);
    if (right - left <= 1 || bottom - top <= 1 || row.height > innerHeight || whole(first)) return [];
    const above = bottom <= row.top + UNEVEN && Math.min(right, seen.right) - Math.max(left, seen.left) > 1;
    if (!above || row.bottom - (bottom - top) > innerHeight + CUT) return []; // beside it, or something else pushes the row out
    return [`${name(bar).replace(/ «.*/, '')} ${round(bottom - top)} high, first row at ${round(row.top)} of ${innerHeight}`];
  }

  /** `rows`, `main`, `filters`: selectors. `roles`: { secondary: '.btn-second', danger: '.btn-danger' }. */
  function measure(layer = 'body', { rows = '', main = '', filters = '', roles = {} } = {}) {
    const root = find(layer), controls = looks(root, roles);
    const list = rows ? [...root.querySelectorAll(rows)].filter(drawn) : [], full = list.filter(whole);
    const heights = list.map(e => box(e).height);
    return {
      coarse: matchMedia('(pointer: coarse)').matches,
      unevenRows: unevenRows(root), cutContent: cutContent(root), sameLook: sameLook(controls),
      pushedOut: pushedOut(filters ? document.querySelector(filters) : null, list[0]),
      numbers: {
        window: `${innerWidth}×${innerHeight}`, controls: controls.length, shaped: controls.filter(c => c.look.shape).length, regions: regions(controls),
        ...(rows && { rowsWhole: full.length, rowHighest: round(Math.max(0, ...heights)), firstRowAt: list.length ? round(box(list[0]).top) : null }),
        ...(main && { mainShare: share(find(main)) }),
      },
    };
  }

  /** One button in its two states: call `look` when it is off and when it is ready, then `states` with both. */
  const look = selector => paint(find(selector));
  const states = (off, ready) => [
    ...(off.ground === ready.ground && off.edge === ready.edge && off.image === ready.image && off.opacity === ready.opacity ? ['off and ready are painted alike'] : []),
    ...(ready.shape && !off.shape ? ['off has no shape of a button'] : []),
  ];

  // Tooltips: `still()` with the pointer at rest on a control, press without moving, wait, then `strayTooltips()`.
  const hints = () => [...document.querySelectorAll('[role=tooltip]')].filter(drawn);
  let rest = null, last = null; // `last`: where the pointer was seen, since the probe is in the page
  const place = event => `${event.clientX},${event.clientY}`;
  for (const type of ['pointermove', 'pointerover']) addEventListener(type, event => { last = place(event); }, { capture: true, passive: true });
  function still() {
    rest?.stop();
    const open = new Map(hints().map(e => [e, text(e)])), seen = { at: last, moved: false };
    const move = event => {
      const at = place(event); // a browser also sends this event when the page moves: same place
      if (seen.at !== null && seen.at !== at) seen.moved = true;
      seen.at = at;
    };
    for (const type of ['pointerdown', 'pointermove', 'pointerover']) addEventListener(type, move, true);
    rest = { open, seen, stop: () => ['pointerdown', 'pointermove', 'pointerover'].forEach(type => removeEventListener(type, move, true)) };
  }
  function strayTooltips() {
    if (!rest) throw new Error('Call still() first');
    const { open, seen, stop } = rest;
    stop(); rest = null;
    if (seen.moved) throw new Error('The pointer moved: this run says nothing');
    return hints().filter(e => open.get(e) !== text(e) && !(e.id && document.querySelector(`[aria-describedby~="${CSS.escape(e.id)}"]:focus-visible`))).map(e => {
      const { left, top, right, bottom } = box(e);
      const covers = [...document.querySelectorAll(CONTROLS)].filter(c => { const b = box(c), x = b.left + b.width / 2, y = b.top + b.height / 2;
        return drawn(c) && !e.contains(c) && x > left && x < right && y > top && y < bottom; }).map(name);
      return `${name(e)}${covers.length ? ' covers ' + covers.join(', ') : ''}`;
    });
  }
  return { measure, look, states, still, strayTooltips };
})();
```
