/* What the probes of the UXUI Engineering Framework share: which parts are drawn, and which colours the browser paints.
   Load it before `phone-probe.js`, `density-probe.js` or `focus-probe.js`. It changes nothing in the page under test. */
window.uxuiProbe = (() => {
  const GRID = 8; // samples across and down for the ground of the page
  const DARK = 0.179; // luminance below which white text has more contrast than black text
  const CONTROLS = 'button, a[href], input:not([type=hidden]), select, textarea, summary, [role=button], [role=tab], [role=option], '
    + '[role^=menuitem], [role=switch], [role=checkbox], [role=radio]';
  const HIDING = { opacityProperty: true, visibilityProperty: true, checkOpacity: true, checkVisibilityCSS: true }; // new and old names
  const css = e => getComputedStyle(e);
  const box = e => e.getBoundingClientRect();
  /** `clip` or `clip-path` leaves nothing of the box: the usual way to keep a text for screen readers only. */
  const clipped = e => {
    const { clip, clipPath, position } = css(e), { width, height } = box(e);
    const rect = /^rect\((.+)\)$/.exec(clip), inset = /^inset\((.+?)(?: round .+)?\)$/.exec(clipPath);
    if (rect && /absolute|fixed/.test(position)) {
      const [top, right, bottom, left] = rect[1].split(/[\s,]+/).map(parseFloat);
      if (right <= left || bottom <= top) return true;
    }
    if (!inset) return /^circle\(0(px|%)?[ )]/.test(clipPath);
    const [top, right = top, bottom = top, left = right] = inset[1].split(' ');
    const lost = (side, size) => side.endsWith('%') ? parseFloat(side) * size / 100 : parseFloat(side);
    return lost(top, height) + lost(bottom, height) >= height || lost(left, width) + lost(right, width) >= width;
  };
  const drawn = e => {
    const { width, height } = box(e);
    if (width <= 1 || height <= 1) return false;
    if (e.checkVisibility ? !e.checkVisibility(HIDING) : css(e).visibility !== 'visible' || css(e).opacity === '0') return false;
    for (let up = e; up; up = up.parentElement) if (clipped(up)) return false;
    return true;
  };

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
  /** What the browser paints where the page paints nothing: `Canvas` in the `color-scheme` of the root, read without touching the DOM. */
  const canvas = () => {
    const root = document.documentElement, play = root.animate({ columnRuleColor: ['Canvas', 'Canvas'] }, 1000);
    play.pause();
    const seen = colour(css(root).columnRuleColor);
    play.cancel();
    return seen ? seen.slice(0, 3) : [255, 255, 255];
  };
  let base = canvas();
  const refresh = () => { base = canvas(); }; // at the start of a measurement: a page may change its theme
  /** What lies under an element: the grounds of its ancestors, one over the other. */
  const behind = e => {
    const grounds = [];
    for (let up = e.parentElement; up; up = up.parentElement) grounds.unshift(colour(css(up).backgroundColor));
    return grounds.reduce((under, top) => over(top, under), base);
  };
  /** A picture or a gradient lies on or under the element: its colour is not known. */
  const overImage = e => {
    for (let up = e; up; up = up.parentElement) {
      if (up.matches('img, video, canvas, iframe, svg') || css(up).backgroundImage !== 'none') return true;
      if (colour(css(up).backgroundColor)?.[3] === 1) return false;
    }
    return false;
  };
  /** The ground most of the layer stands on, `null` over a picture or out of the window. */
  const groundOf = root => {
    const page = root.matches('html, body'), seen = new Map(), at = page ? { left: 0, top: 0, width: innerWidth, height: innerHeight } : box(root);
    for (let i = 0; i < GRID * GRID; i += 1) {
      const under = document.elementFromPoint(at.left + (i % GRID + 0.5) * at.width / GRID, at.top + (Math.floor(i / GRID) + 0.5) * at.height / GRID);
      if (!under || !(page || root.contains(under))) continue;
      const key = overImage(under) ? '' : over(colour(css(under).backgroundColor), behind(under)).join();
      seen.set(key, (seen.get(key) || 0) + 1);
    }
    return [...seen].sort((a, b) => b[1] - a[1])[0]?.[0] || null;
  };
  /** What the browser asks for, what the page says and what is painted. */
  const themeOf = root => {
    const tops = [document.documentElement, document.body], said = ['data-theme', 'data-color-scheme', 'data-mode', 'data-bs-theme'];
    const theme = tops.flatMap(e => said.map(key => e.getAttribute(key))).find(Boolean)
      ?? tops.flatMap(e => [...e.classList]).find(c => /^(dark|light)$/.test(c)) ?? null;
    const ground = groundOf(root);
    return { prefersDark: matchMedia('(prefers-color-scheme: dark)').matches, theme, ground,
      looksDark: ground && light(ground.split(',').map(Number)) < DARK };
  };
  return { CONTROLS, css, box, drawn, colour, over, contrast, behind, overImage, themeOf, refresh };
})();
