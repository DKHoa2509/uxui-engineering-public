# Test matrix mẫu — chọn theo profile

| Dimension | Baseline / cases | Evidence |
|---|---|---|
| Viewport | 320, 360, 390, 768, 1024, 1280, 1440; landscape; zoom 200/400 | Screenshot + overflow/focus |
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
