# Dashboard · Data Visualization

Dashboard phục vụ quyết định, không chỉ trang trí số.

### DSH-001 — MUST — KPI có định nghĩa

KPI có definition, đơn vị, phạm vi, timezone, kỳ, source và freshness; so sánh cùng kỳ đúng; null khác zero. Mốc dự báo/ước lượng phân biệt dữ liệu thực.

**Verify:** Đối chiếu dữ liệu mẫu với source; test timezone, thiếu data, filters, permission, tài khoản mới chưa thiết lập.

### DSH-002 — SHOULD — Chart dễ đọc

Chọn biểu đồ theo câu hỏi, axis/unit/legend rõ; tránh 3D, scale gây hiểu sai; bar thường bắt đầu zero, nếu khác giải thích. Màu không là tín hiệu duy nhất; cung cấp text summary/table cho thông tin quan trọng.

**Verify:** Test color blindness, contrast, keyboard/AT, small viewport, negative/outlier/missing values.

### DSH-003 — SHOULD — Drill-down và trạng thái

Click KPI dẫn đến danh sách cùng filter/context khi phù hợp; giữ kỳ/filter khi back. Hiển thị loading, error từng widget, partial data, stale timestamp; không blank toàn dashboard vì một widget lỗi.

**Verify:** Test drill-down, source mismatch, filters, one-widget failure, latency, tài khoản mới chưa có dữ liệu.



[Quay về Rulebook](../RULEBOOK.md)
