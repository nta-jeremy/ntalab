---
phase: 2
title: Property tests và invariant
status: completed
priority: P1
effort: medium
dependencies: [1]
---

## Việc làm

- [x] Lập danh mục lỗi từ 32 commit không merge và changelog; phân biệt code đã bỏ.
- [x] Chạy property tests Unicode/BOM, xung đột, revision, retry, crash và sửa khi chờ ack.
- [x] Kiểm hết các lớp tương đương nội dung của hàm quyết định; ghi giả thiết chứng minh.
- [x] Kiểm hợp đồng prompt, link, YAML, namespace và manifest; rà diff cuối.
- [x] Smoke parser/validator AgentKit thật và claude plugin validate.

## Giới hạn

Không chứng minh LLM tuân thủ prompt hay server Orrery hoạt động đúng chỉ từ mô
hình local. Không dựng lại installer Windows đã xoá chỉ để có test xanh; kiểm
điều kiện loại bỏ và ghi rõ phần không còn thực thi.
