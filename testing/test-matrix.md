# Test matrix mẫu — chọn theo profile

| Dimension | Baseline / cases | Evidence |
|---|---|---|
| Viewport | 320, 360, 375, 390, 768, 1024, 1280, 1440; ngang 844×390; thấp 375×400; zoom 200/400 | Screenshot + overflow/focus |
| Điện thoại | Chromium và WebKit với `pointer: coarse`: số hàng đầu trang, vùng chạm ≥44×44, ô nhập ≥16px, `elementFromPoint` tại tâm từng nút của lớp đang mở | Kết quả `testing/phone-probe.md` |
| Bố cục | 375, 768, 1024, 1440: hàng nút xuống dòng khi còn chỗ, hàng cuối của lưới thẻ, vùng báo trạng thái rỗng | Kết quả `testing/layout-probe.md` |
| Bàn phím ảo | Màn có ô soạn ghim đáy: `visualViewport` thu nhỏ và trượt; `interactive-widget=resizes-content` chỉ giúp Android; một lượt trên iPhone thật | Kết quả `testing/phone-probe.md` + máy thật |
| Banner / hero | Container width, height by profile, text reflow, asset crop/focal point, CTA, contrast, LCP/CLS | Screenshot + measurements + real assets |
| Input | Keyboard, mouse, touch, IME, paste, scanner nếu POS | Interaction trace |
| Theme/density | Light/dark, compact/comfortable/touch, forced colors, reduced motion nếu hỗ trợ | Screenshots + contrast |
| Browser/AT | Chromium, Firefox, Safari theo support; NVDA/VoiceOver/TalkBack thực | Manual results |
| Data | Empty/1/large, long Vietnamese, null/zero/unknown, permission, locale | Fixtures + expected |
| Network | Fast/slow/offline/reconnect, 4xx/5xx, timeout after commit, out-of-order | Test log |
| Security | Role/tenant, direct API, revoked permission, session, export, PII | Backend security test |
| Commerce/booking | Price changes, slot race, unknown payment, duplicate, receipt | E2E staging |
| ERP/CRM | Assignment, concurrent edit, batch partial, stale ERP, delivery state | E2E staging |
| AI | Grounding, injection, approval, stop, handoff, tool permission | Eval set + logs |
| Performance | Lab baseline repeated, RUM field p75, task p95 and throughput | Raw measurements |

Mỗi test ghi PASS/FAIL/NOT RUN/N/A kèm lý do. Chọn representative tasks theo profile, không tuyên bố test toàn bộ nếu chỉ chạy smoke demo.
