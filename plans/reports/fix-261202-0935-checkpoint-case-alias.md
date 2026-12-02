# Sửa checkpoint khác hoa/thường và review sau sửa

Đã sửa trong plugin 0.7.0-dev.3. Không commit/push, không ghi Orrery và giữ
nguyên thay đổi chưa commit có trước.

## Nguyên nhân và sửa

Git index giữ cách viết tên riêng, trong khi filesystem có thể coi tên khác
hoa/thường là cùng file. Truy vấn literal phân biệt hoa/thường đã bỏ sót
checkpoint/lock tracked qua alias ở tên file hoặc thư mục cha.

Helper tìm biến thể bằng pathspec icase/literal, rồi dùng danh tính filesystem
để xác nhận cùng file. Tên tracked chính xác luôn bị chặn; biến thể đã mất nên
không thể xác minh cũng dừng an toàn. Không tự untrack, ghi đè index hay sửa
nội dung artifact trước khi chặn.

Review tiếp phát hiện alias chưa tracked vẫn có thể bị stage khi offline và
core.ignorecase=false. Đã sửa rule exclude để bao phủ alias hoa/thường cho
artifact riêng và đường thư mục. Rule literal cũ được giữ và bổ sung khi cần;
spec/plan không bị ignore theo các rule này.

## Test hồi quy và bằng chứng

- Trước sửa: 7 ca regression mới thất bại, gồm checkpoint/lock, tên file,
  thư mục hoặc cả hai, và file identity qua hardlink/alias.
- Sau đó mở rộng chạy với core.ignorecase=true/false, kiểm nội dung, index và
  info/exclude không bị đổi khi artifact đã tracked; kiểm trường hợp biến thể
  đã mất và trường hợp hai file riêng trên filesystem phân biệt hoa/thường.
- Trong review: 3 ca alias untracked khi offline và rule literal cũ thất bại;
  đã sửa và chạy lại cả bộ.
- `.venv/bin/python -m pytest tests -q -ra`: **82 passed, 1 skipped**.
  Ca skipped cần filesystem phân biệt hoa/thường để tạo hai file riêng; máy
  này không đáp ứng. Các ca alias filesystem thật và core.ignorecase cả hai
  giá trị đều chạy, cùng kiểm nâng checkpoint v1/v2 và nhiều đích công bố.
- Plugin validate, Python syntax, git diff --check: passed. Plugin validate
  vẫn cảnh báo thiếu icon như trước.

## Review sau sửa

Đã đọc lại các đường bảo vệ Git trước lock/write, đối chiếu checkpoint tracked
chính xác/alias/missing, nâng cấp exclude cũ, giữ index/rule có sẵn và các đường
sync/ack/cancel/rebase. Chưa phát hiện thêm issue có bằng chứng trong phạm vi
bản sửa sau khi xử lý nhánh offline nêu trên. Review thực hiện trực tiếp, không
có reviewer độc lập; không coi test qua là chứng minh toàn bộ môi trường.

Giới hạn cũ vẫn áp dụng: force-add chủ động có thể vượt ignore, nội dung đã
commit cần người làm xử lý lịch sử riêng, và helper không khóa editor ngoài nó.
