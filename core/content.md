# Content · Sự thật, ngôn ngữ, localization

Thông tin thật lấy từ hệ thống có thẩm quyền theo phạm vi, thời điểm, biến thể, quyền. Không tự suy đoán dữ liệu thiếu.

### CNT-001 — MUST — Nguồn sự thật có phạm vi

Giá, tồn kho, lịch, giờ mở cửa, số liệu KPI có source owner, timestamp/validity, đơn vị và phạm vi. Cùng thực thể + phạm vi + thời điểm + quyền phải nhất quán; số khác nhau giữa chi nhánh/thời điểm là hợp lệ khi ghi rõ. Không bịa review, SLA, hotline, giá, stock hoặc nguồn.

**Verify:** So sánh API/CMS/ERP, cache, bản dịch, source và trạng thái stale; kiểm tra record mẫu.

### CNT-002 — SHOULD — Microcopy rõ ràng

Viết ngắn, động từ cụ thể, nhãn thống nhất. Giá có currency, đơn vị, phí/thuế, điều kiện “từ”; ngày giờ có ngày/múi giờ khi cần. Thông báo lỗi có hành động tiếp theo; không đổ lỗi người dùng. Bước tiếp phải làm được ngay và gọi tên nút đúng như nhãn trên màn. Ở thanh hẹp, biểu tượng phổ thông (đóng, menu, tìm, tải lại, sáng tối) có thể bỏ chữ nhìn thấy nếu còn accessible name (`A11Y-005`). Trên màn cảm ứng, nút đóng dùng biểu tượng đóng hoặc chữ «Đóng», không dùng tên phím tắt như «Esc».

**Verify:** Review content theo ngữ cảnh, task test; link có đích và mô tả có nghĩa; trên thiết bị `(pointer: coarse)` không nút nào chỉ ghi tên phím tắt.

### CNT-003 — MUST — Ngôn ngữ và định dạng

Nếu hỗ trợ nhiều locale, toàn hành trình gồm validation, receipt, auth, chính sách và hỗ trợ phải đúng ngôn ngữ hoặc báo giới hạn rõ. Dùng locale-aware number/currency/date, timezone nguồn, định dạng số không nhập nhằng. Không suy luận timezone từ ngôn ngữ. Không ghép câu dịch bằng nối chuỗi.

**Verify:** Test vi-VN, locale thứ hai, text expansion, font fallback, RTL nếu cam kết, rounding/timezone/DST; locale switch giữ context.

### CNT-004 — SHOULD — Discovery có chủ đích

Search/links tìm được nội dung thực sự cung cấp và được phép xem; bài viết nhắc đến hàng không bán không bắt buộc tạo trang giá giả. Review thật có nguồn/thời điểm; không sao chép PII vào ví dụ hoặc tracking.

**Verify:** Test synonym, links, permission, sản phẩm ngừng bán và empty state.



### CNT-005 — SHOULD — Cắt chữ bằng dấu …

Dấu … đứng sau một từ trọn, và tên đủ phải đọc được ở nơi chạm tới được, không chỉ ở `title`.

**Verify:** Thử tên dài tiếng Việt ở 320px; đọc tên đủ bằng chạm và bằng bàn phím.

[Quay về Rulebook](../RULEBOOK.md)
