# Density probe

A source file does not show how much of the work a window holds, or whether two buttons end up alike. `uxui verify` lists these Rules
as `NOT_RUN` in `browserChecks`; this probe measures them on the rendered page: CMP-007 (one height in a row), CMP-009 (roles and
states of buttons), RSP-012 (room for the open object). It also helps with FND-005 (cut content), NAV-003 (filters), A11Y-006 (stray
tooltips) and ENT-005 (visible rows).

The code is [density-probe.js](density-probe.js), which needs [probe-base.js](probe-base.js) loaded first.

## How to run it

1. Render the page in Chromium, Firefox **and** WebKit at the sizes marked for this probe in the
   [test matrix](test-matrix.md#cỡ-màn-của-các-bộ-đo) and at the window your users have, in light and dark, with real data: the row that
   carries every sign it can have. The sizes with touch need `(pointer: coarse)` to match, as step 1 of the [phone probe](phone-probe.md)
   says; with `coarse: false` they say nothing about a touch screen. Leave the page at its top, wait until nothing moves and keep the
   pointer off the page.
2. Load both files with `page.evaluate`:

   ```js
   for (const file of ['probe-base.js', 'density-probe.js']) {
     await page.evaluate(await readFile(`vendor/rulebook/testing/${file}`, 'utf8'));
   }
   ```

   Not with `addScriptTag`: a page whose Content Security Policy forbids inline script refuses it, and `evaluate` still works.
   Without a driver, paste both files in the console, in this order.

   Then call
   `uxuiDensity.measure('body', { rows: '<row>', main: '<content>', filters: '<filter bar>', roles: { primary: '<selector>', secondary: '<selector>', danger: '<selector>' } })`.
   Every option can be left out; what needs it is then not measured (`null`). `roles.primary` names the primary button of an app that does not
   paint it with `--ds-component-button-primary-bg`; without either, `primary` is `null`. A filter bar that is folded or not in the page is no
   defect. Call it again for each layer: `uxuiDensity.measure('dialog[open]')`.
3. Primary button: `const off = uxuiDensity.look('<button>')` while it is off, fill the form, `const ready = uxuiDensity.look('<button>')`,
   then `uxuiDensity.states(off, ready)`.
4. Tooltips: move the pointer to a control whose press changes the layout, call `uxuiDensity.still()`, press and release **without
   moving**, wait for the delay of the tooltip, then `uxuiDensity.strayTooltips()`. It needs `role="tooltip"`.
   Firefox tells the page nothing until the next event of the pointer: the call then refuses to answer; send a move to the same point, wait
   again and repeat the call.

| List | What it holds | When an entry is fine |
|---|---|---|
| `unevenRows` | Controls of one line side by side with different heights, also a field with its label beside a button | One is larger on purpose, as in a media player |
| `cutContent` | A box or icon that loses part of its top or bottom in a one-line frame | The frame is moving (ticker, opening panel) |
| `sameLook` | Two buttons of different role, or one on and one not, painted alike in one region | The difference is an icon or a word: say so |
| `pushedOut` | Filters straight above the list push its first row out of the first screen: without their height the row would be whole. Filters beside the list, or a banner that pushes it, are not named | The list waits for a first search |
| `states()` | The button off and ready look the same, or off has no shape | Never for the primary button |
| `strayTooltips()` | A tooltip that opened although the pointer did not move, and what it covers | Never |

**Dark run.** `prefersDark` is what the browser asks for, `theme` what the page says of itself, `ground` the colour most of the layer stands on
and `looksDark` whether that colour is dark. A run meant to be dark counts only with `looksDark: true`: with a light ground it is `NOT_RUN`.
Over a picture or a gradient both are `null`: look at the page.

`notRun` says what this run could not measure: a dark run on a light ground, a selector of rows that matches nothing. Such an item is
`NOT_RUN`, even with every list empty.

`numbers` are not defects. `rowsMatched` is the number of rows that `rows` found; when it is 0, `rowsWhole`,
`rowHighest` and `firstRowAt` are `null`. Compare `rowsWhole`, `rowHighest`, `firstRowAt` and `mainShare` (percent of the window height) with the target
of the product. `regions` counts buttons with a ground or an edge, and the primary ones: none is right where people only read or pick,
two or more in one task group need a reason.

`toReview.fieldEdges` is for a person to look at, no violation by itself: fields whose edge and ground both stay under 3:1 against what is
around them (WCAG 1.4.11). An entry is fine when something else shows where to type.

A size, engine, theme or layer that was not run is `NOT_RUN`. The probe changes nothing in the page. What it does not list can still be
wrong: look at the page as well.
