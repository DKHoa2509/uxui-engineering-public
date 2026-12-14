# Input reconciliation: skills/adapters audit ↔ PRD nháp

- Ngày: 2026-12-11
- Nguồn đối chiếu: `_bmad-output/planning-artifacts/research/audit-2026-12-11/skills-adapters.md` (SA-01…SA-20, SA-U1…SA-U5)
- PRD đối chiếu: `prd.md` và `addendum.md` trong cùng thư mục với file này (bản đọc lúc 13:11).
- Cách làm: đọc toàn văn PRD và addendum, so từng ID với FR/NFR/§7.2/addendum; kiểm lại một số số liệu trên repo tại `a1e18fb` (ghi rõ ở chỗ dùng). Không sửa `prd.md`, `addendum.md`.

## Verdict

PRD phủ đủ cả 25 ID của nguồn này (không ID nào THIẾU hẳn), nhưng có 4 chỗ cần sửa trước khi chốt:

- FR-28 ghi cách gọi CLI vào Lock, trong khi Lock được commit và dùng chung giữa các máy.
- FR-35 cần ghi hook vào cấu hình Host, mâu thuẫn với FR-55 («`init` không sửa cấu hình … hook»).
- Nhiều phép kiểm của FR-29, FR-30, FR-34 hoặc yếu hơn phát hiện, hoặc chỉ kiểm được trên LLM thật.
- Phần «hợp đồng sống» và «description Use when / Do not use» của FR-34 là điều kiện tiên quyết của FR-26 và FR-30 (R2), nên phải kéo lên R2.

## 1. Bảng phủ ID → nơi phủ

| ID | Nội dung tóm tắt | Nơi phủ trong PRD | Mức phủ |
|---|---|---|---|
| SA-01 | `--task <tên skill>` trả 0–7 rule lạc đề | FR-26 (R2); FR-33 (validator kiểm Task hint) | Đủ, xem 2.1 |
| SA-02 | Không có `uxui` trên PATH của consumer | FR-28 (R2) | Phủ nhưng sai cơ chế, xem 2.2 |
| SA-03 | Marketplace Codex sai schema; `skillsDir` | FR-29 (R2) | Thiếu một nửa: phép kiểm không chạm `plugin.json`, xem 2.3 |
| SA-04 | Marketplace Claude sai chỗ | FR-29 (R2) | Đủ |
| SA-05 | `docs/compatibility.md` khẳng định quá mức | FR-29 (R2) và FR-37 (R3) | Đủ; lưu ý khoảng R2→R3, xem 2.3 |
| SA-06 | Description thiếu «khi nào dùng / không dùng» | FR-30 (R2) | Phủ; phép kiểm mơ hồ, xem 3 |
| SA-07 | Skill chồng lấn | FR-34 (R4); addendum §2 «Skill» | Phép kiểm yếu, xem 2.5 |
| SA-08 | Skill sinh từ khuôn, không ví dụ, không tầng nạp | FR-34 (R4) | Đủ |
| SA-09 | Skill ghi tự kích hoạt được | FR-30 (R2) | Phép kiểm cần LLM thật, xem 2.4 |
| SA-10 | `workflow-contracts.json` chỉ là tài liệu | FR-34 (R4); addendum §2 «Ngữ cảnh Rule», «Skill» | Phủ nhưng xếp quá muộn, xem 4 |
| SA-11 | Không kiểm drift builder trong CI | FR-34 (R4) và FR-38 (R3) | Phủ hai lần; xếp muộn hơn các FR R2 đổi builder, xem 4 |
| SA-12 | 144 bản SKILL.md trong consumer; adapters trong gói consumer | FR-31 (R2) | Phủ; chỉ số 30% không đạt được bằng FR này, xem 3 |
| SA-13 | Chiếu trùng `.gemini`/`.agents`; `doctor` tìm sai chỗ | FR-31 (R2) | Phủ; mâu thuẫn với FR-35 (Copilot), xem 2.6 |
| SA-14 | Managed block mỏng, Antigravity nạp 2 lần | FR-32 (R2) | Thiếu phép kiểm cho nội dung, xem 2.7 |
| SA-15 | Gemini manifest ngoài spec; 7/18 lệnh | FR-29 (R2) | Phần «7/18 lệnh» THIẾU |
| SA-16 | Không dùng hook/bin/subagent; `hooksEnabled` rỗng | FR-35 (R4) | Phủ; mâu thuẫn FR-55, xem 2.8 |
| SA-17 | Đường dẫn pattern không nhất quán | FR-33 (R2) | Đủ |
| SA-18 | Lệch ngôn ngữ; `AGENTS.md:4` trỏ sai `skills/` | FR-32 (R2); NFR-7 | Phần «AGENTS.md trỏ sai đường dẫn» chỉ phủ ngầm, xem 2.7 |
| SA-19 | Stub Cursor/Copilot | FR-35 (R4) | Đủ |
| SA-20 | Validator yếu | FR-33 (R2); addendum §4 dòng FR-33 | Đủ |
| SA-U1 | Một nguồn Projection + plugin Claude | FR-29, FR-31, FR-38 | Đủ |
| SA-U2 | Viết lại skill, tầng nạp | FR-34 (R4) | Đủ, xem 4 về tách |
| SA-U3 | Hợp đồng sống | FR-34 (R4) | Phủ, xếp muộn, xem 4 |
| SA-U4 | Hook + `bin/` + subagent | FR-28 (CLI), FR-35 (hook) | `bin/` và subagent reviewer THIẾU (không FR nào nhắc) |
| SA-U5 | Bộ đánh giá kích hoạt | FR-36 (R4) | Đủ; không có ngưỡng đạt, xem 3 |

Mục Cursor/Copilot/Windsurf của nguồn: Cursor và Copilot phủ ở FR-35; Windsurf/Cline không có trong PRD và cũng không nằm trong §7.2. Nên ghi vào §7.2 cho rõ (nguồn ghi «chưa kiểm»).

## 2. FR yếu hơn, sai lệch hoặc mâu thuẫn với phát hiện

### 2.1 FR-26 (SA-01)

- Phép kiểm «Task hint không khớp gì → exit 2» phá mọi skill hiện hành: skill đang gọi `--task build`, `verify`… (trả 0–1 rule, không phải «không khớp gì», nhưng sau khi đổi sang khớp theo từ nguyên vẹn thì rất có thể thành 0). FR-26, FR-33 và việc sửa `--task` trong SKILL.md phải vào cùng một bản, cùng một PR. Nên ghi thành ràng buộc thứ tự trong §7.1.
- «Mỗi Skill có một Task hint mặc định trả ít nhất một Rule MUST đúng nhóm»: «đúng nhóm» chưa định nghĩa. `uxui-setup`, `uxui-help`, `uxui-context` không có nhóm Rule tự nhiên. Cần bảng skill → tiền tố Rule kỳ vọng nằm trong hợp đồng workflow, và danh sách skill được miễn.

### 2.2 FR-28 (SA-02) — sai cơ chế

- «Managed block và Lock ghi cách gọi CLI chạy được trên máy đã cài». Lock (`.uxui/lock.json`) được commit vào repo và dùng chung giữa các máy và CI. Ghi đường dẫn tuyệt đối của một máy vào Lock sẽ sai trên máy khác. Nguồn SA-02 cũng đề xuất ghi vào Lock — đó là đề xuất sai của nguồn, được sửa ở đây.
- Sửa: Lock không chứa thông tin riêng của máy. Managed block ghi thứ tự phân giải CLI (ví dụ `uxui` trên PATH → biến môi trường `UXUI_BIN` → `uvx`/`pipx run`). `doctor` thử chạy theo đúng thứ tự đó.
- Phép kiểm đề xuất: trong shell sạch chỉ có PATH hệ thống cộng bước cài theo hướng dẫn, chạy đúng dòng lệnh mà Managed block ghi → exit 0, in phiên bản khớp Lock.
- Đường `bin/` của plugin Claude (SA-U4) không có trong FR nào. Nguồn: `https://code.claude.com/docs/en/plugins-reference` (mục Standard layout, `bin/`).

### 2.3 FR-29 (SA-03, SA-04, SA-05, SA-15)

- «Lệnh thêm marketplace … thành công» chỉ kiểm được file marketplace, không kiểm được `plugin.json`. Ví dụ, với Codex, `marketplace add` thành công vẫn không phát hiện được `skillsDir` sai. Cần thêm bước cài plugin thật rồi liệt kê skill: Claude `claude plugin install <tên>@<marketplace>` cộng `claude plugin validate --strict`; Codex `codex plugin add …`. Sau đó kiểm 18 (hoặc số trong hợp đồng) skill hiện ra.
- «Manifest của Gemini chỉ dùng trường có trong đặc tả»: không có Gemini CLI trên máy và trong CI, nên chỉ kiểm được bằng danh sách trường cho phép. Danh sách đó phải ghi URL nguồn và ngày tra (`https://geminicli.com/docs/extensions/reference/`). Nếu kiểm theo cách này thì trạng thái phải ghi `SCHEMA_CHECKED`, không ghi PASS.
- SA-15 «chỉ 7/18 lệnh TOML» không có phép kiểm nào. Cần một trong hai: sinh đủ lệnh, hoặc ghi lý do chọn tập con vào hợp đồng.
- Khả thi CI: cần cài Claude Code và Codex CLI ở phiên bản ghim trên runner. `claude plugin validate` và `marketplace add` từ thư mục cục bộ chạy được không cần đăng nhập — đã chạy cục bộ với Claude Code `2.1.334` và Codex CLI `0.173.0`; trên runner CI thì chưa kiểm. Thiếu ghi phiên bản ghim, cách cập nhật phiên bản ghim, và hành vi khi Host đổi schema.
- Khoảng R2→R3: FR-29 (R2) yêu cầu bảng tương thích ghi `NOT_RUN` khi không có lượt cài thử, nhưng bảng chỉ được sinh tự động ở FR-37 (R3). Giữa R2 và R3 bảng vẫn sửa tay. Nên ghi rõ: R2 sửa tay theo kết quả CI, R3 sinh tự động.

### 2.4 FR-30 (SA-06, SA-09)

- «… chỉ chạy khi người dùng gọi tường minh trên Host có hỗ trợ cờ đó»: không kiểm được nếu không chạy LLM thật. Phép kiểm tĩnh thay thế: Projection cho Claude có `disable-model-invocation: true`; Projection cho Codex có `agents/openai.yaml` với `policy.allow_implicit_invocation: false`. Nguồn Codex: `https://learn.chatgpt.com/docs/build-skills`. Trường Claude: chưa kiểm trên tài liệu.
- Xung đột ngầm với FR-31: cờ riêng của Host làm Projection Claude khác Projection `.agents/skills`, phá bất biến «byte-identical projection» mà README và `build_adapters.py:234` đang khẳng định. Không sai về thiết kế, nhưng PRD cần nói rõ bất biến mới là «cùng nguồn, khác cờ theo Host», và đổi assertion tương ứng.
- Thêm khoá ngoài spec agentskills vào SKILL.md dùng chung có thể bị Host khác từ chối hoặc bỏ qua: chưa kiểm. Nên chỉ chèn cờ vào Projection của Host cần nó.

### 2.5 FR-34 (SA-07, SA-08, SA-10, SA-11)

- «Không còn hai Skill có cùng câu ví dụ kích hoạt»: ở alpha.1 đã đạt sẵn (18 câu ví dụ đều khác nhau), nên phép kiểm này không đo được chồng lấn. Thay bằng: mỗi cặp skill cùng cụm có câu phân định («prefer X when…») trong description; và tỷ lệ chọn nhầm trong cụm audit/review/verify và build/… trên bộ FR-36 dưới một ngưỡng.
- «Mỗi Skill có một ví dụ đầu ra hoàn chỉnh»: «hoàn chỉnh» cần định nghĩa — ví dụ đầu ra hợp lệ theo schema ledger (task/scope, rule IDs, findings, evidence).
- «`update` chuyển sang bộ Skill mới mà không mất Projection đã sửa tay» mâu thuẫn trực tiếp với FR-2: FR-2 bắt `update` dừng khi có Managed file bị sửa tay. Cần chọn một: (a) dừng như FR-2 và in hướng dẫn hợp nhất; hoặc (b) giữ file đã sửa, bỏ khỏi manifest và báo. Uninstall hiện đang làm theo (b) (`retainedModifiedFiles`).

### 2.6 FR-31 (SA-12, SA-13) mâu thuẫn với FR-35

- «Mỗi Host thấy mỗi Skill đúng một lần» không đạt được khi cấu hình cả `claude` và Copilot hoặc Cursor: Copilot đọc `.github/skills`, `.claude/skills` và `.agents/skills` (`https://code.visualstudio.com/docs/agents/reference/agent-skills-reference`), nên thấy cả bản Claude lẫn bản dùng chung. Cursor đọc `.claude/skills` chỉ có ở nguồn bên thứ ba: chưa kiểm.
- Cần quy tắc tường minh, ví dụ: khi có Copilot/Cursor và Claude, chỉ chiếu `.claude/skills`, hoặc chấp nhận trùng và ghi vào `doctor`. Symlink giữa hai thư mục: Codex có theo symlink (`https://learn.chatgpt.com/docs/build-skills`); Claude Code với symlink: chưa kiểm.
- «`doctor` phát hiện Skill trùng với plugin cài ở cấp người dùng»: kiểm được với HOME tạm. Nên ghi cả `~/.agents/skills` và `~/.claude/plugins`.
- Tương thích ngược: consumer alpha.1 đã có `.gemini/skills`. Khi FR-31 bỏ thư mục này, `update` phải gỡ bản chưa sửa và giữ, báo bản đã sửa. FR-8 chỉ nói «Host bị bỏ», còn ở đây Host vẫn giữ nhưng đường chiếu đổi. Cần một phép kiểm riêng.

### 2.7 FR-32 (SA-14, SA-18)

- Mô tả FR nêu ba nội dung (cách gọi CLI, bảng chọn Skill, luật no-ui) nhưng không phép kiểm nào kiểm chúng. Cần: block chứa dòng gọi CLI của FR-28; bảng chọn sinh từ hợp đồng workflow; câu luật no-ui; giới hạn kích thước.
- «Không bị nạp hai lần trên Host đọc nhiều file hướng dẫn»: chỉ kiểm được tĩnh qua bảng «Host → file hướng dẫn Host đọc», ghi URL nguồn. Antigravity đọc cả `AGENTS.md` và `GEMINI.md` (`https://antigravity.google/docs/rules-workflows`). Khi cấu hình cả Gemini lẫn Antigravity thì khó tránh trùng, trừ khi Gemini dùng `contextFileName: "AGENTS.md"` (`https://geminicli.com/docs/extensions/reference/`; với Gemini không qua extension: chưa kiểm).
- SA-18 phần «`AGENTS.md:4` của repo Framework trỏ `skills/`» không được nêu. Cũng chưa rõ `AGENTS.md` của repo Framework là «nội dung cho agent» (tiếng Anh theo NFR-7) hay «tài liệu kỹ thuật» (tiếng Việt). Cần chốt.

### 2.8 FR-35 (SA-16) mâu thuẫn với FR-55

- FR-55: «`init` không sửa cấu hình MCP, hook hay cài đặt Host của dự án». FR-35: bật `hooksEnabled` thì verify tự chạy trên Claude Code. Hook cấp project của Claude nằm trong `.claude/settings.json`, tức là cấu hình Host mà FR-55 cấm sửa.
- Cách gỡ: hook chỉ đi qua plugin/extension (Claude `hooks/hooks.json` trong plugin; Gemini `hooks/hooks.json` trong extension; Codex plugin hook cần người dùng trust, theo `https://developers.openai.com/codex/plugins/build`). Hoặc FR-55 thêm ngoại lệ: chỉ khi người dùng bật `hooksEnabled` tường minh, và kế hoạch dry-run liệt kê file sẽ sửa.
- Phép kiểm «sửa một file UI trên Claude Code → verify tự chạy» cần phiên Claude thật. Phép kiểm tĩnh thay thế: chạy script hook với JSON `PostToolUse` mẫu trên stdin, đường dẫn `.tsx` → gọi verify; `.py` → thoát 0 không gọi. Kèm một lượt E2E thật, ghi `NOT_RUN` khi không chạy.

## 3. FR không khả thi hoặc mơ hồ

- **FR-31, «Runtime giảm ≥ 30%»: không đạt được bằng phạm vi của FR-31.** Đo trên repo `a1e18fb` (`du -sk`): `adapters/` 380 KB trên khoảng 2,8 MB của gói consumer, tức khoảng 13–14%. `tokens/` chiếm 1.752 KB, trong đó `tokens.bundle.json` 1.208 KB (TP-19). Muốn đạt 30% phải gộp thêm TP-19 (FR-38) hoặc FR-46 (R4). Nên đổi chỉ số thành «gói consumer không chứa `adapters/`, số SKILL.md trong consumer = số skill × số đường chiếu», hoặc chuyển mốc 30% sang FR khác.
- **FR-30, «Validator fail khi mô tả thiếu điều kiện dùng hoặc điều kiện loại trừ»:** cần mẫu cụ thể (ví dụ description phải chứa «Use when» và «Do not use»), nếu không validator chỉ đoán.
- **FR-36:** có bộ câu và cách ghi kết quả nhưng không có ngưỡng đạt, cũng không chỉ số SM nào dùng nó. Hoặc ghi rõ đây là phép đo không chặn phát hành, hoặc thêm ngưỡng (ví dụ kích hoạt nhầm cho câu backend ≤ 5%) vào §9.
- **FR-29 trong CI:** khả thi nhưng thiếu ghim phiên bản Host và quy trình khi Host đổi schema (xem 2.3).
- **FR-35, Cursor/Copilot «tạo đúng file hướng dẫn của từng Host»:** chưa có danh sách file cụ thể và nguồn. Copilot: `.github/copilot-instructions.md` (chưa kiểm trong phiên audit). Cursor: `.cursor/rules/*.mdc` có frontmatter (chưa kiểm).

## 4. FR-34: có nên tách lên sớm hơn không, và rủi ro cho consumer đã cài

### Đề xuất tách FR-34 thành ba phần

1. **FR-34a «Hợp đồng sống tối thiểu» → R2, cùng FR-26/FR-30/FR-33.**
   - Hợp đồng workflow sinh: `mode`/`release` cho frontmatter, Task hint mặc định cho từng skill, tiền tố Rule kỳ vọng, cờ không tự kích hoạt cho từng Host, bảng chọn skill của Managed block.
   - Lý do: FR-26 cần Task hint mặc định theo skill; FR-30 cần cờ theo Host; FR-32 cần bảng chọn skill. Addendum §2 đã ghi bảng từ khoá «nằm trong dữ liệu (cạnh hợp đồng workflow)» và «hợp đồng workflow sinh ra … cờ không tự kích hoạt». Nếu hợp đồng chỉ thành nguồn ở R4 thì R2 phải khai các dữ liệu này ở chỗ khác rồi R4 chuyển lại. Công sức S theo nguồn SA-10.
2. **FR-34b «Kiểm drift builder» → R1 hoặc R2 (thay vì R3 ở FR-38).**
   - Lý do: R2 sửa `build_skills.py` và `build_adapters.py` nhiều lần (FR-29…FR-33). Không có kiểm drift thì sửa tay SKILL.md lọt qua ngay trong R2. Công sức S.
3. **FR-34c «Gộp còn khoảng 9 skill + references/ + ví dụ đầu ra» → giữ R4.**

Phần «description Use when / Do not use» đã nằm ở FR-30 (R2), nên không cần tách khỏi FR-34. Nhưng nếu R2 viết lại description cho 18 skill rồi R4 gộp còn 9, khoảng một nửa công viết description ở R2 bỏ đi. Có hai cách:

- (a) chấp nhận làm hai lần (công sức S, rẻ);
- (b) kéo luôn FR-34c lên R2.

Khuyến nghị (a): giữ R2 hẹp, vì R2 đã nặng với JSX/TSX.

### Rủi ro phá consumer đã cài khi gộp skill (FR-34c)

- **Tên skill biến mất.** Người dùng hoặc tài liệu của consumer (CLAUDE.md riêng, workflow BMAD, ghi chú) có thể gọi `uxui-banner`, `uxui-enterprise`…, hoặc tên có namespace plugin `uxui-engineering:uxui-banner`. Sau khi gộp, lời gọi đó không còn trỏ tới skill nào. Giảm thiểu: giữ skill cũ một bản phát hành dưới dạng stub, description «Deprecated: use uxui-build (references/banner)», rồi mới xoá; ghi changelog theo NFR-5.
- **Projection đã sửa tay.** Xem mâu thuẫn FR-34 ↔ FR-2 ở 2.5. Với skill bị xoá mà người dùng đã sửa: giữ file, bỏ khỏi manifest, báo trong Envelope (giống hành vi `retainedModifiedFiles` của `uninstall` hiện có).
- **Plugin cấp người dùng.** Người cài plugin Claude/Codex sẽ nhận bộ skill mới khi plugin tự cập nhật, lệch với Runtime pin trong repo. Cần ghi `engines`/phiên bản và để `doctor` báo lệch phiên bản giữa plugin và Lock.
- **Số consumer đã cài.** Không biết (câu hỏi mở 4 của PRD). Nếu = 0 ngoài Chuẩn đích thì có thể bỏ stub; cần chốt trước R4.

## 5. Ghi chú về chính nguồn

- SA-02 trong nguồn đề xuất ghi đường dẫn CLI vào `.uxui/lock.json`. Đề xuất này sai vì Lock được commit và dùng chung (xem 2.2). FR-28 đã chép theo; nên sửa cả hai.
- Phép kiểm trùng Copilot (2.6) dựa trên tài liệu VS Code; hành vi dedupe của Copilot khi trùng tên: chưa kiểm.
