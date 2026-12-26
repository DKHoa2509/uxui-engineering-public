/* Density probe of the UXUI Engineering Framework: `testing/density-probe.md` says how to load it and how to read its results.
   It runs in the page under test only, changes nothing there, and no command of the Framework runs it. */
if (!window.uxuiProbe) throw new Error('Load probe-base.js before this file');
window.uxuiDensity = (() => {
  const { CONTROLS, css, box, drawn, colour, over, contrast, behind, overImage, themeOf, refresh } = window.uxuiProbe;
  const OWN_HEIGHT = 'textarea, input[type=checkbox], input[type=radio], input[type=range], input[type=color], input[type=file], input[type=image], '
    + '[role=checkbox], [role=radio], [role=switch]';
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
  const EDGE = 3; // contrast ratio WCAG 1.4.11 asks of the edge of a field
  const AROUND_FIELD = 3; // boxes around an input that may carry its edge
  const FIELDS = `select, textarea, input:not(${['hidden', 'checkbox', 'radio', 'range', 'color', 'file', 'image', 'submit', 'button', 'reset'].map(t => `[type=${t}]`)})`;
  const px = value => parseFloat(value) || 0;
  const round = value => Math.round(value * 10) / 10;
  const text = e => (e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40);
  const name = e => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${[...e.classList].slice(0, 2).map(c => '.' + c).join('')} «${text(e)}»`;

  /** Ground, edge, text and opacity of a control as they are now, and whether its shape can be seen. */
  const paint = e => {
    const s = css(e), around = behind(e), ground = over(colour(s.backgroundColor), around);
    const edges = ['Top', 'Right', 'Bottom', 'Left'].map(side => px(s[`border${side}Width`]) && s[`border${side}Style`] !== 'none'
      ? over(colour(s[`border${side}Color`]), ground) : null);
    const image = s.backgroundImage === 'none' ? '' : s.backgroundImage, shadow = s.boxShadow === 'none' ? '' : s.boxShadow;
    // What marks an item as on in forced colors (`runtime.css`); the ring of the focus is no part of the look.
    const line = s.outlineStyle === 'none' || !px(s.outlineWidth) || e.matches(':focus-visible') ? '' : `${s.outlineStyle} ${s.outlineWidth} ${s.outlineColor}`;
    const shape = Boolean(image || shadow || line) || contrast(ground, around) >= SEEN || edges.every(edge => edge && contrast(edge, around) >= SEEN);
    return { ground: ground.join(), edge: edges.map(edge => edge ? edge.join() : '-').join(' '), text: over(colour(s.color), ground).join(),
      image, shadow, line, opacity: s.opacity, weight: s.fontWeight, shape };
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

  /** Fields whose edge and ground stand out less than WCAG 1.4.11 asks; the edge may be drawn by a box around the input. */
  function fieldEdges(root) {
    const found = [];
    for (const field of root.querySelectorAll(FIELDS)) {
      if (field.matches(OFF) || !drawn(field)) continue;
      let best = 0, image = false;
      for (let up = field, left = AROUND_FIELD; up && left >= 0; up = up.parentElement, left -= 1) {
        if (up !== field && (up.matches(REGION) || up.querySelectorAll(CONTROLS).length > 1 || box(up).height > box(field).height + lineOf(field))) break;
        const { ground, edge, shadow } = paint(up), around = behind(up);
        const seen = [ground, ...edge.split(' ')].filter(c => c !== '-').map(c => contrast(c.split(',').map(Number), around));
        best = Math.max(best, ...seen);
        image ||= Boolean(shadow) || (up.parentElement !== null && overImage(up.parentElement));
      }
      if (best < EDGE) found.push(`${name(field)} ${round(best)}:1${image ? ', with a shadow or over a picture: look at it' : ''}`);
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
  function regions(controls, known) {
    const seen = new Map();
    for (const { e, look, off, role: said, region } of controls) {
      const entry = seen.get(region) || { region: name(region).replace(/ «.*/, ''), controls: 0, shaped: 0, primary: known ? [] : null };
      entry.controls += 1; entry.shaped += look.shape ? 1 : 0;
      if (known && said === 'primary' && !off) entry.primary.push(name(e));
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
    refresh();
    const root = find(layer), controls = looks(root, roles), seen = themeOf(root), notRun = [];
    const list = rows ? [...root.querySelectorAll(rows)].filter(drawn) : [], full = list.filter(whole);
    const heights = list.map(e => box(e).height), matched = list.length > 0;
    const told = Boolean(roles.primary || token(root, '--ds-component-button-primary-bg'));
    if (rows && !matched) notRun.push(`rows: nothing drawn matches ${rows}`);
    if (filters && !rows) notRun.push('pushedOut: needs `rows`');
    if (!seen.looksDark && (/dark|night/i.test(seen.theme) || (seen.prefersDark && !/light/i.test(seen.theme)))) {
      notRun.push(`dark: the page is asked for dark, its ground is ${seen.ground || 'not known'}`);
    }
    return {
      coarse: matchMedia('(pointer: coarse)').matches, ...seen,
      unevenRows: unevenRows(root), cutContent: cutContent(root), sameLook: sameLook(controls),
      pushedOut: filters && matched ? pushedOut(document.querySelector(filters), list[0]) : null,
      numbers: {
        window: `${innerWidth}×${innerHeight}`, controls: controls.length, shaped: controls.filter(c => c.look.shape).length, regions: regions(controls, told),
        ...(rows && { rowsMatched: list.length, rowsWhole: matched ? full.length : null, rowHighest: matched ? round(Math.max(...heights)) : null,
          firstRowAt: matched ? round(box(list[0]).top) : null }),
        ...(main && { mainShare: share(find(main)) }),
      },
      toReview: { fieldEdges: fieldEdges(root) }, notRun,
    };
  }

  /** One button in its two states: call `look` when it is off and when it is ready, then `states` with both. */
  const look = selector => { refresh(); return paint(find(selector)); };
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
    const open = new Map(hints().map(e => [e, text(e)])), seen = { at: last, moved: false, pressed: null };
    const move = event => {
      const at = place(event); // a browser also sends this event when the page moves: same place
      if (seen.at !== null && seen.at !== at) seen.moved = true;
      seen.at = at;
      seen.pressed = event.type === 'pointerdown' ? event.target : null; // stays until the browser sends the next event
    };
    for (const type of ['pointerdown', 'pointermove', 'pointerover']) addEventListener(type, move, true);
    rest = { open, seen, stop: () => ['pointerdown', 'pointermove', 'pointerover'].forEach(type => removeEventListener(type, move, true)) };
  }
  function strayTooltips() {
    if (!rest) throw new Error('Call still() first');
    const { open, seen, stop } = rest;
    // Firefox tells the page nothing when the layout moves under a pointer at rest: no tooltip had a reason to open yet.
    if (seen.pressed && document.elementFromPoint(...seen.at.split(',').map(Number)) !== seen.pressed) {
      throw new Error('The browser sent nothing after the layout moved: move the pointer to the same point once more, wait, call this again');
    }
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
