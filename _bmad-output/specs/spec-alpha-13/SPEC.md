---
id: SPEC-alpha-13
status: dang-lam
baseline_revision: bac7f24
risk: medium
---

# Phương án uxui 4.0.0-alpha.13

Một câu: alpha.13 là bản **công cụ nói đúng**. Bớt báo sai, bớt «kiểm chưa hết», nói rõ điều chưa kiểm. Sau đó mới thêm câu chữ vào luật.

Ràng buộc: dùng được cho mọi repo; «never `PASS` by omission»; không Rule mới; không Check mới; không giá trị token nào đổi; test chỉ chạy trên GitHub Actions.

Bằng chứng: ba người kiểm làm độc lập rồi soát chéo ba vòng. Bản thử của PR 2, 1c, 1d đã chạy trên 6 repo thật (chỉ đọc), hơn 270 ca thử và toàn bộ test hiện có trên GitHub Actions. Hai người soát cuối đều kết luận «duyệt nếu sửa»; mọi điều kiện của họ đã nằm trong bản này. Các điều kiện của vòng cuối **chưa** có trong bản thử, nên phải được chứng minh bằng test khi làm. Phần 1a, 1b, 1e đến 1j, 2c xuyên tệp, 2g và PR 3 đến 6 mới được soát trên câu chữ và mã hiện có.

## 1. Việc chủ dự án cần quyết

**Đã quyết (27/12/2026): Q1 đổi sang `PARTIAL` theo đề xuất; bắt đầu làm alpha.13.**

**Q1. Giao diện viết trong tệp mẫu mà uxui chưa đọc được.** Hôm nay những repo này vẫn được `PASS`:

- tệp mẫu phía máy chủ (`.blade.php`, `.twig`, `.liquid`, `.hbs`, `.php` có thẻ HTML…);
- lớp do dấu mẫu sinh ra trong `.html`: `class="btn {{ cls }}"`;
- mẫu viết trong chuỗi (`` html`…` `` của Lit, htm, FAST; khoá `template:` của Angular, Vue);
- thuộc tính ràng buộc của Angular trong `.html` (`[ngClass]`, `[class.x]`, `[style.x]`, `(click)`).

Đề xuất: coi như `.vue`, kết quả thành `PARTIAL`. Chạy thường vẫn exit 0; `--release` từ chối.

Hai điều cần biết trước, không phải câu hỏi:

- **Nâng bản sẽ hiện thêm lỗi thật.** PR 2 đọc lớp viết trong hằng, bảng tra và object. Ba repo thật có thêm 118, 570 và 478 Issue, cùng loại với Issue đang có khi lớp viết thẳng. Repo đang exit 0 nhờ `PARTIAL` có thể thành exit 1, kể cả khi chưa nâng pin, vì Check chạy theo phiên bản CLI. Một số Issue cũ cũng đổi vân tay, vì đổi Rule (bộ ba `data-*` sang `FND-007`) hoặc đổi Check (giá trị trong hằng: từ `raw-literal-sweep` sang `css-design-values`), nên Baseline cũ không khớp chúng. Lối đi: `uxui baseline --rewrite --apply` một lần sau khi nâng.
- **Sàn bắt buộc (`EXC-001`) giữ nguyên.** Hai lối ra đang nói ngược nhau: sổ ngoại lệ có hạn thì bị cấm với luật sàn, Baseline không hạn thì nhận. Alpha.13 chỉ ghi rõ điều này trong tài liệu.

## 2. Các PR

Đợt 1, chạy song song: PR 1 đến PR 4. Đợt 2: PR 5, PR 6. Cuối: PR 7. Nếu phải cắt: 4g, 4h, 5c, 5d trước.

### PR 1. Check không báo nhầm

| Mã | Làm gì | Ca ngược phải còn bắt |
|---|---|---|
| 1a | `html-document` không sập (`INTERNAL_ERROR`, exit 5) khi thuộc tính không có giá trị: `<a href>`, `<label for>`, `<img src>`, `<img srcset>`, hai `<div id>` | hai ID trùng có giá trị |
| 1b | `html-document` chỉ giữ, dưới `A11Y-005`: ID trùng, tham chiếu ID hỏng, neo `#…` hỏng. Hai loại sau chỉ xét khi tệp là trang đủ (có `<html>`) và không có `<base href>`. Neo: bỏ qua `#`, `#top`, `#/…`, `#!…`, `#:~:text=…`; giải mã phần trăm; nhận `<a name>`. ID trong `<template>`, `<ng-template>` không tính. Bỏ hẳn: liên kết ngoài, `/…`, script và CSS trong trang, `on*`, JSON-LD. Đường dẫn tương đối không có tệp: ghi chú `localLinksToReview`; có `<base>` thì không xét. Bộ ba `data-brand/theme/density` và chế độ chưa khai: chỉ xét khi App scope dùng token của khung (có `--ds-` ở bất kỳ tệp nào của App scope), Issue mang `FND-007`, ngoài sàn. Độ nghiêm của hai trang mẫu chuyển sang `tools/browser_smoke.py` | `style="color:#f00"`, `<style>`, `<script>` có màu thô: `raw-literal-sweep` vẫn bắt |
| 1c | HTML có dấu mẫu (Angular, Django, Jinja, Jekyll, Hugo, ERB, Handlebars): luật ở mục 2.1 | `class="{% if on %}text-red-500{% endif %}"` hôm nay lọt, nay là Issue; hai `<div id="main">` thật trong tệp có `{% if %}` ở chỗ khác không được im lặng |
| 1d | **Tailwind và at-rule.** `@plugin`, `@source`, `@reference`, `@custom-variant`, `@variant`, `@slot`, `@custom-selector`, `@font-feature-values`, `@font-palette-values`, `@color-profile`: được đọc; khối có khai báo thì được kiểm. `@screen` (v3) đọc như `@media`. `@source inline(…)` sinh lớp nên `PARTIAL`; `@source not inline(…)` thì không. `@custom-media`: khai ở bất kỳ tệp `.css` nào của App scope thì được thay vào `@media (--x)`; Issue về bề rộng báo một lần ở dòng khai; chưa khai ở đâu thì `PARTIAL`, câu báo nêu tên và cách khai. At-rule có tên lạ: tệp `PARTIAL`, không còn là Issue `FND-001` | `@variant dark { .a { color: #f00 } }`, `@plugin "x" { --a: #f00 }`; `@import url(https://…)` và at-rule sai cú pháp vẫn là Issue. Khối `@variant`, `@plugin` trong tệp `tokenSources` vẫn làm `token-contrast` `PARTIAL`: **không đổi** `tests/test_verify_token_source_unread.py` |
| 1e | `click-non-interactive`: bảng ở mục 3 | mục 3 |
| 1f | (67) `select-appearance`: `appearance: none` ở tệp khác của App scope mà chạm cùng `select` thì hết Issue. Ngược lại, `appearance: none` nằm trong `@media` hẹp hơn không còn được tính cho ngoài `@media` (cũng vậy với `@container`, `@scope`, `@starting-style`; còn `@supports`, `@layer`, `@media screen`, `@media (forced-colors: none)` không coi là hẹp hơn) | tệp khác chỉ có `.btn { appearance: none }` |
| 1g | (68) Nút rỗng có `hidden` tĩnh trên nó hay trên tổ tiên, hoặc nằm trong `<template>`: ghi chú. Cả HTML lẫn JSX | `hidden={x}`, `hidden="until-found"` |
| 1h | (69) Ghi chú tên nút: mục 4 | nhánh rỗng, `{icon}`, component trần vẫn được nêu |
| 1i | `verify` không ghi `.git/index` của repo được kiểm (`--no-optional-locks`) | kết quả `--scope changed` không đổi |
| 1j | `checks/__init__.py`: `__all__` nêu đúng tên đang có | |

1d là lỗi rộng nhất: `globals.css` mặc định của shadcn có `@custom-variant`, nên `verify` ra `FAIL`. Bốn trong sáu repo thật đang dính 38 lỗi oan loại này; bản thử đưa về 0. Một repo khác có 164 tệp CSS `PARTIAL` chỉ vì 16 tên `@custom-media`: thêm một tệp khai 16 dòng là hết `PARTIAL`; bề rộng nào không phải token breakpoint thì thành Issue ở dòng khai.

Kiến thức xuyên tệp đi theo mẫu `verify/derived_tokens.py: definitions()`: tiến trình chính đọc trước, đưa vào `ScanJob`, nên đúng cả với `--scope changed`. Không dùng `CheckDecl.gathers`: cơ chế đó vẫn chạy từng tệp. `ScanJob` **không** nằm trong khoá bộ nhớ đệm. Thứ dùng ở tầng Check (1f, cờ `--ds-`) không sao; thứ làm đổi dữ kiện của adapter (`@custom-media` ở 1d, 2c) phải thêm digest của đầu vào xuyên tệp vào khoá, hoặc quyết ở tầng không đệm như `TailwindSetup.apply`.

Khoá mới của Envelope (`localLinksToReview`, `controlNamesFromData` ở PR 1; hai khoá ở PR 5) (mảng `[{ appScope, count }]`) phải vào `uxui_cli/kernel/verify-envelope.schema.json`, nơi `consistencySignals` đang `additionalProperties: false`. CHANGELOG nhắc ai giữ bản sao schema.

### 2.1. Luật đọc dấu mẫu trong HTML (1c)

1. Dấu được thay bằng ký tự cùng độ dài trước khi phân tích: dòng cột không đổi, dấu có ngoặc kép bên trong không làm vỡ thuộc tính. `snippet` của Issue lấy từ **văn bản gốc**, để vân tay không đổi.
2. Thành khoảng trắng: chỉ dấu rẽ nhánh, dấu lặp, dấu đóng của chúng và chú thích (`if`, `elif`/`elsif`, `else`, `for`, `unless`, `case`/`when`, `with`, `range`, `end…`, `{{#if}}`, `{{#each}}`, `{{else}}`, `{{/…}}`, dạng `{{- … -}}`, `<% … %>`). Lớp ở hai nhánh được đọc.
3. Mọi dấu khác là dấu ghi giá trị, kể cả `{% trans %}`, `{% include %}`, `{% block %}`, `{% cycle %}`, `{{> … }}`, `{{ partial … }}`, `{{ template … }}`, `<?php … ?>`. Trong `class`: `PARTIAL`. Trong nút hay liên kết: có thể là tên, không báo thiếu tên. Trong `id`, `for`, `href`: không xét. Ở vị trí thuộc tính (`<img {{ attrs }}>`): phần tử đó chưa biết.
4. Dấu rẽ nhánh dính liền chữ của một lớp (`text-{% if a %}red{% endif %}-500`) là dấu ghi giá trị.
5. ID trùng trong tệp có lệnh rẽ nhánh (dấu mẫu, `@if`/`@else`/`@switch`, `*ngIf`, `v-if`/`v-else`, `x-if`) là chưa biết: tệp `PARTIAL`, không phải Issue và không bỏ qua. Lệnh nằm trong `<script>`, `<style>`, `<pre>`, `<code>` không tính. Tham chiếu ID và neo không tìm thấy cũng là chưa biết khi tệp có dấu ghi nội dung (`{{ form.email }}`, `{% include %}`).
6. **Không bao giờ đọc ít hơn alpha.12.** Dấu có thẻ bên trong thì để nguyên; dấu mang `class="…"`/`style="…"` thì để nguyên và `PARTIAL`; so thẻ của hai lần đọc, thẻ nào mất vì thay dấu thì giữ cách đọc cũ và `PARTIAL`. Ca: `<div {% > %}<img src="a.png">`, `<p title="{% " %}><img …>`.
7. **Thời gian tuyến tính.** Một lượt, nhớ vị trí dấu đóng và thẻ kế tiếp. Regex `\{%.*?%\}` với nhiều dấu mở không đóng mất tới 17,6 giây cho 40 KB.

### PR 2. Đọc JSX: bớt `PARTIAL`, thấy giá trị bị giấu (65)

Số tệp `PARTIAL` vì biểu thức lớp ở 6 repo thật, đo bằng bản thử: 178 → 107, 185 → 113, 180 → 125, 232 → 201 (còn khoảng 37 nếu khai `@custom-media`), 22 → 6, 0 → 0. Không tệp nào bị `PARTIAL` thêm. Các số này đo **trước** khi siết theo vòng soát cuối (2b, 2e), nên phải đo lại trong PR 2 và ghi số mới vào CHANGELOG. Trong khoảng 5.300 test hiện có, bản thử làm 6 test đổi mốc ở phần này và 5 test ở 1d, đều vì hành vi cố ý đổi.

| Mã | Làm gì | Vì sao không bỏ lọt |
|---|---|---|
| 2a | Đọc hằng cùng tệp, bảng tra cùng tệp, nhánh tĩnh trong `` `a ${on ? "b" : ""}` ``, lời gọi gộp lồng nhau. Lớp đọc từ hằng thuộc về **phần tử dùng nó** (cùng `elementId`), để `class-contrast` ghép được cặp chữ và nền | Là đọc **thêm**. Chỉ nhận `const` khai một lần. Vẫn `PARTIAL`: `let` gán lại, tham số trùng tên; bảng bị sửa, tính theo gốc biểu thức sau khi bóc `.a`, `[i]`, `as`, ngoặc (`TONE.bad = …`, `T.list.push(…)`, `(T as string[]).push(…)`, `Object.assign(T, …)`); bảng bị trao đi (`const ref = T`, `patch(T)`, `return T`), trừ `Object.keys/values/entries/freeze` và hàm gộp. Giới hạn ghi trong tài liệu: bảng `export` bị tệp khác sửa |
| 2b | `className` là tham số của chính component, không bị gán lại: «chuyển tiếp», không `PARTIAL` | Luật đóng ở nơi viết, không liệt kê lối đi. Ở **mọi** tệp JS/TS, kể cả `.ts` không có JSX, khoá lớp dưới mọi dạng (`className`, `"className"`, viết tắt `{ className }`, `*ClassName`, `classNames`, gán `x.className = …`, `x["className"] = …`, giá trị mặc định, `defaultProps`) đọc được thì đọc, không đọc được thì `PARTIAL` tại đó. Trừ khi giá trị là đọc lại lớp sẵn có (`el.className`, `el.getAttribute("class")`). Khoá tính toán trong object đi vào component: `PARTIAL`. Thêm `ClassName`, `classNames` vào `CLASS_MARKERS` (`workers/analyze.py`). Vẫn `PARTIAL`: `props.class`, đổi tên (`{ tone: className }`), hàm thường, prop khác dùng làm lớp, và **`{...rest}`** (còn chở `alt`, `onClick`, tên; chỉ chữa được 19 tệp ở 3 repo, riêng `className` chữa 57) |
| 2c | `s.title` với `s` import từ `*.module.*`: không `PARTIAL` | Chỉ khi tệp đó có trong danh sách tệp đang quét: đường dẫn tương đối so trực tiếp, bí danh giải bằng `verify/import_resolve.py`. Không giải được hay không thấy thì vẫn `PARTIAL` |
| 2d | Thân `cn(...inputs)`: chuyển tiếp | Chỉ khi thân hàm trả về đúng một lời gọi gộp. `clsx(inputs) + " text-red-500"` vẫn `PARTIAL`. Tham số có giá trị mặc định thì đọc giá trị đó |
| 2e | **Phép đối xứng** cho giá trị động ở prop và ở khoá object: chỉ tính ở chỗ mà viết thẳng một số trần hay một tên màu là Issue. Vậy `gap={g}`, `width={w}`, `transform={t}`, `{ gap: x.gap }`, `{ color: x.color }` (sao chép một trường màu) thôi tính. Vẫn tính: `bg={c}`, `fill={c}`, `{ fontSize: n }`, `{ fill: c }`, `{ color: palette[i] }`, `{ color: getTone() }`, và prop nhận cả object style (`sx={x}`, `css={x}`) | Mã hex và chuỗi có đơn vị đã bị bắt ở nơi viết; tên màu và số trần thì chỉ còn thấy ở nơi dùng. `const` chuỗi cùng tệp đọc như viết thẳng. Giá trị ráp thành CSS (`` `${n}px` ``, `n + "px"`, `"#" + h`, `rgb(${r}…)`) luôn tính. Chỗ mang màu lấy đúng `CSS_COLOR_PROPERTIES` và prop màu của `STYLE_PROP_NAMES`. Tên hàm CSS chỉ xét trong chuỗi và template (`Math.max(0, w)` không phải CSS). Object là style khi có ít nhất một khoá chỉ CSS có; nhóm khoá mơ hồ ghi thành danh sách trong `config`, không gồm `fill`, `stroke` |
| 2f | `css.includes(s)`, `css.slice(…)`: tên phương thức của `String` và `Array`, không phải CSS-in-JS | `css({…})`, `` css`…` ``, `css.div({…})` vẫn đọc. Không áp dụng khi gốc là `styled` (`styled.filter`, `styled.map` là thẻ) |
| 2g | Giá trị của API nền tảng, đúng ngữ cảnh. Không xét: `sizes`, `media` khi là thuộc tính của `img`, `source`, `link`, `Image`; `rootMargin`, `scrollMargin` khi đứng cạnh `root`/`rootMargin`/`threshold`. Màu buộc phải viết thô (`theme-color`, `msapplication-TileColor`, `mask-icon`, `theme_color` và `background_color` của manifest, `themeColor` của Next, `initial-value` của `@property`): hết Issue khi **bằng giá trị một token** của App scope | Màu lệch token vẫn là Issue; `const sizes = { sm: "13px" }` vẫn là Issue. `ctx.fillStyle` của canvas vẫn là Issue |

Hai yêu cầu an toàn, vì `verify` đọc cả mã không tin cậy:

- Mỗi giá trị cục bộ chỉ đọc **một lần, kể cả khi không đọc được**. Nếu chỉ nhớ lần thành công, chuỗi `const x2 = c ? x1 : x1` làm thời gian tăng gấp đôi sau mỗi hằng: 18 hằng mất 1,85 giây, 40 hằng là treo. Nhớ cả hai: 3.000 hằng mất 0,1 giây. Giá trị gặp lại khi đang đọc là «không biết».
- Template lồng nhau tính vào `check_code_depth`: quá 100 tầng thì tệp bị từ chối đích danh.

### PR 3. Nói rõ điều chưa kiểm, đầu ra gọn

| Mã | Làm gì |
|---|---|
| 3a | (Q1) Tệp mẫu **có thẻ HTML ngoài khối mã** (`.php`, `.twig`, `.liquid`, `.erb`, `.hbs`, `.ejs`, `.njk`, `.cshtml`, `.razor`, `.phtml`, `.heex`, `.j2`, `.mustache`, `.jsp`, `.ftl`…) → `UNSUPPORTED`. Riêng `.pug`, `.haml`, `.slim` không viết thẻ nên tính theo đuôi. Vì xét nội dung, mẫu sinh mã, `nginx.conf.erb` hay controller PHP không bị kéo vào. Đọc ở bước trước; `ui_selection.py` vẫn là hàm thuần. Ngoài `sourceRoots` thì vào khoảng trống `SCOPE_EXCLUDED`. Repo WordPress thật: 12 trong 236 tệp `.php` |
| 3b | (Q1) Mẫu trong chuỗi: template gắn thẻ tên `html` hoặc `svg`, hoặc khoá `template:` có chuỗi chứa thẻ, bất kể import từ đâu → `PARTIAL`, câu báo nêu đích danh. Thuộc tính ràng buộc của Angular trong `.html` cũng vậy. `innerHTML`, `el.style.x = …` để alpha.14; `README` và `uxui-help` ghi rõ giới hạn |
| 3c | `verify --format summary`: trạng thái, lý do, khoảng trống, số Issue theo Check và theo thư mục, 20 Issue đầu, số tệp `PARTIAL` theo lý do, số ghi chú, số mục bị cắt. MCP `uxui_verify` mặc định trả bản này và có tham số xem từng trang. JSON đầy đủ không đổi. Dựng thử từ 6 repo thật: 2,2–8,9 KB, thay cho 373 KB–4 MB |
| 3d | `--release` khi bị từ chối nêu đúng khoá phải sửa trong `design.config.json` |
| 3e | `init` đặt `sourceRoots` theo chỗ thật có File UI |
| 3f | `browserChecks` thêm `RSP-006`, `RSP-007` |

### PR 4. Bộ đo trên trình duyệt

| Mã | Làm gì |
|---|---|
| 4a | Probe thành tệp `.js` (`testing/phone-probe.js`, `density-probe.js`, `focus-probe.js`), là bản gốc duy nhất; tài liệu `.md` dẫn tới tệp, không chép mã. (70) Dặn nạp bằng `page.evaluate` |
| 4b | (64) Trả nền thật: `prefersDark`, `theme`, `ground`, `looksDark`. Lượt «nền tối» mà nền vẫn sáng là `NOT_RUN` |
| 4c | (71) `drawn()` dùng `checkVisibility()` cùng `clip`/`clip-path`. Không bật `contentVisibilityAuto`, không dặn «chờ hai khung hình» |
| 4d | (79) `rowsMatched`; `rowsWhole`, `rowHighest` là `null` khi bộ chọn không khớp; `rows: null` khi không có thanh |
| 4e | `CONTROLS` thêm vai trò `tab`, `option`, `menuitem*`, `switch`, `checkbox`, `radio`; nền gốc theo `color-scheme` thật thay cho trắng; ghi `roles.primary` vào tài liệu |
| 4f | (53) Hộp thoại có ô nhập: đo ở hai độ trượt, cuộn tới phần tử trong lớp rồi mới kết luận; `resetKeyboard()` trả `visualViewport` về như cũ |
| 4g | (62, 74, 76) `focus-probe`: Tab và Shift+Tab qua trang, báo phần tử nhận focus mà bị che hẳn, và lớp nổi không modal còn mở. Tài liệu ghi: Tab của WebKit có thể bỏ qua liên kết |
| 4h | (77, 78, 82) Ba danh sách cho người xem, không phải vi phạm: `standaloneLinks` (dưới 44px; dưới 24px mới nói tới WCAG 2.5.8), `fieldEdges`, `brokenWords` (từ đứng sau `&shy;` đo từ chữ cái thứ hai, vì Chromium tính cả dấu gạch nối) |
| 4i | (77) Một nguồn cỡ màn ở `testing/test-matrix.md`, thêm 1024×768 cảm ứng, đo số hàng của thanh nút |

### PR 5. `runtime.css` và ghi chú

| Mã | Làm gì |
|---|---|
| 5a | (75) Khi `forced-colors: active`, mục đang chọn (`aria-pressed`, `aria-selected`, `aria-checked`, `aria-current`) có viền trong 3px `Highlight`, thành viền đôi 6px khi `:focus-visible`; bộ chọn trong `:where()`, có `!important`. Đã đo 5 loại, gồm `option` lúc nghỉ và lúc focus, trên 6 bản trình duyệt. Mục đang trỏ bằng `aria-activedescendant` mà chưa chọn là việc của app. `paint()` của density-probe đọc cả `outline` |
| 5b | Luật ép viền ở `forced-colors` thôi áp cho `input` loại checkbox, radio, range, file, color. Nút, ô gõ chữ, `select`, `textarea` giữ nguyên |
| 5c | (74) Ghi chú `stickyWithoutScrollPadding`: App scope có thanh `sticky`/`fixed` bám đầu hoặc đáy mà không chỗ nào có `scroll-padding` (CSS hay lớp `scroll-p*`). Tối đa một lần mỗi App scope, chỉ với `--scope full` |
| 5d | (82) Ghi chú `wordBreakOnRoot`: `overflow-wrap: anywhere` hoặc `word-break: break-all` đặt trên `html`, `body`, `*` |

### PR 6. Câu chữ, skill, tài liệu

- Câu thêm vào Rule đang có: mục 5.
- (73) Bộ sinh skill: đường chỉ xem cho sáu skill sửa mã; mỗi skill một lệnh `context`; skill chỉ đọc không còn dặn chạy `verify`. Năm skill dùng `--scope full` chuyển sang `--format summary` trước.
- (80) `uxui-ai`, `uxui-banner`, `uxui-enterprise`: bước đầu hỏi sản phẩm có thứ đó không; không có thì ghi `N/A` rồi dừng. `uxui-ai` có thì đọc `uxui rules --task ai`.
- (76) `uxui-accessibility`, `uxui-responsive` dẫn tới ba probe; một bảng 55 tiêu chí cho mỗi app, chỉ ghi ngoại lệ theo trang.
- `uxui-help` nói đúng: tệp Vue, Svelte, Astro, MDX là `UNSUPPORTED` nhưng giá trị thô trong đó vẫn bị quét; nêu giới hạn ở 3b, ở mục 3, và «tương phản giữa nền ở component cha với chữ ở nơi gọi không được ghép».
- Một cách viết `NOT_RUN`. Task hint thêm từ khoá (chat, copilot, realtime, keyboard, focus, mobile, select, date…), `RSP-006`, và `FND-008`, `FND-009` cho `--task icon`.
- Ánh xạ `wcag` cho 15 tiêu chí còn thiếu, **chỉ gắn vào Rule `A11Y-*`**: Rule nào có `wcag` cũng thuộc sàn (`rules/floor.py`), nên gắn cho `CNT-002`, `RSP-004`, `NAV-*` sẽ lặng lẽ mở rộng sàn. Phân bổ: `A11Y-005` nhận 1.3.2, 2.4.2, 2.4.4, 3.1.1, 3.1.2; `A11Y-007` nhận 1.3.5, 3.2.2; `A11Y-002` nhận 3.2.1; `A11Y-008` nhận 2.5.4; `A11Y-001` nhận 1.3.3, 1.4.5; `A11Y-010` nhận 2.4.5, 3.2.3, 3.2.4, 3.2.6. Hai test: mỗi tiêu chí có ít nhất một Rule; danh sách sàn trước và sau bằng nhau.
- (72) `docs/upgrade.md`: mục «token đổi giá trị theo con trỏ», kể cả hàng bảng; mục «Issue tăng sau khi nâng»; câu «Check chạy theo phiên bản CLI».
- Sửa tài liệu cũ: ngày ở `RULEBOOK.md`; `frameworkVersion` ở `workflows/workflow-contracts.json` (đưa vào `tools/version-checklist.json`); `governance/threat-model.md` còn ghi chưa có chữ ký, SBOM và adapter JSX; `docs/compatibility.md` còn dẫn bằng chứng CI của alpha.1; `DESIGN.md` dẫn schema v1; `core/responsive.md` ghi `RSP-009`–`011` để dành cho PR #24.

### PR 7. Phát hành

CHANGELOG, VERSION, tổng duyệt `release.yml` trên nhánh, Trust catalog sau cùng.

## 3. `click-non-interactive`: bảng quyết định (1e)

Dùng ba kết quả Check đang có: đạt, chưa biết (tệp `PARTIAL`), Issue. Không cần dữ kiện mới, không cần khoá ghi chú.

**Bảng chỉ xét phần tử mà `a11y_elements.click_access` hôm nay cho là Issue hoặc chưa biết.** Phần tử nó cho là đạt hay không áp dụng thì giữ nguyên, kể cả điều kiện của nó: role thuộc `INTERACTIVE_ROLES` và `tabIndex` ≥ 0.

«Điều khiển tới được» nghĩa là: thẻ gốc, không `disabled`, `aria-disabled="true"`, `tabIndex={-1}`, `hidden`, `aria-hidden`, `inert`, lớp `hidden`; `<a>` phải có `href`.

| Ca | Kết quả |
|---|---|
| Hàm viết tại chỗ, hoặc `const` cùng tệp (khai một lần, không trùng tên tham số), chỉ gọi `stopPropagation`, `preventDefault`, hay `focus`/`select`/`blur` trên `e.target`, `e.currentTarget` hoặc một ref | Đạt |
| Mục con (`option`, `tab`, `menuitem*`, `treeitem`, `gridcell`, `row`, `radio`) trong khung đúng role, cùng tệp; có hàm phím ở khung hoặc ở mục; vào được bằng `tabIndex` hoặc `aria-activedescendant`. `tablist`, `menubar`, `radiogroup` luôn hiện nên cần một `tabIndex` khác -1 | Đạt |
| Như trên, phím và focus nằm ở ô `combobox` có `aria-controls`/`aria-owns` trỏ tới `id` của khung (chỉ `listbox`, `tree`, `grid`) | Đạt; có ô mà không có liên kết đó thì chưa biết |
| Khung cùng tệp thiếu hàm phím, hoặc không vào được | **Issue** |
| Mục con có role, không thấy khung: mục là gốc của cây JSX trả về, hoặc có component trong các tổ tiên | Chưa biết; còn lại **Issue** (`<ul><li role="option">`) |
| Cùng cây JSX (fragment là cùng cây) có điều khiển tới được mang đúng hàm đó ở `onClick`, phím, `onChange` hay `onFocus`; so sau khi bỏ `stopPropagation()`. Với component: chỉ tính prop thao tác (`onClick`, `onPress`, `onSelect`, `on…Change`, `onClose`, `onDismiss`, `onSubmit`) và không tính tên `*Icon`, `*Svg`, `*Logo`, `*Image`, `*Avatar`. Lớp nền `aria-hidden="true"` thì xét cả tệp | Đạt |
| Hàm là điều hướng và liên kết bên trong có đích là **cùng biểu thức** (`navigate(x)` với `<Link to={x}>`) | Đạt |
| Hàm gọi `X.current.click()` với `ref={X}` trên điều khiển gốc trong cây | Đạt |
| Bên trong có `button`, `summary`, checkbox/radio tới được và **không có việc riêng**: phím bấm trên đó nổi bọt lên khung. Có việc riêng khi có `onClick`, `onChange`, `onInput`, `onKey*`, `type="submit"`/`reset` (thiếu `type` trong `<form>` cũng là gửi), `popovertarget`, `command`, hoặc là con của component có `asChild`. Không áp dụng khi hàm của khung so `e.target` với `e.currentTarget` | Đạt |
| `<dialog>` gốc, không `open` tĩnh, có `onCancel` hoặc hàm gọi `.close()` hay so `e.target` với `e.currentTarget` (Esc là lối bàn phím) | Đạt; `<dialog>` khác thì chưa biết |
| Còn lại: thẻ chỉ chứa nút «Xoá» có hàm khác, chỉ chứa `mailto:`, `role="none"`, biểu tượng giả nút, `<label htmlFor>` có hàm riêng | **Issue** |

Bản tham khảo của bảng đã chạy trên 45 ca và 3 ca thật (cả ba thành đạt); nó chưa có các điều kiện siết của vòng soát cuối.

Check chỉ đọc `onClick`; `onMouseDown`, `onPointerUp`… không đọc, vì kéo thả và giữ focus dùng chúng hợp lệ. Tài liệu ghi rõ giới hạn này.

## 4. Ghi chú tên nút (1h)

Đo 372 chỗ ở 4 repo: 163 là `{label}`, `{x.ten}`; 87 có chữ tĩnh; 77 là lời gọi hay biểu thức khác; 45 còn lại là rỗng, component con, `{children}`, `.map`, tên gợi hình. Soát tay 24 chỗ ngẫu nhiên thuộc nhóm bị bỏ: cả 24 đều có chữ.

- Có chữ tĩnh ở mọi nhánh: có tên, không nêu.
- Biến, thuộc tính, lời gọi mà tên không gợi hình: không nêu từng chỗ, chỉ đếm theo App scope ở `controlNamesFromData` (một số).
- Component trần, `{children}`, nhánh rỗng, `&&`, tên gợi hình (`icon`, `svg`, `avatar`, `logo`, `glyph`, `symbol`, `spinner`, `render*`…): nêu từng chỗ như hôm nay.

## 5. Câu thêm vào Rule (không Rule mới)

Ý 53, 59 và 74 thêm chữ vào luật MUST sẵn có (`A11Y-002`, `SEC-005` thuộc sàn). CHANGELOG ghi rõ điều đó.

| Ý | Rule | Mức | Câu |
|---|---|---|---|
| 53 | `RSP-006` | có sẵn | Hộp thoại, tấm trượt có ô nhập cũng vậy: lớp nằm trọn trong `visualViewport` khi bàn phím mở, ô đang gõ thấy được, nút kết thúc tới được bằng cuộn trong lớp |
| 54 | `INT-004` | SHOULD | Lỗi của thao tác vừa làm hiện cạnh điều khiển vừa bấm, trong phần đang thấy. Phần «báo cho công nghệ hỗ trợ» đã là MUST ở `A11Y-007`: dẫn chéo |
| 55 | `CMP-005` | làm rõ câu có sẵn | «Phải tồn tại ở vùng nội dung» gồm cả chế độ thu gọn: thu gọn không ẩn lỗi hay cảnh báo |
| 56 | `CNT-002` | SHOULD | Bước tiếp phải làm được ngay và gọi tên nút đúng như nhãn trên màn |
| 57 | Verify của `FDB-001`, `DSH-001`, `DSH-003` | — | Thêm ca «tài khoản mới, chưa thiết lập» |
| 58 | `FRM-002` | SHOULD | Nút đang chạy dùng `aria-disabled` và chặn trong hàm xử lý, kể cả gửi bằng Enter; `disabled` làm mất focus |
| 59 | `SEC-005` | làm rõ câu có sẵn | Phiên bản gửi đi là phiên bản lúc mở hoặc nạp lại biểu mẫu, không lấy từ dữ liệu tự tải nền |
| 60 | `FRM-003` | nên | Việc đã xong thì tải lại, Back hay mở lại địa chỉ cũ vẫn hiện đã xong, cho đúng người đã làm (`AUT-001`) |
| 61 | `RSP-012` | SHOULD | Back đóng lớp trên cùng trước. `<dialog>`, `popover`, `CloseWatcher` làm sẵn ở nơi có hỗ trợ; nơi khác cần một mục lịch sử (Safari phát hành chưa có `CloseWatcher`) |
| 62 | `A11Y-006` | nên | Focus rời lớp nổi không modal thì đóng lớp, hoặc lớp không che điều khiển kế tiếp |
| 63 | `FDB-001` | nên | Trên màn có việc làm dở, tệp tải hỏng thì thử lại tại chỗ |
| 66 | Verify của `RSP-001` | — | `fieldset` không tự co dưới bề rộng nội dung: đặt `min-inline-size: 0` khi khung hẹp |
| 74 | `A11Y-002` | có sẵn | Thanh dính ở đầu **hay** đáy không được che phần tử đang focus. Cách đã đo đạt ở cả ba engine là `scroll-padding` trên khung cuộn thật; `scroll-margin` không đủ trên WebKit |
| 81 | `RTL-001`, `FDB-001` | có sẵn | Độ mới tính theo từng màn; danh sách sau lỗi tải không được hiện như «trống» |
| 81 | Verify của `NAV-003` | — | Tải lại trang: bộ lọc còn, trừ phần nhạy cảm |
| 82 | `FND-004` | SHOULD | Từ ngắn bị bẻ giữa chừng thì chữa khung quá hẹp; `overflow-wrap: anywhere` chỉ đặt ở chỗ chứa chuỗi dài (email, mã, URL) |

## 6. Không làm, và vì sao

- Danh sách từ cấm chung (56): repo khai ở `projectRules`.
- Check tĩnh cho `disabled={busy}` (58): mẫu quá phổ biến, ghi chú sẽ ngập.
- Đặt lại `fieldset` trong `runtime.css` (66): thắng luật của Tailwind v4; trong `@layer base` thì tuỳ thứ tự lớp của app.
- Dùng lại kết quả `verify` (73): Envelope chưa mang danh tính cây tệp; chạy lại 1,6 giây.
- Ghi chú «token cỡ nút trong `calc()`» (72): 59 chỗ ở một repo, đa số cố ý. Phép đo 1024×768 cảm ứng cùng số hàng của thanh nút bắt được cả hai lỗi góp ý nêu.
- `uxui update` quét CSS của dự án (72); khoá cấu hình số dòng (79); đổi nghĩa `context --task ai` (80); hai trang phát hành (81: `NAV-005` thuộc PR #24).

## 7. Để alpha.14

Hằng import từ tệp khác, `{...rest}` và spread object vào component (phần lớn số `PARTIAL` còn lại); đọc thật tệp mẫu, Lit, `innerHTML`, `el.style`; số trần ở prop của hệ style (`fontSize={13}`), làm cùng lúc với việc tính lại giá trị động ở đúng prop đó; `max-md:h-screen` (0 lần dùng trong 2.688 tệp thật); `field-border`, `select-appearance` đọc `style={{…}}` và lớp Tailwind; xuất token `component.*` cho Tailwind; danh tính cây tệp trong Envelope; hạn giữ của bộ nhớ đệm; `uninstall` nêu đủ tệp giữ lại; kiểm RTL.

## 8. Nghiệm thu

1. Mỗi dòng «ca ngược» ở PR 1 và 2 là một test; bộ ca của ba bên vào `tests/fixtures/`.
2. 14 trang HTML thường, `globals.css` mặc định của shadcn, và mẫu Angular, Django, Jekyll, Hugo, Handlebars (có `{% trans %}`, `{% include %}`, `{% block %}`, `{{ partial }}`, `{{> }}`, `@if`/`@else` trong nút, liên kết và lớp) không còn `FAIL` oan hay `INTERNAL_ERROR`.
3. Bộ mã React mẫu trung lập trong `tests/`: `cn()`, `className` chuyển tiếp, CSS Modules, hằng cùng tệp không `PARTIAL`; `text-red-500` trong hằng ra Issue; tệp `.ts` máy chủ có khoá `class` không `PARTIAL`; 3.000 hằng nối nhau đọc dưới 1 giây; template lồng 120 tầng bị từ chối đích danh; tệp HTML 1 MB dấu mở không đóng đọc dưới 2 giây; sửa tệp khai `@custom-media` mà không sửa tệp dùng thì lượt ấm bằng lượt lạnh.
4. Ba probe chạy ở Chromium, Firefox, WebKit, không báo gì trên hai trang mẫu.
5. `verify --scope full --format summary` dưới 12 KB trên dự án 600 tệp.
6. `verify` không đổi SHA của `.git/index`.
7. Repo đang `PASS` hay `NO_NEW_ISSUES` trên alpha.12 không thành `FAIL`, trừ bốn chỗ bỏ lọt được vá và ghi rõ trong CHANGELOG: 1c (lớp thô giữa hai dấu mẫu), 1d (giá trị thô trong khối `@variant`, `@plugin`), 1f (`appearance` chỉ nằm trong `@media` hẹp), 2b (lớp thô ở khoá `className` của object). Ngoài ra Issue cũ có thể đổi vân tay vì đổi Rule ID hoặc `checkId` (mục 1). Có thể thành `PARTIAL` vì Q1. Tệp đang `PARTIAL` có thể thành `FAIL` vì 2a, 2b.

## 9. Rủi ro

| Rủi ro | Cách chặn |
|---|---|
| PR 2 nới sai làm `PASS` giả | Mỗi điều nới có ca ngược; so Envelope trước và sau trên mã mẫu; mọi trạng thái vẫn do `aggregate_run` quyết |
| Issue tăng sau khi nâng bản | Mục riêng ở CHANGELOG và `docs/upgrade.md`: kiểm bằng bản cũ, nâng, rồi ghi lại Baseline |
| Đọc mã không tin cậy làm treo | Hai yêu cầu an toàn ở PR 2 có test thời gian và độ sâu |
| Câu mới làm `context` vượt hạn 8 KB | Test hạn đã có |
| Đụng PR #24 | Không dùng `NAV-005`, `FND-010`, `RSP-009`–`011`, `FDB-004` |

## 10. Liên quan, chưa gồm

Góp ý đợt 5 (ý 83–86: hộp thoại cao 0 khoá trang, `bg-subtle` trên `bg-surface` ở nền tối chỉ 1,08:1, tiếp ý 72, bàn phím giả phải cuộn tới ô đang gõ) chưa được kiểm trong đợt này. Ý 86 nên xét cùng 4f.
