# Token contract — v4.0.0-alpha.14

DTCG 2025.10 Format/Color **supported subset**, not full DTCG/Resolver certification. Supports structured opaque/alpha sRGB (optional hex fallback), px/rem, ms/s, numbers, font weight, font family strings/arrays, cubicBezier, shadow object or array, whole-token references, group metadata/inherited type/deprecated, token extensions preserved in source. Internal rules: description required per token, three layers with whole-value aliases, names collision-free. No `$extends`, JSON Pointer, property-level refs, arbitrary color spaces or general composite support; not a Figma/native adapter (Tailwind and TypeScript: `uxui tokens export`, below). Hex fallback is preserved, canonical components used; review inconsistent fallbacks. Generated resolved bundle is our JSON contract, not DTCG Resolver Module.

- `primitive.json`, `semantic.json`, `component.json`: canonical typed source. `modes.json` declares brand/theme/density overlays; build discovers declared files and rejects missing/undeclared overlays. Brand overrides brand primitive palette only; theme changes semantic colors/elevation; density size/space/font only.
- `tokens.json` merged base DTCG-style source; `tokens.bundle.json` resolved all declared mode tuples (source repository only; the installed Runtime does not ship it, `uxui_tokens` resolves the modes in memory); `tokens.css` complete selectors; `runtime.css` motion/reduced-transparency/forced-colors/focus foundation; `presets/<name>/preset.css` optional build-time visual preset delta (e.g. `presets/clarity/preset.css`, imported immediately after `tokens.css` and before app styles + `runtime.css`). Import both `tokens.css` and `runtime.css` (and `presets/<name>/preset.css` when `modes.preset` is set); `runtime.css` after app styles. Never use primitive variables directly in application UI.
- On a touch screen (`@media (pointer: coarse)`) `tokens.css` raises `size.control-height`, `size.control-small` and `size.hit-target` to 44px and `font.control` to 16px in every density where they are smaller (`compact`: all of them). Use the control tokens for heights and input text, and the app needs no coarse-pointer rule of its own. `size.control-large` is a visual size: for a touch target use `size.hit-target` or the control's own height token; they reach 44px with a coarse pointer by themselves.
- The control sizes are for controls only, because they grow with a finger. A picture, logo or avatar takes `size.avatar` (36px) or `size.thumbnail` (64px): both are the same in every density and with every pointer. So does a `calc()` that must not grow.
- A control that must keep its look in a tight bar keeps its size and gets a larger touch area instead: see `.icon-button-tight` below. The area must not reach a neighbour (`space.touch-gap`) and must not be cut by an ancestor with `overflow: hidden`; `testing/phone-probe.md` measures it.
- A control of size `control-small` takes `space.control-small-padding-y`; the two other sizes take `space.control-padding-y`. The build fails when one line of `font.control` at `line-height.body`, the padding and a `border.control-width` border exceed the size token, with a fine or a coarse pointer. Set the size as `min-height`, never as a fixed height: wrapped or enlarged text must grow the control (`A11Y-004`).
- `font.title` is 16px in every density: the title of a panel, dialog or section where `font.heading-small` (20px) is too large. In `comfortable` and `touch` it equals body text, so font weight carries the hierarchy.
- `runtime.css` keeps a `<small>` without a class at 12px (`font.caption`) or more; browsers would draw it at 11.67px inside 14px text. Any unlayered rule of the app wins over it.
- In forced colors (`forced-colors: active`) `runtime.css` marks what is selected or on (`aria-pressed`, `aria-selected`, `aria-checked`, `aria-current`) with an outline inside its box, double while it has the focus: the browser drops the background that showed it. An option pointed at by `aria-activedescendant` and not selected needs an outline of the app. A checkbox, radio, slider, color or file field gets no forced border.
- Error text on a plain background (under a field) is `text.danger`; `status.danger.fg` is only for text on the `status.danger.bg` fill, where the dark theme makes it almost white. `component.input.error` is `text.danger`.
- A destructive button without a fill uses `component.button.danger-quiet.fg`, `.border`, `.hover` and `.active`. Its text is `text.danger`; the border colour is too weak for text on a dark hover (4.42:1).
- A selected item shows `selection.bg` plus an edge, bar or check mark; the edge or bar is `selection.border` (3:1 or more on every plain background, on `selection.bg` and on the app chrome). The ground alone is below 3:1 in every mode. `selection.border` has the colour of `focus.ring`, so keep the focus outline and its offset for focus.
- A status icon on a plain background is `status.<name>.icon` (3:1 or more). It is never a text colour: status text is `status.<name>.fg`, error text `text.danger`.
- App chrome (sidebar and header of a workspace) shares one frame colour: `color.chrome.bg`, `.fg`, `.hover`, `.selected-bg`, `.selected-fg`, `.border`. It is one step away from `bg.page` and `bg.surface` in both themes (`NAV-004`).
- Opt-in translucent chrome uses `--ds-semantic-color-surface-glass`, `--ds-semantic-color-surface-glass-border`, and `backdrop-filter: blur(var(--ds-semantic-blur-glass))` with the `data-ds-glass` attribute so `runtime.css` falls back to opaque surfaces under `prefers-reduced-transparency: reduce`, `forced-colors: active` and where the browser has no backdrop blur (`!important`: an app selector cannot undo it). Write both `backdrop-filter` and `-webkit-backdrop-filter`, and check the built CSS still has the unprefixed one. On glass, use only `--ds-semantic-color-text-primary` for normal-size text and links (underline or weight marks a link): the build checks that role at 4.5:1 over black and white content behind the glass; `text.secondary`, `text.muted`, `text.link` and `status.*.fg` can fall below 4.5:1 when content scrolls underneath. Default OFF on dense data tables, critical forms, and checkout flows.
- Use full explicit tuple at each scope boundary (root/nested/portal): `[data-brand][data-theme][data-density]`; descendants inherit. The element carrying the tuple must also set `color: var(--ds-semantic-color-text-primary)` and `background: var(--ds-semantic-color-bg-page)` (or another text/background role pair): children inherit the computed color of the outer theme, not the token, so without it text of a dark scope inside a light page has the color of its background. Partial attributes not supported, consumer HTML linter rejects. Keep tuple atomic in JS. CSS custom properties do not dynamically flow through computed alias values inherited from another scope; re-declare all layers at explicit boundaries to prevent that.
- `contrast-pairs.json` measured declared opaque sRGB pairs. `coverage-contract.json` records required roles, modes and pair floor, including explicit change history from v2 danger fill boundary to distinct danger border. Do not delete required pairs to make build pass. Every mode and preset must also keep `text.primary` > `text.secondary` >= `text.muted` in contrast, and `bg.hover` visibly different from `bg.page`, `bg.surface`, `bg.elevated` and `bg.subtle`; `bg.subtle` must stand out from `bg.surface` and `bg.elevated` (1.09:1 in a dark theme, 1.04:1 in a light one). A pair marked `optional` (app chrome, `text.danger`, `selection.border`, `status.*.icon`) is measured for a Token bridge only when the repo maps both roles. This inventory does not cover images, gradients, alpha (except primary text on glass) or every context. Dark shadow uses rim + shadow, not sole accessible boundary. APCA remains informational; not tested in this RC.

```css
.button {
  background: var(--ds-component-button-primary-bg);
  color: var(--ds-component-button-primary-fg);
  min-height: var(--ds-component-button-height);
  padding: var(--ds-semantic-space-control-padding-y) var(--ds-component-button-padding-x);
  border-radius: var(--ds-component-button-radius);
}
.button-small {
  min-height: var(--ds-semantic-size-control-small);
  padding-block: var(--ds-semantic-space-control-small-padding-y);
}
.icon-button-tight {
  position: relative;
  inline-size: var(--ds-semantic-size-avatar);
  block-size: var(--ds-semantic-size-avatar);
}
.icon-button-tight::after { /* takes the finger, moves nothing */
  content: "";
  position: absolute;
  inset-block-start: 50%;
  inset-inline-start: 50%;
  inline-size: max(100%, var(--ds-semantic-size-hit-target));
  block-size: max(100%, var(--ds-semantic-size-hit-target));
  transform: translate(-50%, -50%);
}
```

A repo that keeps its own tokens maps them to these roles in a [Token bridge](../governance/token-bridge.md). A new brand, theme or role is a change to these JSON sources in the Framework source repository; an installed `vendor/rulebook/` copy is never edited.

## Export to Tailwind and TypeScript (`uxui tokens export`)

`uxui tokens export --format tailwind-v3|tailwind-v4|ts [--preset <name>] --out <dir> [--dry-run|--apply] --json` writes the semantic tokens of the pinned Runtime (defaulting `--preset` to `modes.preset` in `design.config.json`, else `default`) into the app: `tailwind-preset.cjs` (Tailwind 3 preset, `presets: [require("./<dir>/tailwind-preset.cjs")]`), `tailwind-theme.css` (Tailwind 4 `@theme inline` block, imported after `@import "tailwindcss";`) or `tokens.ts` (typed constants). Theme values are the `--ds-semantic-*` variables, so keep importing `tokens.css` (plus `presets/<name>/preset.css` when using a visual preset). Without `--apply` nothing is written. The files are managed by the command (Ownership manifest source `tokens-export`; the Lock records each format and path): do not edit them; re-run `uxui tokens export --apply` (no flags: every recorded format) after `uxui update`. A hand-edited export stops the command (exit 4, `MODIFIED_MANAGED_FILE`); `--out` outside the project, in `vendor/rulebook/` or in `.uxui/` is `PATH_BOUNDARY_DENIED` (exit 2).

TS code that needs a colour or length value (email templates, canvas) imports it from the generated module instead of writing a literal:

```ts
import { SEMANTIC_TOKENS, tokenValue } from "./design/tokens";
ctx.fillStyle = tokenValue("color.text.primary", "default/dark/comfortable");
const emailLink = { color: SEMANTIC_TOKENS["color.text.link"] };
```

Framework source repository only: run `python tools/build_tokens.py` and `python tools/verify.py --mode package`; build index separately. Do not edit generated output by hand. CSS structural breakpoints are not runtime custom properties; use build-time/layout rules and documented structural exceptions. Deprecated tokens remain until reviewed migration. See [migration](migration.md) and [Rulebook](../RULEBOOK.md).
