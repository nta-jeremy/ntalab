# Kết quả lưu trữ Orrery và AgentKit

Status: DONE_WITH_CONCERNS

Đã triển khai bản làm việc bằng file trong worktree và bản công bố revision
trên Orrery. Plugin version 0.7.0-dev.1. Giữ thay đổi đổi tên ntalab có trước;
không commit/push, không đổi cài đặt AgentKit toàn cục, không migrate tài liệu
thật của người dùng. Skill flow chứa đủ giao thức khi chỉ cài thư mục plugin.

## Phạm vi đã kiểm

- `.venv/bin/python -m pytest tests -q`: 55 passed, không skip trong lượt này.
- AgentKit thật: parse/validate plan của lượt này; tests trong Git repo tạm
  xác nhận checkbox theo file, pin đúng worktree, chặn outside/symlink và phase
  trùng ordinal. Không ghi vào plan index thật của người dùng để làm smoke.
- `claude plugin validate plugins/ntalab`: passed; warning thiếu icon có từ trước.
- Python syntax và `git diff --check`: passed.
- Orrery MCP thật: create, ack/noop khi server thêm ID, update/ack giữ sửa local
  trong khi chờ, từ chối stale CAS, phát hiện local/remote cùng đổi. Note fixture
  đã chuyển trash bằng revision hiện hành; đọc lại not_found; local smoke đã dọn.
- Kiểm toàn bộ 45 lớp tương đương nội dung/revision của hàm quyết định, kèm
  chứng minh cấu trúc có tiền điều kiện và phản ví dụ trong docs/verification.md.
- Rà 32 commit không merge: danh mục 22 lỗi/rủi ro lịch sử, 14 active và 8
  retired-boundary. Không tuyên bố đã chạy installer Windows đã bị xóa.

Helper được rà cuối tại SHA-256:
`8b94c63c82487a592baf9fa1fc4eddd26d40c94ba53ab373ae544dc43274c360`.

## Các lỗi được bắt trong quá trình kiểm

Đã bổ sung bảo vệ cho CLI workspace-key, đường ghi tài liệu quản trị, response
MCP thiếu/sai schema, checkpoint hỏng, ack bằng revision không phải kế tiếp và
conflict lần gặp đầu không có lối tiếp tục. Rebase giữ draft đã được duyệt,
không tự công bố và vẫn CAS ở lần sync tiếp theo. Property test còn phát hiện
fixture test dùng universal-newline; đã sửa test để kiểm bytes UTF-8 đúng nghĩa.

## Giới hạn còn áp dụng

- Pull yêu cầu editor/writer ngoài helper tạm dừng. Lock không khóa được editor;
  không có chứng minh chống mọi writer không hợp tác hay mất điện.
- Sync theo file, không có transaction cả plan. Cửa duyệt cần manifest đủ file /
  note ID / revision. Đồng bộ thành công không phải quyền duyệt hay merge.
- JSON response phải là kết quả MCP thật của request; helper không tự xác thực
  response, không quét toàn bộ bí mật và không giới hạn quyền MCP editor khác.
- Những kiểm prompt/manifest chỉ chứng minh thuộc tính artifact; hành vi LLM
  vẫn cần review policy và công cụ kiểm soát của môi trường.
- Workspace chưa đặt ID chung không tự di động giữa máy; migration cần mapping
  đã xác nhận, giữ nguồn cũ và không tự ghi đè.

Thiết kế: [document-storage.md](../../docs/document-storage.md).
Invariant và lịch sử: [verification.md](../../docs/verification.md).
