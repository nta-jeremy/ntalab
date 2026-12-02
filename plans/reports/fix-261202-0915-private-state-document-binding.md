# Sửa bảo vệ checkpoint và binding từng tài liệu

Đã sửa hai finding của review 2026-12-02 trong plugin 0.7.0-dev.2.
Giữ nguyên các thay đổi chưa commit có trước, không commit/push hay ghi Orrery.

## Thay đổi

- Helper bảo vệ checkpoint, lock và file tạm bằng info/exclude local, độc lập
  với việc repo commit plan. Giữ rule có sẵn, escape đường dẫn, resolve Git của
  linked worktree và kiểm hiệu lực exclude. Checkpoint/lock đã tracked hoặc
  exclude bị rule cấp cao hơn vô hiệu hóa làm helper dừng trước khi ghi dữ liệu.
  Không tự untrack, stage hoặc sửa .gitignore của repo.
- Checkpoint v2 lưu target trong từng record tài liệu. Flow/spec điều phối và
  plan repo cùng thư mục có thể công bố tới các prefix riêng. Ack, cancel và
  rebase giữ đúng binding của file; đổi đích của cùng file vẫn bị chặn.
- Đọc v1 tương thích, kế thừa đích cũ cho từng record, giữ baseline và pending.
  Chỉ ghi v2 khi có lần lưu checkpoint; không tự di chuyển note trên Orrery.
- Cập nhật hướng dẫn flow/setup, README, hợp đồng storage, verification và
  changelog; thêm hai finding vào danh mục hồi quy.

## Kiểm chứng

Trước sửa, tám ca mới tái hiện thất bại về binding cấp thư mục và lộ checkpoint
qua stage Git. Sau sửa:

- `.venv/bin/python -m pytest tests -q`: **65 passed**.
- Có kiểm Git thật với khoảng trắng/glob trong tên thư mục, linked worktree,
  plan tracked, giữ index/rule cũ, chạy lại không thêm rule trùng và chặn unignore.
- Property test chạy sync/ack/cancel/rebase với hai binding; nâng v1 giữ pending
  ngay cả khi lưu v2 qua một tài liệu khác trước khi ack request cũ.
- `claude plugin validate plugins/ntalab`: passed; warning thiếu icon có trước.
- Python syntax và `git diff --check`: passed.

Đã rà trực tiếp các đường sync/ack/cancel/rebase và đọc checkpoint v1/v2 sau
thay đổi; không chạy reviewer độc lập. Không cần ghi mạng để kiểm hai lỗi local.

## Giới hạn

Git exclude không chặn force-add chủ động và không xóa nội dung đã commit trong
lịch sử. Nếu artifact riêng đã tracked cần người làm xử lý index/lịch sử trước.
Không dùng helper cũ để đọc checkpoint v2. Các giới hạn cũ về writer ngoài helper,
pull và giao dịch nhiều file vẫn áp dụng.
