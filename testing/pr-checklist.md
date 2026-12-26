# PR checklist — Definition of Done

Mỗi mục ghi PASS / FAIL / `NOT_RUN` / N/A (N/A có lý do). Ghi command, artifact/URL, environment, date, reviewer. Không đánh dấu PASS chỉ vì checklist tồn tại.

- [ ] Profile/scope, task, acceptance criteria, rule IDs và data source đã xác định; UI không lấy archive làm rule hiện hành.
- [ ] Component contract, tokens và theme/density; build + verify pass; không hard-code mới ngoài exception; visual diff được review.
- [ ] Happy path, empty/loading/error/forbidden/offline/stale/pending/partial phù hợp; giữ input, duplicate/retry/conflict và rollback.
- [ ] Accessible name, role/state, keyboard/focus, contrast, resize/reflow, target, status, AT theo scope; chạy axe và manual criterion review.
- [ ] Viewport/device/browser/long text/locale/keyboard ảo/reduced motion/forced colors theo support matrix.
- [ ] Client/server validation, auth/tenant, telemetry PII, idempotency và audit nếu thay mutation; test backend thật.
- [ ] Performance baseline và budget cùng điều kiện; không báo field pass khi không có field data; SEO chỉ public.
- [ ] Test unit/component/E2E liên quan; link báo cáo; cập nhật docs/changelog/version/migration nếu contract thay đổi.
- [ ] Risk/exception owner + expiry; không P0/P1 chưa xử lý theo [gate](../governance/exceptions.md).

Dùng [evidence template](../templates/test-evidence.md).
