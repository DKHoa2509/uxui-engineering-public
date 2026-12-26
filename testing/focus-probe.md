# Focus probe

A source file does not show where the focus goes, or what lies on it. This probe looks at the element that has the focus while a driver
presses Tab and Shift+Tab: A11Y-002 (the focus can be seen and nothing covers it), A11Y-006 (a layer that stays open behind the focus).

The code is [focus-probe.js](focus-probe.js), which needs [probe-base.js](probe-base.js) loaded first.

## How to run it

1. Render the page in Chromium, Firefox **and** WebKit at the sizes marked for this probe in the
   [test matrix](test-matrix.md#cỡ-màn-của-các-bộ-đo), with enough content to scroll.
2. Load both files with `page.evaluate`:

   ```js
   for (const file of ['probe-base.js', 'focus-probe.js']) {
     await page.evaluate(await readFile(`vendor/rulebook/testing/${file}`, 'utf8'));
   }
   ```

   Not with `addScriptTag`: a page whose Content Security Policy forbids inline script refuses it, and `evaluate` still works.
   Without a driver, paste both files in the console, in this order.
3. Walk both ways. The keys must be real ones, sent by the driver: an event made in the page does not move the focus.

   ```js
   await page.evaluate(() => uxuiFocus.start());
   for (const key of ['Tab', 'Shift+Tab']) {
     for (let presses = 0; presses < 300; presses += 1) {
       await page.keyboard.press(key);
       if (await page.evaluate(k => uxuiFocus.step(k), key)) break;
     }
   }
   const found = await page.evaluate(() => uxuiFocus.result());
   ```

4. Do it again for every layer, on a fresh page: open it, then `start()` and the same walk. The walk begins where the focus is. See that the
   layer is still open at the end.

| List | What it holds | When an entry is fine |
|---|---|---|
| `hidden` | Elements that took the focus while no part of them could be seen, and what lies on them. Usually a bar that stays at the top or the bottom: give the box that scrolls a `scroll-padding` | Never |
| `leftOpen` | Layers that are not modal and stayed open after the focus left them, and the element they cover | The layer covers no control and is meant to stay |

`toReview` is for a person to look at, no violation by itself: `notDrawn` holds elements that took the focus and are not drawn themselves
(fine when something else shows the focus, as with a custom checkbox; not for a skip link), `notReached` holds controls that no press reached.

**WebKit.** Tab in Safari may pass over links; the person turns that on in the settings. Links in `notReached` on WebKit are then `NOT_RUN`,
not a defect: nothing was measured on them.

**Firefox.** After the last element the focus goes to the window of the browser and the page keeps the element: the walk back begins there, so
the second way has one stop less.

`stops` is the number of elements reached each way. `notRun` says what this run could not measure: a way not walked to its end, a frame, an
element that takes no pointer. Such an item is `NOT_RUN`, even with every list empty. An overlay with `pointer-events: none` is not seen.
