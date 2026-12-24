# Phone probe

A source file does not show how a phone lays out a page. `uxui verify` lists these Rules as `NOT_RUN` in `browserChecks`; this
probe measures them on the rendered page: A11Y-003 (touch area, input text), RSP-003 (nothing covered), RSP-006 (virtual
keyboard), RSP-007 (rows of the header).

## How to run it

1. Render the page in Chromium **and** WebKit with a touch screen (Playwright: `hasTouch: true, isMobile: true`), so that
   `(pointer: coarse)` matches. The probe reports `coarse: false` otherwise: that run says nothing about touch.
2. Sizes: 320×640, 375×667, 844×390 (lying down) and 375×400 (what a keyboard leaves).
3. Paste the block below in the page (`page.addScriptTag({ content })` or the console), then call `uxuiPhone.measure()`.
   Call it again with a selector for every layer the page can show: `uxuiPhone.measure('dialog[open]')`.
4. A screen with a composer pinned to the bottom: focus the field, then `uxuiPhone.keyboard(331, 336)` in a 375×667 window or
   `uxuiPhone.keyboard(402, 358)` in a 390×760 one, then `uxuiPhone.inKeyboardView(['<title>', '<field>', '<send button>'])`.

Every list of the result must be empty. `rows` is the number of rows of the header: compare it with the design. A size, engine or
layer that was not run is `NOT_RUN`. The simulation follows what Safari reports on an iPhone; it does not replace one run
on a real device. `interactive-widget=resizes-content` in the viewport meta helps Android only.

## Code

```js
window.uxuiPhone = (() => {
  const TOUCH = 43.5; // 44 CSS px, less what a browser rounds
  const INPUT_TEXT = 16; // below it Safari on iOS zooms the page on focus
  const CONTROLS = 'button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button]';
  const NOT_TYPED = /^(checkbox|radio|range|color|file|button|submit|reset|image)$/;
  const name = e => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''} «${(e.getAttribute('aria-label') || e.textContent || e.getAttribute('name') || '').trim().replace(/\s+/g, ' ').slice(0, 40)}»`;
  const box = e => e.getBoundingClientRect();
  const drawn = e => {
    const { width, height, right, bottom } = box(e), style = getComputedStyle(e);
    // A skip link waits outside the page, a visually hidden control is one pixel.
    return width > 1 && height > 1 && right > 0 && bottom + scrollY > 0 && style.visibility === 'visible' && style.opacity !== '0';
  };
  const inline = e => e.matches('a[href]') && getComputedStyle(e).display === 'inline'; // exception of WCAG 2.5.8
  const area = e => [e, e.closest('label')].filter(Boolean).map(box);
  const hit = e => {
    const { left, top, width, height } = box(e), under = document.elementFromPoint(left + width / 2, top + height / 2);
    return { under, ok: under !== null && (e.contains(under) || Boolean(e.closest('label')?.contains(under))) };
  };
  const rows = bar => {
    const lines = [];
    for (const { top, bottom } of [...bar.querySelectorAll(CONTROLS)].filter(drawn).map(box).sort((a, b) => a.top - b.top)) {
      const last = lines.at(-1);
      if (last && top < last - 1) lines[lines.length - 1] = Math.max(last, bottom); else lines.push(bottom);
    }
    return lines.length;
  };
  async function measure(layer = 'body', header = 'header') {
    const root = document.querySelector(layer);
    if (!root) throw new Error(`No element for ${layer}`);
    const bar = document.querySelector(header), small = [], smallText = [], covered = [];
    const controls = [...root.querySelectorAll(CONTROLS)].filter(drawn);
    for (const control of controls) {
      if (!inline(control) && !area(control).some(b => b.width >= TOUCH && b.height >= TOUCH)) {
        small.push(`${name(control)} ${Math.round(box(control).width)}×${Math.round(box(control).height)}`);
      }
      const typed = control.matches('textarea, select') || (control.matches('input') && !NOT_TYPED.test(control.type));
      if (typed && parseFloat(getComputedStyle(control).fontSize) < INPUT_TEXT) smallText.push(name(control));
      if (!hit(control).ok) {
        control.scrollIntoView({ block: 'center', behavior: 'instant' });
        await new Promise(requestAnimationFrame);
      }
      const { under, ok } = hit(control);
      if (!ok) covered.push(`${name(control)} under ${under ? name(under) : 'nothing'}`);
    }
    const page = document.documentElement;
    return {
      coarse: matchMedia('(pointer: coarse)').matches, controls: controls.length, small, smallText, covered,
      overflow: page.scrollWidth > page.clientWidth + 1 ? [`page ${page.scrollWidth} in ${page.clientWidth}`] : [],
      rows: bar ? rows(bar) : 0,
    };
  }
  /** What Safari says when the keyboard comes up: a shorter visual viewport, slid down, in a window that keeps its height. */
  function keyboard(height, offsetTop) {
    const seen = window.visualViewport;
    Object.defineProperty(seen, 'height', { configurable: true, get: () => height });
    Object.defineProperty(seen, 'offsetTop', { configurable: true, get: () => offsetTop });
    seen.dispatchEvent(new Event('resize'));
  }
  /** The parts that are not whole inside what the keyboard leaves, or lie under something else. */
  function inKeyboardView(selectors) {
    const { height, offsetTop } = window.visualViewport;
    return selectors.filter(selector => {
      const part = document.querySelector(selector);
      if (!part) return true;
      const { top, bottom } = box(part);
      return top < offsetTop - 1 || bottom > offsetTop + height + 1 || !hit(part).ok;
    });
  }
  return { measure, keyboard, inKeyboardView };
})();
```
