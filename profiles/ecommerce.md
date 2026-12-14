# Profile · E-commerce

[Commerce & booking](../patterns/commerce-booking.md) là contract nghiệp vụ canonical; không lặp hoặc hạ yêu cầu server authority.

Chọn khi khách duyệt, cấu hình và mua sản phẩm. Ưu tiên mobile nếu nghiên cứu xác nhận; comfortable/touch, 16px body mặc định. Đọc [Commerce & booking](../patterns/commerce-booking.md), [Navigation](../patterns/navigation.md), [Forms](../patterns/forms.md).

### ECM-001 — MUST — Discovery tới checkout

Product card/trang có tên, variant, giá/phạm vi, trạng thái, ảnh và thông tin quyết định; cart/checkout giữ cấu hình, tổng và phí rõ, xác nhận server trước payment. Guest checkout tùy nghiệp vụ, không ép tạo account nếu không cần.

**Verify:** Test search/filter, unavailable variant, cart price change, payment failure/unknown, duplicate và receipt.

### ECM-002 — SHOULD — Đo conversion đúng

KPI discovery success, add-to-cart, completion, refund/error; không dark pattern, không countdown/review/stock giả. Public SEO chỉ cho nội dung có ích và đúng.

**Verify:** Review tracking privacy, copy, actual catalog, RUM mobile/desktop và usability test.



[Quay về Rulebook](../RULEBOOK.md)
