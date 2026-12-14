---
title: Audit độc lập bộ Spec, PRD, Kiến trúc & Kế hoạch thi công — uxui-engineering v4 (alpha.2 → beta.1)
created: 2026-12-11
baseline_commit: a1e18fb7eca6fbd9c06e62f2b824a10aba40a145
verdict: NO-GO (cần vá các lỗi Critical/High trước khi commit hợp đồng thi công & mở R1)
inputs:
  - _bmad-output/specs/spec-uxui-engineering/SPEC.md
  - _bmad-output/planning-artifacts/prds/prd-uxui-engineering-2026-12-11/prd.md
  - _bmad-output/planning-artifacts/prds/prd-uxui-engineering-2026-12-11/addendum.md
  - _bmad-output/planning-artifacts/architecture/architecture-uxui-engineering-2026-12-11/ARCHITECTURE-SPINE.md
  - _bmad-output/planning-artifacts/epics.md (13 epic, 121 story)
  - _bmad-output/implementation-artifacts/sprint-status.yaml
  - _bmad-output/planning-artifacts/implementation-readiness.md
  - _bmad-output/planning-artifacts/research/audit-2026-12-11/*.md
  - _bmad-output/planning-artifacts/research/target-repo.md
  - _bmad-output/planning-artifacts/research/tech-verification-2026-12-11.md
  - mã nguồn thật 4.0.0-alpha.1 tại commit a1e18fb (uxui_cli/, tools/, tokens/, core/, governance/, schemas/, workflows/, consumers/, tests/, .github/workflows/, pyproject.toml, AGENTS.md, rule-index.json)
---

# Báo cáo Audit Độc lập — Spec, PRD, Kiến trúc & Kế hoạch (`uxui-engineering` v4)

## 1. Kết luận tổng quan (Verdict)

**Verdict: NO-GO trước khi vá.**

Bộ tài liệu có nền tảng rất tốt: tư duy phân tầng rủi ro (R1 an toàn & PASS thật → R2 chạy trên stack thật → R3 bằng chứng tự sinh → R4 nội dung & token), `sprint-status.yaml` khớp **1:1** với `epics.md` (13 epic, 13 retrospective, 121 story), 58/58 FR có story, và định hướng của **hai thay đổi cuối chưa qua reviewer độc lập** (`NO_NEW_ISSUES` + công nhận Token bridge đã phê duyệt trong `FND-001`) là đúng đắn.

Tuy nhiên, đối chiếu trực tiếp toàn bộ 6 tài liệu với **mã nguồn thật `4.0.0-alpha.1` (`a1e18fb`)** và khảo sát Chuẩn đích phát hiện **54 phát hiện có bằng chứng tận file**, trong đó **14 lỗi CRITICAL** và **20 lỗi HIGH** sẽ chặn trực tiếp quá trình thi công, làm hỏng PR CI, phá bỏ ràng buộc `PASS` nghiêm ngặt vừa thêm, hoặc tạo race condition mất dữ liệu.

| Mức độ | Tổng số | Liên quan 2 thay đổi cuối (`PASS`/Token bridge) | Spine / R1 (Epics 1–4) | R2 (Epics 5–9) | R3–R4 (Epics 10–13) |
|---|---:|---:|---:|---:|---:|
| **CRITICAL** | **14** | 3 (`SPA-01..03`) | 5 (`SPA-04..08`) | 1 (`SPA-09`) | 5 (`SPA-10..14`) |
| **HIGH** | **20** | 2 (`SPA-15..16`) | 9 (`SPA-17..25`) | 4 (`SPA-26..29`) | 5 (`SPA-30..34`) |
| **MEDIUM** | **15** | 0 | 7 (`SPA-35..41`) | 5 (`SPA-42..46`) | 3 (`SPA-47..49`) |
| **LOW** | **5** | 0 | 0 | 2 (`SPA-50..51`) | 3 (`SPA-52..54`) |
| **Tổng** | **54** | **5** | **21** | **12** | **16** |

> [!IMPORTANT]
> Đánh số ID `SPA-01..SPA-54` (*Spec-Plan Audit*) là duy nhất và ổn định để theo dõi qua `bmad-correct-course` và `bmad-create-epics-and-stories`, tương tự chuỗi `RD-01..RD-40` trong `implementation-readiness.md`.

---

## 2. Những điểm đã kiểm chứng là ĐẠT (không cần làm lại)

- **`sprint-status.yaml` ↔ `epics.md` (1:1):** Khớp 100% ở tất cả 13 epic, 13 mục retrospective và 121 story (kể cả các story đã tách `1.2a/b`, `1.6a/b`, `1.9a/b`, `2.1a/b/c`, `2.6a/b/c`, `2.10a/b`, `4.1a/b`, `6.10a/b`, `7.1a/b`), đúng thứ tự, đúng slug.
- **Phủ 58/58 FR & thứ tự phát hành:** R1 → R2 → R3 → R4 nhất quán giữa `SPEC.md`, `prd.md §7`, `ARCHITECTURE-SPINE.md` và `epics.md` (chỉ có 1 tag `FR-18` lạc ở Story 1.9a, xem `SPA-41`).
- **Tính nhất quán tổng thể của chữ `NO_NEW_ISSUES` trong PRD / SPEC / Spine / Story 3.4 / Epics 10–13:** Không còn dòng `PASS` nào đi kèm Baseline, Check bị tắt hay Token bridge chưa phê duyệt ở SPEC, PRD, AD-5, Story 3.4, 7.5, 7.6, 10.3 và 13.9 (`consumers/react-tailwind` dùng token `--ds-*` gốc nên `PASS` hợp lệ).
- **Ranh giới `LOCK_MISSING` vs `UNINITIALIZED`:** Rõ ràng giữa Story 2.8/2.13 (`UNINITIALIZED`, exit 2 cho lệnh ghi) và Story 3.3 (`LOCK_MISSING`, exit 4 cho `verify --release`).
- **Đối chiếu đường dẫn & commit nền:** Commit `a1e18fb7eca6fbd9c06e62f2b824a10aba40a145` và các mốc số liệu nền (127 rule, 359 token, 1.092 contrast check, `tokens.css` 288.109 byte, `rule-index.json` 134.912 byte) khớp mã nguồn thật.

---

## 3. PHÁT HIỆN CRITICAL (`SPA-01` … `SPA-14`)

### Nhóm 1 — Hai thay đổi cuối chưa qua reviewer độc lập (`NO_NEW_ISSUES` & Token bridge trong `FND-001`)

#### `SPA-01` [CRITICAL] `init --apply` tạo sẵn Token bridge rỗng chưa phê duyệt nhưng không định nghĩa «đang dùng» → chặn `PASS` trên mọi repo sạch
- **Phạm vi:** Thay đổi cuối #1 & #2 · Story 7.1a, 7.3, 3.4, 3.6 · AD-5, AD-14 · PRD §3, FR-51.
- **Vị trí:** `epics.md:2279, 2285-2288` (7.1a), `epics.md:2392-2394` (7.3), `epics.md:1367` (3.4), `epics.md:1420` (3.6), `prd.md:108-109, 411`.
- **Bằng chứng:** Story 7.1a:2279 quy định: *"`init --apply` tạo Token bridge rỗng hợp lệ schema, có khoá `$comment` mô tả cách khai, `owner`, `reviewer`, `approvedOn` để trống nên ở trạng thái chưa phê duyệt, là file `seeded`."* Trong khi đó PRD §3:109, AD-5, Story 3.4:1367 và 7.1a:2288 quy định lượt verify dùng Token bridge chưa phê duyệt trả `NO_NEW_ISSUES` (`TOKEN_BRIDGE_UNAPPROVED`, `--release` exit 1), còn Story 7.3:2392-2394 đánh `NOT_RUN` (`TOKEN_ROLE_UNMAPPED` → `PARTIAL`) cho vai trò bắt buộc chưa ánh xạ. **Không tài liệu nào định nghĩa điều kiện «Token bridge đang dùng»** (file tồn tại, `paths.tokenBridge` được khai, `mappings` khác rỗng, hay `bridgedTokenUsageCount > 0`?).
- **Tác động:** Một Consumer repo mới dùng 100% `--ds-*` sau khi `init --apply` sẽ có sẵn file Token bridge rỗng chưa duyệt → không bao giờ đạt `PASS` trừ khi xoá tay file hoặc bịa chữ ký duyệt 2 người.
- **Cách vá (AD-14, PRD §3/FR-51, Story 7.1a, 7.3):** Định nghĩa tường minh: Token bridge ở trạng thái **không kích hoạt** khi `mappings` gốc rỗng và mọi `scopes[i].mappings` đều rỗng (không phát `TOKEN_BRIDGE_UNAPPROVED`, không chạy kiểm contrast/vai trò trên bridge). Chỉ kích hoạt kiểm phê duyệt và phủ vai trò khi có ≥ 1 ánh xạ.
- **Sở hữu sửa:** `bmad-correct-course` (AD-14/PRD) + `bmad-create-epics-and-stories` (7.1a, 7.3).

#### `SPA-02` [CRITICAL] Story 6.9 bỏ `reviewer`/`mitigation` và cho miễn `A11Y-005` → tạo cửa hậu tự duyệt để lấy `PASS`, phá `EXC-002` và `tier: strict` (`V-13`)
- **Phạm vi:** Thay đổi cuối #1 (`PASS` nghiêm ngặt) · Story 6.9, 7.5 · PRD FR-25, §6.
- **Vị trí:** `epics.md:2183-2195` (6.9), `epics.md:2466-2469` (7.5) vs `tools/lint_consumer.py:48-52, 170`, `tools/mutation_tests.py:138-144` (`V-13`), `governance/exceptions.md:11-15` (`EXC-002 — MUST`), `governance/rule-metadata.json` (`A11Y-005` ánh xạ WCAG `1.1.1, 1.3.1, 2.4.6, 2.5.3, 4.1.2`).
- **Bằng chứng:**
  1. Alpha.1 (`lint_consumer.py:48-52`) và `EXC-002` (MUST) bắt buộc ngoại lệ có `reviewer != owner`, `mitigation`, chỉ cho `FND-001`, và cấm miễn nghĩa vụ luật/WCAG.
  2. Story 6.9:2183,2193 thu gọn schema còn `{ruleId, checkId, glob, reason, owner, expires}` — **mất `reviewer` (`owner != reviewer`) và `mitigation`** — và dòng 2186 cho khai ngoại lệ trên **`A11Y-005`** (Rule WCAG 2.2 AA MUST).
  3. Kết hợp với Story 7.5:2469 («ngoại lệ còn hạn không phải khoảng miễn… không có mục trong `conformanceGaps`»), một dev bất kỳ có thể tự ghi `glob: "**/*"` cho `FND-001` hoặc `A11Y-005` với `expires: "2099-12-31"` và nhận **`PASS` (exit 0 kể cả `--release`)**, làm vô hiệu hoàn toàn mục tiêu bảo vệ chữ `PASS`.
  4. Từ `tier` không xuất hiện lần nào trong toàn bộ `epics.md`; cổng `tier: "strict"` (`lint_consumer.py:170`, case `V-13` trong `mutation_tests.py:143`: strict tier từ chối `PASS` khi có ngoại lệ) bị bỏ sót, sẽ làm gãy PR gate Story 1.4.
- **Cách vá (Story 6.9, 7.5, PRD FR-25):** Khôi phục bắt buộc `id`, `reviewer` (`owner != reviewer`), `mitigation` trong schema ngoại lệ; cấm khai ngoại lệ cho mọi Rule có `wcag` khác rỗng (`A11Y-*`) hoặc bảo mật (`SEC-*`); bảo toàn hành vi `tier: strict` không cho `PASS` khi có ngoại lệ (giữ `V-13` xanh).
- **Sở hữu sửa:** `bmad-create-epics-and-stories` (6.9, 7.5) + cập nhật FR-25 nếu cần.

#### `SPA-03` [CRITICAL] Mô hình dữ liệu Token bridge (`consumerVar → 1 vai trò`), tên vai trò sai, 54 vai trò contrast và nghịch lý CSS `:root` làm tắc cả Chuẩn đích lẫn đường về `PASS`
- **Phạm vi:** Thay đổi cuối #2 (Token bridge) · Story 7.1a, 7.2, 7.3, 7.5, 7.6 · AD-14 · PRD FR-51, FR-57.
- **Vị trí:** `epics.md:2276, 2290-2293` (7.1a), `epics.md:2341-2345` (7.2), `epics.md:2374, 2392-2394` (7.3), `epics.md:2461-2463` (7.5) vs `tokens/contrast-pairs.json`, `tokens/semantic.json`, `tools/lint_consumer.py:78-92`, `target-repo.md §2.4`.
- **Bằng chứng (3 lỗi liên hoàn xác minh trực tiếp trên mã thật):**
  1. **Không thể ánh xạ 1-1:** `tokens/contrast-pairs.json` có **91 cặp** dùng **54 vai trò `semantic.*` riêng biệt** (`semantic.color.ai.accent`, `semantic.color.ai.surface`, `semantic.color.action.ghost.*`, `semantic.color.bg.inverse`, `semantic.color.focus-outer`, `semantic.color.input.readonly-bg`, `semantic.color.selection.*`…). Chuẩn đích chỉ có ~20–30 biến semantic kiểu shadcn (`--primary`, `--background`, `--foreground`, `--destructive`…). Story 7.1a:2276 dùng `mappings` theo chiều `consumerVar → 1 vai trò duy nhất` nên về toán học 1 biến consumer không thể phủ nhiều vai trò Framework → mãi mãi dính `TOKEN_ROLE_UNMAPPED` (`NOT_RUN` → `PARTIAL`), đường về `PASS` ở Story 7.5:2461-2463 là bất khả thi trên mọi repo shadcn.
  2. **Tên vai trò sai/không tồn tại trong AC:** Story 7.1a:2276 bỏ tiền tố `semantic.` (`color.action.primary.bg` thay vì `semantic.color.action.primary.bg`, và `color.blue.700` thay vì `primitive.*`). Story 7.3:2374 dùng `color.text.default` và `color.bg.default` — **cả hai đều không tồn tại** trong `tokens/semantic.json` lẫn `tokens/contrast-pairs.json` (tên thật là `semantic.color.text.primary`, `semantic.color.bg.page`, `semantic.color.bg.surface`).
  3. **Nghịch lý file định nghĩa token nằm trong `sourceRoots`:** Ở Chuẩn đích, `packages/pkg-ui/src/styles/index.css` và `apps/app-01/src/index.css` nằm trong `sourceRoots` và khai `:root { --primary-700: 221 83% 33%; --primary: var(--primary-700); --radius: 0.5rem; }`. Story 7.2 cần `custom_property` từ các file này, nhưng `lint_consumer.py:80-92` và Story 7.1a:2292 báo lỗi `FND-001` trên chính các khai báo định nghĩa biến (raw value + `var(--primary-700)`). Không có cơ chế phân biệt file định nghĩa token với file UI tiêu thụ token.
- **Cách vá (AD-14, Story 7.1a, 7.2, 7.3):**
  - Cho phép `mappings` dạng `consumerVar → role | role[]` (hoặc khoá `role → consumerVar` kèm `extraApprovedVars`), đồng thời định nghĩa tập «vai trò bắt buộc» theo Profile thay vì mặc định toàn bộ 54 vai trò.
  - Sửa toàn bộ ví dụ vai trò sang tên chuẩn `semantic.*` / `component.*` lấy từ `tokens/semantic.json` và `tokens/contrast-pairs.json`.
  - Thêm `tokenSources` (danh sách đường dẫn/glob file CSS khai token) vào schema Token bridge để vừa trích `custom_property` (Story 7.2) vừa miễn báo lỗi `FND-001` cho khai báo định nghĩa primitive/semantic bên trong các file nguồn token đó.
- **Sở hữu sửa:** `bmad-correct-course` (AD-14) + `bmad-create-epics-and-stories` (7.1a, 7.2, 7.3).

---

### Nhóm 2 — Kiến trúc Spine & R1 (Epics 1–4)

#### `SPA-04` [CRITICAL] AD-6 & Story 2.6a đặt «phục hồi Journal dở» TRƯỚC «lấy khoá» → race phá dữ liệu + tự mâu thuẫn + dry-run ghi đĩa
- **Phạm vi:** R1 · Spine AD-6 · Story 2.6a, 2.2 · FR-3, FR-5, NFR-3.
- **Vị trí:** `ARCHITECTURE-SPINE.md:112, 313-316` (AD-6 & sơ đồ luồng), `epics.md:891-892` (2.6a) vs `uxui_cli/lifecycle.py:665-666, 817-818, 909-910, 978-979`.
- **Bằng chứng:** Cả AD-6 và Story 2.6a:891 ghi chuỗi: `phục hồi Journal dở → ảnh chụp → kế hoạch → lấy khoá → chụp lại và so dấu vân tay → …`, ngay trước câu `trước khi giữ khoá, lệnh không ghi byte nào trong Consumer repo` (dòng 892). Trong alpha.1, `recover_incomplete_transaction(root)` chạy **bên trong** `with project_lock(root):`.
- **Tác động (3 hậu quả chí mạng):**
  1. Tự mâu thuẫn trực tiếp với test kiểm 0 byte (mtime/size/inode) trước bước lấy khoá ở chính Story 2.6a:892.
  2. **Race phá dữ liệu (phá ngược `LC-03`):** Tiến trình B khởi chạy trong khi tiến trình A đang giữ khoá và đã ghi `.uxui/transactions/active.json` sẽ tưởng A bị crash rồi chạy phục hồi, lùi/xoá `vendor/rulebook` và preimage đang sống của A.
  3. **`--dry-run` ghi đĩa (phá NFR-3 & Story 2.2:779):** AD-6 nói `Dry-run là chuỗi này dừng sau bước kế hoạch`, tức nằm *sau* bước phục hồi Journal.
- **Cách vá:** Đưa `phục hồi Journal dở` vào **ngay sau `lấy khoá`** (chỉ chạy trong `--apply`). Trước khi lấy khoá (và ở `--dry-run`), chỉ đọc kiểm `active.json` ở chế độ read-only và báo `INCOMPLETE_TRANSACTION` mà không ghi đĩa.
- **Sở hữu sửa:** `bmad-correct-course` (AD-6 + Mermaid flowchart) + `bmad-create-epics-and-stories` (2.6a).

#### `SPA-05` [CRITICAL] Thứ tự tách package bất khả thi: Story 1.2b & 1.7 cần `tokens` và `rules` nhưng tới Story 3.1 mới tách
- **Phạm vi:** R1 · Epics 1 & 3 · Story 1.2a, 1.2b, 1.7, 3.1 · AD-1, AD-3, FR-19.
- **Vị trí:** `epics.md:332-335` (1.2a), `epics.md:352-355` (1.2b), `epics.md:531-536` (1.7), `epics.md:1229-1256` (3.1); `ARCHITECTURE-SPINE.md:65-67`; `tools/verify.py:9-12, 91, 107-116`.
- **Bằng chứng:** Story 1.2a cấm mọi package trong `uxui_cli/` import `tools/`. Story 1.2b dời `package()` của `tools/verify.py` vào `uxui_cli/release/` (bỏ subprocess `tools/verify.py`), và Story 1.7 chạy `uxui verify --package --json` từ wheel sạch (không có `tools/`). Nhưng `tools/verify.py:10-12` gọi trực tiếp:
  - `build_tokens.{get_base, overlays, combinations, build_outputs, catalog, TD}` (`tools/build_tokens.py`),
  - `build_rule_index.index` (`tools/build_rule_index.py`),
  - `lint_consumer.HTML` (`tools/lint_consumer.py`, dùng tại `check_link` dòng 91),
  - `common.{load, read, files, inside, check_manifest}` (`tools/common.py`).
  Tất cả các file này hiện được lên lịch dời vào `uxui_cli/{tokens,rules,verify}` ở tận **Epic 3, Story 3.1**.
- **Cách vá:** Kéo việc tách `uxui_cli/tokens` (`build_tokens.py` + contrast) và `uxui_cli/rules` (`build_rule_index.py`) cùng helper trích ID HTML lên Epic 1 trước Story 1.2b (khớp cạnh `release --> tokens, rules` của AD-1). Giữ Story 3.1 cho phần consumer verifier (`lint_consumer.py` + `verifier.py`).
- **Sở hữu sửa:** `bmad-create-epics-and-stories` (1.2b, 3.1) + cập nhật `sprint-status.yaml` nếu tách thêm story.

#### `SPA-06` [CRITICAL] Deadlock kiến trúc giữa AD-1, AD-21, AD-22 và Story 3.8: `verify` không được phép đọc Journal
- **Phạm vi:** R1 · Spine AD-1, AD-21, AD-22 · Story 3.1, 3.3, 3.8.
- **Vị trí:** `ARCHITECTURE-SPINE.md:56-58, 76, 82` (AD-1), `ARCHITECTURE-SPINE.md:202` (AD-21), `ARCHITECTURE-SPINE.md:208, 213` (AD-22), `epics.md:1240` (3.1), `epics.md:1474-1476` (3.8).
- **Bằng chứng:** AD-21 và Story 3.8 bắt `uxui verify` phát hiện Journal chưa `COMMITTED` dưới `.uxui/transactions/` và trả `BLOCKED` (`INCOMPLETE_TRANSACTION`, exit 4). AD-22 giao quyền đọc/ghi Journal độc quyền cho `lifecycle`. Nhưng AD-1 cấm cả `verify` lẫn `frameworkdata` import `lifecycle` hoặc `lifecycle.inspect` (dòng 82 chỉ cho `mcp` và `context`). Không thể cài Story 3.8 mà không làm fail test AST của Story 1.2a hoặc vi phạm AD-22/AD-23.
- **Cách vá:** Thêm cạnh chỉ đọc `verify --> lifecycle.inspect` trong AD-1 (và allowlist AST ở Story 1.2a/3.1), **hoặc** chuyển hàm chỉ đọc `is_transaction_incomplete()` sang `frameworkdata` cạnh Lock và cập nhật bảng AD-22.
- **Sở hữu sửa:** `bmad-correct-course` (AD-1 hoặc AD-22) + `bmad-create-epics-and-stories` (1.2a, 3.1, 3.8).

#### `SPA-07` [CRITICAL] Job `audit-regression-proof` (Story 1.1) xung đột không thể chạy với các test `LC-01..04`, `LC-07`, `LC-08`, `TP-03`
- **Phạm vi:** R1 · Story 1.1, 1.8, 2.4, 2.5, 2.6a, 2.9, 2.10a, 2.10b, 2.11 · FR-39.
- **Vị trí:** `epics.md:291-296` (1.1), `epics.md:565-591` (1.8), `epics.md:1109-1112` (2.10b), `epics.md:1134-1137` (2.11); `uxui_cli/main.py:107-117, 162-165`.
- **Bằng chứng:** Story 1.1 yêu cầu `audit-regression-proof` cài `a1e18fb` vào venv riêng, chạy mọi test `closed` trong sổ hồi quy, cấm import module ngoài `uxui_cli.main`, bắt gọi CLI qua `sys.executable`, và fail job nếu có bất kỳ lỗi thu thập/setup nào (`error`). Có 4 chỗ gãy cứng:
  1. **`LC-08` (Story 2.11:1134-1137):** Đòi «test vá hàm băm» (`sha256_file`) để tráo ZIP sau khi băm — không làm được qua subprocess khi cấm import nội bộ (và tên module cũng đổi giữa `a1e18fb` và hậu-2.1c).
  2. **`LC-01..04`, `LC-07` vs Story 2.10b:** Các test dùng ZIP giả không có trong Trust catalog; sau Story 2.10b phải truyền `--allow-untrusted-runtime`, nhưng cờ này không có ở `a1e18fb` (`main.py:107-117` → argparse exit 2 lỗi setup).
  3. **Fixture `two_releases` (Story 1.8:588-590):** Sửa `uxui_cli/kernel/` và chạy generator của Story 1.5 — cả hai không tồn tại ở `a1e18fb` → lỗi setup.
  4. **`TP-03`/`MV-06` (Story 1.8:565-568):** Gọi `uxui release build --allow-dirty` — cờ không có ở `a1e18fb` (`main.py:162-165`), fail vì argparse chứ không tái hiện lỗi đóng gói `.env`.
- **Cách vá:** (a) Cho `TP-03` chạy `uxui release build` không cờ trên cây có `.env` (trên `a1e18fb` exit 0 và lọt `.env`; trên mã mới exit 4 `WORKTREE_DIRTY`), tách test `--allow-dirty` ra ngoài nhóm chứng minh baseline; (b) cung cấp helper dựng ZIP test tự chứa (không phụ thuộc `kernel`/generator mới) + seam tiêm Trust catalog riêng cho test; (c) với `LC-08`, ghi rõ ngoại lệ cho phép fault-injection/import nội bộ trong Story 1.1.
- **Sở hữu sửa:** `bmad-create-epics-and-stories` (1.1, 1.8, 2.10b, 2.11).

#### `SPA-08` [CRITICAL] Quy tắc dòng đánh dấu file sinh (Story 1.3) phá `SKILL.md`, DTCG `tokens.json` và schema manifest Host
- **Phạm vi:** R1 · Story 1.3 · AD-15 · FR-38.
- **Vị trí:** `epics.md:377-379` (1.3) vs `tools/validate_skills.py:36`, `uxui_cli/mcp_server.py:46`, `tools/build_tokens.py:12, 24-25, 140`, `tools/build_adapters.py:33-160`, `docs/v4-verification-report.md:26`.
- **Bằng chứng:** Story 1.3 bắt buộc *mọi* file sinh của 5 generator mang dòng đánh dấu ở **dòng 1** (văn bản) và khoá gốc **`$generatedBy`** (JSON). Thực tế:
  1. **`SKILL.md`:** YAML frontmatter (`---\n`) **bắt buộc ở dòng 1** (`validate_skills.py:36`, `mcp_server.py:46`, chuẩn Agent Skills / Claude / Codex / Gemini). Thêm comment ở dòng 1 làm hỏng toàn bộ hệ Skill.
  2. **`tokens/tokens.json`:** DTCG 2025.10 cấm khoá bắt đầu bằng `$` ngoài bộ chuẩn (`$description`, `$extensions`, `$deprecated`, `$type` — `build_tokens.py:12, 24-25`).
  3. **Manifest Host (`plugin.json`, `marketplace.json`, `gemini-extension.json`):** Schema ngoài từ chối khoá lạ (`docs/v4-verification-report.md:26` đã phải gỡ `runtimeApiRange` khỏi `plugin.json` để qua `claude plugin validate`).
- **Cách vá:** Quy định đánh dấu theo định dạng: comment HTML *sau* dấu `---` đóng (hoặc `metadata.generatedBy` trong frontmatter) cho `SKILL.md`; `$extensions` cho DTCG JSON; miễn đánh dấu nội bộ cho manifest Host theo schema bên ngoài (drift đã có `git diff --exit-code` bảo vệ).
- **Sở hữu sửa:** `bmad-create-epics-and-stories` (1.3).

---

### Nhóm 3 — R2 (Epics 5–9)

#### `SPA-09` [CRITICAL] Đụng kiểu khoá `adapters` trong `design.config.json` v2 (`string[]` ở alpha.1 & 5.1/5.3 vs nested `object` ở AD-9 & 6.4/6.7)
- **Phạm vi:** R2 · Spine AD-9 · Story 5.1, 5.3, 6.4, 6.7 · NFR-5.
- **Vị trí:** `schemas/design.config.v2.schema.json:18, 60-64`, `ARCHITECTURE-SPINE.md:130` (AD-9), `epics.md:1663, 1667, 1674` (5.1), `epics.md:1738` (5.3), `epics.md:2040` (6.4), `epics.md:2139` (6.7).
- **Bằng chứng:** `schemas/design.config.v2.schema.json:60-64` khai `"adapters": {"type": "array", "items": {"type": "string"}}` (bắt buộc, ví dụ `["css-html"]`). Story 5.1:1674 và 5.3:1738 tiếp tục dùng `adapters` làm mảng tên adapter (cả ở gốc lẫn `scopes[i]`), nhưng AD-9:130, Story 5.1:1663, Story 6.4:2040 (`adapters.jsx.classMergeFunctions`) và Story 6.7:2139 (`adapters.tailwind.configPath`) dùng `adapters` làm object lồng nhau. Không thể giữ `schemaVersion: 2` tương thích ngược (NFR-5) khi cùng một khoá vừa là mảng vừa là object.
- **Cách vá:** Giữ `adapters: string[]` cho danh sách adapter bật (gốc & `scopes[i]`), đổi khoá cấu hình chi tiết adapter thành `adapterConfig.<adapterId>` (hoặc `verify.adapters.<adapterId>`). Đồng thời nới `required` của `rulebookVersion`, `performanceBudgetRef`, `supportMatrixRef`, `exceptionRegisterRef` trong schema v2 để tương thích AD-9.
- **Sở hữu sửa:** `bmad-correct-course` (AD-9) + `bmad-create-epics-and-stories` (5.1, 6.4, 6.7).

---

### Nhóm 4 — R4 (Epics 12–13)

#### `SPA-10` [CRITICAL] Story 13.1 & 13.2 tự mâu thuẫn với `tokens/tokens.css` alpha.1, nested scope reset (`V-11`) và `lint_consumer.py`
- **Phạm vi:** R4 · Story 13.1, 13.2 · FR-46 · `CT-07`, `CT-09`.
- **Vị trí:** `epics.md:3772-3788` (13.1), `epics.md:3799-3815` (13.2) vs `tokens/tokens.css:2, 363-4334, 4695-4696`, `tools/browser_smoke.py:45-52, 73`, `tools/mutation_tests.py:108-110`, `tools/lint_consumer.py:122, 150`.
- **Bằng chứng:**
  1. Ở alpha.1 `tokens/tokens.css`, 12 khối biến mode dùng selector ghép 3 trục `[data-brand="..."][data-theme="..."][data-density="..."]`; dòng 4696 `[data-theme="dark"]` chỉ đặt `color-scheme: dark`, **0 biến `--ds-*`** → phần tử gốc chỉ có `data-theme="dark"` cho ra **màu sáng**.
  2. Story 13.1:3777-3779 bắt giá trị tính toán cho phần tử chỉ có `data-theme="dark"` phải khớp fixture alpha.1 (tức màu sáng). Nếu 13.1 đổi sang selector từng trục (`[data-theme="dark"]`, nhẹ hơn ~90%) → 13.1 tự fail AC của chính mình. Nếu 13.1 giữ selector ghép 3 trục → Story 13.2:3799-3801 (so `data-theme="system"` + `prefers-color-scheme: dark` với `data-theme="dark"` đơn lẻ) bị vô nghĩa hoặc phải phá fixture 13.1.
  3. Bỏ khai báo giá trị mặc định phá nested scope reset `V-11` (`browser_smoke.py:46-50` đặt `probe-reset` `default/light/touch` bên trong `probe-dark` `emerald/dark/compact`), và `mutation_tests.py:109` tìm cứng selector ghép 3 trục.
  4. `lint_consumer.py:122, 150` từ chối `data-theme` đơn lẻ thiếu `data-brand`/`data-density` và từ chối `data-theme="system"` nếu chưa khai trong `modes.themes`.
- **Cách vá:** Chốt ở Story 13.1 dùng **selector từng trục kèm khối reset tối giản** (`[data-brand="default"]`, `[data-theme="light"]`, `[data-density="comfortable"]` chỉ phát các biến bị trục đó đổi: 11+63+9 ≈ 166 khai báo, vẫn giảm ~85% so với 288 KB và giữ trọn `V-11`); bỏ câu so `data-theme="dark"` đơn lẻ với alpha.1, thay bằng test khẳng định `[data-theme="dark"]` ra giá trị `default/dark/comfortable`; cập nhật `V-11` và HTML mode validator ở Story 13.2.
- **Sở hữu sửa:** `bmad-create-epics-and-stories` (13.1, 13.2).

#### `SPA-11` [CRITICAL] Trần giảm 30% (`≤ 94.438` byte) cho `rule-index.json` ở Story 12.2 là bất khả thi về mặt toán học
- **Phạm vi:** R4 · Story 12.2 · PRD FR-45 (`prd.md:691`) · `CT-04`.
- **Vị trí:** `epics.md:3451-3464` (12.2), `ARCHITECTURE-SPINE.md:245`, `rule-index.json` (134.912 byte), `tools/build_rule_index.py:43`.
- **Bằng chứng (đo trực tiếp trên `rule-index.json` alpha.1 với `indent=2, sort_keys=True` theo Spine):**
  - Mốc nền: `134.912` byte → trần giảm 30%: **`≤ 94.438` byte** (phải cắt ≥ 40.474 byte).
  - Ngay cả khi **xoá trắng cả `passWhen` lẫn `evidence` thành `""`** trên đủ 127 Rule: file vẫn nặng **`96.318` byte** — vượt trần **1.880 byte** trước khi viết bất kỳ chữ nào cho `passWhen`, `evidence` và trước khi thêm mảng `checks` của Story 12.1.
  - Cận dưới thực tế (xoá hẳn `evidence`, `passWhen` ~60 ký tự, `checks: []`, `indent=2`): **`103.684` byte** (chỉ giảm 23,1%). Giữ `evidence` ~40 ký tự + `passWhen` ~60 ký tự: **`111.558` byte** (chỉ giảm 17,3%).
- **Cách vá:** Chọn 1 trong 2: (1) xuất chỉ mục cho agent dạng JSON nén gọn (miễn `indent=2`, đưa `evidence` mặc định lên cấp gốc, giảm xuống ~84 KB); **hoặc** (2) điều chỉnh `[ASSUMPTION: 30%]` trong PRD FR-45 & Story 12.2 xuống `≥ 15%` (`≤ 114.675` byte).
- **Sở hữu sửa:** `bmad-correct-course` (PRD FR-45) + `bmad-create-epics-and-stories` (12.2).

#### `SPA-12` [CRITICAL] Story 12.13 (`≥ 25%` Rule có Check đứng tên) ngắt kết nối khỏi Story 12.3 & PRD §7.3, ép ~32 Check tĩnh mới vào 1 story
- **Phạm vi:** R4 · Story 12.1, 12.3, 12.7–12.10, 12.13 · PRD FR-45, §7.3 · `CT-03`, `E2E-05`.
- **Vị trí:** `epics.md:3416-3435` (12.1), `epics.md:3473-3499` (12.3), `epics.md:3728-3758` (12.13), `prd.md:687-689, 789`, `content-tokens.md:74-76, 429-432`.
- **Bằng chứng:**
  1. Tổng số Rule tại Story 12.13: 127 (alpha.1) + ≥ 16 (4 nhóm mới ở 12.7–12.10) = **≥ 143 Rule** → 25% đòi **≥ 36 Rule** có Check đứng tên.
  2. Đến hết Epic 7, `uxui_cli/verify` chỉ có Check phủ **3–4 Rule** (`FND-001`, `A11Y-005`, `A11Y-001`, tuỳ chọn `A11Y-002`).
  3. Audit `CT-03`/`CT-U5` đạt 25–30% nhờ cộng cả `axe-core` + `browser_smoke.py` `B-*` (Story 12.3). Nhưng Story 12.3 đặt mapping browser trong `tools/` ngoài `uxui_cli`, còn Story 12.1 và 12.13 chỉ đếm registry Check tĩnh trong `uxui_cli/verify/`.
  4. Khoảng 80+/143 Rule là quy trình/nghiệp vụ/backend/hành vi, và PRD §7.3:789 đã hoãn mở rộng HTML adapter tĩnh (`lang`, `<title>`, nhãn form, thứ tự heading). Việc viết ~32 Check tĩnh mới (kèm case dương/âm/golden facts) trong 1 story duy nhất là quá cỡ và có nguy cơ ép mapping hình thức.
- **Cách vá:** Gắn trường `layer: "static" | "package" | "browser"` trong manifest Check (vẫn giữ mã browser ngoài `uxui_cli`, truyền manifest dữ liệu vào `tools/build_rule_index.py`) để tính minh bạch cả Check trình duyệt của 12.3 vào chỉ số 25%; **hoặc** liệt kê danh sách Rule tĩnh khả thi và tách Story 12.13 thành 2–3 story (và rà lại PRD §7.3).
- **Sở hữu sửa:** `bmad-create-epics-and-stories` (12.1, 12.3, 12.13).

#### `SPA-13` [CRITICAL] Story 13.6 & 13.7 so parity giá trị với alpha.1 (`a1e18fb`) sau khi Story 12.4 & 13.5 cố tình đổi giá trị token
- **Phạm vi:** R4 · Story 12.4, 12.9, 13.1, 13.5, 13.6, 13.7.
- **Vị trí:** `epics.md:3509-3521` (12.4), `epics.md:3651-3653` (12.9), `epics.md:3777-3779` (13.1), `epics.md:3877-3880` (13.5), `epics.md:3914-3916` (13.6), `epics.md:3934` (13.7).
- **Bằng chứng:** Story 12.4 (đổi độ sáng màu chart), 12.9 (có thể đổi line-height tiếng Việt) và đặc biệt **Story 13.5** (*bắt buộc* đổi `semantic.color.focus.ring` và `component.focus.ring` khác `action.primary.bg`) đều chạy **trước** Story 13.6 và 13.7. Thế nhưng Story 13.6:3916 đòi mọi token khớp `tokens/tokens.bundle.json` của **alpha.1**, và Story 13.7:3934 đòi mọi biến CSS khớp fixture của Story 13.1 (lấy từ **alpha.1 `a1e18fb`**) → cả hai story chắc chắn FAIL.
- **Cách vá:** Chụp fixture parity từ commit **ngay trước story** (13.1 chụp sau Epic 12; 13.6 chụp trước 13.6; 13.7 chụp trước 13.7), không so cứng với `a1e18fb`.
- **Sở hữu sửa:** `bmad-create-epics-and-stories` (13.1, 13.6, 13.7).

#### `SPA-14` [CRITICAL] `tools/lint_consumer.py:163-167` chạy `node --check <file consumer>` (vi phạm AD-2) không có story nào gỡ bỏ khi dời mã
- **Phạm vi:** R1/R2 · Spine AD-2 · Story 3.1, 3.2, 6.1, 6.3 · FR-10.
- **Vị trí:** `tools/lint_consumer.py:163-167`, `ARCHITECTURE-SPINE.md:88` (AD-2), `epics.md:1229-1293` (3.1, 3.2), `epics.md:1927-2025` (6.1, 6.3).
- **Bằng chứng:** AD-2 cấm tuyệt đối khởi chạy tiến trình con nào ngoài `git` và lệnh hỏi phiên bản Host của `doctor`, và cấm trỏ tới file trong Consumer repo. Tuy nhiên, `tools/lint_consumer.py:164-167` hiện gọi `subprocess.run([node, '--check', str(f)])` trên mọi file `.js`/`.mjs` trong `sourceRoots` (kể cả `consumers/enterprise/src/app.js`!) và phát `ruleId: 'JS-SYNTAX'`. Grep toàn bộ `epics.md` không có dòng nào nhắc gỡ `node --check` hay xử lý `.js`/`.mjs` trong giai đoạn chuyển tiếp R1 (trước khi `tree-sitter` ở Story 6.3 tiếp nhận).
- **Cách vá:** Ở Story 3.1/3.2 (R1), bỏ hẳn lời gọi `node --check` để tuân thủ AD-2 tuyệt đối (ghi rõ `.js`/`.mjs` được kiểm cú pháp tĩnh bằng `tree-sitter` từ Story 6.3, không gọi Node lúc chạy) và cập nhật `test_v4_suite.py` / Reference consumer nếu đang dựa vào `JS-SYNTAX`.
- **Sở hữu sửa:** `bmad-create-epics-and-stories` (3.1 hoặc 3.2, 6.3).

---

## 4. PHÁT HIỆN HIGH (`SPA-15` … `SPA-34`)

### Nhóm 1 — Hai thay đổi cuối (`NO_NEW_ISSUES` & Token bridge)

#### `SPA-15` [HIGH] Hợp đồng `conformanceGaps`, đăng ký Reason code và hành vi theo Scope còn hở / mâu thuẫn
- **Vị trí:** `epics.md:1344, 1366-1367` (3.4), `epics.md:1420` (3.6), `epics.md:1808` (5.5), `epics.md:2260` (6.10b), `epics.md:2288` (7.1a), `epics.md:2444-2465` (7.5), `prd.md:108-117`.
- **Bằng chứng:**
  1. **Lệch schema `conformanceGaps`:** Story 3.6:1420 khai `{code, count}`, còn Story 7.1a:2288 bắt `TOKEN_BRIDGE_UNAPPROVED` có kèm lý do (`trùng người, thiếu trường`) mà không khai trường `detail`/`reason` hay giá trị `count`.
  2. **Thiếu trong enum `kernel`:** Story 3.4:1344 không liệt kê `BASELINE_NOT_EMPTY`, `CHECKS_DISABLED`, `TOKEN_BRIDGE_UNAPPROVED` vào danh sách mã thêm vào enum `kernel`; cũng chưa định nghĩa thứ tự chọn `reasonCode` khi nhiều khoảng miễn đồng thời xuất hiện.
  3. **Mập mờ `--scope changed` & `--app-scope`:** Chưa chốt nếu `--scope changed` sửa 1 file sạch trên repo có 500 mục Baseline (hoặc `--app-scope web` sạch còn `admin` có Baseline) thì trả `PASS` hay `NO_NEW_ISSUES`, và `count` đếm theo scope hay toàn repo.
  4. **Có mặt khi `FAIL`/`PARTIAL`:** PRD §3:117 viết «Envelope của lượt `NO_NEW_ISSUES` liệt kê… `conformanceGaps`», nhưng Story 6.10b:2260 và 7.6:2500 đòi `conformanceGaps` xuất hiện ngay cả khi trạng thái gộp là `FAIL` hoặc `PARTIAL` (lưu ý: khi đồng thời `PARTIAL` + `NO_NEW_ISSUES` với `--release`, `PARTIAL` thắng → exit 3 thay vì 1).
- **Cách vá:** Chốt mục `conformanceGaps` dạng `{code, count, detail?}` luôn xuất ở mọi lượt verify; đăng ký 3 mã vào enum `kernel` với thứ tự ưu tiên rõ; chốt `--scope changed` trên repo còn Baseline vẫn trả `NO_NEW_ISSUES` (khớp UJ-2, `prd.md:47`).

#### `SPA-16` [HIGH] Story 7.1b cập nhật chưa đủ nguồn & xung đột tiếng Việt/Anh với Story 8.7
- **Vị trí:** `epics.md:2305-2331` (7.1b) vs `epics.md:2719-2730` (8.7); `governance/rule-metadata.json:786`, `AGENTS.md:8, 10`, `tools/build_skills.py:86` (`skills/uxui-build/SKILL.md:26`), `skills/uxui-verify/SKILL.md:3`.
- **Bằng chứng:**
  1. `governance/rule-metadata.json:786` (`FND-001.passWhen`, đi vào `rule-index.json`) vẫn ghi `"No undeclared raw design literal, primitive usage or unknown token in supported CSS adapter"` (không nhắc Token bridge đã phê duyệt).
  2. `AGENTS.md` mục 6 (dòng 10) chưa thêm `NO_NEW_ISSUES`/`PARTIAL`; `tools/build_skills.py:86` (`uxui-build`) vẫn yêu cầu cứng `--ds-semantic-*`/`--ds-component-*`; `uxui-verify` vẫn chỉ liệt kê `PASS, FAIL, NOT_RUN, N/A`.
  3. `AGENTS.md` hiện 100% tiếng Việt; Story 7.1b sửa `AGENTS.md`, ngay sau đó Story 8.7:2727-2729 chạy test cấm ký tự tiếng Việt có dấu trong `AGENTS.md` và `DESIGN.md` đi vào Runtime (NFR-7) — trong khi không có AC nào nêu việc dịch `AGENTS.md`/`DESIGN.md`, và Story 8.7:2719 mô tả Managed block «ba mục» bỏ quên điều khoản Token bridge của 7.1b. (Lỗi từ vựng: 7.1b:2321 viết «Projection sinh từ nguồn Managed block» — đúng phải là «Managed block».)
- **Cách vá:** Bổ sung `rule-metadata.json`, `AGENTS.md` mục 6, nguồn `uxui-build`/`uxui-verify` vào Story 7.1b (hoặc phối hợp rõ với 8.2/8.7); sửa chữ «Projection» ở 7.1b:2321; thêm AC dịch `AGENTS.md`/`DESIGN.md` và giữ câu Token bridge trong Story 8.7.

---

### Nhóm 2 — R1 (Epics 1–4)

#### `SPA-17` [HIGH] Story 1.4 ép toàn bộ 52 case `tools/mutation_tests.py` làm PR gate, nhưng Stories 2.12, 3.1, 3.2, 3.4 phá trực tiếp bộ này
- **Vị trí:** `epics.md:418-421` (1.4), `:1184-1186` (2.12), `:1244, 1249` (3.1), `:1276-1278` (3.2), `:1349-1352` (3.4); `tools/mutation_tests.py:21, 35-37, 80, 126, 132, 164-171`, `tools/run_suite.py:22`.
- **Bằng chứng:** 5 điểm gãy chưa có AC cập nhật harness: (1) `V-13 version` (`:132`) đòi `rulebookVersion: '0.0.0'` fail — trái Story 2.12/AD-9 bỏ qua `rulebookVersion`; (2) `V-18 unsupported` (`:169`) thêm `src/test.ts` vào `enterprise` và đòi exit ≠ 0 — trái PRD §3 (`.ts` không phải File UI) và Story 3.4 (`PARTIAL` exit 0); (3) `V-05` (`:80`) & `V-12` (`:126`) chạy `p/tools/verify.py --mode package` trên bản copy `dist` — bị gỡ ở 3.1/3.2; (4) `consumer_run` (`:36`) & `run_suite.py:22` chạy `vendor/rulebook/tools/verify.py` — bị xoá ở 3.2; (5) `token_copy()` (`:21`) vá biến toàn cục `bt.TD = vf.TD = td` — gãy khi dời sang `uxui_cli/tokens` ở 3.1.
- **Cách vá:** Thêm AC cập nhật tương ứng `tools/mutation_tests.py` và `tools/run_suite.py` ngay trong các story 2.12, 3.1, 3.2 và 3.4.

#### `SPA-18` [HIGH] Ba vi phạm AD-1 còn sót ở Stories 2.1c (`lifecycle` → `context`, `release`), 3.1 (`verify` → `context`), 4.2 (`mcp` → `config`)
- **Vị trí:** `ARCHITECTURE-SPINE.md:41-76`, `epics.md:738-744` (2.1c), `:1240` (3.1), `:1532` (4.1b), `:1571` (4.2); `uxui_cli/lifecycle.py:48, 297, 533, 994-1136`, `uxui_cli/verifier.py:25, 63`.
- **Bằng chứng:**
  1. Story 2.1c xoá `lifecycle.py` khỏi allowlist AST và đòi `lifecycle` chỉ import `hosts`, `config`, `frameworkdata`, `kernel`. Nhưng `lifecycle.py` hiện import `context.{detect_stack, find_repo_root}` (`:48`, `init` gọi `detect_stack` đến 5.3 mới chuyển sang `cli`), gọi `release_builder.populate_distribution` (`:297`), và chứa `project_status`/`project_doctor` (đến 4.1a mới dời sang `context`).
  2. Story 3.1 đòi `verify` không import `context`, nhưng `verifier.py:25, 63` gọi `find_repo_root` từ `context` và chưa story nào chuyển `find_repo_root` sang `kernel`.
  3. Story 4.2 đòi `mcp` đọc `mcp.maxLineBytes` từ cấu hình (`config`), nhưng AD-1 cấm `mcp → config` (và giới hạn dòng áp *trước* khi parse JSON-RPC nên ở chế độ nhiều repo không có 1 file `design.config.json` duy nhất để đọc).
- **Cách vá:** Chuyển `find_repo_root` vào `kernel` ở 1.2a; chuyển staging `init` sang `frameworkdata` ở 1.6b; bàn giao `detect_stack` qua `cli` ở 2.1c (hoặc giữ allowlist tạm có hạn tới 4.1a/5.3); đặt `maxLineBytes` là cờ CLI/hằng của `mcp` (mặc định 4 MiB).

#### `SPA-19` [HIGH] Mâu thuẫn phạm vi sổ hồi quy audit (Story 1.1 chốt cứng 36 ID vs Stories 2.6c, 3.2, 3.6, 4.2, 4.4 thêm ID medium/low/DOC)
- **Vị trí:** `epics.md:282, 289` (1.1) vs `:953` (2.6c: `LC-19`), `:1274` (3.2: `DOC-03`), `:1432` (3.6: `MV-20`), `:1574` (4.2: `MV-18`), `:1626, 1641` (4.4: `MV-08, MV-16, MV-17`).
- **Bằng chứng:** Story 1.1:282 yêu cầu sổ khớp 1-1 đúng 36 ID critical/high và dòng 289 làm CI fail nếu có tên test mang ID không có trong sổ. Các story sau lại thêm test cho ID medium/low/`DOC-03` vào sổ.
- **Cách vá:** Đổi luật Story 1.1: 36 ID critical/high là tập tối thiểu bắt buộc (và là cổng của `beta.1`), cho phép ghi thêm mục medium/low/`DOC-*` vào sổ.

#### `SPA-20` [HIGH] Mâu thuẫn mô hình Reason code & trạng thái với alpha.1 (`INCOMPLETE_TRANSACTION`, `PIN_MISMATCH`, `INVALID_SCOPE`, `MISSING_CONFIG`)
- **Vị trí:** `ARCHITECTURE-SPINE.md:106, 202`, `epics.md:324-326` (1.2a), `:1006` (2.8), `:1346-1347` (3.4); `uxui_cli/lifecycle.py:1051-1104`, `uxui_cli/main.py:219-221, 327-335`, `uxui_cli/verifier.py:69-74, 108-111`, `tests/test_v4_suite.py:336`.
- **Bằng chứng:**
  1. Story 2.8:1006 khẳng định sai rằng alpha.1 `status --json` trả exit 4 / `INCOMPLETE_TRANSACTION` khi Journal bị cắt cụt. Thực tế ở alpha.1, `INCOMPLETE_TRANSACTION` chỉ là finding của `doctor` (`lifecycle.py:1098`), còn `project_status()` trả **exit 0** với `"incompleteTransaction": True` (được test khẳng định tại `test_v4_suite.py:336`).
  2. AD-5 & Story 1.2a đòi mỗi Reason code có đúng 1 trạng thái, nhưng ở alpha.1 `main.py:328` mọi `UxuiError` (gồm cả exit 4 `PIN_MISMATCH`) trả `status: "ERROR"`, trong khi `verify` trả `status: "BLOCKED"` cho `PIN_MISMATCH`.
  3. AD-5:106 ghi alpha.1 dùng `status: "ERROR"` cho exit 2, nhưng `verifier.py:69, 108` thực tế trả `status: "FAIL"` (exit 2) cho `INVALID_SCOPE` và `MISSING_CONFIG`.
- **Cách vá:** Giữ `status --json` exit 0 với `incompleteTransaction: true` + `journalCorrupt: true` (hoặc ghi rõ breaking change và cập nhật `test_v4_suite.py:336`); chuẩn hoá mã exit 4 về `BLOCKED` thống nhất tại `main.py:328` và cho phép `doctor` tái dùng mã từ enum chính.

#### `SPA-21` [HIGH] Story 1.5 đóng dấu phiên bản & quét toàn repo tự làm fail chính mình, trái `TP-05`, FR-58 và Story 10.7 / 2.10b
- **Vị trí:** `epics.md:444-449` (1.5), `:1116` (2.10b), `:3179-3181` (10.7); `tests-ci-packaging.md:130` (`TP-05`); `governance/audit-register.md:1`, `README.md:3, 74-85`, `docs/SPEC.md`, `docs/PLAN.md`, `tests/test_v4_suite.py:65-67`, `.github/workflows/release.yml:7`.
- **Bằng chứng:**
  1. Story 1.5:444 đóng dấu `VERSION` v4 lên `governance/audit-register.md`, trái trực tiếp `TP-05` & FR-58 (sổ v3 chưa đối chiếu cho tới R3 FR-41) và xung đột với Story 10.7:3181 (dòng 1 giữ chữ `v3`, bị chính scanner của Story 1.5 bắt lỗi!).
  2. Scanner toàn repo của Story 1.5:446-448 chỉ miễn schema v1, fixture v1 và `CHANGELOG.md` → lập tức FAIL trên `docs/SPEC.md`, `docs/PLAN.md` (giữ lịch sử theo PRD §0), `README.md`, `tests/`, `.github/workflows/release.yml`, và **`trust-catalog.json`** của Story 2.10b (lưu vĩnh viễn chuỗi `4.0.0-alpha.1`).
- **Cách vá:** Gỡ `governance/audit-register.md` khỏi danh sách đóng dấu ở Story 1.5; miễn rõ tài liệu lịch sử (`docs/SPEC.md`, `docs/PLAN.md`, `governance/audit-register.md`, `archive/`), `tests/`, `trust-catalog.json` và trường `deprecatedUntil` (Story 11.4) trong scanner.

#### `SPA-22` [HIGH] AC đối chiếu 1-1 giữa 8 tool MCP và lệnh CLI (Stories 4.1b, 4.3) sai thực tế mã `uxui_cli/main.py`
- **Vị trí:** `epics.md:1537` (4.1b), `:1606` (4.3); `uxui_cli/main.py:49-174`, `uxui_cli/mcp_server.py:87-178`.
- **Bằng chứng:** Story 4.3:1606 bắt test khẳng định `inputSchema`, kiểu yêu cầu dịch vụ và cờ CLI khớp tên/kiểu/enum/mặc định cho cả 8 tool. Thực tế `uxui_tokens` và `uxui_skill_read` **không có lệnh CLI tương ứng** ở alpha.1 lẫn R1 (`main.py` không có `uxui tokens`; `uxui skills` chỉ có `list`). Ngoài ra tên cờ CLI (`--id`, `--project`, `--package`) khác tên trường MCP (`ruleId`, `projectPath`, `packageMode`).
- **Cách vá:** Giới hạn test parity CLI cho 6 tool có lệnh CLI (hoặc bổ sung `uxui tokens` / `uxui skills read`), kiểm qua ánh xạ chuẩn từ kiểu yêu cầu (`camelCase` ↔ `--kebab-case`, loại trừ cờ transport như `--json`).

#### `SPA-23` [HIGH] R1 Stories 3.4 & 3.5 ngầm ôm phạm vi R2 (`FR-21` / `E2E-01`, `E2E-02`), mâu thuẫn PRD §7.2 và Story 6.2
- **Vị trí:** `epics.md:1349-1352` (3.4), `:1388-1391` (3.5), `:1418-1420` (3.6) vs `:1960-1992` (6.2); `prd.md:347-354, 781-782`; `tools/lint_consumer.py:135, 168`.
- **Bằng chứng:** PRD §7.2 giao `E2E-01` (báo `UNSUPPORTED` theo từng file thay vì dừng cả lượt) và `E2E-02` (bỏ `require(count_css and count_html)`) cho R2 (Story 6.2). Nhưng Story 3.4 (R1) dùng fixture chỉ có 1 `.css` + 1 `.tsx` (không `.html`) và đòi `PARTIAL` exit 0, còn Story 3.5 (R1) chạy `--scope staged` với 1 `.css` duy nhất và đòi `PASS` — cả hai đều đòi giải quyết `E2E-01` và `E2E-02` ngay từ R1.
- **Cách vá:** Chốt ranh giới R1/R2 nhất quán: kéo tách `UNSUPPORTED` theo file & gỡ `count_css and count_html` về Story 3.4/3.5 (thu gọn 6.2 về `unsupportedRatioMax` + điều phối theo facts, cập nhật PRD §7.2), hoặc đổi fixture của 3.4/3.5.

#### `SPA-24` [HIGH] Story 2.10b nạp Trust catalog từ `dist/` bị gitignore / commit cũ (`c073ff29`) & thiếu đường test đa phiên bản
- **Vị trí:** `epics.md:1109-1122` (2.10b), `:1320-1322` (3.3); `.gitignore:7`, `dist/v4.0.0-alpha.1/release-manifest.json:47`, `tests/test_v4_suite.py:62-68, 128, 260-269`.
- **Bằng chứng:** Repo không có tag `v4.0.0-alpha.1`; thư mục `dist/` bị gitignore; file cục bộ `dist/v4.0.0-alpha.1/release-manifest.json:47` build từ commit cũ `c073ff29` (không phải `a1e18fb`) với danh sách file khác. Ngoài ra, sau khi bật kiểm Trust catalog ở 2.10b, test `update` sang bản giả `alpha.2`/`5.0.0` rồi chạy `verify PASS` sẽ bị chặn bởi `UNTRUSTED_RUNTIME` (Story 3.3).
- **Cách vá:** Chốt nguồn digest seed của `4.0.0-alpha.1` là cây consumer dựng từ commit `a1e18fb`; định nghĩa seam tiêm Trust catalog chỉ dùng cho test trong `frameworkdata`.

#### `SPA-25` [HIGH] Story 5.5 đặt `projectRules` trước mọi Rule của Framework, mâu thuẫn `EXC-001` (MUST) và `uxui_cli/context.py:254-260`
- **Vị trí:** `epics.md:1799-1802` (5.5), `prd.md:455-458, 755` vs `governance/exceptions.md:5-7` (`EXC-001 — MUST`), `uxui_cli/context.py:254-260`.
- **Bằng chứng:** `EXC-001` (MUST) chốt thứ bậc: `1. Luật / Bảo mật / Accessibility bắt buộc > 2. Core MUST > 3. Profile/Pattern MUST > 4. Luật dự án cục bộ > 5. SHOULD/MAY`. Story 5.5:1801 đặt `projectRules` lên trước **mọi** Rule của Framework mà không giữ sàn pháp lý/bảo mật/WCAG và không sửa `EXC-001` trong rulebook.
- **Cách vá:** Chốt thứ bậc rõ trong Story 5.5 và cập nhật `EXC-001`: `1. Luật, bảo mật & sàn WCAG bắt buộc > 2. Luật dự án (projectRules) > 3. Rule Framework` (xung đột với Core MUST báo owner quyết định).

---

### Nhóm 3 — R2 (Epics 5–9)

#### `SPA-26` [HIGH] Phụ thuộc tiến & mâu thuẫn trực tiếp giữa Epic 6 (6.7, 6.10b) và Epic 7 (7.1a, 7.2, 7.4, 7.5)
- **Vị trí:** `epics.md:2119-2122` (6.7), `epics.md:2255, 2260` (6.10b), `epics.md:2290-2292` (7.1a).
- **Bằng chứng:**
  1. **Phụ thuộc tiến ở 6.10b:** Đòi ghi `conformanceGaps` (Baseline, `TOKEN_BRIDGE_UNAPPROVED`), `bridgedTokenUsageCount` và nêu «Token bridge thử nghiệm chưa phê duyệt» trong khi Token bridge (7.1a), đếm bridge (7.2) và Baseline (7.4–7.5) đều nằm ở Epic 7.
  2. **Mâu thuẫn 6.7 vs 7.1a:** Story 6.7:2122 khẳng định `bg-primary` (`hsl(var(--primary) / <alpha-value>)`) không sinh Issue mà *không* có Token bridge; sau đó Story 7.1a:2291-2292 biến mọi `var(--unmapped)` thành lỗi `FND-001` → làm fail test của Story 6.7.
- **Cách vá:** Gỡ các chỉ số Baseline/Token bridge khỏi 6.10b (chỉ giữ ở Story 7.6); ở 6.7 chỉ khẳng định không sinh lỗi *màu thô* (raw color literal) và cập nhật fixture 6.7 kèm Token bridge ở Story 7.1a.

#### `SPA-27` [HIGH] Story 8.10 vi phạm sơ đồ AD-1 (`hosts` và `tools` không được import `cli` hoặc `lifecycle`)
- **Vị trí:** `epics.md:2813-2821, 2832-2834` (8.10), `epics.md:2519, 2524, 2535` (8.1), `ARCHITECTURE-SPINE.md:41-82`.
- **Bằng chứng:** Story 8.1 chuyển logic `validate_skills` vào `uxui_cli/hosts` (chỉ được import `rules`, `frameworkdata`, `kernel`) và `tools/validate_skills.py` là vỏ mỏng (`tools` không có cạnh tới `cli` hay `lifecycle`). Nhưng Story 8.10 đòi validator kiểm lệnh/cờ từ bộ phân tích tham số của `cli` và đối chiếu cây sau `init --apply` (`lifecycle`) → bị test AST Story 1.2a chặn.
- **Cách vá:** Giữ `hosts.validate_skills(skills, *, cli_spec, expected_consumer_paths)` thuần nhận tham số từ bên ngoài; gọi từ pytest hoặc từ `cli` (tầng được phép import `hosts`, `lifecycle` và chính mình).

#### `SPA-28` [HIGH] Story 6.6 (R2) phá ngay cả 2 Reference consumer (`47.99rem`), và Story 8.5 (R2) xoá `tokens.bundle.json` phá `browser_smoke.py` & `mutation_tests.py`
- **Vị trí:** `epics.md:2097-2103` (6.6), `epics.md:2654-2660` (8.5); `consumers/enterprise/src/app.css:68`, `consumers/marketing/src/app.css:44`, `tokens/primitive.json:54-60`, `tools/browser_smoke.py:56`, `tools/mutation_tests.py:44`, `uxui_cli/mcp_server.py:79`.
- **Bằng chứng:**
  1. **Story 6.6:** Cả hai Reference consumer đều đang chứa `@media (max-width: 47.99rem)` — chính xác ví dụ mà 6.6 gắn `FND-001` → gãy CI ngay ở R2 trong khi Story 13.3/13.8 (R4) mới sửa 2 consumer này. Ngoài ra `primitive.breakpoint.768` lưu `768px` chứ không phải `48rem`, chưa nêu quy ước quy đổi 16px/rem.
  2. **Story 8.5:** Gỡ `tokens/tokens.bundle.json` khỏi Runtime mà không cập nhật `tools/browser_smoke.py:56` và `tools/mutation_tests.py:44` (PR gate từ Story 1.4). Đồng thời trích dẫn «lệnh CLI tương ứng» của `uxui_tokens` vốn không tồn tại, và đòi hash giống alpha.1 trong khi `mcp_server.py:79` trả `"bundleKeys": ["axes","format","modes","version"]`.
- **Cách vá:** Sửa 2 `@media` trong Reference consumer + chốt quy đổi `px`↔`rem` ngay ở 6.6; bổ sung AC chuyển `browser_smoke.py`/`mutation_tests.py` sang `uxui_cli.tokens` và làm rõ `bundleKeys` ở 8.5.

#### `SPA-29` [HIGH] Ba lỗi logic nặng ở Epic 7–9: Managed block bất khả thi + `@AGENTS.md` (8.7), contrast `text-foreground/50` trên JSX (7.3), Task hint khoá `saas-erp-crm` (9.3)
- **Vị trí:** `epics.md:2722-2725` (8.7), `target-repo.md §2.1`; `epics.md:2377, 2383-2385` (7.3), `epics.md:1937` (6.1), `epics.md:2049-2051` (6.4); `epics.md:2943-2946` (9.3), `uxui_cli/context.py:30-31`, `workflows/workflow-contracts.json:40-42`.
- **Bằng chứng:**
  1. **Story 8.7:** Với `--agents codex,gemini,antigravity`, bắt buộc có cả `AGENTS.md` và `GEMINI.md` → Antigravity *chắc chắn* đọc 2 Managed block, không thể giữ bất biến tuyệt đối ở dòng 2725. Quan trọng hơn, trên Chuẩn đích một tệp hướng dẫn nạp tệp còn lại — ghi vào cả `CLAUDE.md` và `AGENTS.md` khi `--agents claude,codex` khiến Claude Code nạp Managed block **2 lần** (trái FR-32).
  2. **Story 7.3:** Facts của 6.1–6.4 là danh sách phẳng không có `elementId` nên Check không biết `text-foreground/50` và `bg-background` có nằm trên cùng phần tử không; 6.4 chỉ tách `/alpha` cho hex tuỳ ý; AD-12 chốt `file` là file CSS định nghĩa token, gây đụng dấu vân tay cho các vị trí `.tsx` khác nhau.
  3. **Story 9.3:** Chạy test toàn bộ 18 Skill trên duy nhất Profile `saas-erp-crm`, nhưng `MED-002`/`LND-001` (`uxui-banner`, `defaultProfile: landing-content`) và `AIU-*`/`AIP-*` (`uxui-ai`, `defaultProfile: ai-native`) bị loại khỏi `saas-erp-crm`, còn tiền tố `MBN-` ở `context.py:30-31` khớp **0 Rule** trong `rule-index.json`.
- **Cách vá:** (1) Story 8.7: cho phép cảnh báo khi phủ tối thiểu bắt buộc trùng (như 8.4) và phát hiện `@AGENTS.md` trong `CLAUDE.md`; (2) Story 6.1/6.4/6.7/7.3: thêm `elementId` vào `class_token`, trích `/alpha` cho màu theme, giới hạn phạm vi cùng phần tử (hoặc nền mặc định `semantic.color.bg.page`) và định nghĩa dấu vân tay cho ca `.tsx`; (3) Story 9.3: test từng Skill theo `defaultProfile` trong `workflow-contracts.json` và thay `MBN-` bằng `MED-`/`LND-`.

---

### Nhóm 4 — R3–R4 (Epics 10–13)

#### `SPA-30` [HIGH] Story 10.1 (`cyclonedx-py` trong `uxui release build`) vi phạm AD-2, phá `SHA256SUMS` 3 OS (Story 10.2) và đụng fixture chặn socket (Story 3.2)
- **Vị trí:** `epics.md:3018-3026` (10.1), `epics.md:3043-3049` (10.2), `ARCHITECTURE-SPINE.md:88, 148`, `tech-verification-2026-12-11.md:101, 106`, `uxui_cli/release_builder.py:224-242`.
- **Bằng chứng:**
  1. `release_builder.py:224-242` đưa `*-sbom.cdx.json` vào `SHA256SUMS.txt`. `cyclonedx-py 9.0.2` mặc định sinh UUID `serialNumber` và `metadata.timestamp` ngẫu nhiên (phá AD-12 và phá ngay cả 2 lần build liên tiếp!). Chế độ `environment` lại quét venv từng OS → sinh danh sách gói khác nhau trên Windows/macOS/Linux (phá Story 10.2).
  2. Gọi `cyclonedx-py` bằng subprocess từ `uxui release build` vi phạm AD-2 (chỉ cho `git` và `doctor` probe Host); import trực tiếp thì kéo công cụ build thành runtime dependency.
  3. Test `pip-audit` ở dòng 3026 cần HTTPS ra PyPI/OSV → fail dưới fixture chặn socket của Story 3.2.
- **Cách vá:** Sinh SBOM xác định (xoá `serialNumber`/`timestamp`, sắp xếp thành phần) từ file lockfile xuất độc lập OS (hoặc chạy qua script `tools/` lúc build/CI để giữ AD-2); dùng fixture OSV offline hoặc tách test `pip-audit` sang workflow phát hành.

#### `SPA-31` [HIGH] Story 10.6 `git grep -i mutation` không thể pass nếu không phá Rulebook, `AGENTS.md` và `workflow-contracts.json`
- **Vị trí:** `epics.md:3147-3150` (10.6) vs `workflows/workflow-contracts.json:17`, `AGENTS.md:5`, `core/security-privacy.md`, `patterns/data-table.md`, `rule-index.json`, `skills/uxui-design/SKILL.md`, `skills/uxui-ai/SKILL.md`, `docs/SPEC.md`, `docs/PLAN.md`.
- **Bằng chứng:** Chữ `mutation` là thuật ngữ kỹ thuật chuẩn dùng trong `mutationPath`, «Không chạy mutation, commit…», «Mutations nhạy cảm…» ở hàng chục file hợp lệ. AC dòng 3149 chỉ miễn 3 file (`CHANGELOG.md`, `_bmad-output/`, `governance/audit-register.md`).
- **Cách vá:** Thu hẹp pattern kiểm tra về tên định danh bộ test (`mutation_tests`, `mutation-results`, `run_mutations`, `rule_mutation`, `mutation suite`, `mutation family`) và miễn thêm `docs/SPEC.md`, `docs/PLAN.md`.

#### `SPA-32` [HIGH] Story 11.2 đọc «cùng URI Rule» cho nhiều project mâu thuẫn giao thức MCP và Story 4.4
- **Vị trí:** `epics.md:3235-3246` (11.2) vs `epics.md:1624` (4.4).
- **Bằng chứng:** Story 11.2 công bố template `uxui://rules/{ruleId}` (không có tham số project), nhưng dòng 3245 đòi đọc **cùng URI** cho 2 project để nhận 2 Runtime khác nhau. Trong MCP `resources/read`, chỉ có tham số `uri`. Story 4.4 đã chốt quy ước `uxui://config?projectPath=<B>`.
- **Cách vá:** Đổi template sang `uxui://rules/{ruleId}{?projectPath}` (chuẩn RFC 6570) và đọc `uxui://rules/FND-001?projectPath=<A|B>`.

#### `SPA-33` [HIGH] Story 11.4 (9 stub Skill ngừng dùng) phá validator của Epic 8/9 và scanner phiên bản Story 1.5
- **Vị trí:** `epics.md:3286-3290` (11.4) vs `epics.md:2585-2586, 2603` (8.3), `epics.md:2805-2836` (8.10), `epics.md:2935-2960` (9.3), `epics.md:446-448` (1.5).
- **Bằng chứng:** Stub có `description` bắt đầu bằng `Deprecated` không có quy định miễn khỏi kiểm `Use when`/`Do not use` (8.3, `SA-06`), ngân sách mô tả (8.10) và kiểm Task hint trả MUST Rule (9.3). Chuỗi cứng `"4.0.0-beta.1"` trong `workflow-contracts.json` cũng làm fail scanner SemVer major-4 của Story 1.5.
- **Cách vá:** Ghi rõ quy tắc validator cho `deprecated: true` (miễn `Use when`/`Do not use` và kiểm Task hint MUST, nêu rõ có tính vào ngân sách mô tả hay không; `SA-06` kiểm nhóm không deprecated) và miễn trường `deprecatedUntil` khỏi scanner 1.5.

#### `SPA-34` [HIGH] Story 13.4 & 13.7 mâu thuẫn với `coverage-contract.json`, luật tầng alias và danh mục token thật của alpha.1
- **Vị trí:** `epics.md:3841-3867` (13.4), `epics.md:3924-3945` (13.7) vs `tokens/coverage-contract.json`, `tools/verify.py:44`, `tools/build_tokens.py:65-72, 112-126`, `tokens/{primitive,semantic,component}.json`.
- **Bằng chứng:**
  1. **Story 13.4:** `coverage-contract.json` khoá đủ cả 359 token alpha.1 (gồm 23 orphan) mà 13.4 không nhắc cập nhật, đồng thời dòng 3860 cấm xoá bất kỳ tên token công khai nào (trái tiêu đề «Remove Orphan Tokens»). Hơn nữa bí danh `$deprecated` không có tham chiếu nội bộ nên sẽ tự kích hoạt cảnh báo orphan (làm fail AC «0 cảnh báo» dòng 3852), và `build_tokens.py:69-71` cấm alias cùng tầng (`semantic → semantic` khi đổi tên `focus-inner` → `focus.inner`).
  2. **Story 13.7:** Dòng 3932 đòi token `$type: typography` tham chiếu `letterSpacing` từ «token sẵn có», nhưng alpha.1 có **0 token `letterSpacing`/`letter-spacing`/`tracking`**; `build_tokens.py:69-71, 112-126` chưa hỗ trợ `$value` đối tượng tổ hợp ở tầng semantic và Story 13.7 không quy định cách xuất `typography` ra `tokens.css`/Tailwind/TS.
- **Cách vá:** Ở 13.4: cho phép `$deprecated` alias cùng tầng trong `check_layers`, miễn cảnh báo orphan cho `$deprecated`, và chốt cách xử lý `coverage-contract.json` với orphan nội bộ. Ở 13.7: thêm token `letter-spacing` (`normal`, `tight`, `wide`), cho phép composite ở `check_layers`, và ghi rõ định dạng xuất CSS/Tailwind/TS.

---

## 5. PHÁT HIỆN MEDIUM (`SPA-35` … `SPA-49`)

### Nhóm R1 (Epics 1–4)

- **`SPA-35` [MEDIUM] Ba nhận định sai về mã/tài liệu alpha.1 (Stories 4.1a, 1.2b, 1.10):**
  - `epics.md:1505` (4.1a): ghi `status`/`doctor` nằm ở `uxui_cli/main.py` — thực tế nằm ở `uxui_cli/lifecycle.py:994-1136` (và bị sót khỏi danh sách module ở Story 2.1c:738).
  - `epics.md:364` (1.2b): đòi `SHA256SUMS` không đổi trước/sau Story 1.2b trên cùng commit — bất khả thi vì chính Story 1.2b sửa `uxui_cli/` và `tools/verify.py` (cả hai được đóng vào `source.zip`/`consumer.zip`). Cần so trên cùng `source_root` cố định.
  - `epics.md:661-662` (1.10): quét chuỗi `"strictly read-only"` trong `README.md` sẽ lọt `strictly **read-only` (dòng 3, 96 có dấu in đậm Markdown); và sửa tay `adapters/mcp/README.md` (do `tools/build_adapters.py:218` sinh ra) sẽ fail job drift Story 1.3. Cần dùng regex `strictly\s+\*{0,2}read-only` và sửa nguồn `build_adapters.py`.
- **`SPA-36` [MEDIUM] Bảy chi tiết nhỏ của các phát hiện audit R1 bị rớt khỏi AC:**
  - `MV-04` (Story 4.2): thiếu case từ chối `"id": null` bằng `-32600`.
  - `MV-05` (Story 4.3): thiếu case `params` không phải object (`"params": "x"` gây `-32603 AttributeError` ở `mcp_server.py:300,319`).
  - `MV-18` (Story 4.2 & Epic 11): rớt vế 2 (bắt buộc `initialize` trước ở giao thức cũ).
  - `MV-19` (Story 1.5): rớt dọn `_staging` trong `try/finally` (`release_builder.py:244`).
  - `TP-08` (Story 1.4): rớt gỡ `--no-sandbox` vô điều kiện ở `tools/browser_smoke.py:44`.
  - `TP-10`/`TP-13` (Story 1.9a/1.9b/3.2): Story 1.9a chỉ quét `.github/workflows/`, bỏ sót `templates/ci/uxui-verify.yml:17-18` (chưa ghim SHA, thiếu `persist-credentials: false`, `timeout-minutes`).
  - `LC-13` (Story 2.10a): rớt provenance khi `init` cục bộ (`assetName`, `assetSha256 != manifestSha256`, `commitSha` trong wheel/cây bẩn).
- **`SPA-37` [MEDIUM] Story 2.7 (`LC-05`) kiểm Journal v2 chỉ so snapshot đặt chung trong `.uxui/transactions/`:** Kẻ tấn công giả được `active.json` cũng có thể giả snapshot cùng thư mục. Cần ép đồng thời ranh giới vùng sở hữu AD-8 độc lập (như Story 2.8) + `pre-<txId>/.complete`.
- **`SPA-38` [MEDIUM] Story 2.12 giữ bất biến cấu hình trên đĩa làm tắc nâng cấp `schemaVersion: 1` (`consumers/enterprise/design.config.json`) & làm gãy 2 test alpha.1:** Cấu hình v1 không có `agentIntegration`/`hosts`/`channel`; không ghi migration lên đĩa khiến `init` không lưu được Host chọn, lần `update` sau sẽ quay về mặc định và xoá Projection (tái diễn `LC-11`). Cần chốt đường migrate v1→v2 tường minh và ghi chú cập nhật `test_l15_l16` (`test_v4_suite.py:367`) & `ROLLBACK_CONFIG_CONFLICT` (`:290-292`).
- **`SPA-39` [MEDIUM] Story 1.6b quên viết lại `_stage_consumer_from_source(FRAMEWORK_ROOT)` cho Story 1.7:** Trong wheel sạch, `FRAMEWORK_ROOT` là `site-packages/`, nên `init --dry-run` (không `--artifact`) gọi `release_builder.populate_distribution(FRAMEWORK_ROOT)` sẽ gãy. Cần thêm AC stage từ `frameworkdata`.
- **`SPA-40` [MEDIUM] Story 3.2 vá toàn cục `socket.socket` làm gãy `multiprocessing`/`ProcessPoolExecutor` (AD-24):** `socketpair()` và IPC loopback trên Windows dùng `socket.socket`. Nên vá `connect`, `connect_ex`, `create_connection`, `getaddrinfo` (hoặc miễn `AF_UNIX`/`socketpair`).
- **`SPA-41` [MEDIUM] Ngoại lệ AST cho `lifecycle.inspect` & các điểm hở nhỏ khác ở Epics 1–4:**
  - `epics.md:332-335` (1.2a) & `:744` (2.1c): cần khai `uxui_cli/lifecycle/inspect/` là subpackage barrel được phép import trong test AST.
  - `epics.md:439` (1.5): `version = {attr = "uxui_cli.kernel.VERSION"}` sẽ phải import `uxui_cli.kernel` nếu re-export → nên trỏ thẳng `uxui_cli.kernel.version.VERSION` để setuptools đọc AST không cần import dependency lúc build wheel.
  - `epics.md:621` (1.9a): gắn nhầm `Covers: FR-18` (FR-18 thuộc R3 / Epic 10).
  - `epics.md:1071-1073` (2.10a): trả không xác định (`DOWNGRADE_REFUSED` hoặc `CLI_OLDER_THAN_RUNTIME`) khi CLI `alpha.1` chạy trên repo `alpha.2` → chốt ưu tiên `CLI_OLDER_THAN_RUNTIME` trước theo AD-20.
  - `epics.md:1211` (2.13): mới kiểm `UNINITIALIZED` cho `--apply`, cần phủ cả `--dry-run`.
  - `epics.md:1313` (3.3): `runtimeTrust` mới định nghĩa `null` cho `UNTRUSTED_RUNTIME`, bỏ trống cho `ERROR`, `PIN_MISMATCH`, `LOCK_MISSING`, `INCOMPLETE_TRANSACTION`, `--package`.
  - `epics.md:1401` (3.5): nhắc thời gian chờ `kernel.git` đọc từ cấu hình nhưng chưa đặt tên khoá trong schema `config`.
  - `epics.md:1621, 1624` (4.4): đổi `PATH_BOUNDARY_DENIED` từ JSON-RPC `-32000` (`test_v4_suite.py:482`) sang `isError: true` mà không ghi migration test, và chỉ test `?projectPath=` trên `uxui://config` thay vì đủ 4 resource.

### Nhóm R2 (Epics 5–9)

- **`SPA-42` [MEDIUM] Story 6.7 đọc tĩnh Tailwind v3 dễ đánh `NOT_RUN` oan khi gặp `plugins: [...]` & thiếu resolve preset workspace pnpm:** `tailwind.config.ts` thật (kể cả Chuẩn đích) thường có `plugins: [tailwindcssAnimate]` và import preset dạng `pkg-ui/tailwind.preset`. Cần tách `tailwindUnresolved` theo mục (`theme.colors`, `theme.spacing`, `plugins`) để `plugins` chỉ là cảnh báo không làm `NOT_RUN` Check màu/contrast, và hỗ trợ resolve package workspace trong `presets`.
- **`SPA-43` [MEDIUM] Benchmark Story 6.10a/6.10b bỏ sót ~8.897 file `.ts` và rủi ro nghẽn IPC pickle:** Chuẩn đích có ~6.937 File UI + **8.897 file `.ts`** phải quét `cn()`/`cva()` (Story 6.4), nhưng benchmark 6.10b chỉ tạo 7.000 `.tsx`/`.css` và 0 `.ts`. Đồng thời chạy mỗi adapter ở worker rồi pickle hàng triệu fact dict qua IPC dễ vượt trần 60 giây → nên thêm ~8.500 `.ts` vào benchmark, lọc nhanh bằng substring tên `classMergeFunctions` trước khi parse `.ts`, và chạy Check không trạng thái ngay trong worker.
- **`SPA-44` [MEDIUM] Story 8.8 cài thật Claude Code & Codex CLI trong CI chưa xác minh khả năng chạy headless không cần đăng nhập:** Audit cục bộ dừng ở `marketplace add` nên chưa kiểm `plugin install` / liệt kê Skill không tương tác trên runner GitHub Actions trống. Cần bước preflight xác minh lệnh zero-auth, ghim phiên bản/hash cài CLI, và cô lập lỗi mạng/CLI bên thứ ba khỏi PR gate Python cốt lõi.
- **`SPA-45` [MEDIUM] Story 8.6:2696 mâu thuẫn AD-2 về tiến trình con trong `doctor` & thiếu trường trong schema Hợp đồng workflow (Story 8.2):**
  - Story 8.6:2696 cấm `doctor` khởi chạy mọi tiến trình con ngoài `kernel.git`, trái AD-2:88 cho phép `doctor` hỏi `--version` của Host qua `kernel` (chỉ cần giới hạn kiểm `CLI_NOT_RESOLVABLE` không chạy `uxui`).
  - Story 8.2:2551 liệt kê schema Hợp đồng workflow thiếu `description` (8.3 dùng), `descriptionBudget` (8.10 dùng, mặc định 6000), `userInvocable` (8.9 dùng cho lệnh Gemini), và cần ghi rõ đổi khoá `"task"` → `"defaultTaskHint"`.
- **`SPA-46` [MEDIUM] Story 9.4 trần 8 KB ngữ cảnh mặc định dễ vỡ trên monorepo 9 app:** `uxui_cli/context.py:261-263` nhúng nguyên `design.config.json` và `detectedStack` vào Envelope (Story 9.4:2987 cấm bỏ trường cấp gốc alpha.1). Trên monorepo 9 app + 8 package, hai trường này đã gần/vượt 8 KB trước khi xuất Rule. Cần thu gọn `config`/`detectedStack` về `--app-scope` đang chọn ở chế độ mặc định và thêm fixture ≥ 9 scope vào test 8 KB.

### Nhóm R3–R4 (Epics 10–13)

- **`SPA-47` [MEDIUM] Story 11.5 giao hook cho Gemini CLI chưa xác minh đặc tả & Story 13.3/13.8 sót chi tiết trên Reference consumers:**
  - `tech-verification-2026-12-11.md:135-136` chưa hề xác minh API hook của Gemini CLI, nhưng Story 11.5 đòi sinh script hook + `uxui hooks print --host gemini` + test `.gemini/settings.json` (và chỉ có test event stdin cho Claude). Cần bước xác minh đặc tả trước thi công như Cursor (Story 11.6).
  - Story 13.3 chỉ quét `@media` trong CSS, bỏ sót `<source media="(max-width: 47.99rem)">` trong `consumers/marketing/src/index.html:36`.
  - Story 13.8:3965 kiểm nút `aria-disabled="true"` bấm Enter «không gửi form», nhưng ở `consumers/enterprise/src/index.html:128` nút đó là `type="button"` nằm ngoài `<form>` (cần kiểm không kích hoạt handler / không đổi `#button-result`); đồng thời sót phần eyebrow tiếng Anh viết hoa toàn bộ (`OPERATIONS / REFERENCE WORKSPACE`, `01 / COMPONENTS`…) của `CT-19`.
- **`SPA-48` [MEDIUM] Story 13.6 & 12.1 yêu cầu «dòng đánh dấu file sinh» trên file JSON & mâu thuẫn trục thứ 4 (`contrast`) của `modes.json`:** JSON không có comment (thêm khoá mới vào `modes.json` phá `set(c) == {'brand','theme','density'}` ở `build_tokens.py:79`); `uxui.resolver.json` có 4 trục (`brand`, `theme`, `density`, `contrast`) nhưng 13.6 lại ghi `modes.json` giữ nguyên 12 tổ hợp alpha.1. Cần thay bằng thuộc tính JSON khai trong schema và chốt rõ trục `contrast` (24 tổ hợp).
- **`SPA-49` [MEDIUM] Rớt tag `TR-16` ở Story 12.9 & các thông tin cũ trong `implementation-readiness.md`:**
  - `TR-16` (PRD FR-49:722, chiều cao dòng cho dấu tiếng Việt + subset `vietnamese`) không xuất hiện lần nào trong `epics.md` (cần thêm vào Story 12.9 cùng Rule rõ cho chiều cao dòng tiếng Việt).
  - `implementation-readiness.md:70` ghi không còn số story cũ chưa tách nhưng `epics.md:1925` vẫn ghi `6.10` (phải là `6.10b`); lưu ý #1 dòng 47 đã được sửa ở `epics.md:1329,1332`; lưu ý #2 dòng 48 vẫn ghi `7.1` (nay là `7.1a`); ghi chú sau cổng dòng 16 thiếu `AD-14` và `SPEC Constraints/Success signal`.

---

## 6. PHÁT HIỆN LOW (`SPA-50` … `SPA-54`)

- **`SPA-50` [LOW] Story 5.1:1667-1670:** `scopes[i]` dùng `profile` (số ít) còn gốc alpha.1 dùng `profiles` (mảng số nhiều) — cần nêu rõ quy tắc kế thừa giữa hai khoá khác tên này.
- **`SPA-51` [LOW] Story 8.11:2846-2852 & ghi nhận thu hẹp phạm vi `TR-14`/`TR-19`:** Quét `~/.claude/plugins` nên đọc `installed_plugins.json` và bỏ qua plugin đã tắt thay vì glob thô. Ghi chú rõ `TR-14` (ngưỡng dòng file 300/360/500 ở consumer) chưa có Check đếm dòng consumer ở R2, và `TR-19` đã chủ động thu hẹp theo AD-8 (giữ `.uxui/` ở gốc, chỉ dời file `seeded` và Baseline theo `paths.root`).
- **`SPA-52` [LOW] Story 12.1:3418 vs `:3438`:** Dòng 3418 chốt `method` chỉ có `manual`/`mixed` (không còn `automated`), nhưng dòng 3438 lại giải thích fail trên alpha.1 bằng `(0 Rule automated, method viết tay)` → nên sửa thành `(không có trường checks đứng tên và method viết tay)` để dev không viết assertion `automated > 0`.
- **`SPA-53` [LOW] Story 12.5:3557:** Gắn nhầm tag `CT-20` (đã đóng ở Story 6.9, không liên quan link underline).
- **`SPA-54` [LOW] Story 11.2:3237:** Thiếu tên trường chính xác `uriTemplate` (trong `resourceTemplates[]`) và các trường bắt buộc của MCP `2026-07-28` (`resultType`, `ttlMs`, `cacheScope`).

---

## 7. Bảng đối chiếu độ phủ toàn bộ ID Audit gốc (`2026-12-11`)

| Nhóm ID | Tập gốc | Tình trạng phủ trong `epics.md` | Điểm có lỗ hổng / lưu ý |
|---|---|---|---|
| `LC-01..19`, `LC-U1..U5` | Đủ | Phủ đủ (Epic 1, 2, 10) | `LC-03` bị phản tác dụng bởi `SPA-04`; `LC-01..04, 07, 08` vướng `audit-regression-proof` (`SPA-07`); `LC-05` xem `SPA-37`; `LC-13` rớt provenance (`SPA-36`). |
| `MV-01..20`, `MV-U1..U5` | Đủ | Phủ đủ (Epic 1, 3, 4, 10, 11) | `MV-04/05/18/19` rớt chi tiết (`SPA-36`); `MV-07` URI đa project (`SPA-32`); `MV-12/14` SBOM 3 OS (`SPA-30`). |
| `TP-01..20`, `TP-U1..U5` | Đủ | Phủ đủ (`TP-U5` ngoài phạm vi PRD §7.3) | `TP-03` vướng `--allow-dirty` (`SPA-07`); `TP-05` bị 1.5 đóng dấu nhầm (`SPA-21`); `TP-08/10/13` rớt chi tiết (`SPA-36`); `TP-09` grep quá rộng (`SPA-31`); `TP-12` `pip-audit` offline (`SPA-30`). |
| `SA-01..20`, `SA-U1..U5` | Đủ | Phủ đủ (Epic 8, 9, 11) | `SA-06` & `SA-07` xung đột stub 11.4 (`SPA-33`); `SA-16` Gemini hook chưa xác minh (`SPA-47`). |
| `CT-01..23`, `CT-U1..U5` | Đủ | Phủ đủ (`CT-23` không cần sửa; `CT-U4` ngoài phạm vi PRD §7.3) | `CT-03`/`CT-U5` (`SPA-12`), `CT-04` (`SPA-11`), `CT-07/09` (`SPA-10`), `CT-08` (`SPA-34`), `CT-10` (`SPA-47`), `CT-11` (`SPA-34`), `CT-19` (`SPA-47`), `CT-20` gắn nhầm 12.5 (`SPA-53`). |
| `E2E-01..08` | Đủ | Phủ đủ (`E2E-08` là xác nhận dương) | `E2E-01/02` lệch ranh giới R1/R2 (`SPA-23`); `E2E-05` (`SPA-12`, `SPA-52`). |
| `DOC-01..07` | Đủ | Phủ đủ (1.10, 3.2, 8.8, 10.3, 10.7) | `DOC-03` ở `README.md` có Markdown bold (`SPA-35`); `DOC-07` vướng scanner 1.5 (`SPA-21`). |
| `TR-01..23` | Đủ | 22/23 trong phạm vi (`TR-22` ngoài phạm vi PRD §7.3) | **`TR-16` rớt tag** ở Story 12.9 (`SPA-49`); `TR-06/07` tắc bởi mô hình Token bridge (`SPA-03`); `TR-08` tắc bởi `@AGENTS.md` (`SPA-29`); `TR-14`/`TR-19` thu hẹp phạm vi (`SPA-51`). |

---

## 8. Lộ trình vá đề xuất trước khi commit & thi công

### Wave 0 — Bắt buộc vá NGAY trước khi commit hợp đồng thi công & bắt đầu R1
1. **`bmad-correct-course` (sửa `ARCHITECTURE-SPINE.md`, `prd.md`, `SPEC.md`):**
   - **AD-6 (`SPA-04`):** Đưa `phục hồi Journal dở` vào *bên trong* `lấy khoá` (`--apply`); dry-run chỉ đọc kiểm.
   - **AD-1 / AD-22 (`SPA-06`):** Thêm `verify --> lifecycle.inspect` (hoặc đưa hàm chỉ đọc kiểm Journal sang `frameworkdata`).
   - **AD-9 (`SPA-09`):** Giữ `adapters: string[]`, chuyển cấu hình chi tiết sang `adapterConfig.<id>`.
   - **AD-14 & PRD FR-51/FR-57 (`SPA-01`, `SPA-03`):** Định nghĩa rõ Token bridge «đang dùng» (`mappings` khác rỗng), hỗ trợ ánh xạ 1 biến → nhiều vai trò + danh sách vai trò bắt buộc theo Profile + trường `tokenSources`.
   - **PRD FR-25 & AD-5 (`SPA-02`, `SPA-15`, `SPA-25`):** Giữ `reviewer != owner` + `mitigation` + cấm miễn WCAG/SEC + bảo toàn `tier: strict`; chốt schema `{code, count, detail?}` cho `conformanceGaps`, nạp 3 mã vào `kernel`, chốt hành vi `--scope changed`/`--app-scope`; giữ sàn `EXC-001` trên `projectRules`.
2. **`bmad-create-epics-and-stories` (vá R1 Epics 1–4 + các story của 2 thay đổi cuối):**
   - Critical R1: **`SPA-05`** (kéo tách `tokens`/`rules` trước 1.2b), **`SPA-07`** (sửa luật `audit-regression-proof` cho `LC-01..04/07/08`, `TP-03`, `two_releases`), **`SPA-08`** (đánh dấu file sinh theo định dạng ở 1.3), **`SPA-14`** (gỡ `node --check` ở 3.1/3.2).
   - High R1: **`SPA-17`** (`mutation_tests.py` harness), **`SPA-18`** (AD-1 cho 2.1c/3.1/4.2), **`SPA-19`** (sổ 1.1), **`SPA-20`** (`status`/Reason code), **`SPA-21`** (scanner 1.5), **`SPA-22`** (parity MCP↔CLI), **`SPA-23`** (ranh giới R1/R2 3.4–3.5 vs 6.2), **`SPA-24`** (Trust catalog `a1e18fb` & test seam).
   - 2 thay đổi cuối: **`SPA-01`**, **`SPA-02`** (6.9, 7.5), **`SPA-03`** (7.1a, 7.2, 7.3), **`SPA-15`** (3.4, 3.6, 5.5, 7.1a, 7.5), **`SPA-16`** (7.1b, 8.7).
   - Dọn nhanh `SPA-35`…`SPA-41` và `SPA-49` (`epics.md:1925` `6.10` → `6.10b`).

### Wave 1 — Vá trước khi mở cổng R2 (Epics 5–9)
- **`SPA-25`..`SPA-29`** (5.5 `EXC-001`, 6.6 `47.99rem`, 6.7/6.10b vs Epic 7, 7.3 `elementId` + `/alpha`, 8.5 `tokens.bundle.json`, 8.7 `@AGENTS.md` + trùng bắt buộc, 8.10 AD-1, 9.3 `defaultProfile`/`MBN-`) và **`SPA-42`..`SPA-46`**, **`SPA-50`..`SPA-51`**.

### Wave 2 — Vá trước khi mở cổng R3–R4 (Epics 10–13)
- **`SPA-10`..`SPA-13`** (13.1/13.2 selector từng trục + `V-11`, 12.2 toán học 30% `rule-index.json`, 12.13 định nghĩa 25% Check gồm tầng browser 12.3, 13.6/13.7 fixture parity), **`SPA-30`..`SPA-34`** (10.1 SBOM xác định 3 OS, 10.6 grep `mutation`, 11.2 URI `{?projectPath}`, 11.4 stub deprecated, 13.4 `coverage-contract`/alias & 13.7 `letterSpacing`), và **`SPA-47`..`SPA-49`**, **`SPA-52`..`SPA-54`**.
