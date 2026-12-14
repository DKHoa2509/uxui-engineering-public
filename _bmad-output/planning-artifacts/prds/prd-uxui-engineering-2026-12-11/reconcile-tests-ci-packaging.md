# Input reconciliation — Kiểm thử, CI, đóng gói (TP-*) đối chiếu PRD nháp

- Ngày: 2026-12-11
- Nguồn: `../../research/audit-2026-12-11/tests-ci-packaging.md` (TP-01…TP-20, TP-U1…TP-U5), commit `a1e18fb`
- Đối chiếu với: `prd.md` và `addendum.md` trong cùng thư mục (bản nháp ngày 2026-12-11)
- Cách làm: đọc toàn văn PRD và addendum; với mỗi TP tìm FR/NFR/mục ngoài phạm vi/addendum phủ nó; đọc lại «Hệ quả kiểm được» của FR-16…FR-20, FR-37…FR-41 và kiểm từng dòng có kiểm được bằng CI không, có trái số liệu đã đo không. Một số liệu được đo lại trên bản sao repo để kiểm câu trong addendum (ghi ở mục 2.1).

## Verdict

PRD phủ đủ 20/20 TP ở mức ý định (17 phủ đủ, 3 phủ một phần), nhưng có ba chỗ cần sửa trước khi chốt:

1. Thứ tự phát hành mâu thuẫn với phụ thuộc kỹ thuật: FR-10 (R1) và mẫu CI consumer của nó cần CLI cài được và mang mã verifier (FR-19, R2); kiểm drift (FR-38, R3) bị FR-23 (R2) dùng trước.
2. Số liệu nền của addendum ghi sai loại độ phủ, nên ngưỡng FR-39 bị đặt lệch.
3. Vài «Hệ quả kiểm được» tự mâu thuẫn hoặc phá test hiện có: FR-16 cờ dirty với `commitSha`, FR-17 «build với phiên bản khác nguồn → dừng» với fixture hai bản phát hành, FR-19 «`release build` từ wheel đều đúng» với FR-16 lấy file từ git.

## 1. Bảng phủ: ID → nơi phủ

| ID | Mức | Nơi phủ trong PRD | Bản | Đánh giá |
|---|---|---|---|---|
| TP-01 | critical | FR-19; FR-38 («cài thử wheel»); addendum §2 Phát hành (package-data, `importlib.resources`) | R2 (FR-19), R3 (FR-38) | Phủ đủ về nội dung; quá muộn (xem mục 4, khoảng trống G1) |
| TP-02 | high | FR-11; addendum §2 Verify đáng tin | R1 | Phủ đủ; cơ chế trong addendum sai một chỗ (mục 3, A1) |
| TP-03 | high | FR-16; addendum §2 Phát hành (`git ls-files -z`) | R1 | Phủ đủ; một hệ quả tự mâu thuẫn (mục 2, B1) |
| TP-04 | high | FR-17 | R3 | Phủ đủ; quá muộn so với SM-1 (mục 4, G3); hệ quả «dừng» phá fixture test (mục 3, A2) |
| TP-05 | medium | FR-17 | R3 | Phủ đủ; danh sách loại trừ quá hẹp (mục 3, A3) |
| TP-06 | medium | FR-38 | R3 | Phủ đủ; quá muộn, FR-23 (R2) đã dựa vào nó (mục 4, G2) |
| TP-07 | medium | FR-33 («xoá thư mục Skill không còn trong danh mục»); addendum §4 dưới FR-38 | R2 | Một phần: thiếu kiểm `adapters/*/skills` khớp hash bản canonical và thông báo số lượng đúng |
| TP-08 | medium | FR-38 | R3 | Phủ đủ; số đếm cứng trong hệ quả (mục 2, B4); quá muộn vì FR-10 viết lại đường verify (mục 4, G2) |
| TP-09 | medium | FR-40 («gọi đúng tên là hồi quy âm») | R3 | Phủ phần đổi tên; mutation testing thật (mutmut) không có FR nào, cũng không ghi ngoài phạm vi |
| TP-10 | medium | FR-20; NFR-4 | R3 | Một phần: chỉ ghim SHA và cập nhật action; thiếu `persist-credentials: false`, `concurrency`, `timeout-minutes`, pin pip/setuptools |
| TP-11 | medium | FR-20; FR-18 (so `SHA256SUMS` ba OS); câu hỏi mở 3 (attestation) | R3 | Phủ đủ; bản R1, R2 được dựng qua pipeline chưa cứng (mục 4, G3) |
| TP-12 | medium | FR-18; addendum §2 Phát hành | R3 | Phủ đủ; CVE pytest sửa được ngay, không cần chờ R3 |
| TP-13 | medium | FR-10 (mẫu CI lấy pin từ nhánh gốc); addendum §2 Verify đáng tin (gốc tin cậy a/b) | R1 | Phủ đủ; phụ thuộc FR-19 (R2) và mơ hồ khi nhánh gốc chưa có Lock (mục 3, A4; mục 4, G1) |
| TP-14 | low | FR-12 (exit code từ Reason code); FR-39 (độ phủ, chia test theo miền); addendum §4 (`MV-15`) | R1 / R3 | Phủ đủ; ngưỡng độ phủ dựa trên số liệu sai (mục 2.1) |
| TP-15 | low | FR-39 («không phụ thuộc `uxui` trên PATH») | R3 | Một phần: fixture `two_releases` build từ cây làm việc không được nêu; chỉ gián tiếp nhờ FR-16 |
| TP-16 | low | FR-40 («chỉ còn một bộ dựng bản phát hành») | R3 | Phủ đủ |
| TP-17 | low | FR-18; addendum §2 Phát hành (`.gitattributes` ép LF) | R3 | Phủ đủ; rủi ro khả thi về zlib (mục 3, A5) |
| TP-18 | low | FR-40 (`.gitignore`, `SECURITY.md`, `CODEOWNERS`); FR-20 (cập nhật tự động); addendum §4 | R3 | Phủ đủ; PR template không được nhắc (nhỏ) |
| TP-19 | low | Chỉ addendum §4 dưới FR-38; FR-46 giảm `tokens.css` nhưng không nói chuyện track file sinh | R3/R4 | Một phần: không có hệ quả kiểm được nào cho `tokens.bundle.json` |
| TP-20 | low | FR-40 (lint, kiểm kiểu, 300 dòng); NFR-6 | R3 | Phủ đủ về ý; giới hạn số dòng bị lách bằng mã nén một dòng (mục 3, A6); lint npm không nhắc |
| TP-U1 | — | FR-19 + FR-38 | R2/R3 | Phủ |
| TP-U2 | — | FR-38 | R3 | Phủ; nên kéo về R1 |
| TP-U3 | — | FR-17, FR-18 | R3 | Phủ |
| TP-U4 | — | FR-16, FR-17, FR-18, FR-20 | R1/R3 | Phủ |
| TP-U5 | — | FR-39 | R3 | Phủ một phần (không có mutation testing thật) |

Không ID nào THIẾU hoàn toàn. Các ID phủ một phần: TP-07, TP-09, TP-10, TP-15, TP-19.

## 2. FR diễn đạt yếu, sai lệch hoặc mâu thuẫn với phát hiện

### 2.1 Số liệu nền sai loại độ phủ (addendum §1, FR-39)
- Addendum §1 ghi «độ phủ nhánh `uxui_cli` khoảng 86%». Báo cáo TP ghi 86% là độ phủ **theo statement**, không phải theo nhánh.
- Đo lại (đã chạy, `coverage json` trên dữ liệu đã gộp, có tính tiến trình con): statement 1387/1616 = 85,8%; nhánh 428/606 = 70,6%; chỉ số gộp mà coverage.py in ra (statement + nhánh) = 82%.
- Hệ quả: FR-39 «Độ phủ nhánh của `uxui_cli` ≥ 85%» hiện cách 14,4 điểm nếu hiểu là độ phủ nhánh thuần, và cách 3 điểm nếu hiểu là chỉ số gộp `--cov-branch`. Cần ghi rõ đo bằng chỉ số nào (đề xuất: chỉ số gộp của coverage.py với `branch = True` và `patch = subprocess`, ngưỡng 85%) và sửa addendum §1.

### 2.2 «Hệ quả kiểm được» của FR-16…FR-20

- **B1 — FR-16, dòng «`commitSha` trong manifest luôn khớp nội dung».** Mâu thuẫn với dòng ngay trên (cho phép build cây bẩn kèm cờ). Khi có cờ, `commitSha` là HEAD còn nội dung đã khác. Sửa: «Không có cờ dirty: nội dung ZIP bằng đúng `git archive <commitSha>`; có cờ: manifest ghi `dirty: true` và danh sách file khác HEAD». Dòng sửa này kiểm được bằng CI (so danh sách file trong ZIP với `git ls-tree -r`). Hai dòng còn lại của FR-16 kiểm được bằng CI và đúng sự thật (đã tái hiện `.env`, `.claude/settings.local.json` lọt vào source zip).
- **B2 — FR-17, «Build với phiên bản khác nguồn → dừng».** Đúng ý TP-04 nhưng phá cách test hiện có: fixture `two_releases` trong `tests/test_v4_suite.py:62-68` dựng `4.0.0-alpha.2` và `5.0.0` từ cùng nguồn để test update, rollback, chặn major (FR-2, FR-4, FR-6 đều cần). FR-17 cần thêm một hệ quả: «Test dựng bản phát hành giả qua một đường chỉ dành cho test (tham số hoặc fixture tường minh), không qua `uxui release build`». Nếu không, FR-17 ở R3 sẽ làm vỡ test của R1.
- **B3 — FR-19, «`uxui release build` đều đúng» khi cài từ wheel.** Mâu thuẫn với FR-16: release build lấy file từ git; wheel cài trong `site-packages` không có checkout git. Hành vi đúng là `release build` từ chối với lỗi rõ (Reason code kiểu `SOURCE_CHECKOUT_REQUIRED`), khớp dòng thứ hai của FR-19 («không lệnh nào trả exit 0 với kết quả rỗng»). Hiện tại lệnh này trả rc=0 và đóng gói 790 file của `site-packages` (đã chạy).
- **B4 — FR-38, «112 Check trình duyệt và 52 case hồi quy âm chạy trong CI ở mỗi PR».** Con số cứng sẽ sai ngay khi FR-45 (R4) thêm Check trình duyệt, hoặc khi FR-10 buộc viết lại các case V-13, V-15, V-18 (chúng gọi thẳng `vendor/rulebook/tools/verify.py`). Sửa: «Toàn bộ Check trình duyệt và case hồi quy âm chạy trong CI ở mỗi PR; số lượng ghi trong evidence và không được giảm nếu không có ghi chú». Số 112/52 là đúng sự thật tại `a1e18fb` (đã chạy: 112 PASS, 20/20 họ, 52/52 case, 17,65s với headless-shell có sẵn).
- **B5 — FR-18, «Không còn dependency có lỗ hổng đã biết trong lượt quét tại thời điểm phát hành».** Kiểm được bằng CI (`pip-audit` trên lockfile). Nên ghi rõ công cụ và nguồn dữ liệu lỗ hổng, và nói rõ bước này cần mạng (CI), không trái NFR-2 vì NFR-2 nói về lệnh của CLI. Hiện có 1 lỗ hổng thật: pytest 8.3.5, PYSEC-2026-1845, sửa ở 9.0.3.
- **B6 — FR-20.** Hệ quả chỉ nêu ghim SHA, cập nhật action, input qua biến môi trường. Thiếu so tag với phiên bản (đang nằm ở FR-17) và các khoá vận hành của TP-10 (`persist-credentials: false`, `concurrency`, `timeout-minutes`, pin pip/setuptools). Dòng «Workflow phát hành đã chạy thật ít nhất một lần trên bản dựng thử» là cổng phát hành một lần, không phải check CI lặp lại; nên ghi rõ bằng chứng là mã lượt chạy của `release.yml`. Hiện `gh run list -w release.yml` trả rỗng (đã chạy).

### 2.3 «Hệ quả kiểm được» của FR-37…FR-41

- **FR-37.** Kiểm được bằng CI nếu có script quét hai tài liệu và đòi mỗi dòng PASS có lệnh và mã lượt chạy. Không sai sự thật về phần TP: báo cáo `docs/v4-verification-report.md` ghi 112/112 và 52/52, mình tái hiện được đúng số đó. Lý do chính đáng để sinh tài liệu từ CI là con số hiện chỉ chạy được tay (FR-38), không phải vì con số sai.
- **FR-38.** Xem B4. Dòng «Sửa tay một `SKILL.md` sinh ra mà không sửa nguồn → CI fail» đúng và kiểm được (đã tái hiện: hiện CI không bắt). Nên thêm: «Sửa tay `adapters/<host>/skills/*/SKILL.md` → CI fail» (TP-06, TP-07: drift adapter cũng lọt hiện nay).
- **FR-39.** Xem 2.1 về ngưỡng. Dòng «Bảng ánh xạ ID phát hiện → tên test … CI kiểm đủ» kiểm được. Thiếu hệ quả cho TP-15 phần fixture: «Fixture dựng bản phát hành từ `git archive HEAD`, không từ cây làm việc».
- **FR-40.**
  - «Không file mã nào quá 300 dòng (dung sai 360)» bị lách được: `tools/verify.py` 126 dòng, `tools/mutation_tests.py` 195 dòng nhưng mỗi dòng chứa nhiều lệnh. Cần thêm formatter (ruff format) và giới hạn độ dài dòng, nếu không thì luật này vô nghĩa với `tools/`.
  - Hiện có 5 file vượt: `lifecycle.py` 1.146, `test_v4_suite.py` 645, `mcp_server.py` 384, `build_skills.py` 368, `main.py` 344. Bật CI kiểm ở R3 đồng nghĩa phải tách xong cả 5 trong R3. Riêng `lifecycle.py` sẽ bị R1 sửa nhiều (FR-1…FR-9); tách trước hay sau R1 là quyết định kiến trúc cần ghi rõ.
  - «Bộ "mutation" được gọi đúng tên là hồi quy âm»: đúng với TP-09. Nếu không làm mutation testing thật thì ghi vào §7.2 ngoài phạm vi.
- **FR-41.** Không thuộc phạm vi TP.

## 3. FR không khả thi hoặc mơ hồ

- **A1 — Cơ chế Scope `changed` trong addendum §2 bỏ sót file tracked đang sửa.** `git diff --name-only -z <base>...HEAD` chỉ thấy thay đổi đã commit; cộng `git ls-files --others` chỉ thêm file chưa track. File tracked đã sửa nhưng chưa commit (trường hợp phổ biến nhất của UJ-2) bị bỏ sót. Cần thêm `git diff --name-only -z` (cây làm việc) và `--cached`. Quy về gốc project phải dùng `git rev-parse --show-prefix` hoặc `git -C <root> ... --relative`; `--show-toplevel` không đủ. FR-11 cũng chưa nói mốc mặc định khi người dùng không truyền mốc (HEAD? `origin/<default>`? merge-base?), file bị xoá và file đổi tên xử lý ra sao.
- **A2 — FR-17 với fixture test.** Xem B2.
- **A3 — FR-17, «Một test quét repo và fail khi còn chuỗi phiên bản lệch (trừ schema v1 và changelog)».** Danh sách loại trừ quá hẹp: `docs/SPEC.md`, `docs/SPEC-PLAN-AUDIT.md`, `docs/baseline-report.json`, `governance/audit-register.md`, `governance/decisions.md` (ADR-110) nhắc v3 một cách hợp lệ (lịch sử). Cần một file allowlist có lý do từng mục, nếu không test sẽ fail ngay hoặc bị nới tuỳ tiện.
- **A4 — FR-10, «Mẫu CI cho Consumer repo so digest Runtime với giá trị pin lấy từ nhánh gốc».** Mơ hồ trong ba trường hợp: PR đầu tiên cài Framework (nhánh gốc chưa có Lock); sự kiện `push` lên nhánh mặc định (không có nhánh gốc); PR cố ý nâng phiên bản (pin mới khác pin gốc một cách hợp lệ). Addendum có phương án (a) CLI mang danh mục digest đã biết, giải được cả ba trường hợp; PRD nên chốt (a) là bắt buộc, (b) là bổ sung. Mẫu CI cũng phải gọi `uxui verify` thay cho `vendor/rulebook/tools/verify.py`, tức consumer CI phải cài được CLI, điều chỉ đạt sau FR-19.
- **A5 — FR-18, «cùng commit cho cùng checksum trên Linux, macOS và Windows».** Khả thi với `.gitattributes`, nhưng byte của ZIP nén deflate phụ thuộc bản zlib mà Python liên kết (zlib và zlib-ng cho output khác nhau ở cùng mức nén). Suy luận, chưa chạy trên ba OS. Nên có phương án dự phòng ghi trong addendum: so hash nội dung (MANIFEST) giữa các OS, hoặc dùng `ZIP_STORED` cho artifact cần tái lập byte.
- **A6 — FR-40 / NFR-6 giới hạn dòng.** Xem 2.3.
- **A7 — SM-1 với bản của FR.** SM-1 đòi 0 phát hiện critical/high tái hiện được khi phát hành R1 và R2, nhưng TP-04 (high) nằm ở FR-17 (R3). Hoặc kéo phần «dừng khi tag/phiên bản lệch» của FR-17 về R1, hoặc ghi SM-1 chỉ tính các ID đã gán cho R1/R2. SM-1 cũng ghi «Xác nhận FR-1…FR-16» trong khi FR-15 thuộc R4.

## 4. Thứ tự R1→R4: hạng mục CI/đóng gói đặt quá muộn

| Hạng mục | Hiện ở | Đề xuất | Lý do |
|---|---|---|---|
| G1 — Dữ liệu và mã verifier đi cùng package, packaging smoke (FR-19, TP-01, TP-U1) | R2 | R1 (ít nhất phần cơ chế và job smoke) | FR-10 (R1) yêu cầu verify «chỉ thực thi mã nằm trong bản cài của CLI». Hiện mã verifier nằm ở `tools/`, ngoài package `uxui_cli`; cài wheel thì không có (đã chạy: `verify --package` lỗi «can't open file .../site-packages/tools/verify.py»). Đạt FR-10 đòi chuyển mã kiểm vào package, tức là làm luôn cơ chế của FR-19. Mẫu CI consumer của FR-10 cũng cần cài CLI. |
| G2 — Job regen + `git diff --exit-code` và job trình duyệt / hồi quy âm (FR-38, TP-06, TP-08, TP-U2) | R3 | R1 | Chi phí nhỏ (regen vài giây, suite trình duyệt khoảng 18s). R1 viết lại đường verify (FR-10), chính các case V-13, V-15, V-18 đang canh. FR-23 (R2) ghi «kết quả xuất nằm trong kiểm drift» và FR-33 (R2) sửa generator Skill: cả hai dùng kiểm drift trước khi nó tồn tại. |
| G3 — Chặn phiên bản lệch tag/nguồn và cứng hoá input `release.yml` (một phần FR-17 và FR-20, TP-04, TP-10, TP-11) | R3 | R1 | R1 phát hành `4.0.0-alpha.2`. Nếu dựng qua `release.yml` hiện tại thì input chưa kiểm được nội suy vào `run:` và phiên bản chỉ đóng dấu một phần (đã chạy: build `9.9.9` thì adapter vẫn ghi `4.0.0-alpha.1`). TP-04 mức high, đụng SM-1 (A7). |
| G4 — Nâng pytest ≥ 9.0.3 (một phần FR-18, TP-12) | R3 | R1 | Một dòng pin; lỗ hổng đã biết. Lockfile có hash và SBOM vẫn để R3. |
| G5 — Ghim SHA action (một phần FR-20, TP-10) | R3 | R1 hoặc R2 | Cảnh báo Node 20 đã xuất hiện trên cả 6 job CI (run 48236256600); công sức S. |

Các hạng mục còn lại ở R3 là hợp lý: lockfile, SBOM, tái lập ba OS (FR-18), một nguồn phiên bản đầy đủ (phần quét repo của FR-17), FR-37, FR-39 ngưỡng độ phủ, FR-40 lint và kiểm kiểu.

## 5. Đề xuất sửa PRD (gọn)

1. §7.1: chuyển G1 (cơ chế FR-19 + job packaging smoke), G2 (FR-38 phần regen-diff và suite trình duyệt/hồi quy âm), G3 (phần chặn phiên bản và input của FR-17/FR-20), G4 vào R1; hoặc tách các FR này thành hai nửa R1/R3.
2. Addendum §1: sửa «độ phủ nhánh khoảng 86%» thành «statement 85,8%, nhánh 70,6%, gộp 82%». FR-39: ghi rõ chỉ số đo.
3. FR-16: viết lại dòng `commitSha` (B1). FR-17: thêm đường dựng bản giả cho test (B2) và allowlist có lý do (A3). FR-19: `release build` từ wheel phải từ chối (B3). FR-38: bỏ số đếm cứng, thêm drift adapter (B4).
4. FR-11 / addendum: thêm file tracked đang sửa và file staged vào cơ chế `changed`, chốt mốc mặc định, xử lý file xoá/đổi tên (A1).
5. FR-10: chốt gốc tin cậy (a) là bắt buộc; nêu hành vi mẫu CI khi nhánh gốc chưa có Lock (A4).
6. FR-40: thêm formatter và giới hạn độ dài dòng; quyết định thời điểm tách `lifecycle.py` so với R1.
7. Ghi rõ vào §7.2 (ngoài phạm vi) hoặc thêm hệ quả cho: mutation testing thật (TP-09), file sinh lớn đang track (TP-19), lint npm (TP-20).
