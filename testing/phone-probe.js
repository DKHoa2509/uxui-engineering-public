/* Phone probe of the UXUI Engineering Framework: `testing/phone-probe.md` says how to load it and how to read its results.
   It runs in the page under test only; no command of the Framework runs it. */
if (!window.uxuiProbe) throw new Error('Load probe-base.js before this file');
window.uxuiPhone = (() => {
  const { CONTROLS, css, box, drawn } = window.uxuiProbe;
  const TOUCH = 43.5; // 44 CSS px, less what a browser rounds
  const SPACED = 24; // CSS px of WCAG 2.5.8, which also accepts a smaller target with room around it
  const INPUT_TEXT = 16; // below it Safari on iOS zooms the page on focus
  const NOT_TYPED = /^(checkbox|radio|range|color|file|button|submit|reset|image)$/;
  const STILL = 3; // frames in a row without a move: the layer has come to rest
  const FRAMES = 120; // about two seconds: longer than the opening of a layer
  const LONG = 20; // letters: a longer string must be allowed to break
  const WORD = /[\p{L}\p{N}]/u;
  const CODE_LIKE = /[@\\/_=\d]/; // address, path, code: breaks where it must
  const NO_SPACES = /[\p{sc=Han}\p{sc=Hira}\p{sc=Kana}\p{sc=Hang}\p{sc=Thai}\p{sc=Laoo}\p{sc=Khmr}\p{sc=Mymr}]/u; // may break inside
  const name = e => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''} «${(e.getAttribute('aria-label') || e.textContent || e.getAttribute('name') || '').trim().replace(/\s+/g, ' ').slice(0, 40)}»`;
  const size = e => `${Math.round(box(e).width)}×${Math.round(box(e).height)}`;
  const onPage = e => box(e).right > 0 && box(e).bottom + scrollY > 0; // a skip link may wait outside the page
  /** A modal dialog that is open and draws nothing: the page around it takes no click, and nobody sees why. */
  const hiddenModals = () => [...document.querySelectorAll('dialog')].filter(e => e.matches(':modal'))
    .filter(e => (box(e).width < 1 || box(e).height < 1 || css(e).visibility !== 'visible') && ![...e.querySelectorAll('*')].some(drawn))
    .map(e => `${name(e)} ${size(e)}`);
  const inline = e => e.matches('a[href]') && css(e).display === 'inline'; // exception of WCAG 2.5.8
  const typed = e => e.matches('textarea, select') || (e.matches('input') && !NOT_TYPED.test(e.type));
  const area = e => [e, e.closest('label')].filter(Boolean).map(box);
  const frame = () => new Promise(requestAnimationFrame);
  const find = selector => {
    const e = document.querySelector(selector);
    if (!e) throw new Error(`No element for ${selector}`);
    return e;
  };
  const hit = e => {
    const { left, top, width, height } = box(e), under = document.elementFromPoint(left + width / 2, top + height / 2);
    return { under, ok: under !== null && (e.contains(under) || Boolean(e.closest('label')?.contains(under))) };
  };
  /** A part outside the box of the control takes the finger too, such as an `::after`: 44px across and down around its middle. */
  const reaches = async control => {
    const half = TOUCH / 2, points = () => {
      const { left, top, width, height } = box(control), x = left + width / 2, y = top + height / 2;
      return [[x - half, y], [x + half, y], [x, y - half], [x, y + half]];
    };
    if (points().some(([x, y]) => x < 0 || y < 0 || x >= innerWidth || y >= innerHeight)) {
      control.scrollIntoView({ block: 'center', behavior: 'instant' });
      await frame();
    }
    return points().every(([x, y]) => control.contains(document.elementFromPoint(x, y)));
  };
  const rows = bar => {
    const lines = [];
    for (const { top, bottom } of [...bar.querySelectorAll(CONTROLS)].filter(drawn).map(box).sort((a, b) => a.top - b.top)) {
      const last = lines.at(-1);
      if (last && top < last - 1) lines[lines.length - 1] = Math.max(last, bottom); else lines.push(bottom);
    }
    return lines.length;
  };

  const blockOf = e => {
    let up = e;
    while (up.parentElement && /^(inline|contents)$/.test(css(up).display)) up = up.parentElement;
    return up;
  };
  /** Words of the same paragraph around the link: only there may a link be as low as its text. */
  const inSentence = link => {
    const block = blockOf(link), texts = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
    while (texts.nextNode()) {
      const { data, parentElement } = texts.currentNode;
      if (WORD.test(data) && !parentElement.closest(CONTROLS) && blockOf(parentElement) === block) return true;
    }
    return false;
  };
  const standaloneLinks = controls => controls.filter(e => inline(e) && !inSentence(e))
    .filter(e => box(e).width < TOUCH || box(e).height < TOUCH)
    .map(e => `${name(e)} ${size(e)}${Math.min(box(e).width, box(e).height) < SPACED ? `, under ${SPACED}: see WCAG 2.5.8` : ''}`);

  /** Short words that go on in the next line without a hyphen. */
  function brokenWords(root) {
    const found = [], texts = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), range = document.createRange();
    const letter = (node, at) => { range.setStart(node, at); range.setEnd(node, at + 1); return range.getClientRects()[0]; };
    while (texts.nextNode()) {
      const node = texts.currentNode, around = node.parentElement, style = css(around);
      if (!WORD.test(node.data) || around.closest('pre, code, kbd, samp, textarea, script, style, svg')) continue;
      if ((style.hyphens ?? style.webkitHyphens) === 'auto' || !style.writingMode.startsWith('horizontal') || !drawn(blockOf(around))) continue;
      range.selectNodeContents(node);
      if (range.getClientRects().length < 2) continue; // one line
      for (const token of node.data.matchAll(/\S+/g)) {
        if (CODE_LIKE.test(token[0]) || NO_SPACES.test(token[0])) continue;
        for (const run of token[0].matchAll(/[\p{L}\p{M}]+/gu)) {
          const start = token.index + run.index, end = start + run[0].length - 1;
          // Chromium gives the letter after a soft hyphen the box of the hyphen as well, which stands in the line before.
          const from = node.data[start - 1] === '\u00AD' ? start + 1 : start;
          if (run[0].length > LONG || from >= end) continue;
          const first = letter(node, from), last = letter(node, end);
          if (first && last && last.top > first.top + first.height / 2) found.push(`«${run[0]}» in ${name(around)}`);
        }
      }
    }
    return found;
  }

  /** `header`: the bar whose rows are counted. `bars`: selector of the bars of buttons, `null` in the result without one. */
  async function measure(layer = 'body', header = 'header', bars = '') {
    const root = find(layer), bar = document.querySelector(header), small = [], smallText = [], covered = [], notRun = [];
    const controls = [...root.querySelectorAll(CONTROLS)].filter(e => drawn(e) && onPage(e));
    for (const control of controls) {
      if (!inline(control) && !area(control).some(b => b.width >= TOUCH && b.height >= TOUCH) && !await reaches(control)) small.push(`${name(control)} ${size(control)}`);
      if (typed(control) && parseFloat(css(control).fontSize) < INPUT_TEXT) smallText.push(name(control));
      if (!hit(control).ok) {
        control.scrollIntoView({ block: 'center', behavior: 'instant' });
        await frame();
      }
      const { under, ok } = hit(control);
      if (!ok) covered.push(`${name(control)} under ${under ? name(under) : 'nothing'}`);
    }
    const page = document.documentElement, coarse = matchMedia('(pointer: coarse)').matches;
    const seen = bars ? [...document.querySelectorAll(bars)].filter(drawn).map(e => ({ bar: name(e), rows: rows(e) })) : [];
    if (!coarse) notRun.push('touch: (pointer: coarse) does not match');
    if (!controls.length) notRun.push(`controls: none is drawn in ${layer}`);
    if (bars && !seen.length) notRun.push(`bars: nothing drawn matches ${bars}`);
    return {
      coarse, controls: controls.length, small, smallText, covered, hiddenModals: hiddenModals(),
      overflow: page.scrollWidth > page.clientWidth + 1 ? [`page ${page.scrollWidth} in ${page.clientWidth}`] : [],
      rows: bar && drawn(bar) ? rows(bar) : null, bars: seen.length ? seen : null,
      toReview: { standaloneLinks: standaloneLinks(controls), brokenWords: brokenWords(root) }, notRun,
    };
  }

  const tell = () => ['resize', 'scroll'].forEach(type => window.visualViewport.dispatchEvent(new Event(type)));
  /** What Safari says when the keyboard comes up: a shorter visual viewport, slid down, in a window that keeps its height. */
  function keyboard(height, offsetTop) {
    Object.defineProperty(window.visualViewport, 'height', { configurable: true, get: () => height });
    Object.defineProperty(window.visualViewport, 'offsetTop', { configurable: true, get: () => offsetTop });
    tell();
  }
  /** The keyboard goes down: the browser's own values again. */
  function resetKeyboard() {
    delete window.visualViewport.height;
    delete window.visualViewport.offsetTop;
    tell();
  }
  const scrolls = e => e.scrollHeight > e.clientHeight && (e === document.scrollingElement
    ? !/hidden|clip/.test(css(e).overflowY + css(document.body).overflowY) : /auto|scroll/.test(css(e).overflowY));
  /** Scroll the boxes around `part`, up to `last`, until it stands in what the keyboard leaves, as a browser does for a field. */
  function reveal(part, last, centre = false) {
    const { height, offsetTop } = window.visualViewport;
    for (let up = part.parentElement; up; up = up === last ? null : up.parentElement) {
      if (!scrolls(up)) continue;
      const from = up === document.scrollingElement ? 0 : box(up).top + up.clientTop, at = box(part);
      const top = Math.max(from, offsetTop), bottom = Math.min(from + up.clientHeight, offsetTop + height);
      const near = at.top < top ? at.top - top : Math.max(0, Math.min(at.bottom - bottom, at.top - top));
      up.scrollBy({ top: centre ? (at.top + at.bottom - top - bottom) / 2 : near, behavior: 'instant' });
    }
  }
  const inView = part => {
    const { height, offsetTop } = window.visualViewport, { top, bottom } = box(part);
    return top >= offsetTop - 1 && bottom <= offsetTop + height + 1 && hit(part).ok;
  };
  /** A field that scrolling cannot bring into what is left: the browser slides the visual viewport only as far as the field needs. */
  async function slideTo(field) {
    const { height, offsetTop } = window.visualViewport, { top, bottom } = box(field);
    let slide = offsetTop;
    if (top < offsetTop) slide = Math.max(0, top);
    else if (bottom > offsetTop + height) slide = Math.min(innerHeight - height, bottom - height);
    if (slide === offsetTop || !Object.hasOwn(window.visualViewport, 'height')) return;
    keyboard(height, slide);
    await frame();
    await frame(); // a page that follows the viewport draws in the next frame
  }
  /** The parts that are not whole inside what the keyboard leaves, or lie under something else. The field in use is brought into view
      first, as a browser does: by scrolling, then by the slide. */
  async function inKeyboardView(selectors) {
    const field = document.activeElement;
    if (field && (typed(field) || field.isContentEditable)) {
      reveal(field, document.documentElement);
      await slideTo(field);
    }
    return selectors.filter(selector => {
      const part = document.querySelector(selector);
      return !part || !inView(part);
    });
  }
  async function settled(e) {
    for (let left = FRAMES, last = '', same = 0; left > 0; left -= 1) {
      await frame();
      const now = JSON.stringify(box(e));
      same = now === last ? same + 1 : 0;
      if (same >= STILL) return;
      last = now;
    }
    throw new Error(`${name(e)} does not come to rest: this run says nothing`);
  }
  /** A dialog or a sheet with a field, at both ends of the slide: the layer is whole in what the keyboard leaves, and the field
      and every part can be reached by scrolling inside the layer. Puts the keyboard down again. */
  async function layerInKeyboard(layer, height, field, parts = []) {
    const root = find(layer), entry = find(field), lost = [], slide = innerHeight - height;
    if (!(height > 0 && slide > 0)) throw new Error(`The keyboard must leave less than the window: ${height} of ${innerHeight}`);
    entry.focus({ preventScroll: true });
    if (!root.contains(entry) || document.activeElement !== entry) throw new Error(`${field} does not take the focus in ${layer}`);
    try {
      for (const offset of [0, slide]) {
        keyboard(height, offset);
        await settled(root);
        const { top, bottom } = box(root), where = `with ${offset} to ${offset + height} left`;
        if (top < offset - 1 || bottom > offset + height + 1) lost.push(`${layer} stands at ${Math.round(top)} to ${Math.round(bottom)} ${where}`);
        for (const selector of [field, ...parts]) {
          const part = root.querySelector(selector);
          for (const centre of [false, true]) { // in the middle when a bar that stays in place covers the edge
            if (!part || inView(part)) break;
            reveal(part, root, centre);
            await frame();
          }
          if (!part || !inView(part)) lost.push(`${selector} is ${part ? 'not reached' : 'not in the layer'} ${where}`);
        }
      }
    } finally { resetKeyboard(); }
    return lost;
  }
  return { measure, keyboard, resetKeyboard, inKeyboardView, layerInKeyboard };
})();
