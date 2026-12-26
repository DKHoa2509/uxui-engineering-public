# Realtime · Workspace · Concurrency

Dành cho inbox, collaboration, stock và tác vụ nhiều người.

### RTL-001 — MUST — Connection và sync

Hiển thị connected/reconnecting/offline/stale khi ảnh hưởng quyết định, last sync; độ mới tính theo từng màn, không theo cả ứng dụng; reconnect dùng cursor/snapshot để bắt event thiếu; deduplicate event ID, reconcile order. Không coi optimistic local là server-confirmed.

**Verify:** Test offline, reconnect, duplicate/out-of-order event, missed updates và stale display.

### RTL-002 — MUST — Conflict và ownership

Ownership/assignment/lock có server authority, không silent overwrite. Khi version conflict, giữ bản nháp, show thay đổi và reload/merge/retry an toàn.

**Verify:** Test hai agent mở/sửa/gửi, handoff, permission revoke và stale ownership.

### RTL-003 — SHOULD — Workspace hiệu quả

Split pane/list/detail, resizable với alternative; giữ scroll/selection/draft khi chuyển hội thoại. Unread/count theo quy ước server, không cướp focus khi tin mới đến; notification có mute/priority.

**Verify:** Test bàn phím, resize, new event khi đang đọc/soạn, navigation và mobile fallback.



[Quay về Rulebook](../RULEBOOK.md)
