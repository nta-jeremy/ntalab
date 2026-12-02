---
title: Tài liệu local cho AgentKit và công bố revision lên Orrery
status: completed
priority: P1
effort: medium
branch: main
created: 2026-12-01
---

# Kết quả cần đạt

AgentKit đọc và cập nhật plan bằng file thật trong worktree. Orrery giữ revision
đã công bố để chia sẻ và duyệt. Đồng bộ không làm mất thay đổi local hay remote,
không biến mất kết nối thành quyền tạo lại note, không tự duyệt changeset.

Giữ thay đổi đổi tên ntalab đang có; không commit, push, sửa AgentKit toàn cục
hay di chuyển tài liệu thật của người dùng. Ngoại lệ với quy tắc cũ: tài liệu
tính năng được phép nằm trong thư mục plan của worktree. Luật dùng chung giữ ngoài repo.

## Các giai đoạn

1. [Hợp đồng và bộ đồng bộ](phase-01-storage-contract.md).
2. [Kiểm chứng và hồi quy lịch sử](phase-02-verification.md).

## Nghiệm thu

- Hai backend dùng cùng một bản làm việc local và đường dẫn plan tuyệt đối.
- Có CAS theo revision, checkpoint sau xác nhận, bảo toàn sửa đổi khi chờ MCP.
- Có property tests cho đồng bộ, đường dẫn, namespace và các lỗi lịch sử còn áp dụng.
- Các invariant có phạm vi chứng minh hoặc phản ví dụ cụ thể; không gọi test là chứng minh hệ thống bên ngoài.
- Plan mẫu chạy qua parser/validator AgentKit thật; plugin validate qua.

Thiết kế chọn file làm bản thực thi, Orrery làm bản công bố. Không chọn ghi thẳng
hai nơi (không có baseline để phát hiện xung đột), cũng không chọn symlink tới
kho ngoài repo (CLI AgentKit loại trừ đường dẫn thoát worktree).
