# Layout probe

A source file does not show where a row breaks or what an empty box pushes away. `uxui verify` lists these Rules as `NOT_RUN` in
`browserChecks`; this probe measures them on the rendered page: RSP-009 (a row of actions), RSP-010 (last row of cards), FDB-004
(empty status regions).

## How to run it

1. Render the page in Chromium **and** WebKit at 375×667, 768×1024, 1024×768 and 1440×900, with real data: the longest labels
   and the row with the most actions.
2. Paste the block below in the page (`page.addScriptTag({ content })` or the console), then call `uxuiLayout.measure()`, and
   again with a selector for every layer the page can show: `uxuiLayout.measure('dialog[open]')`.
3. Run it while no message is shown: only a status region without text is measured.

| List | What it holds | When an entry is fine |
|---|---|---|
| `wrapped` | A row of actions on two lines or more, although it fits on one: in its own box when its fields shrink, or with the empty room of the columns beside it | The design asks for two lines; say so in the evidence |
| `unevenGrids` | Cards of one width whose last row has fewer cards and leaves room | The number of cards comes from data |
| `emptyStatus` | A status region without text that moves what is around it, with the distance in px | Never |
| `unheardStatus` | A status region without text that is not rendered: a screen reader may miss its first message | Never |

A size, engine or layer that was not run is `NOT_RUN`. The probe hides an empty region for a moment to see what moves, then puts
its `style` back; it changes nothing else. A row it does not list can still be wrong: look at the page as well.

## Code

```js
window.uxuiLayout = (() => {
  const CONTROLS = 'button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button]';
  const FIELDS = 'input:not([type=hidden], [type=checkbox], [type=radio], [type=button], [type=submit], [type=reset]), select, textarea';
  const STATUS = '[role=status], [role=alert], output, [aria-live]:not([aria-live=off])';
  const FIELD_ROOM = 160; // CSS px a field beside a button can shrink to and still show what is typed
  const ACTION_HEIGHT = 72; // CSS px: a taller part of a row is a card, not an action
  const COLUMN_DEPTH = 4; // how far above a row the columns beside it are looked for
  const px = value => parseFloat(value) || 0;
  const name = e => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${[...e.classList].slice(0, 2).map(c => '.' + c).join('')} «${(e.getAttribute('aria-label') || e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40)}»`;
  const box = e => e.getBoundingClientRect();
  const css = e => getComputedStyle(e);
  const drawn = e => { const { width, height } = box(e); return width > 1 && height > 1 && css(e).visibility === 'visible'; };
  const inFlow = e => !/absolute|fixed/.test(css(e).position);
  const parts = e => [...e.children].filter(c => drawn(c) && inFlow(c));
  const inner = e => { const s = css(e); return e.clientWidth - px(s.paddingLeft) - px(s.paddingRight); };
  const sameBand = (a, b) => Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1;
  /** The boxes cut into lines, from the top. */
  function lines(boxes) {
    const found = [];
    for (const b of [...boxes].sort((a, c) => a.top - c.top)) {
      const last = found.at(-1);
      if (last && b.top < last.bottom - 1) { last.boxes.push(b); last.bottom = Math.max(last.bottom, b.bottom); } else found.push({ bottom: b.bottom, boxes: [b] });
    }
    return found.map(line => line.boxes);
  }
  /** The width of what a box shows, not of the box. */
  function shown(e) {
    const range = document.createRange();
    range.selectNodeContents(e);
    const seen = [...range.getClientRects(), ...[...e.querySelectorAll(CONTROLS)].map(box)].filter(r => r.width > 1);
    const own = css(e);
    return seen.length ? Math.max(...seen.map(r => r.right)) - Math.min(...seen.map(r => r.left)) + px(own.paddingLeft) + px(own.paddingRight) : 0;
  }
  const isAction = e => box(e).height <= ACTION_HEIGHT && (e.matches(CONTROLS) || e.querySelectorAll(CONTROLS).length === 1);
  function isRow(e, kids) {
    const own = css(e), text = [...e.childNodes].some(n => n.nodeType === 3 && n.data.trim());
    if (kids.length < 2 || text || !kids.every(isAction)) return false;
    if (/flex$/.test(own.display)) return own.flexDirection.startsWith('row') && own.flexWrap !== 'nowrap';
    return /^(block|table-cell|list-item|flow-root)$/.test(own.display) && kids.every(k => /^inline-(block|flex|grid)$/.test(css(k).display));
  }
  /** What the row needs on one line, its fields shrunk. */
  function needed(e, kids) {
    const gap = px(css(e).columnGap);
    return kids.reduce((sum, k) => {
      const own = css(k), field = k.matches(FIELDS) || k.querySelector(FIELDS), width = box(k).width;
      return sum + (field ? Math.min(width, FIELD_ROOM) : width) + px(own.marginLeft) + px(own.marginRight);
    }, gap * (kids.length - 1));
  }
  /** The empty room of the columns beside the row. Every row of a table shares its columns, so the fullest cell counts. */
  function roomBeside(e) {
    for (let at = e, depth = 0; at.parentElement && at !== document.body && depth < COLUMN_DEPTH; at = at.parentElement, depth++) {
      const beside = parts(at.parentElement).filter(o => o !== at && sameBand(box(o), box(at)));
      if (!beside.length) continue;
      const rows = at.matches('td, th') ? [...at.closest('table').rows].filter(r => r.cells.length === at.parentElement.cells.length) : null;
      const free = o => rows ? Math.min(...rows.map(r => box(r.cells[o.cellIndex]).width - shown(r.cells[o.cellIndex]))) : box(o).width - shown(o);
      const left = inner(at.parentElement) - [at, ...beside].reduce((sum, o) => sum + box(o).width, px(css(at.parentElement).columnGap) * beside.length);
      return beside.reduce((sum, o) => sum + Math.max(0, free(o)), Math.max(0, left));
    }
    return 0;
  }
  function wrapped(e) {
    const kids = parts(e);
    if (!isRow(e, kids)) return null;
    const count = lines(kids.map(box)).length;
    if (count < 2) return null;
    const need = needed(e, kids), own = inner(e);
    const beside = need > own + 1 ? roomBeside(e) : 0;
    return need <= own + beside + 1 ? `${name(e)} ${count} lines, needs ${Math.round(need)}, has ${Math.round(own)} and ${Math.round(beside)} beside` : null;
  }
  function uneven(e) {
    const own = css(e), kids = parts(e);
    if (!(/grid$/.test(own.display) || (/flex$/.test(own.display) && own.flexWrap !== 'nowrap')) || kids.length < 3) return null;
    if (e.closest('[role=grid]') || kids.some(k => k.matches('button, label') || k.querySelector(FIELDS))) return null; // a calendar, a form
    const boxes = kids.map(box), rows = lines(boxes), full = rows[0].length, last = rows.at(-1).length;
    const oneWidth = boxes.every(b => Math.abs(b.width - boxes[0].width) <= 2);
    if (rows.length < 2 || !oneWidth || last >= full || rows.slice(0, -1).some(r => r.length !== full)) return null;
    return `${name(e)} rows of ${rows.map(r => r.length).join(' + ')}`;
  }
  const says = e => Boolean(e.textContent.trim()) || [...e.querySelectorAll('*')].some(drawn)
    || ['::before', '::after'].some(p => !/^(none|normal|"")$/.test(getComputedStyle(e, p).content));
  /** How far the page around an empty region moves when the region is gone. */
  function pushes(e) {
    const around = e.parentElement, others = [...around.children].filter(o => o !== e);
    const places = () => { const { top, left, width, height } = box(around); return [width, height, ...others.flatMap(o => [box(o).top - top, box(o).left - left])]; };
    const before = places(), style = e.getAttribute('style');
    e.style.setProperty('display', 'none', 'important');
    const after = places();
    e.setAttribute('style', style ?? ''); // written first: a browser may keep an empty attribute it has not written yet
    if (style === null) e.removeAttribute('style');
    return Math.max(...before.map((v, i) => Math.abs(v - after[i])));
  }
  function measure(layer = 'body') {
    const root = document.querySelector(layer);
    if (!root) throw new Error(`No element for ${layer}`);
    const all = [root, ...root.querySelectorAll('*')].filter(e => e instanceof HTMLElement);
    const boxes = all.filter(drawn), silent = all.filter(e => e !== root && e.matches(STATUS) && !says(e));
    const rendered = silent.filter(e => e.getClientRects().length);
    return {
      wrapped: boxes.map(wrapped).filter(Boolean),
      unevenGrids: boxes.map(uneven).filter(Boolean),
      emptyStatus: rendered.map(e => [e, pushes(e)]).filter(([, moved]) => moved > 0.5).map(([e, moved]) => `${name(e)} ${Math.round(moved)}px`),
      // An alert is announced when it appears; the other regions must be there before their first message.
      unheardStatus: silent.filter(e => !e.matches('[role=alert]') && !e.getClientRects().length && e.parentElement.getClientRects().length).map(name),
    };
  }
  return { measure };
})();
```
