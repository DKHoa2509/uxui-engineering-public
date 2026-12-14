---
title: UXUI Engineering Framework v4 — từ alpha.1 tới beta dùng được trên repo thật
status: final
created: 2026-12-11
updated: 2026-12-12
---

# PRD: UXUI Engineering Framework v4 — từ alpha.1 tới beta dùng được trên repo thật

## 0. Mục đích tài liệu

PRD này dành cho chủ sở hữu Framework, người bảo trì và các workflow phía sau (kiến trúc, epics, thi công). Nó thay `docs/SPEC.md` và `docs/PLAN.md` làm nguồn yêu cầu cho giai đoạn `4.0.0-alpha.2` → `4.0.0-beta.1`; hai file cũ giữ làm lịch sử.

Nguồn: audit ngày 2026-12-11 tại commit `a1e18fb` (thư mục `research/audit-2026-12-11/`, ID `LC-*`, `MV-*`, `TP-*`, `SA-*`, `CT-*`, `E2E-*`, `DOC-*`) và khảo sát Chuẩn đích (`research/target-repo.md`, ID `TR-*`). `AUD-*` là ID của sổ audit v3 (`governance/audit-register.md`). Mỗi FR ghi ID phát hiện mà nó đóng. Cơ chế và cách sửa nằm trong các file audit và `addendum.md`.

Cấu trúc: từ vựng chốt ở §3; tính năng ở §4 với FR đánh số toàn cục và mỗi FR thuộc đúng một bản phát hành (§7). FR-51…FR-58 được thêm sau khảo sát Chuẩn đích và sau reviewer gate nên nằm xen trong §4. Chủ sở hữu đã giao toàn quyền quyết định cho người soạn; mọi ngưỡng số do người soạn đặt đều gắn `[ASSUMPTION]` và gom ở §11.

## 1. Tầm nhìn

Một dev cài Framework vào Consumer repo bằng một lệnh, và từ đó mọi agent lập trình trong repo đó thiết kế, viết và kiểm UI theo cùng một bộ Rule và token, với kết quả kiểm do máy chạy lại được mà không cần mô hình AI.

Bản `4.0.0-alpha.1` có nền đúng: công thức contrast và ánh xạ WCAG chính xác, kiểm ZIP chặt, dry-run không ghi byte nào, build tái lập. Nhưng audit cho thấy ba khoảng trống chặn việc dùng thật. `update` và `rollback` có thể ghi đè hoặc xoá Customer file. `verify` chạy mã do chính Consumer repo cung cấp và trả `NOT_RUN` khi gặp file `.ts` hoặc `.tsx` trong `sourceRoots`. Tài liệu trạng thái ghi PASS ở những chỗ audit tái hiện được lỗi.

Luận điểm đặt cược: một framework kiểm UI chỉ có giá trị khi người dùng tin được ba điều, theo thứ tự này. Nó không phá repo của họ (R1). Chữ PASS của nó là thật (R1). Nó chạy được trên stack họ đang dùng mà không bắt họ viết lại (R2). Sau đó mới tới bằng chứng tự sinh (R3) và Rule kiểm được bằng máy nhiều hơn (R4).

## 2. Người dùng mục tiêu

### 2.1 Việc cần làm

- Khi thêm Framework vào repo đang chạy, tôi muốn chắc chắn không file nào của tôi bị đổi ngoài những gì kế hoạch đã liệt kê, để dám chạy `--apply`.
- Khi repo đã có hệ token và gate riêng, tôi muốn Framework ánh xạ vào cái đang có và chỉ chặn vi phạm mới, để không phải viết lại mã cũ.
- Khi agent sửa UI, tôi muốn nó tự biết Rule nào áp dụng cho việc đang làm và tự kiểm lại bằng lệnh, để tôi không phải nhắc.
- Khi đọc chữ PASS, tôi muốn biết chính xác file nào đã được kiểm, bằng Check nào, và phần nào chưa kiểm.
- Khi bảo trì Framework, tôi muốn CI chặn mọi lệch giữa tài liệu, file sinh và mã trước khi phát hành.

### 2.2 Không phải người dùng (giai đoạn này)

- Tổ chức bên ngoài cài Framework từ registry công khai.
- Đội native iOS/Android cần kiểm tự động.
- Người cần chứng nhận WCAG hay chứng nhận bảo mật.

### 2.3 Hành trình chính

Minh, Lan và Quân là ba vai; hiện cùng một chủ sở hữu đảm nhiệm.

- **UJ-1. Minh cài Framework vào monorepo Chuẩn đích mà không mất gì.** Minh bảo trì một monorepo pnpm gồm chín app Vite + React + Tailwind 3, đã có `CLAUDE.md`, BMAD, Skill riêng, hệ token riêng và hàng chục gate kiểm UI tự viết. Anh chạy `uxui init --dry-run`, đọc danh sách file sẽ tạo hoặc gộp, thấy từng App scope được nhận diện đúng stack và Source adapter, khai Token bridge tới token sẵn có, ghi Baseline cho vi phạm cũ, rồi chạy `--apply`. Vài tuần sau anh `update` lên bản mới, sửa tay một Skill, rồi `rollback`. Ở mọi bước, Customer file còn nguyên; lệnh nào đụng tới chúng đều dừng với Reason code và chỉ rõ file.
- **UJ-2. Phiên Claude Code của Minh sửa một bảng dữ liệu và tự kiểm.** Agent nhận yêu cầu bằng tiếng Việt «thêm bộ lọc cho bảng đơn hàng». Nó gọi `uxui context --task` và nhận đúng nhóm Rule về bảng, form và accessibility trong vài KB. Nó sửa file `.tsx`, chạy `uxui verify --scope changed` khi chưa commit, nhận FAIL với ba vị trí dùng màu thô trong class Tailwind, sửa, chạy lại và báo `NO_NEW_ISSUES` nếu kiểm đủ phần chọn hoặc `PARTIAL` nếu còn phần chưa kiểm, kèm danh sách file đã kiểm, số Issue còn trong Baseline và phần chưa kiểm. Nó không báo PASS, vì lượt `--scope changed` không bao giờ `PASS` (luôn mang `SCOPE_EXCLUDED` `partial-scope`) và repo này còn Baseline.
- **UJ-3. Lan phát hành một bản Framework.** Lan gộp thay đổi; CI dựng lại mọi file sinh và so với git, cài wheel vào môi trường sạch, chạy bộ trình duyệt và Bộ hồi quy âm, cài thử từng Host adapter. Bản phát hành chỉ chứa file đã commit. Bảng tương thích được sinh từ kết quả của chính lượt CI đó.
- **UJ-4. Quân đọc bằng chứng trước khi cho thêm repo dùng.** Quân mở báo cáo xác minh, chọn ngẫu nhiên ba dòng PASS và chạy lại lệnh ghi bên cạnh; cả ba cho cùng kết quả. Anh mở bảng phát hiện audit: mỗi phát hiện critical hoặc high hoặc có tên test hồi quy đang pass, hoặc ghi rõ bản phát hành sẽ đóng nó.

## 3. Từ vựng

**Đối tượng**
- **Framework** — repo `uxui-engineering`: Rule, token, Skill, CLI `uxui`, MCP server.
- **Bản cài CLI** — gói Python `uxui` đã cài trên máy người dùng, gồm mã và dữ liệu Framework đi kèm.
- **Consumer repo** — repo ứng dụng đã hoặc sẽ cài Framework.
- **Chuẩn đích** — Consumer repo thật dùng làm thước đo.
- **Reference consumer** — app mẫu nằm trong Framework (`consumers/*`), dùng cho test và minh hoạ.
- **Runtime** — bản dữ liệu Framework đã cài trong Consumer repo. Chỉ là dữ liệu; không bao giờ là mã được chạy.
- **Lock** — file ghi phiên bản, Kênh và digest của Runtime trong Consumer repo. Giá trị digest ghi trong Lock gọi là **Pin**.
- **Kênh** — `stable`, `preview` hoặc `dev`.
- **Trust catalog** — danh mục digest của các bản phát hành đã biết, đi kèm Bản cài CLI.
- **Artifact manifest** — danh sách file kèm hash bên trong một Release artifact hoặc Runtime.
- **Ownership manifest** — danh sách Managed file và Managed block kèm hash trong Consumer repo.
- **Managed file** — file do Framework tạo, có trong Ownership manifest, nội dung còn khớp hash.
- **Modified managed file** — file có trong Ownership manifest nhưng nội dung đã bị sửa tay.
- **Unmanaged file** — file trong Consumer repo không có trong Ownership manifest.
- **Customer file** — mọi phần do khách hàng sở hữu, gồm Unmanaged file, Modified managed file, file `seeded` (Framework chỉ khởi tạo một lần) và phần ngoài Managed block của file hướng dẫn (AD-8).
- **Managed block** — đoạn có marker do Framework chèn vào file hướng dẫn của Host.
- **Release artifact** — wheel, các file ZIP, Artifact manifest, SBOM và checksum do `uxui release build` tạo.

**Hành vi**
- **Lệnh ghi** — `init`, `install`, `update`, `rollback`, `uninstall`, `repair`, `baseline` và `tokens export` khi ghi vào Consumer repo (AD-6).
- **Giao dịch** — một lượt chạy Lệnh ghi có `--apply`, có Journal.
- **Journal** — bản ghi trạng thái Giao dịch dùng để phục hồi khi gián đoạn.
- **Backup slot** — bản lưu Runtime và cấu hình của một phiên bản đã cam kết thành công.
- **Trạng thái nhất quán** — Runtime khớp Pin, Ownership manifest khớp file trên đĩa, không còn Journal dở.
- **Envelope** — đối tượng JSON mà mọi lệnh trả về khi có `--json`.
- **Reason code** — mã lỗi có cấu trúc trong Envelope, quyết định exit code.

**Kiểm tra**
- **Rule** — một điều khoản có ID ổn định trong rulebook (ví dụ `FND-001`), mức MUST/SHOULD/MAY.
- **Luật dự án** — quy định thiết kế riêng của Consumer repo; không phải Rule.
- **Check** — một phép kiểm do máy chạy, có tên, gắn với một hoặc nhiều Rule.
- **Issue** — một vi phạm do Check tìm ra, có file, dòng, Rule ID và tên Check.
- **Source adapter** — phần của verifier hiểu một loại file nguồn (CSS, HTML, JSX/TSX…).
- **Profile** — nhóm sản phẩm quyết định tập Rule mà `context` đưa cho agent (ví dụ `saas-erp-crm`); Profile không đổi tập Check hay trạng thái của verify.
- **App scope** — một đơn vị cấu hình trong Consumer repo (một app hoặc một package UI của monorepo) có Profile, `sourceRoots` và Source adapter riêng.
- **File UI** — file của project (file git liệt kê dưới gốc project: đã track, chưa track, và file trong git submodule đã có trong cây làm việc; file đã track luôn được tính dù khớp `.gitignore`, chỉ file chưa track khớp `.gitignore` được track mới bị bỏ) có đuôi thuộc danh sách đuôi File UI của Framework (`.tsx`, `.jsx`, `.css`, `.html`, `.htm`, `.vue`, `.svelte`, `.astro`, `.mdx`, `.scss`, `.sass`, `.less`, `.pcss`, `.postcss`, `.styl`, `.stylus`; so khớp không phân biệt hoa thường), không khớp glob test/story mặc định của Framework (file khớp glob đó mà đạt được qua đồ thị import từ một file ngoài glob, kể cả bắc cầu, qua `require()` hay alias `paths` của `tsconfig`, vẫn là File UI). Định nghĩa không phụ thuộc cấu hình của repo: File UI không được kiểm trong một lượt vì khai báo của repo (`sourceRoots`, `inScope: false`, `excludeGlobs`, `generatedRoots`) hoặc vì lượt chỉ chọn một phần file (`--scope changed`/`staged`) là khoảng miễn `SCOPE_EXCLUDED`; File UI không có Source adapter là `UNSUPPORTED`. Danh sách đuôi thuộc Framework, repo không bớt được. File `.ts`/`.js` không phải File UI nhưng vẫn bị Check `raw-literal-sweep` quét giá trị thô (FR-22); `.svg` độc lập là asset, không phải File UI và không bị quét, Envelope đếm chúng trong `svgAssetCount` (đã quyết 2026-12-12). Thư mục Runtime `vendor/rulebook/` chỉ không tính khi project có Lock tin cậy.
- **Scope** — phạm vi verify: `full`, `changed` hoặc `staged`.
- **Token bridge** — bảng do Consumer repo khai, ánh xạ token sẵn có của repo sang vai trò token của Framework. Token bridge **đã được phê duyệt** khi ghi người sở hữu và người duyệt khác nhau cùng ngày duyệt hợp lệ và `approvedDigest` khớp nội dung hiện tại (FR-51); token khai trong đó không sinh Issue `FND-001`. Phê duyệt do chính repo ghi, nên repo đang dùng Token bridge không bao giờ nhận `PASS`. Token bridge **đang dùng** ở một App scope khi có ít nhất một ánh xạ hiệu lực cho App scope đó; file Token bridge chưa có ánh xạ nào thì không đang dùng và không ảnh hưởng kết quả.
- **Baseline** — danh sách Issue đã có tại thời điểm chấp nhận, ghi lại để verify chỉ chặn Issue mới. Baseline khác rỗng nghĩa là repo chưa đạt chuẩn.
- **Verify gói** — `uxui verify --package`, kiểm chính Framework.
- **Bộ hồi quy âm** — bộ case đưa đầu vào hỏng vào verifier và chờ bị từ chối (tên cũ: «mutation»).
- **Task hint** — chuỗi mô tả việc đang làm, dùng để lọc Rule.

**Agent**
- **Host** — công cụ agent lập trình: Claude Code, Codex, Gemini CLI, Antigravity, Cursor, Copilot.
- **Host adapter** — gói khai báo và cấu hình để một Host nhận Skill.
- **Skill** — một thư mục `SKILL.md` theo chuẩn Agent Skills.
- **Projection** — bản sao Skill đặt vào thư mục mà Host đọc trong Consumer repo.
- **Hợp đồng workflow** — file dữ liệu khai danh mục Skill, chế độ ghi, Task hint mặc định và quyền tự kích hoạt.

**Trạng thái kết quả của verify**

| Trạng thái | Nghĩa | Exit |
|---|---|---|
| `PASS` | Mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue nào và không có khoảng miễn nào | 0 |
| `NO_NEW_ISSUES` | Không có Issue mới, nhưng chưa đạt chuẩn rulebook vì còn ít nhất một khoảng miễn: cấu hình khác file ở gốc project, Check bị tắt, còn File UI của project không được kiểm vì khai báo của repo hoặc vì lượt chỉ chọn một phần file (`--scope changed`/`staged`), đang dùng Token bridge (đã ghi phê duyệt hay chưa), Baseline khác rỗng, ngoại lệ đang hiệu lực | 0; với `--release` là 1 (riêng khi khoảng miễn duy nhất là ngoại lệ đang hiệu lực: 0, theo Rule `EXC-003`) |
| `N/A` | Không có gì để kiểm trong Scope (kèm Reason code) | 0 |
| `PARTIAL` | Không có Issue mới, nhưng một phần phạm vi bắt buộc chưa được kiểm | 0; với `--release` là 3 |
| `FAIL` | Có Issue mới (không nằm trong Baseline, không thuộc ngoại lệ còn hạn) | 1 |
| `NOT_RUN` | Không kiểm được vì thiếu điều kiện chạy | 3 |
| `BLOCKED` | Từ chối kiểm vì lỗi tin cậy hoặc xung đột | 4 |
| `ERROR` | Lệnh không chạy được: đầu vào sai (exit 2) hoặc lỗi nội bộ (exit 5) | 2 hoặc 5 |

Khi nhiều điều kiện cùng xảy ra, trạng thái gộp lấy theo thứ tự `BLOCKED` > `FAIL` > `NOT_RUN` > `PARTIAL` > `NO_NEW_ISSUES` > `PASS` > `N/A`. `PASS` chỉ có một nghĩa ở mọi repo và mọi chế độ: mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào. `PASS` không nói gì về Rule chưa có Check tầng `static`; Envelope ghi số Rule đó trong `rulesNotStaticallyChecked`. `PASS` cũng không nói gì về: file nằm ngoài gốc project (`--project` trỏ vào thư mục con là hợp lệ khi không có `--release`, Envelope ghi `projectRoot` là đường dẫn của gốc project tương đối so với gốc git; `--release` chỉ chạy khi gốc project trùng gốc git, hoặc khi không có git và `projectRoot` là `null`); file `.svg` độc lập (asset, đếm trong `svgAssetCount`; SVG viết trong JSX hay HTML vẫn được kiểm); Rule, token và cặp contrast của bản rulebook khác bản Runtime đã Pin (`PASS` là đạt bản rulebook đã Pin, Envelope ghi `runtimeVersion`; Pin cũ hơn Bản cài CLI chỉ là cảnh báo `RUNTIME_OLDER_THAN_CLI`, Pin thấp hơn bản tối thiểu mà Bản cài CLI hỗ trợ bị chặn với `RUNTIME_UNSUPPORTED`); và kết quả nhận qua một MCP server do repo tự khai thay cho Bản cài CLI. Lượt chỉ là `PASS` khi `conformanceGaps` rỗng và các trường sau của Envelope đều bằng 0 hoặc rỗng: `uncoveredUiFileCount`, `outOfScopeAppScopes`, `partiallyCheckedFiles`, `unanalyzedClassExpressions`, `tokenBridgeInUse`, `bridgedTokenUsageCount`, `contrastPairsNotEvaluated`, `classContrastNotEvaluated`. Khoá cấu hình chỉ được làm Check chặt hơn mặc định của Framework; không cờ hay cấu hình nào biến `NO_NEW_ISSUES` hay `FAIL` thành `PASS`. Mọi Envelope của verify, ở mọi trạng thái, có trường `conformanceGaps` liệt kê từng khoảng miễn kèm số lượng; trường này rỗng khi không có khoảng miễn. Khoảng miễn tính theo các App scope được chọn và phần chung của project (FR-53), kể cả khi Scope file không chạm tới mục được miễn: lượt `--scope changed` có file đổi trên App scope còn Baseline đạt tối đa `NO_NEW_ISSUES`. Lượt `--scope changed` hay `--scope staged` không bao giờ `PASS`: Scope file có ít nhất một file thì lượt mang `SCOPE_EXCLUDED` với `detail` `partial-scope`, nên lượt kiểm đủ phần đã chọn, không có Issue mới là `NO_NEW_ISSUES`, exit 0. `--release` chỉ chạy với `--scope full` toàn project, không kèm `--app-scope`, và phải ở gốc git nếu có git; tổ hợp khác là `ERROR`, exit 2, `INVALID_SCOPE`. Khi một lượt vừa `PARTIAL` vừa có khoảng miễn thì `PARTIAL` thắng theo thứ tự gộp. Ngoại lệ có hạn theo quy trình `EXC-002` của rulebook được liệt kê riêng như ở alpha.1 và là khoảng miễn ở mọi `tier`: repo có ngoại lệ đang hiệu lực đạt tối đa `NO_NEW_ISSUES`. Ở `strict`, thực sự miễn một Issue làm lượt `FAIL`. `ERROR` không tham gia thứ tự gộp vì lượt kiểm không chạy.

## 4. Tính năng

### 4.1 Vòng đời ghi file an toàn — R1

**Mô tả:** Mọi Lệnh ghi lập kế hoạch từ cùng một ảnh chụp trạng thái, kiểm quyền sở hữu từng đường dẫn, rồi cam kết dưới khoá. Customer file không bao giờ bị ghi đè hay xoá. Giao dịch gián đoạn luôn về được Trạng thái nhất quán. Realizes UJ-1.

#### FR-1: Không ghi đè Unmanaged file

Mọi Lệnh ghi từ chối khi một đường dẫn sắp ghi đang là Unmanaged file. Đóng `LC-01`, `LC-06`.

**Hệ quả kiểm được:**
- `update` sang bản có thêm Skill trùng đường dẫn với file khách tự viết → exit 4, Reason code `UNMANAGED_COLLISION`, file khách không đổi byte nào.
- Managed block có sẵn mà Ownership manifest không theo dõi và nội dung khác bản sắp ghi → exit 4, cùng Reason code.
- File hướng dẫn có số cặp marker cùng ID khác 1 → exit 4, Reason code `AMBIGUOUS_MANAGED_BLOCK`.

#### FR-2: Không mất chỉnh sửa trên Modified managed file

`update`, `rollback` và `init` chạy lại đều dừng khi có Modified managed file thuộc nguồn lệnh định quản lý (AD-8). Đóng `LC-02`.

**Hệ quả kiểm được:**
- Sau một lần update thành công, sửa một `SKILL.md` đã cài rồi `rollback --to <phiên bản trước> --apply` → exit 4, Reason code `MODIFIED_MANAGED_FILE`, nội dung sửa còn nguyên.
- Kế hoạch dry-run của cả ba lệnh liệt kê Modified managed file trước khi người dùng chạy `--apply`.

#### FR-3: Hai Giao dịch đồng thời cho kết quả như chạy tuần tự

Hai Giao dịch chạy đồng thời trên một Consumer repo kết thúc ở trạng thái mà một thứ tự chạy lần lượt nào đó cũng cho ra. Đóng `LC-03`.

**Hệ quả kiểm được:**
- Hai `update` song song tới hai phiên bản khác nhau, lặp 20 lần: sau mỗi lần Consumer repo ở Trạng thái nhất quán; phiên bản cuối không bao giờ thấp hơn một phiên bản đã cam kết, trừ khi có cờ cho phép hạ.
- Giao dịch có kế hoạch lập trên trạng thái đã bị Giao dịch khác thay đổi → exit 4, Reason code `STALE_PLAN`.
- Sau mỗi cam kết, Runtime được kiểm toàn vẹn so với Pin; sai thì tự hoàn tác và exit 5 với Reason code `POSTCONDITION_FAILED` (lỗi nội bộ).
- Backup slot chỉ được dùng để `rollback` khi digest Runtime trong slot khớp Pin của chính slot.

#### FR-4: Chạy lại `init`/`install` không hạ phiên bản

`init` và `install` trên Consumer repo đã cài áp cùng các chốt hạ phiên bản, đổi major và đổi Kênh như `update`. Đóng `LC-04`, `LC-13`.

**Hệ quả kiểm được:**
- Repo đang ở alpha.2, chạy `init --apply` bằng Bản cài CLI alpha.1 → exit 4, không đổi gì.
- `init` chạy lại có thay Runtime thì tạo Backup slot cho phiên bản cũ.
- `install --version X` với Release artifact có phiên bản khác X → exit 4, Reason code `VERSION_MISMATCH`. Phiên bản so sánh lấy từ Artifact manifest.
- Cài từ source cục bộ ghi Lock với Kênh `dev`; không nhận `--version` tuỳ ý.

#### FR-5: Journal không thể bị lợi dụng và luôn phục hồi được

Phục hồi Giao dịch chỉ đụng tới file mà chính Giao dịch đó đã tạo hoặc thay. Đóng `LC-05`, `LC-09`, `LC-10`.

**Hệ quả kiểm được:**
- Journal giả liệt kê `README.md` trong danh sách file → Lệnh ghi kế tiếp exit 4, `README.md` còn nguyên.
- Journal bị cắt cụt → `uxui repair --apply` đưa repo về Trạng thái nhất quán; `doctor` chỉ tới lệnh này.
- Ngắt tiến trình ở từng trạng thái có tên của Journal: Lệnh ghi kế tiếp phục hồi về Trạng thái nhất quán, không để lại bản Runtime tạm mồ côi.
- Phục hồi không dừng ở lỗi đầu tiên: khôi phục Runtime trước, rồi từng file, gom lỗi; không đổi quyền truy cập của file được khôi phục.
- Journal và Lock được ghi nguyên tử.
- Journal hợp lệ do alpha.1 để lại được phục hồi đúng.
- Thư mục Giao dịch được loại khỏi git bằng một file ignore nằm trong thư mục do Framework sở hữu; `.gitignore` gốc không bị sửa.

#### FR-6: Backup đáng tin

Backup slot chỉ được tạo từ Giao dịch đã cam kết; Giao dịch thất bại không đẩy slot tốt ra khỏi hạn giữ. Đóng `LC-07`, `LC-15`.

**Hệ quả kiểm được:**
- Sau ba lần `update` thất bại liên tiếp, `rollback` về phiên bản trước vẫn thành công.
- `rollback --to` chỉ nhận chuỗi SemVer đầy đủ và so khớp chính xác với phiên bản ghi trong slot.
- Số slot giữ lại đọc từ cấu hình; mặc định 2 (giữ theo quyết định D-09 của alpha.1).

#### FR-7: Release artifact được kiểm trọn vẹn một lần

Nội dung được cài luôn có đúng digest đã kiểm; mọi file trong Release artifact và trong Runtime phải có trong Artifact manifest. Đóng `LC-08`, `LC-12`, `LC-16`.

**Hệ quả kiểm được:**
- Thay file ZIP trên đĩa ngay sau bước băm → nội dung được cài vẫn là bản đã băm, hoặc lệnh dừng; không bao giờ cài nội dung chưa băm.
- Release artifact chứa `node_modules/x.js` hoặc `.git/hooks/y` không có trong Artifact manifest → exit 4.
- Thêm `node_modules/inject.js` vào thư mục Runtime sau khi cài → `status` báo Runtime không khớp Pin.
- Tên file dành riêng trên Windows, tên kết thúc bằng dấu chấm hoặc khoảng trắng, và cặp tên trùng nhau sau chuẩn hoá Unicode bị từ chối trên mọi hệ điều hành.

#### FR-8: Sở hữu và dọn dẹp rõ ràng

Cấu hình là nguồn duy nhất cho danh sách Host và Kênh; gỡ cài không để lại rác. Đóng `LC-10`, `LC-11`, `LC-17`, `LC-18`.

**Hệ quả kiểm được:**
- Người dùng đổi danh sách Host trong cấu hình rồi `update`: Projection và Managed block của Host bị bỏ được gỡ sạch; Lock khớp cấu hình. Không Lệnh ghi nào tự sửa cấu hình sau khi `init` tạo nó.
- `uninstall --apply` xoá thư mục rỗng do Framework tạo; có tuỳ chọn xoá Backup slot.
- `update`, `rollback`, `uninstall`, `repair` trên thư mục chưa cài → exit 2, không tạo file.
- Không Lệnh ghi nào tự leo lên thư mục cha để tìm repo đã cài; `--project` phải trỏ đúng gốc.
- File hướng dẫn là symlink tới một file hướng dẫn khác trong cùng repo: kế hoạch nêu rõ, Managed block được ghi một lần. Mọi symlink khác vẫn bị từ chối.

#### FR-9: Exit code đúng hợp đồng cho lỗi dự kiến

Mọi lỗi dự kiến ánh xạ tới exit 1–4 qua Reason code; exit 5 chỉ dành cho lỗi nội bộ. Đóng `LC-14`, `LC-19`.

**Hệ quả kiểm được:**
- File hướng dẫn không phải UTF-8 → exit 4 kèm hướng dẫn.
- Cấu hình là mảng JSON → exit 2.
- Release artifact có file trùng tên với thư mục → exit 4.
- Trên Windows, lỗi hệ thống không phải tranh chấp khoá không bị coi là «đang có tiến trình khác».

### 4.2 Verify đáng tin — R1

**Mô tả:** Chữ PASS chỉ có nghĩa khi mã kiểm thuộc về Bản cài CLI và dữ liệu Rule đến từ nguồn tin được, không do repo đang bị kiểm tự khai. Realizes UJ-2, UJ-4.

#### FR-10: Verify không chạy mã và không tin dữ liệu do Consumer repo tự khai

`uxui verify` qua CLI hay MCP chỉ thực thi mã trong Bản cài CLI. Runtime chỉ được đọc như dữ liệu, và chỉ khi digest của nó có trong Trust catalog hoặc bằng digest dữ liệu đi kèm chính Bản cài CLI. Đóng `MV-01`, `TP-13`, `DOC-03`.

**Hệ quả kiểm được:**
- Thay script verifier trong thư mục Runtime bằng script ghi file rồi gọi verify → không file nào được tạo.
- Sửa dữ liệu Runtime (ví dụ hạ mức một Rule) và sinh lại Artifact manifest lẫn Lock cho khớp → `BLOCKED`, Reason code `UNTRUSTED_RUNTIME`.
- Envelope có trường `runtimeTrust` với một trong các giá trị: `catalog`, `local-dev`, `cli-bundled`.
- Consumer repo chưa có Lock: verify thường dùng dữ liệu đi kèm Bản cài CLI và ghi `runtimeTrust: cli-bundled`; verify với `--release` → `BLOCKED`.
- Mẫu CI cho Consumer repo cài Bản cài CLI từ nguồn đã pin; nó không chạy file nào trong thư mục Runtime.

#### FR-11: Scope `changed` và `staged` đúng

Scope `changed` gồm mọi file khác với một mốc git, kể cả file đã sửa chưa commit và file chưa track. Scope `staged` kiểm đúng nội dung đã stage. Đóng `MV-02`, `TP-02`, `TR-11`.

**Hệ quả kiểm được:**
- File lỗi trong thư mục chưa track → FAIL.
- File đã track, đang sửa, chưa commit → được kiểm.
- File stage một phần: Scope `staged` kiểm nội dung trong index, không phải nội dung trên đĩa.
- Không có file nào đổi → `N/A`, Reason code `NO_CHANGED_FILES`.
- Project là thư mục con của một git repo và tên file có dấu tiếng Việt vẫn khớp đúng.
- Với `changed` và `staged`, không có git → `NOT_RUN`, Reason code `NO_GIT`. Mốc không tồn tại → exit 2, Reason code `BASE_NOT_FOUND`.
- Mốc mặc định là điểm rẽ nhánh với nhánh upstream; không có upstream thì là `HEAD`. `[ASSUMPTION: mốc mặc định]`
- Envelope liệt kê `changedFiles` và số Issue ngoài Scope bị lược.
- Từ R2, file đổi trong danh sách quét FR-22 được tính trong `scopeFileCount` dù không phải File UI. `changed` dùng cây làm việc, `staged` dùng nội dung trong index cho cả file và đầu vào phân giải đã track (AD-13). File không đổi có thể cung cấp ngữ cảnh, Issue riêng của nó không làm hỏng lượt hẹp. Chỉ sửa một file `.ts` ngoài `sourceRoots` có màu thô vẫn cho `FAIL`.
- Lượt `changed` hay `staged` không bao giờ trả `PASS`: Scope file khác rỗng, kiểm đủ và không có Issue mới → `NO_NEW_ISSUES`, exit 0, `conformanceGaps` có `SCOPE_EXCLUDED` với `detail` `partial-scope` và `count` là số File UI khác nhau không được kiểm trong lượt, lấy hợp của mọi nguồn, gồm File UI của App scope được chọn nằm ngoài Scope file (tối thiểu 1); hook pre-commit vẫn qua.
- `--release` kèm `--scope changed` hay `--scope staged` → `ERROR`, exit 2, Reason code `INVALID_SCOPE`.

#### FR-12: Envelope tự mô tả

Mọi Envelope của verify nêu file đã kiểm theo từng Source adapter, file `UNSUPPORTED`, Check đã chạy, Check đã tắt, số Issue trong Baseline và Reason code. Ở R1 chỉ có Source adapter CSS và HTML hiện hữu. Đóng `MV-15`, `MV-20`, `TP-14`.

**Hệ quả kiểm được:**
- Exit code được suy từ trạng thái và Reason code theo bảng ở §3, không từ nội dung chuỗi lỗi.
- Verifier quá thời gian → `NOT_RUN`, Reason code `TIMEOUT`; thời gian chờ đọc từ cấu hình.
- Có tuỳ chọn lược đường dẫn tuyệt đối khỏi Envelope.
- Có đầu ra SARIF. Đóng thêm `TR-11`.

### 4.3 MCP server chỉ đọc — R1 và R4

**Mô tả:** MCP server là cửa đọc cho Host. Nó không được chết vì input xấu và không được làm lệch cam kết chỉ đọc. Realizes UJ-2.

#### FR-13: Bền với input xấu và công bố tính chỉ đọc — R1

Server xử lý mọi dòng JSON-RPC mà không dừng tiến trình, kiểm tham số theo schema đã công bố, và công bố mọi tool là chỉ đọc. Đóng `MV-03`, `MV-04`, `MV-05`, `MV-18`.

**Hệ quả kiểm được:**
- Message có `method` không phải chuỗi → lỗi `-32600`; request kế tiếp vẫn được trả lời.
- Notification (message hợp lệ không có `id`) không bao giờ nhận phản hồi.
- Tham số sai kiểu (`{"release": "false"}`), sai giá trị liệt kê hoặc thừa trường bị từ chối bằng lỗi có cấu trúc theo đặc tả MCP đích; không tham số nào bị ép kiểu ngầm.
- Dòng dài hơn 4 MiB → lỗi, server tiếp tục chạy. `[ASSUMPTION: giới hạn 4 MiB]`
- Mọi tool công bố thuộc tính chỉ đọc theo đặc tả.

#### FR-14: Đúng project, không cắt hỏng dữ liệu — R1

Tool và resource đều phân giải theo project được chỉ định; kết quả dài được phân trang. Đóng `MV-08`, `MV-16`, `MV-17`.

**Hệ quả kiểm được:**
- `projectPath` tương đối được phân giải theo gốc `--project`.
- Ở chế độ nhiều repo, resource cấu hình trả đúng dữ liệu của project được hỏi.
- Mọi phản hồi là JSON hợp lệ; danh sách Rule trả theo trang, mặc định 50 Rule mỗi trang. `[ASSUMPTION: 50 mỗi trang]`

#### FR-15: Theo kịp đặc tả MCP hiện hành — R4

Server thương lượng phiên bản giao thức với client theo đặc tả hiện hành và vẫn phục vụ client dùng cách bắt tay của bản trước. Đóng `MV-07`.

**Hệ quả kiểm được:**
- Client dùng bản đặc tả `2026-07-28` (phiên bản đi theo từng request, có `server/discover`) và client dùng cách bắt tay `initialize` của bản `2025-11-25` đều gọi được mọi tool. Hai mốc này đã xác minh ngày 2026-12-11 (`research/tech-verification-2026-12-11.md`).
- Tool trả dữ liệu có cấu trúc kèm schema đầu ra.
- Có resource theo mẫu cho từng Rule.

### 4.4 Phát hành và đóng gói — R1 và R3

**Mô tả:** Release artifact chỉ chứa thứ đã được review, Bản cài CLI cài được bằng đường chuẩn của Python, và build dựng lại được byte-giống-byte. Realizes UJ-3.

#### FR-16: Chỉ đóng gói file đã commit — R1

`uxui release build` lấy nội dung từ git tại commit đang build. Đóng `MV-06`, `TP-03`.

**Hệ quả kiểm được:**
- Có `.env` và `.claude/settings.local.json` chưa track trong cây làm việc → không file nào xuất hiện trong bất kỳ ZIP nào.
- Cây làm việc bẩn → build dừng. Có cờ cho phép; khi đó Artifact manifest ghi `commitSha` kèm hậu tố `+dirty` và Kênh `dev`.
- Không có hậu tố `+dirty` thì nội dung ZIP khớp chính xác commit ghi trong Artifact manifest.

#### FR-17: Một nguồn phiên bản — R1

Phiên bản được khai ở một chỗ; mọi nơi khác sinh từ đó. Đóng `MV-19`, `TP-04`, `TP-05`, `CT-13`, `DOC-06`.

**Hệ quả kiểm được:**
- Một test kiểm mọi file trong danh sách đóng dấu và fail khi có chuỗi phiên bản lệch nguồn phiên bản. Tài liệu lịch sử, Trust catalog và sổ audit v3 không thuộc danh sách đóng dấu.
- Mọi nơi mang phiên bản trong Release artifact đều do generator đóng dấu từ nguồn phiên bản; một test mở artifact và so tất cả.
- Build với `--version` khác nguồn phiên bản → exit 2, Reason code `RELEASE_VERSION_MISMATCH`. Fixture hai bản phát hành trong test dựng từ hai commit.
- Workflow phát hành dừng khi tag khác phiên bản nguồn.

#### FR-18: Dependency khoá và build tái lập đa hệ điều hành — R3

Dependency được khoá kèm hash ở một lockfile; SBOM sinh từ lockfile; cùng commit cho cùng checksum trên Linux, macOS và Windows. Đóng `MV-12`, `MV-14`, `TP-12`, `TP-17`.

**Hệ quả kiểm được:**
- CI build trên ba hệ điều hành và so `SHA256SUMS`.
- SBOM gồm cả dependency bắc cầu, có hash, qua được kiểm schema CycloneDX.
- Lượt quét lỗ hổng tại thời điểm phát hành không còn mục đã có bản sửa.

**Ghi chú:** lỗ hổng đã biết của dependency test (`TP-12`) được vá ngay ở R1 bằng một dòng pin; lockfile và SBOM ở R3.

#### FR-19: Bản cài CLI từ wheel chạy đầy đủ — R1

CLI cài không ở chế độ editable vẫn có toàn bộ mã verifier và dữ liệu Framework. FR-10 phụ thuộc FR này. Đóng `TP-01`.

**Hệ quả kiểm được:**
- Cài wheel vào môi trường sạch: `uxui verify --package`, `uxui init --dry-run` và `uxui skills list` (đủ số Skill trong danh mục) đều đúng.
- Thiếu dữ liệu Framework → mọi lệnh dừng với lỗi rõ; không lệnh nào trả exit 0 với kết quả rỗng.
- `uxui release build` chạy ngoài một git checkout của Framework → dừng với lỗi rõ.
- CI có job cài thử wheel trên ba hệ điều hành; job này thuộc FR-19.

#### FR-20: Pipeline CI và phát hành cứng — R1

Workflow không nhận input chưa kiểm và ghim action theo commit. Đóng `MV-13`, `TP-10`, `TP-11`.

**Hệ quả kiểm được:**
- Mọi action được ghim theo SHA; có cập nhật tự động cho action.
- Input phiên bản đi qua biến môi trường và được kiểm theo mẫu SemVer.
- Job có giới hạn thời gian, không giữ credential sau checkout, có nhóm concurrency.
- Workflow phát hành đã chạy thật ít nhất một lần trên bản dựng thử.
- Mẫu CI Consumer repo tải đúng wheel của bản private bằng `gh release download` với token chỉ đọc. Consumer pin phiên bản và SHA-256 độc lập với file tải về. Thiếu hoặc sai hash phải dừng trước khi cài (1.9b, 3.2). Từ R3 kiểm thêm hash các dependency theo FR-18.

**Ngoài phạm vi:** attestation nguồn gốc bản dựng. GitHub chỉ cấp tính năng này cho repo private ở gói Enterprise Cloud (đã xác minh ngày 2026-12-11); bằng chứng nguồn gốc của giai đoạn này là SHA ghim và checksum. `[ASSUMPTION: repo không thuộc Enterprise Cloud]`

### 4.5 Verify trên stack thật — R2

**Mô tả:** Verifier kiểm được Consumer repo dùng React, TypeScript và Tailwind, tôn trọng token và gate sẵn có, và chỉ chặn vi phạm mới. Realizes UJ-1, UJ-2.

#### FR-21: Mô hình Source adapter theo từng file

Mỗi File UI được giao cho Source adapter theo loại; file không có Source adapter được liệt kê là `UNSUPPORTED` và không làm dừng lượt kiểm. Đóng `E2E-01`, `E2E-02`.

**Hệ quả kiểm được:**
- Project có 1 file `.vue` và 1 file `.css` lỗi → FAIL với Issue của file CSS, kèm danh sách `UNSUPPORTED`.
- Project chỉ có CSS → được kiểm bình thường.
- Project khai `platform: no-ui` mà có File UI hoặc JSX trong tập quét FR-22 → `ERROR`, exit 2, `CONFIG_INVALID`; project `no-ui` không có cả hai vẫn nhận `N/A`.
- Còn ít nhất một File UI `UNSUPPORTED` hoặc chỉ được kiểm một phần → trạng thái cao nhất là `PARTIAL`; không có ngưỡng tỷ lệ nào cho qua. File UI của project mà repo để ngoài phạm vi (thu hẹp `sourceRoots`, glob loại, App scope ngoài phạm vi) được đếm trên toàn project và làm mọi lượt, kể cả lượt `--app-scope`, cao nhất là `NO_NEW_ISSUES` với `SCOPE_EXCLUDED`.
- `--release` chỉ chạy với `--scope full` cho toàn repo và khi gốc project trùng gốc git (hoặc không có git); kèm `--app-scope`, `--scope changed`/`staged`, hay `--project` trỏ vào thư mục con của gốc git → `ERROR`, exit 2, `INVALID_SCOPE`. Chọn App scope ngoài phạm vi → `APP_SCOPE_OUT_OF_SCOPE`; tên App scope không tồn tại → `UNKNOWN_APP_SCOPE`.

#### FR-22: Source adapter cho JSX/TSX

Verifier phát hiện giá trị thiết kế thô và lỗi accessibility tĩnh trong file JSX/TSX. Đóng `E2E-01`, `TR-04`.

**Hệ quả kiểm được:**
- Phát hiện màu thô và độ dài thô trong `style={{…}}`.
- Phát hiện class Tailwind giá trị tuỳ ý cho màu và kích thước (ví dụ `bg-[#123456]`, `text-[11px]`) trong `className` và trong lời gọi gộp class như `cn()`, `cva()`; tên hàm gộp class khai được trong cấu hình.
- Giá trị literal trong `style={…}`, trong prop `fill`, `stroke`, `color` của phần tử JSX và trong CSS-in-JS được kiểm như khai báo CSS; class trong prop `class` được đọc như `className`; class trong `@apply` được giải nghĩa như class Tailwind.
- Chuỗi class trong file `.ts` có lời gọi gộp class cũng được quét; các file này không tính vào mẫu số File UI.
- Check `raw-literal-sweep` quét mọi file mã và style được git liệt kê của project (mọi đuôi File UI, `.js`, `.mjs`, `.cjs`, `.ts`, `.mts`, `.cts`, cấu hình Tailwind và PostCSS), bất kể `sourceRoots`, `inScope`, `excludeGlobs` hay `generatedRoots`, với các loại trừ cố định theo AD-10 và kết quả theo FR-11, FR-53, tìm màu literal và độ dài literal có đơn vị trong chuỗi, template và giá trị CSS chỉ bằng lexer; trong JS/TS chỉ tính chuỗi mà cả giá trị là màu, độ dài, giá trị, khai báo hay stylesheet CSS, chuỗi class có giá trị tuỳ ý, giá trị của khoá là tên thuộc tính CSS hay prop style ở mọi độ sâu, và template có tag kiểu `styled`/`css`, nên văn xuôi như `'Issue #123'` hay `'Tầng #2'` không sinh Issue; ở vị trí style, giá trị không phải literal tĩnh (biến, lời gọi, template có biểu thức xen) được đếm vào `unanalyzedClassExpressions` nên lượt cao nhất là `PARTIAL`; màu có tên của CSS (`red`, `crimson`) và số trần ở khoá kích thước của object style (trừ khoá spacing ánh xạ tới thang theme) cũng là giá trị thô; hàm màu mà mọi kênh màu là `var()` của token hợp lệ theo FR-51 (`hsl(var(--primary) / 0.5)`) là dùng token, không phải literal; file token của Framework chỉ được miễn khi byte trùng bản tin cậy, không theo `.uxui/managed-files.json`; mỗi Issue của Check này nêu điều kiện đã trúng trong `matchRule`; literal chưa được Check chuyên biệt nào báo ở cùng vị trí sinh Issue `FND-001`. Các fixture `sx={{ color: '#ff0000' }}` của MUI, `<Box bg="#f00" p="13px">`, prop `css` của emotion, `<style>` trong JSX, styled-components hay `cva('bg-[#123456]')` trong file `.ts` ngoài `sourceRoots`, và một cấu hình Tailwind mồi bên cạnh cấu hình thật có màu thô đều cho `FAIL`, không `PASS`.
- File chỉ được kiểm một phần mang mã cấp file: `PARSE_ERROR_RECOVERED` (vùng lỗi cú pháp, kể cả file mà lexer của `raw-literal-sweep` không tách được) hoặc `CLASS_EXPRESSION_UNANALYZED` (biểu thức class hay style không phân tích tĩnh được); lượt khi đó cao nhất là `PARTIAL`.
- Phát hiện `<img>` thiếu `alt` và handler click trên phần tử không tương tác.
- Mỗi Issue có file, dòng, Rule ID và tên Check.
- Trên Chuẩn đích, ít nhất 95% File UI được một Source adapter kiểm. SM-2 dùng số đường dẫn File UI khác nhau có adapter thực chạy (kể cả kiểm một phần) chia cho toàn bộ File UI của project theo §3 trước khi áp khai báo phạm vi của repo. File bị loại, `UNSUPPORTED` hay chỉ được sweep vẫn ở mẫu số và không vào tử số. Nếu mẫu số bằng 0 thì không chứng minh được SM-2. `[ASSUMPTION: 95%]`

**Ngoài phạm vi:** phân tích kiểu dữ liệu, luồng dữ liệu, giá trị tính lúc chạy, chuỗi class ghép động. Phần không phân tích được không bị bỏ qua lặng lẽ: biểu thức class hay style không phân tích tĩnh được (ghép động, biến, spread, `style={biến}`, CSS-in-JS không literal, `fill`/`stroke`/`color` không literal, prop dạng class mà adapter không đọc; prop dạng class là prop có tên `className`, `class`, `classNames` hay kết thúc bằng `ClassName`, theo mẫu do Framework giữ) và vùng lỗi cú pháp được đếm theo file, và file như vậy làm lượt kiểm cao nhất là `PARTIAL`. Class dùng bảng màu hay thang đo mặc định của Tailwind, hoặc mục theme do repo khai bằng giá trị literal thay vì `var()` của token hợp lệ, là giá trị thô và sinh Issue.

#### FR-23: Tích hợp Tailwind và xuất token

Token của Framework dùng được trong Tailwind v3 và v4, và verifier hiểu cấu hình lẫn cú pháp của cả hai. Phần xuất token và at-rule đóng `CT-22` (phần xuất), `CT-10` (phần kiểm media query), `TR-05`.

**Hệ quả kiểm được:**
- Có lệnh xuất token thành preset cho Tailwind v3, khối `@theme` cho Tailwind v4 và module TypeScript; kết quả xuất nằm trong kiểm drift.
- Verifier đọc cấu hình Tailwind v3 kể cả `presets`, và hiểu màu khai dạng `hsl(var(--x) / <alpha-value>)`.
- File CSS có `@import "tailwindcss"`, `@theme`, `@utility`, `@apply`, `@property`, `@scope` không bị báo lỗi cú pháp.
- Media query dùng `47.99rem` trong khi token breakpoint là `48rem` → có Issue.
- Phần cấu hình Tailwind không đọc tĩnh được (ví dụ preset dựng bằng hàm) được liệt kê trong Envelope; Check phụ thuộc phần đó ghi `NOT_RUN` với `TAILWIND_CONFIG_UNRESOLVED`, không đoán.
- Framework tự tìm mọi cấu hình Tailwind ứng viên (`tailwind.config.*`, đường dẫn `config` đọc tĩnh được trong `postcss.config.*`, `@config` và `@theme` trong CSS); giá trị cấu hình không phân giải tĩnh được cho `TAILWIND_CONFIG_UNRESOLVED` và lượt cao nhất là `PARTIAL`; `adapterOptions.tailwind.configPath` chỉ thêm ứng viên, không bỏ được ứng viên nào; mục theme có giá trị literal trong bất kỳ ứng viên nào là giá trị thô. Trỏ `configPath` vào một cấu hình mồi không làm mất Issue của cấu hình thật.
- `prefix` và `important` của cấu hình được đọc; class có giá trị tuỳ ý `[...]`, thuộc tính tuỳ ý `[color:#ff0000]` hay modifier `!` được giải nghĩa hoặc làm Check liên quan `NOT_RUN` với `TAILWIND_CLASS_UNRESOLVED`; class Tailwind trong `class` của file `.html` được giải nghĩa như trong `className`.

**Ngoài phạm vi:** thực thi cấu hình Tailwind của Consumer repo (trái FR-10).

#### FR-24: Nhận diện stack và cấu hình đúng

`init` nhận diện stack từ các file khai báo gói và đề xuất App scope, Profile, `sourceRoots`, Source adapter; `doctor` nói thật về khả năng dùng. Đóng `MV-11`, `E2E-03`, `TR-01`, `TR-02`, `TR-03`.

**Hệ quả kiểm được:**
- Khi nhận diện stack, thư mục build (`.next`, `dist`, `out`, `.turbo`…) không bao giờ được quét.
- Trên Chuẩn đích: đề xuất đủ chín app UI và các package UI dùng chung làm App scope, báo đúng React, Vite, Tailwind và thư viện component, gợi ý Profile cho từng App scope, trong dưới 10 giây. `[ASSUMPTION: 10 giây, theo TR-02]`
- Thư mục không thuộc workspace nào (ví dụ mã bên thứ ba lưu để tham khảo) không được đề xuất làm `sourceRoots`.
- Nhận diện không phụ thuộc giới hạn số file quét.
- Cấu hình có Source adapter không kiểm được file nào → `doctor` báo `ADAPTER_UNUSABLE`.
- Host đã cấu hình nhưng không có trên máy → `doctor` nêu thành finding.

#### FR-25: Ngoại lệ có cấu trúc

Người dùng khai ngoại lệ có hạn cho Rule có Check, trong giới hạn của Rule `EXC-002`, và giá trị cấu trúc thông dụng không cần ngoại lệ. Đóng `CT-20`.

**Hệ quả kiểm được:**
- `1px`, `0`, `100%` trong mẫu ẩn-hiển thị không bị báo.
- Ngoại lệ hết hạn làm verify FAIL.
- Ngoại lệ khai được theo đường dẫn hoặc glob (ví dụ component minh hoạ viết bằng JSX).
- Mỗi ngoại lệ giữ đủ trường của alpha.1: mã, Rule, lý do, người sở hữu, người duyệt khác người sở hữu, hạn, biện pháp giảm thiểu. Thiếu trường hoặc người duyệt trùng người sở hữu → sổ ngoại lệ không hợp lệ. Để duyệt miễn theo `EXC-002`, người duyệt còn phải kiểm tác động, bằng chứng test và mã theo dõi. Schema hợp lệ tự nó chưa chứng minh đủ các điều kiện này.
- Không khai được ngoại lệ cho Rule `SEC-*`, Rule `A11Y-*` và mọi Rule có ánh xạ WCAG; mục như vậy làm sổ ngoại lệ không hợp lệ.
- Ngoại lệ khai bằng glob phải nêu Check, có mã theo dõi và có hạn không quá một năm; glob khớp toàn bộ File UI của một App scope làm sổ ngoại lệ không hợp lệ.
- Lượt có ngoại lệ đang hiệu lực không trả `PASS` ở bất kỳ `tier` nào: kết quả tốt nhất là `NO_NEW_ISSUES` với `EXCEPTIONS_ACTIVE`.
- Với `tier: strict`, lượt có ngoại lệ được chấp nhận sinh Issue như ở alpha.1 và không trả `PASS`.
- Envelope luôn liệt kê ngoại lệ đang hiệu lực kèm số chỗ được miễn.

#### FR-51: Token bridge tới token sẵn có

Consumer repo khai Token bridge để dùng tiếp hệ token của mình; verifier coi token đã ánh xạ là hợp lệ và không đòi thay bằng `--ds-*`. Rule `FND-001` yêu cầu «token đã được phê duyệt» và cấm dùng primitive trực tiếp, không yêu cầu tiền tố `--ds-*`; vì vậy token khai trong Token bridge đã được phê duyệt không sinh Issue `FND-001`, và điều này được viết rõ trong rulebook chứ không chỉ nằm trong verifier. Tuy vậy việc phê duyệt là dữ liệu do chính repo ghi, Framework không kiểm được ai đã duyệt: repo đang dùng Token bridge luôn mang khoảng miễn `TOKEN_BRIDGE_ACTIVE` và kết quả cao nhất là `NO_NEW_ISSUES`. Repo chỉ nhận `PASS` khi dùng token của Framework. Đóng `TR-06`, `TR-07`, `TR-10`.

**Hệ quả kiểm được:**
- Với Token bridge của Chuẩn đích (biến kiểu shadcn dạng kênh HSL như `--primary`, `--chart-*`), class và biến dùng token đã ánh xạ không sinh Issue.
- Token bridge ghi người sở hữu, người duyệt, ngày duyệt và digest của nội dung đã duyệt; người duyệt trùng người sở hữu, thiếu một trong các trường, hoặc nội dung đã đổi sau khi duyệt → Token bridge chưa được phê duyệt.
- Vai trò được ánh xạ phải cùng kiểu với giá trị của token (màu với màu, kích thước với kích thước); lệch kiểu làm Token bridge không hợp lệ.
- Theme mà repo có định nghĩa trong file token nhưng không khai trong Token bridge làm Check contrast của App scope đó không chạy; lượt kiểm cao nhất là `PARTIAL`.
- Lượt verify dùng Token bridge chưa được phê duyệt không bao giờ trả `PASS`; trạng thái tốt nhất là `NO_NEW_ISSUES`, và `conformanceGaps` có `TOKEN_BRIDGE_UNAPPROVED`.
- Token bridge chỉ ánh xạ được tới vai trò semantic hoặc component, viết bằng đường dẫn đầy đủ có trong dữ liệu token của Framework; một token của repo ánh xạ được tới nhiều vai trò. Mục ánh xạ tới primitive hoặc tới vai trò không tồn tại làm Token bridge không hợp lệ; dùng trực tiếp token primitive của repo trong mã UI sinh Issue.
- Token bridge khai các file CSS nơi repo định nghĩa token. Khai báo custom property trong các file đó khi Token bridge đang dùng là định nghĩa token và không sinh Issue giá trị thô; mọi khai báo khác trong cùng file vẫn được kiểm.
- File Token bridge do `init` tạo sẵn chưa có ánh xạ nào thì không đang dùng: repo dùng hoàn toàn token `--ds-*` vẫn đạt được `PASS` mà không phải xoá hay duyệt file đó.
- Vai trò bắt buộc là mọi vai trò có trong các cặp contrast của Framework; repo không thu hẹp được tập này. Vì một token của repo ánh xạ được tới nhiều vai trò, bộ biến kiểu shadcn vẫn phủ được đủ.
- App scope đang dùng Token bridge không bao giờ trả `PASS`, kể cả khi đã ghi phê duyệt, đã ánh xạ đủ vai trò và mọi cặp contrast đạt: `conformanceGaps` luôn có `TOKEN_BRIDGE_ACTIVE` kèm số chỗ dùng token đã bridge, và kết quả cao nhất là `NO_NEW_ISSUES`. Còn một cặp chưa tính được vì thiếu ánh xạ → kết quả cao nhất là `PARTIAL`, không bao giờ `PASS`. Envelope luôn ghi số chỗ dùng token đã bridge (`bridgedTokenUsageCount`; bằng 0 khi `PASS`).
- Văn bản Rule `FND-001`, `AGENTS.md` và Managed block được sửa để nói rõ token khai trong Token bridge đã được phê duyệt không sinh Issue, và repo dùng Token bridge nhận `NO_NEW_ISSUES` chứ không nhận `PASS`; chỉ mục Rule được dựng lại. Mức MUST của Rule không đổi.
- Verifier phân giải chuỗi `var()` lồng nhau và giá trị ghi đè theo App scope khi đọc token.
- Token bridge khai được cách repo đổi theme (class `.dark`), brand theo App scope và density, thay cho bộ thuộc tính `data-*` mặc định.
- Token bridge chỉ ánh xạ được token tới vai trò; nó không tắt được Check. `doctor` liệt kê vai trò chưa có ánh xạ.
- Sau `init --apply`, không file khai báo gói hay lockfile nào của Consumer repo thay đổi.

#### FR-57: Contrast cho token đã bridge

Các cặp vai trò bắt buộc được kiểm contrast trên giá trị token thật của Consumer repo, theo từng App scope và theme. Không có FR này thì PASS không nói gì về tương phản.

**Hệ quả kiểm được:**
- Token bridge của một App scope có cặp chữ/nền dưới ngưỡng → Issue của Check contrast, nêu App scope, theme, cặp và tỷ lệ.
- Khai báo `color` và `background-color` dùng token trong cùng một rule CSS được ghép kiểm contrast như class trên cùng một phần tử.
- Mọi cặp contrast của Framework phải được tính. Cặp chưa tính được vì thiếu ánh xạ làm lượt kiểm cao nhất là `PARTIAL`; Envelope ghi số cặp đã tính, số cặp chưa tính và các vai trò còn thiếu.
- Class Tailwind có hệ số độ mờ (ví dụ `/50`) trên màu chữ được tính vào contrast, ở mọi App scope kể cả App scope chỉ dùng token của Framework.
- Issue contrast vào được Baseline như Issue khác, nhưng Envelope luôn đếm riêng nhóm này; khi đó trạng thái tốt nhất là `NO_NEW_ISSUES`.

**Ghi chú:** `[NOTE FOR PM]` Chuẩn đích cấm thiết kế lại token, nên lỗi contrast sẵn có chỉ được ghi nhận qua Baseline, không bị ép sửa. Đánh đổi này không được làm đổi nghĩa chữ PASS: repo còn Baseline đạt tối đa `NO_NEW_ISSUES`, không nhận `PASS`. Rulebook nói rõ ở phần áp dụng cho repo cũ rằng nợ kỹ thuật được ghi nhận nhưng accessibility không được miễn.

#### FR-52: Baseline cho repo đang chạy

Người dùng ghi Baseline một lần; từ đó verify chỉ FAIL với Issue không có trong Baseline. Đóng `TR-13`.

**Hệ quả kiểm được:**
- Ghi Baseline trên Chuẩn đích rồi chạy verify không đổi mã → `NO_NEW_ISSUES` khi đã kiểm đủ hoặc `PARTIAL` khi còn phần chưa kiểm (ví dụ thiếu vai trò contrast), exit 0, kèm số Issue trong Baseline. Không bao giờ `PASS` khi Baseline khác rỗng.
- Thêm một màu thô mới vào file đã có Issue trong Baseline → FAIL đúng Issue mới.
- Chèn 10 dòng trống lên đầu một file có Issue trong Baseline → trạng thái và số Issue mới không đổi, kể cả khi lượt ban đầu là `PARTIAL`.
- Cập nhật Baseline chỉ bỏ bớt mục; ghi lại toàn bộ cần lệnh tường minh.
- Với `--release`, lượt `NO_NEW_ISSUES` có `BASELINE_NOT_EMPTY` trả exit 1, lượt `PARTIAL` trả exit 3.
- Baseline co về rỗng mới bỏ được khoảng miễn `BASELINE_NOT_EMPTY`; lượt chỉ trả `PASS` khi thoả trọn định nghĩa ở §3 (không còn khoảng miễn nào, mọi File UI đã được kiểm).

#### FR-53: Cấu hình theo App scope

Một Consumer repo khai nhiều App scope, mỗi cái có Profile, `sourceRoots`, Source adapter và trạng thái trong hay ngoài phạm vi. Đóng `TR-01`, `TR-03`, `TR-23`.

**Hệ quả kiểm được:**
- Verify chạy được cho một App scope hoặc tất cả; Envelope tách kết quả theo App scope.
- App scope đánh dấu ngoài phạm vi không chạy Check riêng của app và được nêu tên trong Envelope. Phép quét chung FR-22 vẫn xét cả file bị loại và file ngoài mọi App scope. Lượt chạy mọi App scope khi đó có khoảng miễn `SCOPE_EXCLUDED` và không trả `PASS`. Lượt chọn riêng một App scope chỉ lấy kết quả riêng của App scope đó và kết quả chung theo AD-13, nhưng File UI bị repo loại ở bất kỳ đâu trong project vẫn là khoảng miễn `SCOPE_EXCLUDED` của lượt; trạng thái riêng của một App scope không bao giờ là `PASS` khi trạng thái lượt không phải `PASS`.
- `uxui verify` không phụ thuộc Profile: mọi Check tầng `static` của mọi Profile chạy trên mọi repo; Check gắn Profile chỉ sinh Issue nơi mẫu của nó xuất hiện, nên không Check nào «không áp dụng» hay bị tắt vì Profile, và Profile không đổi trạng thái hay exit code. Profile do Framework nhận diện từ stack và cấu trúc repo theo một bảng tín hiệu → Profile do Framework giữ (dependency, route, cấu trúc thư mục), có test dương và âm cho từng Profile; kết quả nhận diện và `profiles` trong cấu hình (chỉ thêm Profile) chỉ dùng cho `context`, hướng dẫn agent và `doctor`; Envelope ghi `detectedProfiles` và `profileDetection` (`signals` hoặc `none`) chỉ để báo. Hai Check tầng `static` của hai Profile mâu thuẫn trên cùng một mẫu làm bước dựng rulebook fail.
- Hai App scope có Profile khác nhau nhận tập Rule khác nhau từ `uxui context`.
- Cấu hình một-scope của alpha.1 tiếp tục hợp lệ.

#### FR-54: Chung sống với Luật dự án và gate sẵn có

Luật dự án đứng trước Rule của Framework nhưng sau sàn bắt buộc (luật, bảo mật, accessibility), và Check trùng với gate sẵn có tắt được có ghi nhận. Đóng `TR-09`, `TR-12`, `TR-14`.

**Hệ quả kiểm được:**
- Cấu hình khai được tài liệu Luật dự án; `uxui context` nêu thứ tự ưu tiên: sàn bắt buộc (luật, Rule `SEC-*`, Rule `A11Y-*` và mọi Rule có ánh xạ WCAG) → Luật dự án → các Rule còn lại của Framework.
- Luật dự án không đổi kết quả verify: Check vẫn chạy. Muốn bỏ một Check thì tắt Check có ghi nhận (`NO_NEW_ISSUES`) hoặc khai ngoại lệ theo `EXC-002`.
- Rule `EXC-001` trong rulebook được sửa để ghi vị trí của Luật dự án trong thứ tự ưu tiên; câu «MUST xung đột thì dừng và hỏi owner» giữ nguyên.
- Một Check tắt bằng cấu hình kèm lý do và tên gate thay thế; Envelope liệt kê Check đã tắt, và lượt có Check bị tắt không bao giờ trả `PASS`.
- Ngưỡng số của Check đọc từ cấu hình; không ngưỡng nào cứng trong mã Check.

#### FR-55: Vị trí cài đặt do người dùng chọn và cảnh báo trước khi ghi

Người dùng chọn thư mục đặt file do `init` tạo, và được cảnh báo khi đích không đi theo git. Đóng `TR-08`, `TR-17`, `TR-18`, `TR-19`, `TR-20`.

**Hệ quả kiểm được:**
- Sổ ngoại lệ, ngân sách hiệu năng, ma trận hỗ trợ, Baseline và Token bridge đặt được dưới một thư mục do người dùng chỉ định thay vì gốc repo.
- Kế hoạch dry-run ghi rõ từng file là tạo mới hay gộp vào file có sẵn.
- Đích bị `.gitignore` phủ → kế hoạch cảnh báo và nêu hệ quả.
- `init` không sửa cấu hình MCP, hook hay cài đặt Host của dự án.
- Tên Skill của Framework trùng Skill sẵn có → dừng trước khi ghi.
- `verify` nhận cấu hình đặt ngoài Consumer repo, để chạy chỉ đọc trên repo chưa cài.
- Tài liệu có đoạn hook mẫu gọi `verify --scope staged` để người dùng tự thêm vào hệ hook của mình.

### 4.6 Ngữ cảnh Rule cho agent — R2

**Mô tả:** Agent nhận đúng Rule cho việc đang làm, bằng tiếng Việt hoặc tiếng Anh, trong ngân sách ngữ cảnh nhỏ. Realizes UJ-2.

#### FR-26: Lọc Rule theo Task hint đúng nghĩa

Task hint được so khớp theo từ nguyên vẹn, có chuẩn hoá dấu tiếng Việt và bảng từ khoá hai ngôn ngữ. Đóng `E2E-04`, `MV-10`, `SA-01`, `CT-12`, `TR-15`.

**Hệ quả kiểm được:**
- `nút` và `button` trả cùng nhóm Rule; `bảng dữ liệu` và `bang du lieu` đều trả các Rule `TBL-*`; `form đăng nhập` không trả `PERF-*`.
- Task hint không khớp gì → exit 2 kèm danh sách gợi ý.
- Mỗi Skill có một Task hint mặc định trả ít nhất một Rule MUST đúng nhóm; có test cho cả danh mục Skill.
- Trên bộ câu hỏi gán nhãn (ít nhất 40 câu, nửa Việt nửa Anh), precision và recall theo nhóm Rule đều ≥ 0,8. `[ASSUMPTION: 40 câu, ngưỡng 0,8]`

#### FR-27: Ngữ cảnh gọn theo mặc định

`uxui context` trả tóm tắt theo mặc định và toàn văn theo yêu cầu. Đóng `E2E-06`, `MV-09`.

**Hệ quả kiểm được:**
- Kết quả mặc định cho một Task hint ≤ 8 KB. `[ASSUMPTION: 8 KB]`
- Toàn văn một Rule lấy được theo ID qua CLI và MCP.
- Không trường văn bản tự do nào lặp cùng một giá trị trên mọi Rule.

### 4.7 Skill và Host adapter — R2 và R4

**Mô tả:** Skill tới được agent qua đúng một đường cho mỗi Host, gọi được CLI, và kích hoạt đúng lúc. Realizes UJ-1, UJ-2, UJ-3.

#### FR-28: CLI gọi được từ Consumer repo — R2

Agent trong Consumer repo chạy được lệnh `uxui` trên mọi máy đã cài Bản cài CLI, không phụ thuộc đường dẫn riêng của một máy. Đóng `SA-02`.

**Hệ quả kiểm được:**
- Managed block ghi thứ tự phân giải lệnh `uxui`; không đường dẫn tuyệt đối nào được ghi vào file đi theo git.
- Host adapter của Claude Code kèm một trình khởi chạy nằm trong thư mục lệnh của plugin.
- `doctor` báo khi không cách nào trong thứ tự phân giải chạy được.
- Trình khởi chạy và `doctor` phân giải đường dẫn thật của CLI; CLI nằm trong gốc project hay gốc git của project (kể cả qua symlink) bị bỏ qua, không bao giờ được khởi chạy, và `doctor` báo `CLI_NOT_RESOLVABLE`; riêng CLI cài trong thư mục bị `.gitignore` được track bỏ qua và không có file nào được track (ví dụ `.venv/`) được dùng, và `doctor` báo vị trí của nó; `.venv` có file được track vẫn bị từ chối.
- `uxui mcp` chạy từ đường dẫn thật bị từ chối theo cùng luật thì dừng lúc khởi động với `CLI_NOT_RESOLVABLE`, exit 3; cấu hình MCP của Host trong repo khai server có lệnh hay đối số nằm trong project hay gốc git → `doctor` báo `CLI_NOT_RESOLVABLE`.

#### FR-29: Host adapter cài được thật — R2

Mỗi Host adapter được công bố là hỗ trợ đều qua một lượt cài thử thật trong CI. Job cài thử thuộc FR này. Đóng `SA-03`, `SA-04`, `SA-05`, `SA-15`, `DOC-02`.

**Hệ quả kiểm được:**
- Với Claude Code và Codex: thêm marketplace, cài plugin, liệt kê Skill; số Skill thấy được bằng số trong danh mục.
- Khai báo của Gemini chỉ dùng trường có trong đặc tả; lệnh sinh ra phủ mọi Skill người dùng gọi được.
- Host adapter chỉ qua kiểm schema được ghi `SCHEMA_ONLY`; không có lượt nào thì ghi `NOT_RUN`. Chỉ lượt cài thật mới được ghi PASS.
- Host adapter của Antigravity hoặc có nơi tiêu thụ thật, hoặc bị gỡ.

#### FR-30: Skill kích hoạt đúng lúc — R2

Phần mô tả của mỗi Skill nêu khi nào dùng và khi nào không; Skill có quyền ghi vòng đời không tự kích hoạt. Đóng `SA-06`, `SA-09`.

**Hệ quả kiểm được:**
- Validator fail khi mô tả thiếu điều kiện dùng hoặc điều kiện loại trừ.
- `uxui-setup`, `uxui-migrate`, `uxui-fix`, `uxui-tokens` mang cờ cấm tự kích hoạt trên mỗi Host có hỗ trợ cờ đó; validator kiểm cờ.

#### FR-31: Một nguồn Projection, gói cài gọn — R2

Framework chỉ tạo một bộ Projection cho các Host đọc chung thư mục; gói cài cho Consumer repo không chứa Host adapter hay file sinh không dùng lúc chạy. Đóng `SA-12`, `SA-13`, `E2E-07`, `TP-19`.

**Hệ quả kiểm được:**
- Cài cho Codex, Gemini và Antigravity cùng lúc chỉ tạo một bộ Projection dùng chung.
- Tổ hợp Host khiến một Host đọc được hai thư mục Projection → `init` chỉ tạo một và nêu trong kế hoạch.
- `doctor` phát hiện Skill trùng với plugin cài ở cấp người dùng.
- Dung lượng Runtime sau khi cài giảm ít nhất 30% so với alpha.1. `[ASSUMPTION: 30%]`

#### FR-32: Managed block đủ dùng — R2

Managed block cho agent biết cách gọi CLI, bảng chọn Skill và luật không kích hoạt cho việc không có UI. Đóng `SA-14`, `SA-18`.

**Hệ quả kiểm được:**
- Validator fail khi Managed block thiếu một trong ba mục: thứ tự phân giải CLI, bảng chọn Skill, luật không-UI.
- Managed block không bị nạp hai lần trên Host đọc nhiều file hướng dẫn.
- Nội dung dành cho agent bằng tiếng Anh theo NFR-7.

#### FR-33: Tham chiếu trong Skill đúng trên Consumer repo — R2

Mọi đường dẫn và lệnh mà Skill nhắc tới đều tồn tại sau khi cài. Đóng `SA-17`, `SA-20`, `TP-07`.

**Hệ quả kiểm được:**
- Validator fail khi Skill tham chiếu đường dẫn, lệnh CLI hoặc Task hint không tồn tại.
- Công cụ sinh Skill xoá thư mục Skill không còn trong danh mục và báo đúng số lượng.
- Validator kiểm tổng độ dài mô tả của danh mục Skill theo ngân sách cấu hình.

#### FR-56: Hợp đồng workflow là nguồn sống — R2

Hợp đồng workflow là nguồn duy nhất sinh ra cấu hình Skill, bảng Task hint và cờ tự kích hoạt. FR-26, FR-30 và FR-32 dựa vào FR này. Đóng `SA-10`, `SA-11`.

**Hệ quả kiểm được:**
- Đổi chế độ ghi của một Skill trong Hợp đồng workflow làm đổi Skill sinh ra và cờ tự kích hoạt.
- Sửa tay một Skill sinh ra mà không sửa nguồn → CI fail.

#### FR-34: Danh mục Skill gọn — R4

Danh mục Skill được gộp về nhóm lõi; tri thức theo miền chuyển thành tài liệu tham chiếu nạp theo Profile. Đóng `SA-07`, `SA-08`.

**Hệ quả kiểm được:**
- Danh mục còn 9 Skill lõi. `[ASSUMPTION: 9, theo đề xuất ở addendum]`
- Mỗi Skill lõi có một ví dụ đầu ra điền đủ mọi trường của sổ kết quả.
- Mỗi Skill theo miền bị gộp còn một bản thay thế trỏ tới Skill lõi trong đúng một bản phát hành.
- `update` từ danh mục cũ sang mới tuân FR-2: Projection chưa sửa được thay; Projection đã sửa làm lệnh dừng kèm hướng dẫn.

#### FR-35: Hook và Host mới — R4

Người dùng bật được hook tự chạy verify sau khi agent sửa File UI; Cursor và Copilot nhận Skill. Đóng `SA-16`, `SA-19`.

**Hệ quả kiểm được:**
- Hook chỉ đi kèm Host adapter cài ở cấp người dùng; lệnh bật hook chỉ in đoạn cấu hình để người dùng tự thêm. Framework không ghi hook vào Consumer repo (giữ FR-55).
- Chạy script hook với dữ liệu mẫu «vừa sửa một File UI» → gọi verify Scope `changed`; với dữ liệu mẫu «vừa sửa file không phải UI» → không gọi.
- Hook dừng sau 30 giây. `[ASSUMPTION: 30 giây]`
- Cài cho Copilot tạo Projection ở thư mục Skill riêng của Copilot và đúng file hướng dẫn của nó; Cursor dùng lại Projection sẵn có. Thư mục Skill của Cursor được kiểm lại trên tài liệu Host trước khi thi công.

#### FR-36: Đo kích hoạt Skill trên Host thật — R4

Có bộ câu hỏi gán nhãn và lệnh chạy nó trên Host thật, ghi lại tỷ lệ kích hoạt đúng và nhầm. Đóng `SA-U5`.

**Hệ quả kiểm được:**
- Bộ câu hỏi có ít nhất 50 câu gồm việc UI, việc backend và cặp dễ nhầm. `[ASSUMPTION: 50 câu]`
- Kết quả ghi rõ Host, phiên bản, số lượt, mẫu số; lượt không chạy ghi `NOT_RUN`.

**Ghi chú:** `[NOTE FOR PM]` Chạy trên Host thật tốn chi phí mô hình; chủ sở hữu duyệt ngân sách trước mỗi lượt.

### 4.8 Bằng chứng trung thực — R1 và R3

**Mô tả:** Mọi câu khẳng định trạng thái trong tài liệu đều truy được về một lượt chạy máy. Phần tối thiểu phải có trước khi mời repo thật dùng (R1); phần tự sinh đến sau (R3). Realizes UJ-3, UJ-4.

#### FR-58: Tài liệu không khẳng định quá mức — R1

Mọi dòng trạng thái không có lượt chạy tái lập được bị gỡ hoặc ghi là chưa xác minh. Đóng `DOC-01`, `DOC-02`, `DOC-03`, `DOC-05`.

**Hệ quả kiểm được:**
- Báo cáo xác minh và bảng tương thích không còn dòng PASS nào mà audit đã có phản ví dụ.
- README và tài liệu MCP không dùng chữ «strictly read-only» khi FR-10 chưa đạt.
- `docs/SPEC.md` và `docs/PLAN.md` mang nhãn đã bị thay thế và trỏ tới PRD này.

#### FR-38: CI chặn mọi lệch — R1

CI dựng lại file sinh và so với git, chạy bộ trình duyệt và Bộ hồi quy âm ở mỗi PR. Đóng `TP-06`, `TP-08`, `DOC-04`.

**Hệ quả kiểm được:**
- Sửa tay một file sinh mà không sửa nguồn → CI fail.
- Toàn bộ bộ trình duyệt và Bộ hồi quy âm chạy trong CI ở mỗi PR.
- Các case không cần trình duyệt vẫn chạy khi không có Chromium.

#### FR-39: Mỗi phát hiện nặng có test hồi quy đứng tên — R1

Repo có bảng ánh xạ mỗi phát hiện audit critical hoặc high tới một test, hoặc tới bản phát hành sẽ đóng nó. Một FR chỉ được coi là xong khi các phát hiện nó đóng đã có test. Đóng `LC-U5`, `TP-15`.

**Hệ quả kiểm được:**
- CI fail khi một phát hiện ghi «đã đóng» không có test, hoặc test của nó không tồn tại.
- Mỗi test `baseline-cli` phải fail bằng assertion đúng hành vi trên alpha.1 và pass sau sửa. Test cần tiêm lỗi nội bộ hoặc cờ mới dùng `post-fix-only` kèm `proofReason`, pass sau sửa và ghi `NOT_RUN` trên alpha.1 (AD-19).
- Không test nào dùng lệnh `uxui` có sẵn trên PATH của máy; fixture bản phát hành dựng từ nội dung đã commit.
- Khi phát hành R4, bảng không còn phát hiện critical hoặc high nào ở trạng thái mở.
- Trước từng bản R1–R4, CI kiểm SM-1 theo §7.2 trên cùng commit. Mọi ID đến hạn hoặc quá hạn phải `closed` và có bằng chứng đúng loại. Một lần dựng thử không xác nhận đạt cổng phát hành.

#### FR-37: Tài liệu trạng thái sinh từ kết quả chạy — R3

Báo cáo xác minh và bảng tương thích được sinh từ đầu ra của CI.

**Hệ quả kiểm được:**
- Mỗi dòng trạng thái có lệnh tái lập và mã lượt chạy.
- Sửa tay hai tài liệu này → CI fail.

#### FR-40: Chuẩn mã, bộ test và vệ sinh repo — R3

Mã nguồn tuân giới hạn kích thước file, qua lint và kiểm kiểu; bộ test chia theo miền và có ngưỡng độ phủ. Đóng `LC-U1`, `TP-09`, `TP-14`, `TP-16`, `TP-18`, `TP-20`.

**Hệ quả kiểm được:**
- File mã tối đa 300 dòng, chỉ cho phép 301–360 dòng nếu có lý do trong danh sách dung sai được track; CI kiểm.
- Lint và kiểm kiểu chạy trong CI.
- Bộ test chia theo miền; độ phủ `uxui_cli` đo cả tiến trình con đạt ≥ 88% theo câu lệnh và ≥ 75% theo nhánh. `[ASSUMPTION: mốc nền là 85,8% và 70,6%]`
- Chỉ còn một bộ dựng bản phát hành.
- Bộ «mutation» được đổi tên thành Bộ hồi quy âm ở mọi nơi.
- Luật ignore phủ thư mục build, file độ phủ, file môi trường; có `SECURITY.md` và `CODEOWNERS`.

#### FR-41: Sổ audit được đối chiếu lại — R3

66 mục của sổ audit v3 có trạng thái hiện hành. Đóng `DOC-07`.

**Hệ quả kiểm được:**
- Mỗi mục `PARTIAL` hoặc `OPEN` của v3 có trạng thái v4 kèm bằng chứng, hoặc được ghi ngoài phạm vi kèm lý do.

### 4.9 Nội dung chuẩn và token — R4

**Mô tả:** R4 phục vụ trụ «chữ PASS là thật» ở tầng nội dung: Rule đúng chuẩn hiện hành và được máy kiểm nhiều hơn, token nhẹ hơn. Realizes UJ-2.

#### FR-42: Biểu đồ đọc được không cần màu

Bảng màu biểu đồ phân biệt được theo độ sáng và có token tách đoạn; có Rule cho dấu hiệu ngoài màu. Đóng `CT-01`.

**Hệ quả kiểm được:**
- Mọi cặp màu biểu đồ kề nhau đạt contrast ≥ 3:1, hoặc có token tách đoạn đạt 3:1 với cả hai.
- Bộ kiểm contrast có nhóm cặp kề nhau cho biểu đồ.
- Bảng màu qua được kiểm mô phỏng ba dạng mù màu phổ biến.

#### FR-43: Link phân biệt được với chữ thường

Link trong đoạn văn có dấu hiệu ngoài màu; màu nhấn cho chữ không phải link dùng token riêng. Đóng `CT-02`.

**Hệ quả kiểm được:**
- Rule về link bắt buộc gạch chân trong đoạn văn; các Reference consumer tuân theo.
- Có token nhấn riêng; Reference consumer không dùng token link cho chữ không phải link.

#### FR-44: Ánh xạ đủ tiêu chí WCAG

Cả 55 tiêu chí WCAG 2.2 mức A và AA có ít nhất một Rule ánh xạ. Đóng `CT-05`.

**Hệ quả kiểm được:**
- Verify gói fail khi còn tiêu chí chưa ánh xạ.

#### FR-45: Nhiều Rule kiểm được bằng máy, metadata có nghĩa

Mỗi Rule ghi rõ phần nào do máy kiểm bằng Check nào; tiêu chí đạt viết riêng cho từng Rule. Đóng `CT-03`, `CT-04`, `E2E-05`.

**Hệ quả kiểm được:**
- Ít nhất 25% Rule có ít nhất một Check đứng tên. Mỗi Check khai tầng chạy: `static` (trong `uxui verify`), `package` (trong Verify gói) hoặc `browser` (bộ trình duyệt của Framework); tỷ lệ tính trên cả ba tầng và báo riêng từng tầng. Rule chỉ có Check tầng `package` hoặc `browser` mang `method` riêng (`framework-checked`), vì các Check đó chạy trên Framework chứ không chạy trên repo của người dùng. Mỗi ánh xạ Check → Rule kèm câu của Rule mà Check kiểm; ánh xạ không dẫn được câu nào thì không được tính. `[ASSUMPTION: 25%]`
- Mỗi Check có ít nhất một case dương và một case âm trong bộ test.
- Bộ trình duyệt của Framework chạy một bộ kiểm accessibility tự động và gắn Rule ID cho từng Check. Bộ kiểm này là dependency lúc phát triển, không nằm trong gói cài cho Consumer repo.
- Không trường văn bản tự do nào của metadata giống hệt nhau trên hơn 10% số Rule. `[ASSUMPTION: 10%]`
- Chỉ mục Rule cho agent nhỏ hơn ít nhất 15% so với alpha.1 (134.912 byte), đo trên cùng cách ghi file. `[ASSUMPTION: 15%]` Con số 30% của bản trước bị loại sau khi đo: xoá trắng cả hai trường văn bản lặp vẫn còn 96.318 byte, trên trần 94.438 byte.

#### FR-46: Token nhẹ và tôn trọng tuỳ chọn người dùng

CSS token chỉ phát phần khác mặc định; theme theo tuỳ chọn hệ điều hành; có chế độ tăng tương phản; breakpoint dùng được. Đóng `CT-07`, `CT-09`, `CT-10` (phần token breakpoint).

**Hệ quả kiểm được:**
- Tính trên 12 tổ hợp mode của alpha.1, `tokens.css` nhỏ hơn ít nhất 60% mà giá trị tính toán không đổi. `[ASSUMPTION: 60%]`
- Có chế độ theme theo hệ thống và chế độ tương phản cao đạt 7:1 cho chữ thường.
- Có đoạn media query sinh từ token breakpoint; Reference consumer dùng đoạn sinh này.

#### FR-47: Token sạch

Không còn token mồ côi không lý do, tên theo một quy ước, vòng focus không thể vô hình. Đóng `CT-11`, `CT-15`, `CT-21`.

**Hệ quả kiểm được:**
- Verify gói cảnh báo token không được tham chiếu.
- Validator fail khi tên token lệch mẫu đặt tên đã công bố; token đổi tên giữ bí danh đánh dấu ngừng dùng trong ít nhất một bản phát hành (giữ NFR-5).
- Không còn token focus đơn lẻ trùng màu nút chính; kiểu focus không ghi đè bóng đổ sẵn có của phần tử.
- Bộ kiểm contrast xử lý màu có alpha bằng cách trộn với nền, và có nhóm cặp cho trạng thái disabled.

#### FR-48: Theo DTCG 2025.10

Token có resolver theo đặc tả cho ba trục brand, theme, density, cùng trục tương phản của FR-46; có token tổ hợp cho typography; chấp nhận không gian màu rộng kèm dự phòng sRGB. Đóng `CT-08`.

**Hệ quả kiểm được:**
- File resolver qua được bộ kiểm dựng từ đặc tả (dùng schema chính thức nếu đặc tả có công bố).
- Token màu OKLCH có giá trị dự phòng; contrast được kiểm trên cả giá trị dự phòng lẫn giá trị đã quy về sRGB.

#### FR-49: Nội dung mới cho 2026

Rulebook có thêm bốn nhóm Rule và phần nguồn dẫn đầy đủ. Đóng `CT-14`, `CT-16`, `CT-17`, `CT-18`, `CT-U1`, `CT-U2`, `CT-U3`, `CT-U5` (phần AI UX), `TR-16`.

**Hệ quả kiểm được:**
- Bốn nhóm mới, mỗi nhóm ít nhất 4 Rule có ID, mức, tiêu chí đạt và nguồn chính thức: trực quan hoá dữ liệu; nền tảng web hiện đại (popover, anchor positioning, container query, view transition); quốc tế hoá và typography tiếng Việt; AI UX mở rộng (trích nguồn kiểm chứng được, xác nhận của người theo mức rủi ro). `[ASSUMPTION: 4 Rule mỗi nhóm]`
- Có test hiển thị tiêu đề tiếng Việt nhiều dòng ở 200% không bị cắt dấu; có Rule yêu cầu webfont kèm bộ ký tự tiếng Việt.
- Các cặp Rule trùng nội dung có một Rule chuẩn và Rule còn lại tham chiếu tới.
- Có mục phạm vi pháp lý về accessibility kèm nguồn.
- Mỗi pattern có ít nhất một nguồn chính; có job kiểm link định kỳ.

#### FR-50: Reference consumer đại diện

Có Reference consumer React + Tailwind dùng token của Framework, và hai Reference consumer hiện có hết lỗi đã nêu. Đóng `CT-06`, `CT-19`, `CT-22` (phần consumer).

**Hệ quả kiểm được:**
- Reference consumer mới qua verify bằng Source adapter JSX/TSX trong CI.
- Trường tên trong Reference consumer marketing dùng giá trị `autocomplete` đúng mục đích.
- Reference consumer enterprise: nhãn cùng ngôn ngữ với trang, ký tự trang trí bị ẩn khỏi trình đọc màn hình, lời giải thích của nút disabled tới được người dùng bàn phím.

## 5. Yêu cầu phi chức năng xuyên suốt

- **NFR-1 Hiệu năng.** `status` p95 ≤ 2 giây. Verify Scope `changed` p95 ≤ 10 giây khi có 100 file đổi, không tính cài đặt. Trên Chuẩn đích (khoảng 7.000 File UI): Scope `full` ≤ 60 giây, cho phép chạy đa tiến trình và dùng cache; Scope `changed` hoặc `staged` với tối đa 20 file đổi ≤ 5 giây khi cache riêng (AD-21) đã có từ một lượt verify trước trên cùng cây, chỉ trừ các file đổi; lượt đầu khi cache trống (sau clone, khởi động lại máy hoặc dọn thư mục tạm) ≤ 60 giây, bằng ngân sách Scope `full`. Envelope ghi trạng thái cache của lượt để biết số đo thuộc mốc nào. `[ASSUMPTION: 2 giây và 10 giây lấy từ docs/SPEC.md §11; 60 giây và 5 giây lấy từ TR-21; chỉnh theo số đo thật]` `[DECISION 2026-12-14, chủ repo: mốc 5 giây tính khi cache đã có; dưới 5 giây ngay lượt đầu cần chỉ mục bền ngoài thư mục tạm hoặc tiến trình nền, trái NFR-3 và AD-21]`
- **NFR-2 Không mạng, không đo lường.** Không lệnh nào ngoài `check-update` mở kết nối mạng. Không gửi dữ liệu đi đâu.
- **NFR-3 Ranh giới ghi.** Lệnh trên Consumer repo chỉ ghi trong gốc project và thư mục tạm hệ thống. Lệnh chỉ đọc ghi 0 byte vào Consumer repo, kể cả qua git. Cache riêng trong thư mục tạm tuân AD-21.
- **NFR-4 Nền tảng.** Python 3.11 và 3.13 trên Linux, macOS, Windows, kiểm trong CI.
- **NFR-5 Tương thích ngược.** Consumer repo đã cài alpha.1 lên được mọi bản R1–R4 bằng `update`. Cấu hình schema v2, mã exit 0–5, Rule ID và tên token công khai không đổi nghĩa; thay đổi phá vỡ cần migration và ghi changelog. Ngoại lệ đã chốt ở kiến trúc: ba trường `rulebookVersion`, `packageManifestSha256`, `packagePath` của cấu hình chỉ còn được đọc khi chuyển đổi, vì phiên bản và Pin chuyển hẳn sang Lock.
- **NFR-6 Bảo trì.** Mã chia theo miền nghiệp vụ, mỗi miền có test riêng; hằng số có tên và lý do. Ngưỡng cụ thể ở FR-40.
- **NFR-7 Ngôn ngữ.** Thông báo CLI và nội dung cho agent bằng tiếng Anh; tài liệu kỹ thuật và rulebook bằng tiếng Việt.
- **NFR-8 Kích thước.** Gói cài cho Consumer repo < 1 MiB nén (mốc alpha.1 đang đạt và có test).

## 6. Ràng buộc và lan can

- Không cài BMAD vào repo này trong giai đoạn lập kế hoạch; mọi tài liệu kế hoạch nằm dưới `_bmad-output/`.
- Không phát hành công khai, không đưa lên registry, không cấp license trong giai đoạn này.
- Rule mức MUST không được nới để đạt chỉ số.
- `PASS` chỉ có một nghĩa ở mọi repo và mọi chế độ: mọi Check tầng `static` áp dụng cho các App scope được chọn đã chạy trên mọi File UI trong phạm vi, không có Issue và không có khoảng miễn nào. `PASS` không nói gì về Rule chưa có Check tầng `static`; Envelope ghi số Rule đó trong `rulesNotStaticallyChecked`. Các khoảng miễn (cấu hình khác file ở gốc project, Check bị tắt, còn File UI của project không được kiểm vì khai báo của repo hoặc vì lượt chỉ chọn một phần file, đang dùng Token bridge (đã ghi phê duyệt hay chưa), Baseline khác rỗng, ngoại lệ đang hiệu lực) giới hạn kết quả ở mức tối đa `NO_NEW_ISSUES`; không cơ chế nào được làm đổi nghĩa `PASS`. Điều gì được coi là đạt chuẩn phải viết trong chính rulebook, không được chỉ nằm trong verifier.
- Không sửa tay file sinh; sửa nguồn rồi dựng lại.
- Khi thi công: dừng ở mọi story, cả trước khi viết mã và sau khi xong.
- Sửa lỗi là sửa tối thiểu; tái cấu trúc đi thành story riêng.
- Đo trên Chuẩn đích chỉ làm trên bản sao hoặc ở chế độ chỉ đọc; không commit gì vào Chuẩn đích trong giai đoạn này.

## 7. Phạm vi và lộ trình

### 7.1 Trong phạm vi

| Bản | Phiên bản | Chủ đề | FR |
|---|---|---|---|
| R1 | `4.0.0-alpha.2` | An toàn và PASS thật | FR-1…FR-14, FR-16, FR-17, FR-19, FR-20, FR-38, FR-39, FR-58 |
| R2 | `4.0.0-alpha.3` | Dùng được trên repo thật | FR-21…FR-33, FR-51…FR-57 |
| R3 | `4.0.0-alpha.4` | Bằng chứng tự sinh | FR-18, FR-37, FR-40, FR-41 |
| R4 | `4.0.0-beta.1` | Rule kiểm được bằng máy | FR-15, FR-34…FR-36, FR-42…FR-50 |

Thứ tự là bắt buộc. R2 không bắt đầu thi công khi R1 chưa đạt, vì R2 mời repo thật dùng Lệnh ghi và tin chữ PASS. Trong R1, FR-19 đi trước FR-10 (verifier phải nằm trong Bản cài CLI) và FR-38 đi trước các FR sửa đường verify (Bộ hồi quy âm canh hành vi cũ). Trong R2, FR-56 đi trước FR-26, FR-30, FR-32.

`[NOTE FOR PM]` R4 gồm 13 FR, phần lớn là nội dung. Nó nằm trong PRD này theo quyết định phạm vi A+B+C+D của chủ sở hữu; nếu cần phát hành beta sớm, FR-42…FR-50 tách được thành PRD nội dung riêng mà không ảnh hưởng R1–R3.

### 7.2 Phát hiện critical và high theo bản phát hành

| Bản | Phát hiện phải hết tái hiện |
|---|---|
| R1 | `LC-01…LC-08`, `MV-01…MV-06`, `TP-01…TP-04`. Ghi chú: trong R1, file không có Source adapter (kể cả `.ts`) vẫn làm cả lượt `NOT_RUN` như alpha.1; điều kiện «phải có cả CSS và HTML» chỉ còn áp cho `--scope full` |
| R2 | `E2E-01…E2E-04`, `SA-01…SA-06` |
| R4 | `CT-01…CT-06`, `E2E-05`, `SA-07` |

### 7.3 Ngoài phạm vi

- License và quyền phân phối (`AUD-53`): chờ chủ sở hữu, chặn mọi phát hành công khai.
- Source adapter cho SCSS, Vue, Svelte, CSS-in-JS: chỉ báo `UNSUPPORTED` theo từng file. Chuẩn đích có 0 file `.scss`.
- Mở rộng Source adapter HTML (ngôn ngữ trang, tiêu đề, nhãn form, thứ tự heading): để sau beta; phần này sẽ do bộ kiểm accessibility của FR-45 phủ trên Reference consumer.
- Xuất token sang biến của công cụ thiết kế (`CT-U4`): để sau beta.
- `doctor` so phiên bản ghi trong tài liệu của Consumer repo với file khai báo gói (`TR-22`): không thuộc việc của Framework.
- Mutation testing thật trên mã Framework (`TP-U5`): để sau beta.
- Kiểm tự động cho native iOS/Android; kiểm bằng trình đọc màn hình thật và thiết bị thật.
- Launcher npm, phát hành lên npm, dịch vụ quản lý tập trung nhiều repo.

## 8. Không phải mục tiêu

- Framework không chứng nhận tuân thủ WCAG; nó báo cáo Check đã chạy và phần chưa chạy.
- Framework không thay hệ thống thiết kế của Consumer repo; nó cung cấp token và Rule để repo ánh xạ vào.
- Framework không điều phối quy trình làm việc của agent; khi BMAD đã có spec và plan, Skill chỉ bổ sung ràng buộc UI.
- Không viết lại CLI sang ngôn ngữ khác.

## 9. Chỉ số thành công

**Chính**
- **SM-1**: Tại mỗi bản phát hành, số phát hiện thuộc tập của bản đó và mọi bản trước ở §7.2 còn tái hiện được = 0. Xác nhận FR-1…FR-14, FR-16, FR-17, FR-19 (R1); FR-21…FR-24, FR-26, FR-28…FR-30 (R2); FR-34, FR-42…FR-45, FR-50 (R4); cơ chế đo là FR-39.
- **SM-2**: Trên bản sao Chuẩn đích, `uxui verify --scope full` trả `NO_NEW_ISSUES`, `FAIL` hoặc `PARTIAL` (không `NOT_RUN`, không `BLOCKED`) với ≥ 95% File UI có Source adapter chạy, trong ngân sách NFR-1. Chỉ số này đo việc chạy được trên stack thật, không đo việc đạt chuẩn; đo trước Baseline bằng cấu hình ngoài repo ở 6.10b, đo lại sau Baseline trên bản sao đã cài ở 7.6. Cả hai dùng mẫu số FR-22. Lượt sau phải là `NO_NEW_ISSUES` hoặc `PARTIAL`. Xác nhận FR-21…FR-24, FR-51…FR-53, FR-57.
- **SM-3**: Chuỗi cài, cập nhật, rollback và gỡ trên bản sao Chuẩn đích làm đổi 0 Customer file, đo bằng so hash trước và sau. Xác nhận FR-1…FR-8, FR-55.

**Phụ**
- **SM-4**: 100% dòng trạng thái trong báo cáo xác minh và bảng tương thích có lượt CI tương ứng. Xác nhận FR-37, FR-38, FR-58.
- **SM-5**: Bộ câu hỏi Task hint đạt precision và recall ≥ 0,8; mọi Skill nhận ≥ 1 Rule MUST đúng nhóm. Xác nhận FR-26, FR-56.
- **SM-6**: Tỷ lệ Rule có Check đứng tên ≥ 25% khi phát hành R4, tính trên cả ba tầng Check và báo riêng tỷ lệ của tầng `static`. Xác nhận FR-45.

**Chỉ số đối trọng (không tối ưu)**
- **SM-C1**: Tỷ lệ File UI `UNSUPPORTED`, số ngoại lệ đang hiệu lực, số Issue trong Baseline, số Check đã tắt và số chỗ dùng token đã bridge. Đối trọng SM-2: không đạt kết quả đẹp bằng cách thu hẹp App scope, thêm ngoại lệ, phình Baseline hay tắt Check.
- **SM-C2**: Số Rule MUST. Đối trọng SM-6: không tăng tỷ lệ bằng cách xoá hay hạ mức Rule chưa có Check.
- **SM-C3**: Số Rule MUST áp dụng bị thiếu trong ngữ cảnh mặc định. Đối trọng ngân sách của FR-27.

## 10. Câu hỏi mở

1. Kiểm thật trên máy Windows (ngoài CI) có cần trước beta không?

Đã quyết theo uỷ quyền của chủ sở hữu (2026-12-11): token khai trong Token bridge đã được phê duyệt không sinh Issue `FND-001`, vì Rule này yêu cầu «token đã được phê duyệt» chứ không yêu cầu tiền tố `--ds-*`; điều kiện ở FR-51.

Chủ sở hữu quyết trực tiếp (2026-12-12): repo dùng Token bridge không bao giờ nhận `PASS`, vì phê duyệt là thứ repo tự khai và Framework không kiểm được ai đã duyệt. Kết quả cao nhất là `NO_NEW_ISSUES` với `TOKEN_BRIDGE_ACTIVE`. Hệ quả đã được nêu khi hỏi: Chuẩn đích chỉ đạt `PASS` nếu chuyển hẳn sang token của Framework.

Đã quyết sau audit độc lập `spec-plan-audit-2026-12-11.md` (2026-12-11), theo cùng uỷ quyền: ngoại lệ giữ điều kiện của `EXC-002` và không áp cho Rule có ánh xạ WCAG hay bảo mật (FR-25); Token bridge chỉ tính khi có ánh xạ, một token ánh xạ được nhiều vai trò (FR-51, FR-57); Luật dự án đứng sau sàn bắt buộc (FR-54); mốc giảm chỉ mục Rule hạ từ 30% xuống 15% vì 30% không đạt được về số học (FR-45); tỷ lệ Rule có Check tính cả ba tầng (FR-45, SM-6).

Đã quyết sau lượt soát độc lập thứ hai (2026-12-11), theo cùng uỷ quyền và theo nguyên tắc «giữ nghĩa chặt của `PASS`, đặt tên riêng cho mọi nhân nhượng»: `PASS` được định nghĩa bằng Check tầng `static`, không còn viết «đạt Rule của rulebook» vì phần lớn Rule cần người duyệt; ngoại lệ đang hiệu lực và cấu hình lấy từ ngoài repo trở thành khoảng miễn; bỏ ngưỡng 5% file không được kiểm; khoá cấu hình chỉ được làm Check chặt hơn; phê duyệt Token bridge gắn với digest nội dung.

Sửa theo phản đối của chủ sở hữu (2026-12-11): bản vá sau audit từng cho repo dùng Token bridge đạt `PASS` khi một phần cặp contrast chưa được kiểm (tập vai trò bắt buộc thu gọn theo Profile). Đã bỏ: mọi cặp contrast của Framework phải được tính; còn cặp chưa tính thì cao nhất là `PARTIAL`.

Đã quyết 2026-12-12 theo uỷ quyền của chủ repo: Profile do Framework nhận diện; repo chỉ được thêm. Bỏ một Profile nhận diện là khoảng miễn `CHECKS_DISABLED` (đã thay bằng quyết định 2026-12-12 «verify không phụ thuộc Profile» bên dưới); nhận diện sai được sửa trong Framework, không bằng cấu hình của repo (FR-53). Cùng ngày: lượt `--app-scope` đếm File UI bị loại trên toàn project; mục theme Tailwind có giá trị literal là giá trị thô; danh sách đuôi File UI thuộc Framework và `.svg` không phải File UI (§3, FR-21…FR-23).

Chủ repo chọn (đã quyết 2026-12-12): `--release` chỉ chạy khi gốc project trùng gốc git; `--project` trỏ vào thư mục con kèm `--release` → `ERROR`, exit 2, `INVALID_SCOPE`. Không có git thì `--release` vẫn chạy và Envelope ghi `projectRoot: null`. Lượt không `--release` trên thư mục con vẫn có thể `PASS`, nhưng chỉ nói về thư mục đó (§3, FR-21).

Đã quyết 2026-12-12 theo uỷ quyền của chủ repo, sau lượt soát thứ ba: (1) Check `raw-literal-sweep` quét giá trị thô trong mọi file mã và style được git liệt kê, bất kể khai báo phạm vi của repo; `adapterOptions.tailwind.configPath` chỉ thêm ứng viên cấu hình Tailwind (FR-22, FR-23). (2) Lượt `--scope changed`/`staged` không bao giờ `PASS` (tốt nhất `NO_NEW_ISSUES` với `SCOPE_EXCLUDED` `partial-scope`), và `--release` đòi `--scope full` (FR-11). (3) `.svg` độc lập là asset, không bị quét, đếm trong `svgAssetCount`; SVG trong JSX hay HTML vẫn được kiểm (§3). Chủ repo uỷ quyền rõ cho điểm này; rủi ro `<style>` trong `.svg` nạp qua SVGR thành CSS toàn cục được ghi nhận và giữ nguyên quyết định. (4) `PASS` là đạt bản rulebook đã Pin; Pin cũ hơn Bản cài CLI chỉ là cảnh báo, Pin thấp hơn bản tối thiểu được hỗ trợ bị chặn (§3). (5) Không nhận diện được Profile nào thì áp mọi Profile (FR-53; đã thay bằng quyết định ngay sau đây).

Đã quyết 2026-12-12 theo uỷ quyền: verify không phụ thuộc Profile, thay cho quyết định Profile trước đó. `uxui verify` chạy mọi Check tầng `static` của mọi Profile trên mọi repo; Profile và `profiles` chỉ còn dùng cho `context`, hướng dẫn agent và `doctor`; nhánh `profiles` → `CHECKS_DISABLED` và luật «không nhận diện được thì áp mọi Profile» bị bỏ khỏi verify; `detectedProfiles` còn trong Envelope chỉ để báo; hai Check tầng `static` của hai Profile mâu thuẫn trên cùng một mẫu làm bước dựng rulebook fail (FR-53, FR-45). Cùng ngày, theo uỷ quyền: không mở rộng glob test/story mặc định (`e2e/`, `tests/`, `fixtures/`), vì giữ glob hẹp nghĩa là kiểm nhiều file hơn. (6) CLI cài trong thư mục bị git bỏ qua của project (ví dụ `.venv/`) được dùng; CLI nằm ở đường dẫn được track vẫn bị từ chối (FR-28).

Đã trả lời ở bước kiến trúc (`ARCHITECTURE-SPINE.md`): công cụ phân tích JSX/TSX (AD-11), dạng lỗi tham số MCP (AD-17), cách cập nhật Trust catalog (AD-4, AD-20).

## 11. Chỉ mục giả định

- §0 — chủ sở hữu giao toàn quyền quyết định cho người soạn ở mọi cổng (ghi trong memlog ngày 2026-12-11).
- FR-11 — mốc mặc định của Scope `changed`.
- FR-13 — giới hạn dòng 4 MiB.
- FR-14 — 50 Rule mỗi trang.
- FR-22 — 95% File UI được kiểm trên Chuẩn đích.
- FR-24 — nhận diện stack dưới 10 giây.
- FR-26 — bộ 40 câu, ngưỡng 0,8.
- FR-27 — ngân sách 8 KB.
- FR-31 — Runtime giảm 30%.
- FR-34 — 9 Skill lõi.
- FR-35 — hook dừng sau 30 giây.
- FR-36 — bộ 50 câu.
- FR-40 — ngưỡng độ phủ 88% và 75%.
- FR-45 — 25% Rule có Check (tính cả ba tầng); 10% trùng lặp metadata; chỉ mục Rule nhỏ hơn 15%.
- FR-46 — `tokens.css` nhỏ hơn 60%.
- FR-49 — ít nhất 4 Rule mỗi nhóm mới.
- NFR-1 — bốn mốc thời gian.
- FR-20 — repo Framework không thuộc gói GitHub Enterprise Cloud.
- NFR-5 — chưa có Consumer repo thật nào cài alpha.1 (Chuẩn đích chưa cài: đã kiểm); cam kết nâng cấp vì vậy chỉ cần chứng minh trên fixture.
