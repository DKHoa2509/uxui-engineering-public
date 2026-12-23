# Token contract — v4.0.0-alpha.10

DTCG 2025.10 Format/Color **supported subset**, not full DTCG/Resolver certification. Supports structured opaque/alpha sRGB (optional hex fallback), px/rem, ms/s, numbers, font weight, font family strings/arrays, cubicBezier, shadow object or array, whole-token references, group metadata/inherited type/deprecated, token extensions preserved in source. Internal rules: description required per token, three layers with whole-value aliases, names collision-free. No `$extends`, JSON Pointer, property-level refs, arbitrary color spaces or general composite support; not a Figma/native adapter (Tailwind and TypeScript: `uxui tokens export`, below). Hex fallback is preserved, canonical components used; review inconsistent fallbacks. Generated resolved bundle is our JSON contract, not DTCG Resolver Module.

- `primitive.json`, `semantic.json`, `component.json`: canonical typed source. `modes.json` declares brand/theme/density overlays; build discovers declared files and rejects missing/undeclared overlays. Brand overrides brand primitive palette only; theme changes semantic colors/elevation; density size/space/font only.
- `tokens.json` merged base DTCG-style source; `tokens.bundle.json` resolved all declared mode tuples (source repository only; the installed Runtime does not ship it, `uxui_tokens` resolves the modes in memory); `tokens.css` complete selectors; `runtime.css` motion/reduced-transparency/forced-colors/focus foundation; `presets/<name>/preset.css` optional build-time visual preset delta (e.g. `presets/clarity/preset.css`, imported immediately after `tokens.css` and before app styles + `runtime.css`). Import both `tokens.css` and `runtime.css` (and `presets/<name>/preset.css` when `modes.preset` is set); `runtime.css` after app styles. Never use primitive variables directly in application UI.
- Opt-in translucent chrome uses `--ds-semantic-color-surface-glass`, `--ds-semantic-color-surface-glass-border`, and `backdrop-filter: blur(var(--ds-semantic-blur-glass))` with the `data-ds-glass` attribute so `runtime.css` falls back to opaque surfaces under `prefers-reduced-transparency: reduce`, `forced-colors: active` and where the browser has no backdrop blur (`!important`: an app selector cannot undo it). Write both `backdrop-filter` and `-webkit-backdrop-filter`, and check the built CSS still has the unprefixed one. On glass, use only `--ds-semantic-color-text-primary` for normal-size text and links (underline or weight marks a link): the build checks that role at 4.5:1 over black and white content behind the glass; `text.secondary`, `text.muted`, `text.link` and `status.*.fg` can fall below 4.5:1 when content scrolls underneath. Default OFF on dense data tables, critical forms, and checkout flows.
- Use full explicit tuple at each scope boundary (root/nested/portal): `[data-brand][data-theme][data-density]`; descendants inherit. The element carrying the tuple must also set `color: var(--ds-semantic-color-text-primary)` and `background: var(--ds-semantic-color-bg-page)` (or another text/background role pair): children inherit the computed color of the outer theme, not the token, so without it text of a dark scope inside a light page has the color of its background. Partial attributes not supported, consumer HTML linter rejects. Keep tuple atomic in JS. CSS custom properties do not dynamically flow through computed alias values inherited from another scope; re-declare all layers at explicit boundaries to prevent that.
- `contrast-pairs.json` measured declared opaque sRGB pairs. `coverage-contract.json` records required roles, modes and pair floor, including explicit change history from v2 danger fill boundary to distinct danger border. Do not delete required pairs to make build pass. Every mode and preset must also keep `text.primary` > `text.secondary` >= `text.muted` in contrast. This inventory does not cover images, gradients, alpha (except primary text on glass) or every context. Dark shadow uses rim + shadow, not sole accessible boundary. APCA remains informational; not tested in this RC.

```css
.button {
  background: var(--ds-component-button-primary-bg);
  color: var(--ds-component-button-primary-fg);
  min-height: var(--ds-component-button-height);
  padding: var(--ds-semantic-space-control-padding-y) var(--ds-component-button-padding-x);
  border-radius: var(--ds-component-button-radius);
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
