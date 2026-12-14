# Upload và media pipeline

Áp dụng theo profile và feature scope, không ép mọi repo triển khai pattern này.

### UPL-001 — MUST — Upload an toàn và dễ tiếp cận

Có file picker keyboard thay drag-and-drop; client gợi ý loại/kích thước, server kiểm MIME thật, kích thước, quyền và scan theo threat model. Pending scan khác ready; preview cách ly active content, không mở file không tin cậy tùy tiện.

**Verify:** Test file sai loại/kích thước, scan pending/rejected, không quyền, keyboard; không hiển thị ready trước server commit.

### UPL-002 — SHOULD — Tiến trình và recovery

Hiển thị per-file progress chỉ khi đo được, cancel/retry và lỗi từng file. Dùng resumable/chunk theo network và kích thước; tránh retry tạo bản ghi trùng.

**Verify:** Ngắt mạng giữa upload, retry và cancel; dữ liệu đã commit đúng một lần, trạng thái cập nhật từ server.

[Quay về Rulebook](../RULEBOOK.md)
