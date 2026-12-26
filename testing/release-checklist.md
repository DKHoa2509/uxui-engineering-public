# Release checklist

- [ ] PR gate đạt, regression suite thực thi, fixtures synthetic/được phép, environment và version ghi rõ.
- [ ] Critical flows end-to-end với server thực/staging: timeout, retry, permission, duplicate, reconciliation; không P0/P1 chưa xử lý theo gate.
- [ ] Accessibility A/AA theo phạm vi, manual keyboard/screen reader và zoom, test mobile/native nếu cam kết; không tuyên bố compliance từ điểm axe/Lighthouse.
- [ ] Performance lab baseline, field sample nếu có, p75 CWV, p95 nghiệp vụ; thiếu dữ liệu ghi `NOT_RUN`/insufficient.
- [ ] Usability theo task và nhóm đại diện khi đổi luồng quan trọng; sample/limitations, findings và iteration.
- [ ] Public SEO, content source/currency/locale/timezone, privacy/retention theo scope.
- [ ] Migration, dependency, rollback, monitoring, feature flags, runbook và owner; AI eval/handoff/approval nếu có AI.
- [ ] Release decision, evidence links, outstanding exceptions, owner/sign-off/date. Không dùng demo của rulebook thay kiểm thử ứng dụng thật.
- [ ] Ngoại lệ (`EXC-002`, FR-25): đối chiếu từng `id` trong `exceptionsApplied` / chi tiết `EXCEPTIONS_ACTIVE` với tác động, biện pháp giảm thiểu, test, hạn (`expires` ≤ 365 ngày) và mã theo dõi (`ticket`; mục dạng cũ: tra bằng chứng theo `id`). Thiếu bằng chứng thì không xác nhận ngoại lệ hợp lệ để phát hành, dù CLI trả exit 0.
