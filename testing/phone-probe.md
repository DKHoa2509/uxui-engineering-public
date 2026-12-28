# Phone probe

A source file does not show how a phone lays out a page. `uxui verify` lists Rules of this kind as `NOT_RUN` in `browserChecks`; this
probe measures them on the rendered page: A11Y-003 (touch area, input text), A11Y-006 (no hidden modal), RSP-003 (nothing covered), RSP-006 (virtual
keyboard), RSP-007 (rows of the header).

The code is [phone-probe.js](phone-probe.js), which needs [probe-base.js](probe-base.js) loaded first.

## How to run it

1. Render the page in Chromium, Firefox **and** WebKit with a touch screen, so that `(pointer: coarse)` matches. Playwright:
   `hasTouch: true, isMobile: true`. Firefox has no `isMobile`: use `hasTouch: true` and start it with
   `firefoxUserPrefs: { 'ui.primaryPointerCapabilities': 1, 'ui.allPointerCapabilities': 1 }`.
2. Sizes: the rows marked for this probe in the [test matrix](test-matrix.md#cỡ-màn-của-các-bộ-đo).
3. Load both files with `page.evaluate`:

   ```js
   for (const file of ['probe-base.js', 'phone-probe.js']) {
     await page.evaluate(await readFile(`vendor/rulebook/testing/${file}`, 'utf8'));
   }
   ```

   Not with `addScriptTag`: a page whose Content Security Policy forbids inline script refuses it, and `evaluate` still works.
   Without a driver, paste both files in the console, in this order.
4. Call `await uxuiPhone.measure()`, and again with a selector for every layer the page can show: `await uxuiPhone.measure('dialog[open]')`.
   Second argument: the bar whose rows are counted in `rows` (default `'header'`). Third: a selector of bars of buttons, for `bars`:
   `await uxuiPhone.measure('body', 'header', '.toolbar')`. Compare `bars` at 1024×768 with touch and with a mouse: a bar that takes
   a second row on a tablet got larger buttons there and no room for them.
   With a dialog open, also turn the phone: change the window to 844×390 and to 375×400 **without closing it**, and call `measure()` again.
   A modal dialog inside a part that a narrow or low window hides is gone, and still locks the whole page (`hiddenModals`).
5. A screen with a composer pinned to the bottom: focus the field, then `uxuiPhone.keyboard(331, 336)` in a 375×667 window or
   `uxuiPhone.keyboard(402, 358)` in a 390×760 one, then `await uxuiPhone.inKeyboardView(['<title>', '<field>', '<send button>'])`. The
   field in use is brought into view first, as a browser does: by scrolling, then by moving the slide only as far as the field needs.
6. A dialog or a sheet with a field: open it, then `await uxuiPhone.layerInKeyboard('<layer>', 331, '<field>', ['<last button>'])` in a
   375×667 window. It measures at both ends of the slide (the page not moved, and moved by all the keyboard takes): the layer must be
   whole in what is left, and the field and each part must be reached by scrolling **inside the layer**. It puts the keyboard down again.
7. After step 5 call `uxuiPhone.resetKeyboard()`: `visualViewport` tells the values of the browser again.

`small`, `smallText`, `covered`, `hiddenModals`, `overflow` and the lists of steps 5 and 6 must be empty. `rows` and `bars` hold numbers of rows: compare
them with the design; they are `null` when there was no bar to count.

`small` counts the area a finger really hits: a control that looks smaller passes when a part of it, such as an `::after`, takes the
touch 44px across and down.

`notRun` says what this run could not measure, for example `(pointer: coarse)` that does not match. Such an item is `NOT_RUN`, even with
every list empty. So is a size, engine or layer that was not run. The simulated keyboard follows what Safari reports on an iPhone; it does
not replace one run on a real device. `interactive-widget=resizes-content` in the viewport meta helps Android only.

`toReview` is for a person to look at. An entry is no violation by itself:

| List | What it holds | When an entry is fine |
|---|---|---|
| `standaloneLinks` | Links lower or narrower than 44px that stand alone, outside a sentence. Only one under 24px says WCAG 2.5.8 | Dense navigation on a desktop. Under 24px: with the room around it that WCAG 2.5.8 accepts |
| `brokenWords` | Short words that go on in the next line without a hyphen: the frame is too narrow, or `overflow-wrap: anywhere` stands too high | The text is a name or a code that must fit |

Text with `hyphens: auto` and scripts written without spaces are left out of `brokenWords`.
