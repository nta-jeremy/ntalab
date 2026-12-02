---
phase: 1
title: Hợp đồng lưu trữ và đồng bộ
status: completed
priority: P1
effort: medium
dependencies: []
---

## Phạm vi

Sửa skill/template hiện có, README, cheat-sheet, manifest và changelog.
Thêm helper Python trong plugin, tài liệu sở hữu hợp đồng trong docs/.

## Việc làm

- [x] Viết quy tắc một bản làm việc local, namespace workspace và kế hoạch nhiều repo.
- [x] Triển khai quyết định đồng bộ ba phía và biên lai request/ack.
- [x] Thống nhất flow/setup/help/why/spec-check, đường dẫn và migration không xoá nguồn.

## Kiểm

Property tests trước; kiểm tra CLI local và schema MCP hiện hành. Dùng thư mục
tạm cho smoke AgentKit, không chỉnh kho plan hay note thật.

## Rủi ro và khôi phục

Không có giao dịch liên hệ thống giữa file và MCP; giữ pending request khi kết
quả chưa rõ. Không tự giải phóng lock của phiên khác. Giữ nguyên bản cũ khi
migration; bỏ thay đổi riêng của lượt này nếu cần rollback.
