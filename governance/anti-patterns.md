# 15 anti-patterns v1.2 — cập nhật và mở rộng

| # | Anti-pattern | Làm đúng / điều kiện |
|---|---|---|
| 1 | Hard-code hex khắp nơi | FND-001: semantic/component tokens; exception theo phạm vi |
| 2 | Xây 30 component trước khi cần | CMP-001: inventory theo nhu cầu, không khóa đúng 10 component |
| 3 | `:focus { outline: none }` | A11Y-002: visible replacement, adjacency và forced colors |
| 4 | Placeholder thay label | CMP-004: label thật, helper chỉ bổ trợ |
| 5 | Validation mọi keystroke | FRM-002: blur/submit; phản hồi khi đang sửa, tôn trọng IME |
| 6 | Lỗi chỉ gom banner trên cùng | FRM-002: lỗi cạnh field, summary hữu ích với form dài |
| 7 | Date/time free text không validation | FRM-001: input phù hợp, keyboard/date picker và locale; không cấm nhập tay |
| 8 | Giấu tổng giá/phí trong accordion | CBK-001: tổng theo scope trước commit, server authority |
| 9 | Hai widget nổi che CTA | RSP-005: hạn chế cạnh tranh, tránh che nội dung/focus; số lượng theo ngữ cảnh |
| 10 | Video lỗi vẫn chiếm màn hình | FDB-001: fallback, retry hoặc gỡ nếu không còn hữu ích; priority theo ảnh hưởng |
| 11 | Search empty trống không hướng dẫn | NAV-002: recovery, query feedback, gợi ý phù hợp và privacy |
| 12 | Hai trạng thái tồn kho mâu thuẫn | SEC-002, CBK-001: nguồn có thẩm quyền, freshness và revalidation |
| 13 | Journey tiếng Anh dẫn form tiếng Việt | CNT-004: giữ locale end-to-end, thông báo fallback |
| 14 | Chữ phụ quá nhỏ hoặc nhạt | FND-004, A11Y-001: semantic typography, contrast, resize; không bắt buộc màu #444 |
| 15 | Hit area 20px cho thao tác cảm ứng | A11Y-003: WCAG AA theo criterion và ngoại lệ; touch target 44px mặc định nội bộ |

## Bổ sung cho v3

| Rule | Không nên | Làm đúng |
|---|---|---|
| INT-001 | Chỉ happy path | Loading, empty, error, pending, partial, recovery |
| FDB-001 | Empty giống lỗi/không quyền | Phân biệt trạng thái, không lộ dữ liệu |
| CMP-005 | Modal không restore focus | Native dialog/primitive đã test; fallback khi opener biến mất |
| SEC-002 | Submit trùng khi retry | Idempotency, pending/unknown/committed |
| RSP-001 | Table bị cắt hoặc ép thành card | Local scroll có cue; layout theo nhu cầu so sánh |
| RSP-005 | Hero fixed height cắt CTA | Min-height/content growth, art direction |
| AIU-001 | AI draft giả làm dữ liệu xác minh | Phân biệt draft/source/approval/sent |
