# Audit lifecycle giao dịch + bảo mật ghi file của CLI `uxui`

- Ngày: 2026-12-11
- Commit: `a1e18fb`
- Phiên bản: `4.0.0-alpha.1`
- Phạm vi đã soi: `uxui_cli/lifecycle.py` (1146 dòng), `uxui_cli/ownership.py`, `uxui_cli/migration.py`, `uxui_cli/constants.py`, `uxui_cli/main.py` (định tuyến lệnh, exit code); đối chiếu `docs/SPEC.md` §7 (exit code), §10 (safe lifecycle transaction) và `docs/PLAN.md` (L-01..L-16).
- Cách kiểm: đọc code toàn bộ phạm vi, rồi chạy thử thật bằng `.venv/bin/uxui` và `.venv/bin/python` trong thư mục nháp `mktemp -d` (`<tmp>/audit`). Dựng 3 bản phát hành alpha.1/2/3 bằng `build_release_bundle` vào thư mục nháp, các dự án thử `p1`..`pv`, công cụ tự viết `tools/mkzip.py` (đóng ZIP consumer có thêm file, tính lại MANIFEST), `tools/ztest.py` (ZIP độc), `tools/toctou.py` (mô phỏng tráo file). Không sửa file nào trong repo ngoài báo cáo này.
- Ghi chú phụ: lúc 12:32:06 trong repo xuất hiện thư mục `build/` (`build/lib/uxui_cli/*`, `build/bdist.macosx-27.0-arm64`), là sản phẩm setuptools/pip. Lệnh của audit này không chạy pip và `release_builder` không ghi vào `build/`, nhiều khả năng do agent khác chạy song song. Không xoá.
- `docs/v4-verification-report.md` ghi «L-01..L-16 PASS»; LC-01..LC-04 là phản ví dụ cho L-02, L-03, L-10, L-11, L-12.

Biến dùng trong lệnh tái hiện: `U=.venv/bin/uxui`, `R1/R2/R3` = đường dẫn ZIP consumer alpha.1/2/3, `S1/S2/S3` = SHA-256 tương ứng, `P` = thư mục dự án thử (đã `git init`).

## Critical

### LC-01. `update` ghi đè file của khách mà framework không quản lý
- Mức: critical
- Vị trí: `uxui_cli/lifecycle.py:767-769`
- Lỗi: `init` có kiểm `UNMANAGED_COLLISION` (dòng 594-599), còn `update` thì không. Khi bản mới có thêm skill trùng đường dẫn với file khách tự viết, file đó bị ghi đè rồi ghi vào danh sách «managed», nên lệnh `uninstall` sau này sẽ xoá luôn.
- Bằng chứng (đã chạy):
  - Tạo ZIP alpha.2 hợp lệ có thêm `skills/uxui-new/SKILL.md`: `python -I tools/mkzip.py $R2 extra.zip 4.0.0-alpha.2 '{"skills/uxui-new/SKILL.md":"---\nname: uxui-new\n---\nframework\n"}'`.
  - `$U install --project $P --version 4.0.0-alpha.1 --artifact $R1 --sha256 $S1 --agents claude --apply` → exit 0.
  - Khách tạo `.claude/skills/uxui-new/SKILL.md` = «CUSTOMER OWNED SKILL».
  - `$U update --project $P --to 4.0.0-alpha.2 --artifact extra.zip --sha256 <sha> --apply --json` → `toVersion 4.0.0-alpha.2`, không lỗi, exit 0.
  - `cat .claude/skills/uxui-new/SKILL.md` → `---\nname: uxui-new\n---\nframework` (nội dung khách mất).
- Cách sửa: đưa vòng kiểm va chạm của `init` thành hàm `_plan_projection_writes(managed, projected)` và dùng chung cho init/update/rollback.
- Công sức: S

### LC-02. `rollback` ghi đè và xoá file managed mà khách đã sửa
- Mức: critical
- Vị trí: `uxui_cli/lifecycle.py:871-894`
- Lỗi: rollback không gọi `detect_managed_drift` và không kiểm va chạm; chỉ kiểm `design.config.json`. `file_deletes` (dòng 894) xoá cả file managed đã sửa.
- Bằng chứng (đã chạy):
  - install alpha.1 → update alpha.2 (đều exit 0).
  - `echo "MY CUSTOM NOTE" >> .claude/skills/uxui-build/SKILL.md`.
  - `$U status --json` → `managedDrift: {'missing': [], 'modified': ['.claude/skills/uxui-build/SKILL.md']}` (phát hiện đúng).
  - `$U rollback --to 4.0.0-alpha.1 --dry-run --json` → không lỗi, 20 file sẽ ghi.
  - `$U rollback --to 4.0.0-alpha.1 --apply --json` → `toVersion 4.0.0-alpha.1`, không lỗi.
  - `grep -c "MY CUSTOM NOTE" .claude/skills/uxui-build/SKILL.md` → `0`. Preimage đã bị dọn sau COMMITTED nên mất hẳn.
- Cách sửa: chặn bằng `MODIFIED_MANAGED_FILE` như update (dòng 711-716) và áp dụng kiểm va chạm của LC-01.
- Công sức: S

## High

### LC-03. Lập kế hoạch ngoài khoá, cam kết trong khoá, không kiểm lại sau cam kết
- Mức: high
- Vị trí: `uxui_cli/lifecycle.py:662-665` (init), `uxui_cli/lifecycle.py:718-821` (update), `uxui_cli/lifecycle.py:906-910` (rollback), `uxui_cli/lifecycle.py:483-501` (`_commit_transaction`)
- Lỗi: guard downgrade/major/channel, đọc `old_lock` và `drift` đều chạy trước `project_lock`. SPEC §10.1 yêu cầu lấy khoá trước; §10.5-6 yêu cầu kiểm postcondition sau cam kết, code không làm.
- Bằng chứng (đã chạy): trên dự án alpha.1, chạy song song `update --to 4.0.0-alpha.3 ... --apply` và `update --to 4.0.0-alpha.2 ... --apply`, 3 lần (a, b, c):
  - Cả hai tiến trình đều báo `fromVersion 4.0.0-alpha.1` và COMMITTED (txId khác nhau).
  - Lần a, b: lock cuối `alpha.3`; lần c: lock cuối `alpha.2`, tức hạ bậc từ alpha.3 mà không có `--allow-downgrade`.
  - Backups mỗi lần có hai slot nhãn `4.0.0-alpha.1`: một chứa vendor alpha.1, một chứa vendor alpha.2 (lần a, b) hoặc alpha.3 (lần c).
  - Trên p9a: `$U rollback --to 4.0.0-alpha.1 --apply` → không lỗi, exit 0, nhưng `status` → `installedVersion 4.0.0-alpha.1, pinMatch False, MANIFEST.json digest mismatch: lock=1c8233e5…, actual=31714f60…`; `vendor/rulebook/MANIFEST.json` version = `4.0.0-alpha.2`.
- Cách sửa: chuyển toàn bộ bước đọc trạng thái + lập kế hoạch vào trong `with project_lock`; hoặc ghi `old_lock.manifestSha256` vào plan rồi so lại trong khoá, lệch thì `STALE_PLAN` (exit 4). Sau khi ghi lock, chạy `verify_installed_runtime_integrity`; sai thì tự rollback và exit 5. Trước khi dùng slot backup, kiểm vendor trong slot khớp `lock.manifestSha256` của chính slot.
- Công sức: M

### LC-04. `init`/`install` trên dự án đã cài: hạ bậc im lặng, không backup
- Mức: high
- Vị trí: `uxui_cli/lifecycle.py:538-545`, `uxui_cli/lifecycle.py:665-681`
- Lỗi: init không đọc lock hiện có, không áp guard downgrade/major/channel, không gọi `_retain_backup`.
- Bằng chứng (đã chạy): p1 init alpha.1 → `update --to 4.0.0-alpha.2 --apply` (backups: slot alpha.1) → `$U init --project $P --agents claude,codex --apply` → `runtimeVersion 4.0.0-alpha.1`; `status` → `installed 4.0.0-alpha.1 pin True`; backups vẫn chỉ có slot alpha.1, không có slot alpha.2.
- Cách sửa: nếu `.uxui/lock.json` tồn tại, init/install áp cùng guard như update và gọi `_retain_backup`, hoặc từ chối và hướng sang `update`.
- Công sức: S

### LC-05. Journal được tin tuyệt đối, có thể xoá file bất kỳ trong dự án
- Mức: high
- Vị trí: `uxui_cli/lifecycle.py:146-165`
- Lỗi: mọi đường dẫn trong `touchedFiles` không có preimage đều bị `unlink`. Không kiểm schema, không kiểm `txId`, không kiểm có `pre-<txId>`. `.uxui/transactions/` (gồm `active.json` và backups ~2,8 MB) không được gitignore (dự án thử không có `.gitignore`, code không tạo), nên có thể bị commit hoặc đưa vào qua PR.
- Bằng chứng (đã chạy):
  - Dự án có `src/app.ts`, `README.md`; ghi `.uxui/transactions/active.json` = `{"txId":"deadbeef","state":"PREPARED","touchedFiles":["src/app.ts","README.md"],"hadPriorVendor":true,"vendorTouched":true}`.
  - `$U init --project $P --agents claude --apply --json` → `recovery: {'previousState': 'PREPARED', 'recoveredTxId': 'deadbeef', 'removed': ['src/app.ts', 'README.md'], 'restored': []}`; `ls README.md` → No such file; `src/` rỗng.
  - `active.json` = `{"txId":"abc","state":"PREPARED","touchedFiles":"CLAUDE.md"}` → update chạy không lỗi; code duyệt chuỗi từng ký tự (`C`, `L`, …) như đường dẫn.
- Cách sửa: validate journal bằng JSON schema; `txId` khớp `^[0-9a-f]{12}$`; chỉ xoá file trong danh sách `createdFiles` ghi sẵn trong journal và chỉ khi có `pre-<txId>/.complete`. Init ghi `.uxui/.gitignore` chứa `transactions/`.
- Công sức: S-M

### LC-06. Managed block có sẵn nhưng manifest không theo dõi bị ghi đè im lặng; marker trùng chỉ xử lý block đầu
- Mức: high
- Vị trí: `uxui_cli/ownership.py:79-86`, `uxui_cli/ownership.py:41-47`
- Lỗi: khi `expected_prev_block_sha=None` (manifest chưa có entry) thì thay block mà không hỏi. Regex chỉ tìm block đầu tiên.
- Bằng chứng (đã chạy): `CLAUDE.md` = `# Team` + block `uxui-core` chứa «TEAM RULE: never delete this» + `tail` + block `uxui-core` thứ hai chứa «SECOND COPY».
  - `$U init --agents claude --apply` → exit 0; `grep -c "TEAM RULE"` → `0`; `grep -c "SECOND COPY"` → `1`.
  - `$U uninstall --apply` → exit 0; file còn `# Team`, `tail` và nguyên block thứ hai «SECOND COPY».
- Cách sửa: không có hash trong manifest mà block đã tồn tại với nội dung khác bản sắp render → `UNMANAGED_COLLISION`. Đếm marker start/end; khác đúng 1 cặp → `AMBIGUOUS_MANAGED_BLOCK`.
- Công sức: S

### LC-07. Backup tạo trước khi cam kết, update thất bại vẫn đẩy backup tốt ra khỏi retention
- Mức: high
- Vị trí: `uxui_cli/lifecycle.py:819-821`, `uxui_cli/lifecycle.py:388-392`
- Lỗi: `_retain_backup` chạy và prune trước `_commit_transaction`; retention hardcode 2 (`DEFAULT_BACKUP_RETENTION`), SPEC §10.7 yêu cầu cấu hình được và chỉ giữ «successful releases».
- Bằng chứng (đã chạy): p4 install alpha.1 → update alpha.2 (backups: slot alpha.1). `chmod 444 CLAUDE.md`; chạy `update --to 4.0.0-alpha.3 --apply` nhiều lần → mỗi lần `INTERNAL_ERROR 5 PermissionError`. Backups thành `…-4.0.0-alpha.2` và `…-4.0.0-alpha.2` (hai slot cùng phiên bản); `rollback --to 4.0.0-alpha.1 --dry-run` → `BACKUP_NOT_FOUND`.
- Cách sửa: tạo backup vào thư mục tạm, chỉ đổi tên thành slot và prune sau COMMITTED; prune loại trùng phiên bản; retention đọc từ config.
- Công sức: S

### LC-08. TOCTOU giữa lúc tính SHA và lúc mở ZIP
- Mức: high
- Vị trí: `uxui_cli/lifecycle.py:194-202`
- Lỗi: `sha256_file(path)` rồi `zipfile.ZipFile(path)` mở file lại lần hai theo đường dẫn.
- Bằng chứng (đã chạy, mô phỏng cửa sổ race): `tools/toctou.py` monkeypatch `sha256_file` để tráo file ngay sau khi hash sang ZIP có `skills/uxui-build/SKILL.md` = «EVIL INSTRUCTIONS» (manifest nội bộ tính lại hợp lệ) → `accepted with good SHA; uxui-build/SKILL.md = EVIL INSTRUCTIONS`. Manifest nội bộ không cứu được vì kẻ tấn công tự tính lại.
- Cách sửa: mở file một lần, đọc vào `BytesIO` (≤ giới hạn kích thước) hoặc copy vào tempdir mode 0600, hash chính bản đó rồi truyền file object cho `ZipFile`.
- Công sức: S

## Medium

### LC-09. Phục hồi giao dịch không bền
- Mức: medium
- Vị trí: `uxui_cli/lifecycle.py:146`, `uxui_cli/lifecycle.py:156-162`, `uxui_cli/constants.py:80-84`, `uxui_cli/constants.py:114-115`
- Lỗi: (a) `shutil.copy2` khôi phục cả mode read-only từ preimage; gặp một lỗi là dừng giữa chừng, chưa trả vendor về. (b) `write_json` không atomic và không fsync; journal bị cắt cụt thì mọi lệnh ghi trả exit 2 mãi mãi.
- Bằng chứng (đã chạy):
  - (a) p4, `CLAUDE.md` chmod 444 → update alpha.3 thất bại, recovery cũng thất bại tại `CLAUDE.md`. `status` → `4.0.0-alpha.2 pinMatch False incompleteTransaction True`; `.uxui/transactions` còn `active.json`, `pre-<id>`, `vendor-pre-<id>`; journal `state: VENDOR_SWAPPED`; vendor là alpha.3, lock alpha.2. Sau `chmod 644`, lần chạy tiếp recovery khôi phục lại mode 444 qua `copy2`, nên lại hỏng ở bước ghi.
  - (b) `active.json` = `{"txId": "abc", "state": "VEND` → `update --apply` → `INVALID_JSON 2 Malformed JSON: Unterminated string…`; `doctor` → `['INCOMPLETE_TRANSACTION']` với lời khuyên «run a write command», nhưng lệnh ghi lại fail → vòng lặp kẹt.
- Cách sửa: ghi qua file tạm + `os.replace` + fsync file và thư mục. Recovery khôi phục vendor trước, sau đó từng file kiểu best-effort, gom lỗi. Dùng `shutil.copyfile` thay `copy2`. Journal hỏng → `uxui doctor --repair-journal` hoặc fallback dựa vào lock + preimage.
- Công sức: M

### LC-10. Rác còn lại sau crash và sau uninstall
- Mức: medium
- Vị trí: `uxui_cli/lifecycle.py:147-149`, `uxui_cli/lifecycle.py:493-500`, `uxui_cli/lifecycle.py:472-475`
- Lỗi: crash sau COMMITTED để lại `vendor-pre-*` (mỗi thư mục là một bản vendor đầy đủ) vì recovery chỉ xoá `active.json`. Commit/uninstall chỉ xoá file, không xoá thư mục rỗng do framework tạo; backups không được dọn.
- Bằng chứng (đã chạy):
  - `kill -9` update ở 16 thời điểm (0.30–1.0 s) → cuối cùng `.uxui/transactions` còn `vendor-pre-0057aa5c706c`, `vendor-pre-344546a11823` mồ côi.
  - Sau `uninstall --apply` trên p2: còn 18 thư mục `.claude/skills/uxui-*` rỗng, `vendor/` rỗng, `.uxui` 2,8 MB (backups).
- Cách sửa: recovery gặp COMMITTED thì dọn `pre-<id>` và `vendor-pre-<id>`. Uninstall xoá thư mục cha rỗng do framework tạo và có tuỳ chọn `--purge-backups`.
- Công sức: S

### LC-11. Đổi host trên config v2 không được lưu, lock và config lệch nhau
- Mức: medium
- Vị trí: `uxui_cli/migration.py:45-53`, `uxui_cli/lifecycle.py:538-545`, `uxui_cli/lifecycle.py:748`
- Lỗi: với config v2, `migrate_v1_to_v2` bỏ qua `hosts`/`channel`. Update lấy host từ config nên xoá projection của host mới thêm.
- Bằng chứng (đã chạy): pg install `--agents claude` → install lại `--agents claude,gemini --apply` → `cfg hosts ['claude']`, `lock adapters ['claude', 'gemini']`, 18 file trong `.gemini/skills`. `update --to 4.0.0-alpha.2 --apply` → `filesDeleted` 18 file gemini; sau đó `.gemini` còn 0 file, 20 thư mục rỗng; lock adapters `['claude']`; `GEMINI.md` vẫn có block ghi `Runtime version: 4.0.0-alpha.1`. Tương tự `update --channel` không được ghi vào config (suy từ đọc code).
- Cách sửa: init/update ghi `agentIntegration.hosts`/`channel` vào config khi người dùng truyền tham số (có diff preview). Block của host bị bỏ phải gỡ theo quy trình uninstall-block.
- Công sức: S-M

### LC-12. `IGNORED_DIRS` làm thủng kiểm manifest và kiểm tamper
- Mức: medium
- Vị trí: `uxui_cli/lifecycle.py:283-286`, `uxui_cli/lifecycle.py:456`
- Lỗi: file dưới `node_modules/`, `.git/`… trong ZIP không nằm trong manifest vẫn được nhận và `copytree` vào `vendor/rulebook`; kiểm tamper sau cài cũng bỏ qua các thư mục này.
- Bằng chứng (đã chạy): `tools/ztest.py` → `ignored_dir_smuggle ACCEPTED unverified-extra=['.git/hooks/post-checkout', 'node_modules/evil.js']`. Thêm `vendor/rulebook/node_modules/inject.js` và `vendor/rulebook/.git/payload` sau khi cài → `status` `pinMatch True`.
- Cách sửa: gói phát hành không chứa thư mục bị bỏ qua; khi verify package/vendor, mọi file không có trong manifest là `MANIFEST_MISMATCH`.
- Công sức: S

### LC-13. Tham số phiên bản/kênh bị bỏ qua, provenance bị bịa
- Mức: medium
- Vị trí: `uxui_cli/main.py:205-215`, `uxui_cli/lifecycle.py:570-575`, `uxui_cli/lifecycle.py:635`
- Lỗi: `install --version` không so với phiên bản artifact; init không áp channel; build từ source cục bộ nhận `--version` tuỳ ý.
- Bằng chứng (đã chạy):
  - `install --version 9.9.9 --artifact $R1` → exit 0, `runtimeVersion 4.0.0-alpha.1`, channel `preview`.
  - `init --channel stable --artifact $R1` (prerelease) → được nhận, lock `channel: preview`.
  - `init --version 7.0.0` không artifact → lock `runtimeVersion 7.0.0`, `channel stable`; `commitSha` = HEAD framework (`a1e18fb7…`, kể cả khi working tree bẩn), `assetSha256` = SHA của `MANIFEST.json` chứ không phải asset (thấy ở p1: `assetSha256 == manifestSha256 == 1c8233e5…`).
- Cách sửa: so `--version` với `pkg_manifest.version` (`VERSION_MISMATCH`); áp `CHANNEL_EXCLUDED` cho init; build từ source cục bộ đánh dấu `channel: dev`, `assetName: local-source`, không nhận `--version` tuỳ ý.
- Công sức: S

### LC-14. Exit code sai so với SPEC §7
- Mức: medium
- Vị trí: `uxui_cli/main.py:334`, `uxui_cli/ownership.py:69`, `uxui_cli/ownership.py:102`, `uxui_cli/lifecycle.py:258-261`, `uxui_cli/lifecycle.py:739`
- Lỗi: lỗi do dữ liệu/đầu vào rơi vào nhánh `Exception` chung → exit 5 `INTERNAL_ERROR`.
- Bằng chứng:
  - Đã chạy: `CLAUDE.md` = `# caf\xe9 latin1` → `init --json` → `INTERNAL_ERROR 5 UnicodeDecodeError: 'utf-8' codec can't decode byte 0xe9…`. Nên là 4 (`NON_UTF8_FILE`) kèm hướng dẫn.
  - Đã chạy: ZIP có file `skills` trùng tên thư mục → `IsADirectoryError` (exit 5 thay vì 4).
  - Suy từ đọc code: config là mảng JSON → `old_cfg.get(...)` dòng 739 → `AttributeError` (exit 5 thay vì 2).
- Cách sửa: decode qua helper fail-closed ném `ConflictError`; kiểm xung đột file/thư mục trong vòng duyệt ZIP; `require(isinstance(cfg, dict))` trước `.get`.
- Công sức: S

## Low

### LC-15. `rollback --to` khớp theo hậu tố, không validate semver
- Mức: low
- Vị trí: `uxui_cli/lifecycle.py:395-404`
- Lỗi: `d.name.endswith(f"-{target_version}")`, `to_version` không qua `parse_semver`.
- Bằng chứng (đã chạy): `rollback --project p3 --to alpha.1 --dry-run` → không lỗi, `toVersion 4.0.0-alpha.1`.
- Cách sửa: `parse_semver(to_version)` rồi so với `meta.json.version` thay vì so tên thư mục.
- Công sức: S

### LC-16. Tên file Windows nguy hiểm và trùng Unicode không bị chặn
- Mức: low
- Vị trí: `uxui_cli/lifecycle.py:222-248`
- Lỗi: không chặn tên dành riêng Windows, ký tự cấm, ADS, dấu chấm cuối; khoá casefold không chuẩn hoá Unicode.
- Bằng chứng (đã chạy, `tools/ztest.py`): `win_reserved ACCEPTED` với `skills/x/CON`, `aux.md`, `trail.`, `a:b.md` (ADS), `q?.md`. `nfc_nfd_dup REJECTED MANIFEST_MISMATCH` chỉ nhờ APFS gộp tên; trên Linux sẽ lọt (suy từ đọc code).
- Cách sửa: khoá so trùng = `unicodedata.normalize('NFC', …).casefold()`; chặn tên dành riêng Windows, ký tự `<>:"|?*`, tên kết thúc bằng dấu chấm hoặc khoảng trắng.
- Công sức: S

### LC-17. `uninstall` đi ngược lên thư mục cha / ghi vào thư mục chưa cài
- Mức: low
- Vị trí: `uxui_cli/context.py:45-54`, `uxui_cli/lifecycle.py:94-95`
- Lỗi: lệnh ghi dùng `find_repo_root` đi ngược lên cha; `project_lock` tạo `.uxui/transactions` cả khi dự án chưa init.
- Bằng chứng (đã chạy):
  - `uninstall --project p2/packages/web --json` (thư mục con chưa cài) → `projectRoot …/p2`, 19 file sẽ xoá.
  - `uninstall --project pe --apply` (chưa từng init) → exit 0, tạo `pe/.uxui/transactions`.
- Cách sửa: lệnh ghi yêu cầu `--project` đúng là root đã init (có `lock.json`), không đi ngược lên cha; chưa init → exit 2.
- Công sức: S

### LC-18. Bố cục phổ biến `CLAUDE.md -> AGENTS.md` (symlink) bị chặn hẳn
- Mức: low
- Vị trí: `uxui_cli/constants.py:139`
- Lỗi: an toàn (fail-closed) nhưng chặn một bố cục rất phổ biến.
- Bằng chứng (đã chạy): `AGENTS.md` thật, `CLAUDE.md` symlink tới nó; `init --agents claude,codex` → `SYMLINK_FORBIDDEN 4 Symlink component not allowed: CLAUDE.md`.
- Cách sửa: nhận diện symlink trỏ tới file instruction khác trong chính dự án, ghi block một lần, báo rõ trong plan.
- Công sức: M

### LC-19. Khoá trên Windows coi mọi `OSError` là có tiến trình khác giữ khoá
- Mức: low
- Vị trí: `uxui_cli/lifecycle.py:104-116`
- Lỗi: mọi `OSError` từ `msvcrt.locking` đều retry rồi báo `CONCURRENT_LOCK`, che lỗi thật.
- Bằng chứng: suy từ đọc code, chưa chạy (máy audit là macOS).
- Cách sửa: chỉ retry khi `errno` là EACCES/EDEADLK, lỗi khác ném nguyên.
- Công sức: S

## Đã thử, đứng vững

Tất cả đã chạy:
- ZIP có `../evil.txt` → `ARCHIVE_PATH_TRAVERSAL`; `/tmp/evil.txt` → `ARCHIVE_PATH_TRAVERSAL`; entry symlink → `ARCHIVE_SYMLINK`; `A.md` + `a.md` → `ARCHIVE_DUPLICATE_CASEFOLD`.
- Zip bomb 1,5 GiB số 0 nén còn 1,5 MB → `ARCHIVE_ZIP_BOMB` sau 0,3 giây.
- Dry-run ghi 0 byte (so mtime, size, inode): `init` mặc định; `update --dry-run`, `rollback --dry-run`, `uninstall --dry-run`, `status`, `doctor`.
- `init --apply` lặp lại 3 lần cho nội dung giống hệt (so SHA-256 mọi file), tuy vẫn ghi lại toàn bộ 36 file và vendor nên chưa phải no-op thật.
- Giữ nguyên CRLF và byte ngoài block (`od -c CLAUDE.md` vẫn `\r\n`).
- Ba `init --apply` song song → cả ba COMMITTED tuần tự, trạng thái nhất quán (`pin True`, không drift). Giữ flock từ bên ngoài → `uninstall --apply` exit 4 sau 5,1 giây. File khoá mồ côi không gây hại (flock tự nhả khi tiến trình chết).
- `kill -9` update ở 16 thời điểm: lệnh ghi tiếp theo luôn phục hồi về trạng thái nhất quán (ví dụ kill@0.30 s → `incomplete True`, lần sau `recovery previousState PREPARED`); trong lúc dở dang `context` trả exit 4; nội dung khách trong `CLAUDE.md` còn nguyên.
- Uninstall giữ lại file managed đã sửa.
- Đường dẫn dự án là symlink → được resolve đúng (`projectRoot …/pt/real`).
- Config hỏng hoặc `schemaVersion` lạ → exit 2; `--agents bogus` → `INVALID_INPUT 2`.

## Đề xuất nâng cấp kiến trúc

### LC-U1. Tách `lifecycle.py` (1146 dòng, vượt giới hạn 300) theo concern
- `lifecycle/locking.py`: `project_lock`.
- `lifecycle/journal.py`: schema journal, ghi atomic, recovery.
- `lifecycle/archive.py`: validate/extract, đọc artifact một lần.
- `lifecycle/planner.py`: hàm thuần, nhận snapshot, trả ra `Plan`.
- `lifecycle/commit.py`: thực thi plan + verify postcondition.
- `lifecycle/backups.py`: retain/prune/find.
- `lifecycle/commands/{init,update,rollback,uninstall,status}.py`: mỗi file vài chục dòng.
- Barrel `lifecycle/__init__.py` và `CLAUDE.md` riêng cho domain.

### LC-U2. Một pipeline chung `snapshot → plan → (lock: re-snapshot, so fingerprint) → commit → verify`
Một `ProjectSnapshot` (lock, manifest, drift, hash file liên quan) dùng chung cho bốn lệnh. Mọi guard (va chạm, drift, downgrade, channel) ở một chỗ. Xoá ba bản sao vòng lặp merge block và vòng lặp projection; đóng LC-01, LC-02, LC-03, LC-04, LC-07 cùng lúc.

### LC-U3. Journal v2 có schema
Các trường `txId`, `createdFiles`, `replacedFiles`, `preimageComplete`. Ghi atomic + fsync. Recovery best-effort, khôi phục vendor trước, dọn cả trạng thái COMMITTED. Thêm `uxui doctor --repair` để thoát vòng lặp kẹt (LC-05, LC-09, LC-10).

### LC-U4. Mô hình sở hữu rõ ràng hơn
Manifest lưu cả host đã chiếu ra, thư mục do framework tạo, block (kèm số lượng marker). Config là nguồn sự thật cho host/channel. Uninstall dựa vào manifest để xoá thư mục rỗng và dọn backup theo tuỳ chọn (LC-06, LC-10, LC-11).

### LC-U5. Bổ sung ca thử thực sự cho L-02, L-03, L-10, L-11, L-12
Update/rollback va chạm file khách, rollback khi có drift, hai update song song khác phiên bản, init chạy lại sau update, journal giả mạo, block không có trong manifest. Bộ test hiện tại (`tests/test_v4_suite.py`) không bắt được LC-01..LC-06.
