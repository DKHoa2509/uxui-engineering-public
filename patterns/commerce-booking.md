# Commerce · Booking · Price · Stock

Pattern nghiệp vụ từ v1.2 được giữ nhưng có điều kiện; áp dụng khi profile cần.

### CBK-001 — MUST — Giá và quote

Hiện tổng trước commit cùng chi tiết dòng, đơn vị, phí/thuế/discount, currency, điều kiện. Tính live nếu có dữ liệu; phân biệt estimate/confirmed. Server revalidate giá tại checkout, thay đổi phải được thấy và xác nhận lại khi cần.

**Verify:** Test option/qty, rounding, discount, price change, unavailable fee, timeout và duplicate checkout.

### CBK-002 — MUST — Stock có ngữ cảnh

Availability theo variant/location/quantity/time/source; cùng scope không mâu thuẫn, unknown khác hết hàng. Lead time/ước lượng có điều kiện và nguồn; recheck lúc giữ chỗ/commit. Không giả tồn kho hay SLA.

**Verify:** Test biến thể, chi nhánh, stale, race, reservation expiry và no stock.

### CBK-003 — SHOULD — Booking flow

Số bước theo tác vụ: dịch vụ, ngày/giờ, thông tin/xác nhận là mẫu 3 bước; có thể gộp/chia. Chọn slot bằng keyboard, timezone, ngày hợp lệ, đã đầy/hết lịch, walk-in chỉ khi thật sự hỗ trợ.

**Verify:** Test no slots, long service, timezone/DST, mobile, back, slot bị lấy mất.

### CBK-004 — MUST — Booking commit và receipt

Server xác nhận slot/quyền, idempotency; hiển thị pending/confirmed/cancelled đúng. Receipt mã/lịch/dịch vụ/địa điểm nếu có, chính sách sửa/hủy, thông tin liên hệ đã xác minh; gửi notification theo consent và hỗ trợ thật.

**Verify:** Test simultaneous booking, lost response, notification failure, cancel/reschedule và refund nếu có.

### CBK-005 — SHOULD — Floating actions

FAB/contact widget chỉ khi có tác vụ thật; mặc định một nút nổi consumer, không chồng CTA, safe area. Số action theo nhu cầu, không ép đúng 2. Gỡ widget lỗi gây cản trở; severity theo tác động.

**Verify:** Test cuối trang, keyboard, overlay/video lỗi, mobile, CTA và screen reader.

_Illustration withheld pending provenance review: Booking flow có nhánh lỗi._

_Illustration withheld pending provenance review: Price summary._

_Illustration withheld pending provenance review: FAB và trạng thái._

[Quay về Rulebook](../RULEBOOK.md)
