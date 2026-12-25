# ADR 0003: a selection edge, status icons, a quiet danger button and controls that fit their size

- Status: accepted
- Date: 2026-12-26
- Changes: `requiredPairs` of `tokens/coverage-contract.json`, 116 to 160 pairs; `requiredTokens`, 369 to 380 tokens

## Context

A product team followed the tokens of alpha.11 and reported gaps that were checked against the sources:

- A small control with the documented padding is taller than its token: 38px for 36px, in `compact` 35px for 32px. `min-height` hides it.
- `compact` has no text size between 14px and 18px, so apps computed one.
- `selection.bg` is close to the background around it: at most 2.07:1 and, in the `clarity` preset, 1.06:1 on a dark menu. Apps borrowed the focus ring colour, and selected looked like focused.
- A status icon had no role. `status.*.fg` is almost white in the dark theme and `status.*.border` names another use.
- A destructive button without a fill had no role. The border colour used as text gives 4.42:1 on a dark hover, below 4.5:1.
- Browsers draw `<small>` at 1/1.2 of the text around it: 11.67px in `compact`, below `font.caption`.

## Decision

- Add `space.control-small-padding-y` (4px), `font.title` (16px), `color.selection.border`, `color.status.*.icon` and `component.button.danger-quiet.*`. No existing value changes.
- The token build fails when one line of control text, its padding and its border exceed `control-small`, `control-height` or `control-large`, in any mode or preset, with a fine or a coarse pointer.
- Add 44 pairs at 3:1: the selection edge on 8 backgrounds and each status icon on 9. They are `optional`, like those of ADR 0002: a Token bridge that does not map the new roles is not `PARTIAL` because of them.
- Add no pair for `danger-quiet`: `action.danger.border` on `bg.hover` and `bg.active` would join two roles that bridges already map, and could raise new Issues. A unit test holds them at 3:1.
- `runtime.css` gives a `<small>` without a class a floor of `font.caption`, with no specificity. The rule is in no cascade layer: any unlayered rule of the app wins over it, a rule in `@layer` does not, however specific.

No pair is removed and no minimum is lowered.

## Not chosen

- A lower `control-padding-y`: it is right for the two other sizes and would move every app.
- 3:1 for `selection.bg` itself: a soft ground cannot reach it. An edge, a bar or a check mark carries the state.
- `text.success`, `text.warning` and `text.info`: left for a later decision.

## Consequences

- Each preset is checked with 1,920 pair and mode combinations instead of 1,392.
- An app gets the new names when it updates; nothing it uses changes, except a `<small>` without a class: one below 12px grows to 12px, and a size the app gives it in `@layer` (Tailwind `@layer base`, for example) no longer applies. To keep that size, give the `<small>` a class or move the rule out of the layer.
- A Token bridge that maps the new roles is measured against them.
- The control gate covers one line of text with the 1px control border. Wrapped text, a thicker border and the inner parts of a date input can still be taller.
