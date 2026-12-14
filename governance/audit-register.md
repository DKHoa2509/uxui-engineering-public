# Audit register — 66 findings (v3.0.0-rc.1)

Decision/disposition is not independent closure. IMPLEMENTED = change in this package, evidence only within local scope; PARTIAL = residual work; OPEN = not resolved; DECISION = intentionally scoped. Original audit and response retained in evidence. Paths are source-root-relative; B/V IDs refer to raw test results.

| ID | Audit finding | Disposition | Action / remaining | Evidence |
|---|---|---|---|---|
| AUD-01 | Điểm 5,7/10 có trọng số; chỉ đủ pilot | DECISION | Release gates replace subjective scoring; no enterprise rollout claim. | `RELEASE.md` |
| AUD-02 | Mất playbook triển khai 7 ngày | IMPLEMENTED | Seven-day reference playbook restored, no SLA. | `governance/adoption.md` |
| AUD-03 | Mất công thức lint CI của repo ứng dụng | PARTIAL | Installed CSS/HTML lint and CI templates (JS syntax not checked since 4.0.0-alpha.2); JSX/TS/CSS-in-JS and optional adapters not run. | `tools/lint_consumer.py; V-04/05/18` |
| AUD-04 | Mất bảng 15 anti-patterns | IMPLEMENTED | 15 historical anti-patterns reintroduced with new semantics and added examples. | `governance/anti-patterns.md` |
| AUD-05 | `primitive.color.gray444` là tàn dư, không được dùng | DECISION | Unused role/palette is not automatically wrong; retain historical palette pending consumer inventory. | `tokens/README.md` |
| AUD-06 | 94/97 dòng migration map ghi chung chung | PARTIAL | 110 v2 IDs retained, v2→v3 crosswalk; full 97-entry v1 semantic mapping and migration tests pending. | `references/migration-v2-v3.md` |
| AUD-07 | 55/55 WCAG A/AA được nhắc tới nhưng worksheet gom 14 hàng | IMPLEMENTED | 55 individually listed criteria; actual conformance remains NOT RUN. | `testing/accessibility-checklist.md` |
| AUD-08 | RSP-005 marketing hero đặt trong Core | IMPLEMENTED | Responsive principle stays Core; marketing sizes, media and safe area moved to pattern. | `core/responsive.md; patterns/media-banner.md` |
| AUD-09 | `INT-001`, `FDB-001/002`, `SEC-005` chồng chéo trạng thái | PARTIAL | Canonical references and domain-specific additions; complete overlap review pending. | `core/interaction.md; patterns/feedback-states.md` |
| AUD-10 | `SEC-002`, `CBK-001/004`, `POS-002` lặp validation/idempotency | PARTIAL | Server authority preserved; domain-specific patterns remain; full editorial dedup pending. | `core/security-privacy.md; patterns/commerce-booking.md` |
| AUD-11 | AI profile và AI pattern lặp; ECM/BKG và CBK lặp | PARTIAL | Profiles cross-link patterns; complete editorial consolidation pending. | `profiles/ai-native.md; profiles/ecommerce.md` |
| AUD-12 | `FND-004` SHOULD dùng rem trực tiếp mâu thuẫn WCAG | DECISION | Outcome required; rem default, not claimed as WCAG mandate. | `core/foundations.md; B-TEXT-200` |
| AUD-13 | `FND-007` SHOULD nhưng builder ép theme/density | IMPLEMENTED | Package mode contract distinct from configured consumer modes; complete tuple required. | `DESIGN.md; V-11/16` |
| AUD-14 | `CMP-001` bắt contract 12 mục cho mọi public component | PARTIAL | Tier-aware component contract; adoption on real product not tested. | `core/components.md; DESIGN.md` |
| AUD-15 | `PERF-001/002` SHOULD nên không có budget gate | PARTIAL | Budget reference/config required; actual RUM/lab measurements not run. | `core/performance.md; tools/lint_consumer.py` |
| AUD-16 | Chỉ một MAY trong 110 rules | DECISION | No normative required distribution of levels. | `RULEBOOK.md` |
| AUD-17 | Regex ép mỗi rule một đoạn; 68/110 Verify mơ hồ | PARTIAL | Multiline canonical source and metadata, drift checks; each passWhen needs independent review. | `tools/build_rule_index.py; V-12` |
| AUD-18 | Dark danger active WCAG 7,28:1 nhưng APCA +51,1 Lc | PARTIAL | Reworked danger states; WCAG checked; APCA not executed. | `tokens/themes/dark.json; contrastDetail` |
| AUD-19 | Danger Dark màu pastel và hover/active khó phân biệt | IMPLEMENTED | Dark destructive state red, distinct boundary, states tokenized. | `tokens/themes/dark.json; browser screenshots` |
| AUD-20 | Inline link vs body 2,65:1 Light / 1,73:1 Dark | IMPLEMENTED | Inline link non-color cue guidance and demo; full page accessibility not certified. | `core/accessibility.md; consumer CSS` |
| AUD-21 | Focus ring trùng primary 1:1 và gần danger | PARTIAL | Two-layer focus + forced colors; computed tests, actual device/AT and clipping coverage pending. | `tokens/runtime.css; B-FOCUS` |
| AUD-22 | Dark shadow không có pixel phân biệt được | PARTIAL | Dark rim/elevation, visually inspected synthetic demo; no display/pixel perception study. | `tokens/themes/dark.json; screenshots` |
| AUD-23 | Semantic roles page/surface và secondary/muted trùng màu Light | DECISION | Role aliases may share values; separate where useful. | `tokens/README.md` |
| AUD-24 | Theme/density trên nested scope không hoạt động | IMPLEMENTED | Full tuple aliases, nested reset/sibling/explicit portal fixture. | `tools/build_tokens.py; V-11` |
| AUD-25 | Thiếu color-scheme và motion support trong tokens.css | IMPLEMENTED | Color scheme and separate runtime motion/forced CSS. | `tokens/runtime.css; V-09/10` |
| AUD-26 | Space/size/radius px, text rem gây mất cân đối | PARTIAL | Flexible controls, long text resize approximation; browser text-only zoom and AT pending. | `B-TEXT-200` |
| AUD-27 | Parser từ chối `$deprecated`, `$extensions`, group metadata | PARTIAL | Accept metadata/type inheritance within subset; no full DTCG round-trip. | `tokens/README.md; V-03` |
| AUD-28 | Không nhận color `hex` fallback | IMPLEMENTED | Optional sRGB hex field; sRGB components canonical. | `tools/build_tokens.py; V-03` |
| AUD-29 | Không nhận multi-shadow array | IMPLEMENTED | Layered shadow array supported in CSS subset. | `tools/build_tokens.py; V-03` |
| AUD-30 | 23/120 primitive token chưa dùng | DECISION | Unused primitives not automatically removed; complete product inventory pending. | `tokens/README.md` |
| AUD-31 | `tokens.json` chỉ có base, thiếu mode cho non-CSS consumer | IMPLEMENTED | Resolved all-mode JSON bundle; not official Resolver Module. | `tokens/tokens.bundle.json; V-16` |
| AUD-32 | Thiếu mono/elevated/hover/inverse/ghost/input/chart/AI roles | IMPLEMENTED | Mono/elevation/hover/inverse/ghost/input/chart/AI roles expanded; real component needs remain. | `tokens/semantic.json; tokens/component.json` |
| AUD-33 | 13 vị trí thiếu UTF-8, Windows crash 100% | PARTIAL | Explicit UTF-8, LF and Unicode tests on Linux; Windows/macOS NOT RUN. | `tools/common.py; V-17` |
| AUD-34 | Reduced motion / forced colors smoke là tautology | IMPLEMENTED | Computed motion and forced border regression plus removal mutations. | `V-09/10` |
| AUD-35 | Hard-code RGB, 3 overlay, archive, illustration text | PARTIAL | Dynamic overlay and token values, thin package; illustration generator remains scoped to known diagrams. | `V-14/15/16`; the illustration generator and the `images/` SVGs are withheld from this distribution pending provenance review |
| AUD-36 | Thiếu generator cho `rule-index.json` | IMPLEMENTED | Generated multiline index and drift guard. | `tools/build_rule_index.py; V-12` |
| AUD-37 | SVG validator chỉ chặn `<script>` | IMPLEMENTED | Restricted safe SVG subset and explicit active/external constructs rejection. | `tools/verify.py; V-07` |
| AUD-38 | HTML inline style breakout | IMPLEMENTED | Parsed offline resources, not inline raw boundary; no arbitrary untrusted code execution claim. | `tools/browser_smoke.py; V-08` |
| AUD-39 | Markdown anchor/reference links không được kiểm tra | PARTIAL | Local fragments and explicit full reference links; collapsed/shortcut and full renderer parity not claimed. | `V-06` |
| AUD-40 | CSS lint không bắt hard-code raw px/rem/hex | PARTIAL | tinycss2 AST enforcement; scoped policy, no universal CSS-in-JS or complete AST coverage. | `V-04/05/18` |
| AUD-41 | Xóa 61/62 contrast pairs vẫn PASS | IMPLEMENTED | Independent required pair inventory; removal/threshold tests. | `V-01/02` |
| AUD-42 | CI chạy trùng self-test, thiếu browser/consumer/config | PARTIAL | OS matrix and browser/consumer jobs provided; hosted CI has not run. | `.github/workflows/verify.yml` |
| AUD-43 | Hero CSS hard-code `clamp(...)`, breakpoint và padding | IMPLEMENTED | Tokenized hero dimensions/spacing, media query structural breakpoint. | `consumers/marketing/src/app.css; B-HERO` |
| AUD-44 | Focus trap chỉ tìm button, trigger không còn vẫn focus | IMPLEMENTED | Native dialog mixed focus and opener/fallback tests. | `B-DIALOG; V-20` |
| AUD-45 | Cập nhật cùng status text không được đọc lần hai | PARTIAL | Repeated status text differs per operation; screen reader announcement NOT RUN. | `B-STATUS` |
| AUD-46 | Button `padding-block: 0` gây sát viền khi wrap | IMPLEMENTED | Button padding/min-height, long CTA resize fixture. | `B-TEXT-200` |
| AUD-47 | Hero CTA không border trong forced colors, underline gượng | IMPLEMENTED | CTA forced border and mutation regression; real Windows forced-colors not tested. | `V-10` |
| AUD-48 | Tìm `dong bo` không ra `đồng bộ sản phẩm` | IMPLEMENTED | Accent folding plus special Vietnamese đ, case and whitespace. | `B-SEARCH` |
| AUD-49 | Label sát input, badge wrap, table thiếu scroll cue | PARTIAL | Field gap, table scroll cue, badge behavior refined; real user/task evaluation pending. | `screenshots; consumer CSS` |
| AUD-50 | HTML minified, khó học và maintain | IMPLEMENTED | Readable source HTML and split CSS/JS; no formatter enforcement yet. | `consumers/` |
| AUD-51 | 11 SVG nền trắng, chói trong Dark Mode | DECISION | White diagram canvas retained for docs with frame/context; full dark SVG variants not implemented. | `images/` withheld from this distribution pending provenance review |
| AUD-52 | 24 URL ngoài là thật; nguồn chính xác | PARTIAL | Curated references retained; 28 external links inventoried, not all fetched this run. | `references/SOURCES.md` |
| AUD-53 | Thiếu LICENSE, mặc định All Rights Reserved | IMPLEMENTED | Apache-2.0 chosen by the owner 2026-12-14 (owner authorship statement for the v1.2/v2.0 rule material); `LICENSE`, `NOTICE`, rights notice updated; v1.2 illustrations withheld pending provenance confirmation. | `LICENSE; NOTICE; LICENSE-NOTICE.md` |
| AUD-54 | Thiếu package.json/pyproject.toml/gitignore/editorconfig/PR template | PARTIAL | Package metadata, ignore/editorconfig and PR template; lockfiles/reproducible external dependency tree pending. | `package.json; pyproject.toml; .github/` |
| AUD-55 | Thiếu Cursor/Claude/IDE adapters và config/schema | PARTIAL | Config/schema and agent adapter templates; no IDE integration execution. | `DESIGN.md; adapters/` |
| AUD-56 | Ngôn ngữ Anh–Việt không đồng nhất | PARTIAL | Vietnamese guidance and English API; complete editorial/localization review pending. | `ADR-109` |
| AUD-57 | Gói nặng do archive/screenshot và copy-paste gây drift | IMPLEMENTED | Source/consumer/evidence split, manifest, local install/reinstall. | `V-15; release archives` |
| AUD-58 | Auth/onboarding/account/billing lifecycle | PARTIAL | Auth/account lifecycle guidance; no backend implementation. | `patterns/auth-account.md` |
| AUD-59 | Upload/media pipeline | PARTIAL | Upload/media guidance; no real upload server. | `patterns/upload-media.md` |
| AUD-60 | Notification/activity center | PARTIAL | Notification lifecycle guidance; no live notification service. | `patterns/notifications.md` |
| AUD-61 | Print/PDF/invoice/receipt | PARTIAL | Print/PDF receipt guidance; no physical print or PDF validation. | `patterns/print-documents.md` |
| AUD-62 | Multi-brand/white-label | PARTIAL | Two-brand web implementation and scope tests; no tenant backend. | `patterns/multi-brand.md; V-11/14` |
| AUD-63 | Mapping native iOS/Android/RN/Flutter | PARTIAL | Native guidance and platform caveats; no native adapter. | `patterns/native-mobile.md` |
| AUD-64 | Export Tailwind v3/v4, TS, mobile; publish npm | PARTIAL | CSS and resolved JSON exported; Tailwind/TS/native export, npm publish not implemented. | `tokens/README.md; adapters/` |
| AUD-65 | Chọn v2.1/v3, thực hiện P0 rồi P1/P2 | PARTIAL | Breaking-contract RC with local suites; independent audit/pilot required. | `RELEASE.md; RG-01..10` |
| AUD-66 | Báo cáo nói 5 pattern và 3 năng lực nền nhưng liệt kê 6 mục | DECISION | Scope based on explicitly listed patterns, no speculative missing category. | `ADR-101` |
