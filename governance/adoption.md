# Playbook áp dụng và migration — 7 ngày tham khảo

Không phải SLA. Legacy dự án lớn chia theo feature và mức rủi ro, có baseline nợ kỹ thuật; không miễn accessibility/security.

| Ngày | Việc làm | Artifact / exit |
|---|---|---|
| 1 | Inventory repo/stack/route, stakeholder, user journey; audit screenshot, scan màu/spacing/component; xác định owner và license | design.config, baseline evidence, scope matrix |
| 2 | Cluster literal theo ý nghĩa, không theo màu đơn thuần; map primitive → semantic → component | Token inventory + ADR, contrast baseline |
| 3 | Author token, build all modes; kiểm scope, theme, export; pin consumer release | Manifest, generated output, install test |
| 4 | Migrate component ưu tiên cao, không big-bang; map từng old name theo semantics | PR migration, regression snapshots, rollback |
| 5 | Tích hợp consumer lint và CI; chạy fixture lỗi để xác minh gate | PASS + negative evidence; violations owner/expiry |
| 6 | Pilot journey trên thiết bị/browser/AT thật; test data integrity, latency, accessibility, visual | QA evidence, open issues, UX metrics |
| 7 | Review pilot, dependency pin, approvals, staged release/rollback | Release gate decision; không rollout khi gate thiếu |

## Multi-repo update

Giữ source package riêng. Consumer chỉ cài thin distribution theo version + SHA-256, không sửa vendor files. Upgrade trên nhánh riêng, chạy build/lint/test và so snapshot; rollback bằng bản đã pin và commit config trước đó. `tools/install.py` thực hiện kiểm digest, manifest và thay thế nguyên tử có backup. Branch protection và rollout thực tế do owner cấu hình. Repo không UI chọn no-ui; không import CSS. Không copy toàn bộ archive.
