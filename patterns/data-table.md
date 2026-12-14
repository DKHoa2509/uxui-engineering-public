# Data Table · Grid · Bulk Actions

Dành cho dữ liệu nghiệp vụ. Dùng HTML table cho đọc, ARIA grid chỉ khi có mô hình tương tác phù hợp ([APG Grid](https://www.w3.org/WAI/ARIA/apg/patterns/grid/)).

### TBL-001 — MUST — Cấu trúc và định dạng

Caption/name, header có association, đơn vị và sort accessible. Số canh phải khi so sánh, null/zero/unknown phân biệt; stable row ID. Grid edit có navigation mode/edit mode và keyboard contract, không thêm role grid cho bảng tĩnh.

**Verify:** Test AT header/sort, row ID, long content, numeric locale, keyboard, zoom.

### TBL-002 — SHOULD — Mật độ và cột

Compact/comfortable/touch theo profile. Sticky header/pinned column không che focus; resize/reorder có keyboard/alternative. Pagination server, virtualization khi có nhu cầu và test focus/row counts; mobile chọn scroll có kiểm soát hoặc cards nếu không mất so sánh.

**Verify:** Test 0/1/1000+ dòng, pinned columns, narrow viewport, virtualization focus, scroll và performance.

### TBL-003 — MUST — Selection và bulk

Phân biệt chọn trang hiện tại và tất cả kết quả lọc, số lượng/đối tượng rõ, snapshot/filter version, quyền per item. Preview tác động; partial result và retry phần lỗi; audit mutation.

**Verify:** Test selection across pages, changed filter, permission revoke, partial/timeout và duplicate.

### TBL-004 — MUST — Inline edit và export

Edit có save/cancel hoặc autosave rõ, validation, conflict handling; export theo scope/permission, báo tiến trình nếu lớn, không lộ cột ẩn bị hạn chế. Không dùng spreadsheet formula không an toàn trong CSV xuất.

**Verify:** Test invalid, concurrent edit, export scope, authorization và file escaping.



[Quay về Rulebook](../RULEBOOK.md)
