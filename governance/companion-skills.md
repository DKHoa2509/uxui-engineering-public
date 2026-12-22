# Companion Design Skills & Visual Presets

UXUI Engineering owns the **deterministic engineering contract** (tokens, accessibility, responsive layout, business states, CI/PR verification). Teams may optionally pair it with an external aesthetic or platform-craft companion skill — such as `dickwu/apple-design-skill` for Apple HIG review — without weakening `uxui verify` or vendoring third-party copyrighted guidelines into this Framework.

---

## 1. Separation of Responsibilities

| Layer | Owner | Decides |
|---|---|---|
| **Contract & Gate** | `uxui-engineering` (`uxui verify`) | Token usage (`FND-001`), WCAG contrast (`A11Y-001`), accessibility, business-state honesty (`pending` vs `committed`, `no permission` vs `empty`, `AI draft` vs `sent`), CI `PASS` |
| **Visual Preset** | `tokens/presets/<name>/` (e.g. `clarity`) | Framework-verified palette, neutral hierarchy, concentric radii, motion easing, elevation and opt-in glass blur across all `brand × theme × density` modes |
| **Craft & Critique Lens** | Optional external companion skill (e.g. `apple-design-skill`) | Visual hierarchy, spacing restraint, composition, micro-interaction polish, screenshot review and platform conventions |

---

## 2. Activating the Public `clarity` Visual Preset

`clarity` is a clean-room visual preset shipped directly in `tokens/presets/clarity/` (verified across all 12 `brand × theme × density` mode combinations and 1,236 WCAG 2.2 AA contrast checks).

1. **Import CSS in order** (keeping the exact `[data-brand][data-theme][data-density]` scope tuple):
   ```html
   <link rel="stylesheet" href="vendor/rulebook/tokens/tokens.css">
   <link rel="stylesheet" href="vendor/rulebook/tokens/presets/clarity/preset.css">
   <link rel="stylesheet" href="src/app.css">
   <link rel="stylesheet" href="vendor/rulebook/tokens/runtime.css">
   ```
2. **Declare the preset in `design.config.json`** (optional; defaults to `"default"`):
   ```json
   "modes": {
     "preset": "clarity",
     "brands": ["default"],
     "themes": ["light", "dark"],
     "densities": ["comfortable", "compact"]
   }
   ```
3. **Export Tailwind or TypeScript tokens** (reads `modes.preset` automatically, or pass `--preset clarity`):
   ```bash
   uxui tokens export --format tailwind-v4 --preset clarity --out src/styles --apply --json
   uxui tokens export --format ts --preset clarity --out src/design --apply --json
   ```
4. **Opt-in translucent chrome (`[data-ds-glass]`)**:
   - Use only on floating navigation bars, secondary toolbars or decorative hero chrome — **default OFF** on ERP data tables, critical forms, POS checkout and error/confirmation dialogs.
   - Always pair with `var(--ds-semantic-color-surface-glass)`, `var(--ds-semantic-color-surface-glass-border)`, `backdrop-filter: blur(var(--ds-semantic-blur-glass))`, and the `data-ds-glass` attribute so `runtime.css` automatically falls back to an opaque elevated surface under `prefers-reduced-transparency: reduce` and `forced-colors: active`.
   - Text and links on glass use `var(--ds-semantic-color-text-primary)` only; other text roles are not guaranteed 4.5:1 over scrolling content.

---

## 3. Pairing `apple-design-skill` Safely (Copy-Paste Policy)

Install the companion skill externally in your agent host (never copy Apple's copyrighted HIG markdown files or `apple-style.css` into your repository or into `uxui-engineering`):

Add a standalone policy block **outside** the UXUI Managed block in your consumer repository's `AGENTS.md`:

```markdown
## Companion Design Skill Policy (e.g., apple-design-skill)

- Role: design critique before implementation and visual craft review after render.
- Precedence: load `uxui context` and UXUI `MUST` rules first. UXUI Engineering owns tokens, accessibility, business states and `uxui verify`.
- Never import, copy or ship `assets/apple-style.css`, `assets/exemplo.html`, `references/web-build.md` or `references/pt-br-copy.md` into this repository.
- Never introduce loose hex/rgba literals, arbitrary CSS variables or overrides of `--ds-*` tokens outside the Framework's generated token files.
- Map every visual recommendation onto approved `--ds-semantic-*` / `--ds-component-*` tokens (or the `clarity` preset); record missing token roles as an RFC instead of bypassing `uxui verify`.
- Keep profile density intact (`compact` for ERP/CRM, `comfortable` for Landing/Ecommerce/Booking, `touch` for Mobile/POS).
- A companion skill review never grants UXUI `PASS`; `uxui verify --scope full --json` remains the deterministic gate.
```

---

## 4. Verification Checklist Before Shipping a Template

1. Run `uxui verify --scope full --json` and confirm `"status": "PASS"` with `"conformanceGaps": []` (no Token Bridge needed for new templates).
2. Confirm CI checks that no forbidden companion asset (`apple-style.css`, `exemplo.html`) was copied into the repo.
3. Verify keyboard focus (`:focus-visible`), dark mode, `prefers-reduced-motion: reduce`, `prefers-reduced-transparency: reduce`, and target density (`compact` / `comfortable` / `touch`) in a real browser.
