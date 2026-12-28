# Accessibility · WCAG 2.2 AA

Web: mục tiêu tuân thủ toàn bộ tiêu chí A và AA áp dụng, cho cả trang và quy trình hoàn chỉnh. Native/POS: dùng API accessibility và hướng dẫn nền tảng tương ứng; không tự tuyên bố WCAG cho native. Checklist này là hướng dẫn thực thi, không thay thế [WCAG 2.2](https://www.w3.org/TR/WCAG22/) hoặc đánh giá conformance.

### A11Y-001 — MUST — Contrast và màu

WCAG 1.4.3: chữ thường ≥4.5:1, chữ lớn ≥3:1 (18pt hoặc 14pt đậm trở lên, tương đương 24 hoặc khoảng 18.67 CSS px). 1.4.11: thông tin phi văn bản cần để nhận biết UI/đồ họa ≥3:1 với màu liền kề, có ngoại lệ theo chuẩn. Không dùng màu là tín hiệu duy nhất (1.4.1); dùng nhãn, biểu tượng, hình dạng hoặc vị trí có nghĩa. APCA và grayscale chỉ bổ trợ, không thay WCAG.

**Verify:** Tính contrast với màu đã compositing; test grayscale và từng state/theme; kiểm tra đồ họa, focus, input, disabled theo đúng phạm vi.

### A11Y-002 — MUST — Bàn phím và focus

Mọi chức năng cần thao tác bàn phím, không bẫy focus ngoài modal đúng nghĩa; focus nhìn thấy, theo thứ tự có nghĩa và không bị che hoàn toàn (2.4.11). Thanh dính ở đầu hay đáy không được che phần tử đang focus: đặt `scroll-padding` trên khung cuộn thật; `scroll-margin` trên từng phần tử không đủ trên WebKit. Cung cấp cơ chế bỏ qua nhóm nội dung lặp như skip link; không lạm dụng tabindex dương. Shortcut một ký tự phải có cách tắt, đổi hoặc chỉ hoạt động khi focus. Hành động chỉ hiện khi rê chuột phải luôn hiện hoặc có lối khác trên thiết bị không rê được, và phải hiện khi nhận focus. Kiểu `:hover` đặt trong `@media (hover: hover)`, vì trên màn cảm ứng nó dính lại sau khi chạm.

**Verify:** Tab/Shift+Tab, Enter/Space, Escape, điều hướng widget; thử sticky header/footer, zoom (`hidden` của `testing/focus-probe.md` rỗng); xác minh focus còn nhìn thấy khi route/DOM đổi; trên thiết bị `(hover: none)` mọi hành động vẫn thấy và chạm được.

### A11Y-003 — MUST — Target size

WCAG 2.5.8 AA: target tối thiểu 24×24 CSS px hoặc thỏa điều kiện spacing/ngoại lệ (inline, equivalent, user agent, essential). 44×44 CSS px là mặc định nội bộ cho touch, tương ứng mức enhanced AAA với ngoại lệ riêng, không phải ngưỡng AA chung. Khi con trỏ chính là cảm ứng (`pointer: coarse`), điều khiển có vùng chạm ≥44×44 CSS px và ô nhập chữ ≥16px ở mọi density; link trong dòng chữ và các ngoại lệ của 2.5.8 được miễn. Không dùng khoảng cách 8px để thay thế phép kiểm tra ngoại lệ 2.5.8.

**Verify:** Đo hit area thực tế bằng trình duyệt với `pointer: coarse` ở 320, 375 và 844×390, khoảng cách target nhỏ, test touch và keyboard; ghi lý do ngoại lệ WCAG.

### A11Y-004 — MUST — Resize, reflow, spacing

Chữ phóng 200% không mất nội dung/chức năng; web reflow tại chiều rộng tương đương 320 CSS px (chiều cao 256 CSS px với nội dung cuộn ngang), trừ nội dung thật sự cần hai chiều. Test override line-height 1.5, paragraph spacing 2em, letter spacing .12em, word spacing .16em theo 1.4.12. Không khóa zoom/orientation trừ lý do thiết yếu.

**Verify:** Kiểm tra 200%, 400% zoom hoặc viewport tương đương, text spacing override, dọc/ngang, tiếng Việt/dài; table có scroll riêng khi cần.

### A11Y-005 — MUST — Semantics và accessible name

Ưu tiên HTML native, landmark, heading có cấu trúc; link điều hướng, button hành động; label gắn input, name chứa nhãn hiển thị, role/state/value đúng. Button và link chỉ có icon phải có tên (chữ ẩn, `aria-label`, `aria-labelledby` hoặc `alt`); hình ý nghĩa có alt phù hợp, trang trí alt rỗng. ARIA không tự tạo behavior; chỉ dùng role custom khi triển khai keyboard đầy đủ.

**Verify:** Kiểm tra accessibility tree và screen reader, accessible name, language/lang, thứ tự đọc, table header và thông tin cấu trúc.

### A11Y-006 — MUST — Dialog, tooltip, popup

Modal có title accessible, focus khởi tạo hợp lý, nội dung ngoài inert, Tab trong modal, đóng trả về trigger hoặc vị trí hợp lý nếu trigger biến mất. Đặt modal ngoài mọi khối có thể bị ẩn khi cửa sổ hẹp hoặc thấp (con trực tiếp của `body` hoặc tương đương): modal đang mở mà không vẽ ra vẫn khoá cả trang. Non-modal không trap. Khi focus rời lớp nổi không modal thì nên đóng lớp, hoặc lớp không che điều khiển kế tiếp. Tooltip/hover content đáp ứng dismissible, hoverable, persistent theo 1.4.13; thông tin thiết yếu không giấu ở tooltip. Tooltip nên chỉ mở khi con trỏ thật sự di chuyển tới hoặc khi focus bằng phím, không mở vì bố cục đổi dưới con trỏ đứng yên, và không che điều khiển kế tiếp của việc đang làm.

**Verify:** Test Escape/close, Tab vòng, screen reader, modal dài/confirm nguy hiểm, hover và zoom; đổi cỡ cửa sổ khi modal đang mở, `hiddenModals` của `testing/phone-probe.md` rỗng; `leftOpen` của `testing/focus-probe.md` rỗng. Bấm mà không di chuột rồi gọi `strayTooltips()` của `testing/density-probe.md`.

### A11Y-007 — MUST — Form và status

Có label/instruction, xác định lỗi bằng text, gắn aria-describedby/aria-invalid khi phù hợp, error summary với form dài; status message được công nghệ hỗ trợ nhận biết mà không tự cướp focus. Dữ liệu đã nhập không bắt nhập lại trong cùng quy trình trừ ngoại lệ 3.3.7; giao dịch pháp lý/tài chính/dữ liệu theo 3.3.4 có cơ chế sửa, kiểm tra hoặc hoàn tác.

**Verify:** Test invalid, submit, async success/error, screen reader, bước quay lại, confirmation và recovery.

### A11Y-008 — MUST — Thao tác và xác thực

Drag có phương thức con trỏ đơn không cần kéo (2.5.7, ngoại lệ thiết yếu/UA); complex gestures có alternative; pointer cancellation; không cản password manager hoặc paste khi xác thực; đáp ứng 3.3.8 bằng cơ chế không đòi cognitive test hoặc alternative/assistance hợp lệ.

**Verify:** Test kéo/di chuyển bằng nút, touch, đăng nhập với password manager, paste OTP/mật khẩu, timeout và phương án gia hạn khi áp dụng.

### A11Y-009 — MUST — Media, thời gian, chuyển động

Cung cấp captions, audio description hoặc alternative phù hợp theo loại media; pause/stop/hide nội dung chuyển động tự động áp dụng; timeout có điều chỉnh/ngoại lệ theo chuẩn. Không flash vượt giới hạn 2.3.1; hỗ trợ giảm chuyển động; không tự phát âm thanh gây cản trở.

**Verify:** Kiểm tra media thật, captions đồng bộ, keyboard player, reduced motion, time limit, flashing và audio controls.

### A11Y-010 — MUST — Kiểm tra có bằng chứng

Automated axe/Lighthouse chỉ bao phủ một phần; không dùng điểm 100 làm chứng nhận. Manual review toàn bộ A/AA liên quan theo quickref và test AT thực; các criterion chưa kiểm tra ghi `NOT_RUN`, không PASS. Phải kiểm tra consistent navigation, consistent help, error prevention, title/lang, media và các criterion còn lại khi áp dụng.

**Verify:** Lập [checklist criterion](../testing/accessibility-checklist.md); lưu browser/AT/version, URL, bước tái hiện và kết quả; release không tuyên bố conformance khi thiếu bằng chứng.

Nguồn: [WCAG 2.2 Quick Reference](https://www.w3.org/WAI/WCAG22/quickref/), [ARIA APG](https://www.w3.org/WAI/ARIA/apg/). Focus ring 2px + offset 2px là mặc định nội bộ, không phải diễn đạt tiêu chí Focus Appearance AAA. Nội bộ ưu tiên focus không bị che dù chỉ một phần.

[Quay về Rulebook](../RULEBOOK.md)
