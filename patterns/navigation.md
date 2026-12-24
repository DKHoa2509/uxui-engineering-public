# Navigation · Search · Filters

Search có nhiều scope: toàn sản phẩm, trong list, lệnh, hoặc tra cứu thực thể.

### NAV-001 — SHOULD — IA và điều hướng

Top nav/sidebar/tab/workspace theo task, số section và vai trò. Không giới hạn cứng 7 mục. Nhãn rõ, active state, route thật, breadcrumb nếu có phân cấp, back giữ filter/scroll khi phù hợp.

**Verify:** Test route direct/back, active, permission, long labels, mobile và keyboard.

### NAV-002 — MUST — Search accessible

Label và scope rõ, loading/empty/error khác nhau; kết quả async chống stale, keyboard phù hợp widget (combobox/dialog nếu dùng). Không highlight bằng màu đơn độc, không lộ dữ liệu restricted qua count/suggestion. Recent/popular tùy privacy.

**Verify:** Test query rỗng, IME, race, Enter/Escape, permission, no results; không ép Ctrl+K cho local search.

### NAV-003 — SHOULD — Filters có thể phục hồi

Hiện filter đã áp dụng, clear, count nếu biết, sort/pagination; mobile có panel phù hợp. Filter range có input/đơn vị thay cho slider-only. Apply tức thời hoặc nút Apply theo chi phí query; lưu state trong URL nếu không chứa thông tin nhạy cảm.

**Verify:** Test combined filters, reset, pagination, no results, query performance, keyboard và privacy.

### NAV-004 — SHOULD — Khung ứng dụng cùng một màu

Thanh bên và đầu trang dùng chung một màu khung (`color.chrome.*`), khác nền nội dung một bậc ở cả sáng và tối.

**Verify:** So màu thanh bên, đầu trang và nền nội dung ở theme sáng và tối.

### NAV-005 — SHOULD — Thanh bên thu gọn được

Thanh bên trên màn rộng thu gọn được về cột biểu tượng. Nút thu gọn luôn trong tầm với, có tên và `aria-expanded`. Khi thu gọn, mỗi mục giữ accessible name, có chú thích khi rê chuột hoặc focus, và số báo vẫn thấy. Nhớ lựa chọn và áp dụng trước lần vẽ đầu. Các ứng dụng cùng sản phẩm làm giống nhau.

**Verify:** Thu gọn rồi tải lại trang: không nháy sang bản rộng; đi hết các mục bằng bàn phím và trình đọc màn hình; so nút, chú thích và số báo giữa các ứng dụng.

_Illustration withheld pending provenance review: Search và các trạng thái._

[Quay về Rulebook](../RULEBOOK.md)
