/* Focus probe of the UXUI Engineering Framework: `testing/focus-probe.md` says how to load it and how to read its results.
   It looks at the element that has the focus; the driver presses the keys. No command of the Framework runs it. */
if (!window.uxuiProbe) throw new Error('Load probe-base.js before this file');
window.uxuiFocus = (() => {
  const { CONTROLS, css, box, drawn } = window.uxuiProbe;
  const LAYERS = '[popover], dialog, [role=dialog], [role=alertdialog], [role=menu], [role=listbox], [role=tree], [role=tooltip]';
  const LINKS = ['aria-controls', 'aria-owns', 'aria-describedby', 'popovertarget']; // how a control names the layer it opens
  const WRAPPERS = 2; // boxes around a layer that may place it, as menu libraries do
  const POINTS = [0.1, 0.5, 0.9]; // of the width and of the height: nine points tell whether any part shows
  const STILL = 3; // frames in a row without a move: the page has come to rest
  const FRAMES = 120; // about two seconds: longer than a smooth scroll
  const CLOSING = 500; // ms a layer may take to fade out
  const INNER = 8; // presses inside one element: the parts of a date and time field, or a frame
  const name = e => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''} «${(e.getAttribute('aria-label') || e.textContent || e.getAttribute('name') || '').trim().replace(/\s+/g, ' ').slice(0, 40)}»`;
  const is = (e, selector) => CSS.supports(`selector(${selector})`) && e.matches(selector);
  const frame = () => new Promise(requestAnimationFrame);
  let walk = null;

  const active = () => {
    let e = document.activeElement;
    while (e?.shadowRoot?.activeElement) e = e.shadowRoot.activeElement;
    return e === document.body || e === document.documentElement ? null : e;
  };
  async function settled(e) {
    for (let left = FRAMES, last = '', same = 0; left > 0; left -= 1) {
      await frame();
      const now = JSON.stringify(box(e));
      same = now === last ? same + 1 : 0;
      if (same >= STILL) return true;
      last = now;
    }
    return false;
  }

  /** What lies on the element at every point looked at; `null` when some part of it shows, or its label for it. */
  function coveredBy(e) {
    const covers = new Set(), parts = [e, ...(e.labels || [])].filter(drawn);
    for (const part of parts) {
      for (const { left, top, width, height } of part.getClientRects()) {
        for (const x of POINTS) for (const y of POINTS) {
          const at = [left + x * width, top + y * height], under = part.getRootNode().elementFromPoint(...at);
          if (under && part.contains(under)) return null;
          covers.add(under ? name(under) : 'nothing: out of the window');
        }
      }
    }
    return [...covers].join(', ');
  }

  const modal = e => is(e, ':modal') || e.getAttribute('aria-modal') === 'true';
  const floating = e => {
    if (!drawn(e) || modal(e)) return false;
    if (is(e, ':popover-open')) return true;
    for (let up = e, left = WRAPPERS; up && up !== document.body && left >= 0; up = up.parentElement, left -= 1) {
      if (/absolute|fixed/.test(css(up).position)) return true;
    }
    return false;
  };
  const opens = (control, layer) => layer.id !== '' && LINKS.some(key => (control.getAttribute(key) || '').split(/\s+/).includes(layer.id));
  /** Open layers that belong to the element: it stands in them, or opens them, or opens one from inside another. */
  function layersOf(e) {
    const all = [...document.querySelectorAll(LAYERS)].filter(floating), mine = new Set(), from = e ? [e] : [];
    for (const at of from) { // grows while it is read
      for (const layer of all) {
        if (mine.has(layer) || !(layer.contains(at) || opens(at, layer))) continue;
        mine.add(layer);
        from.push(...[...document.querySelectorAll(LINKS.map(key => `[${key}~="${CSS.escape(layer.id)}"]`).join())].filter(c => opens(c, layer)));
      }
    }
    return mine;
  }
  const overlap = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;

  /** Begin a walk where the focus is now. */
  function start() {
    const way = () => ({ seen: new Set(), blank: 0, inner: 0, last: null, ended: false });
    walk = { Tab: way(), 'Shift+Tab': way(), layers: layersOf(active()), hidden: [], leftOpen: [], notDrawn: [], notRun: [] };
  }

  /** Call it after each press: looks at what has the focus now. `true` when this direction has been walked to its end. */
  async function step(key = 'Tab') {
    if (!walk?.[key]?.seen) throw new Error(walk ? `Not a direction: ${key}` : 'Call start() first');
    const way = walk[key], first = active();
    if (first && !await settled(first)) walk.notRun.push(`${name(first)}: does not come to rest`);
    const here = active(), layers = layersOf(here);
    for (const layer of walk.layers) {
      if (layers.has(layer)) continue;
      for (const until = performance.now() + CLOSING; floating(layer) && performance.now() < until;) await frame();
      if (floating(layer)) walk.leftOpen.push(`${name(layer)}${here && overlap(box(layer), box(here)) ? ` over ${name(here)}` : ''}`);
    }
    walk.layers = layers;
    if (!here) { // the page has no focus: the end, or the press before the first element
      way.blank += 1;
      way.ended = way.seen.size > 0 || way.blank > 1;
      return way.ended;
    }
    if (way.seen.has(here)) {
      way.inner = here === way.last ? way.inner + 1 : INNER;
      way.last = here;
      way.ended = way.inner >= INNER;
      return way.ended;
    }
    way.seen.add(here); way.last = here; way.inner = 0;
    if (here.matches('iframe, object, embed')) walk.notRun.push(`${name(here)}: a frame, not looked into`);
    if (![here, ...(here.labels || [])].some(drawn)) walk.notDrawn.push(`${key}: ${name(here)}`);
    else if (css(here).pointerEvents === 'none') walk.notRun.push(`${name(here)}: takes no pointer, what lies on it is not known`);
    else {
      const covers = coveredBy(here);
      if (covers !== null) walk.hidden.push(`${key}: ${name(here)} under ${covers}`);
    }
    return false;
  }

  /** Drawn controls that no press reached. A radio group has one stop; an open modal layer is the whole page. */
  function notReached() {
    const root = [...document.querySelectorAll('dialog, [aria-modal=true]')].filter(e => drawn(e) && modal(e)).at(-1) || document.body;
    const seen = e => walk.Tab.seen.has(e) || walk['Shift+Tab'].seen.has(e);
    return [...root.querySelectorAll(CONTROLS)].filter(e => e.tabIndex >= 0 && !e.matches(':disabled, [type=radio]') && !e.closest('[inert]')
      && drawn(e) && !seen(e)).map(name);
  }
  function result() {
    if (!walk) throw new Error('Call start() first');
    const ways = ['Tab', 'Shift+Tab'], notRun = [...walk.notRun];
    for (const key of ways) {
      if (!walk[key].ended) notRun.push(`${key}: not walked to the end`);
      else if (!walk[key].seen.size) notRun.push(`${key}: nothing took the focus`);
    }
    return {
      stops: Object.fromEntries(ways.map(key => [key, walk[key].seen.size])),
      hidden: walk.hidden, leftOpen: [...new Set(walk.leftOpen)],
      toReview: { notDrawn: walk.notDrawn, notReached: ways.every(key => walk[key].ended) ? notReached() : null }, notRun,
    };
  }
  return { start, step, result };
})();
