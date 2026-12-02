---
type: flow
repo: <repo>
feature: <slug>
---
# Biên lai quy trình: <tên tính năng>

<!-- Do ntalab:flow ghi và cập nhật. Dán phần "Tóm tắt" vào mô tả mỗi MR. -->

## Tóm tắt

- Preset: small | medium | large
- Công tắc bật: <danh sách>
- Plan local: <đường dẫn tương đối trong worktree tới plan.md; khi gọi tool resolve tuyệt đối>
- Spec local: <spec.md cùng thư mục, hoặc "không có; dùng plan.md + decisions.md">
- Repo: <danh sách>
- Workspace ID: <khóa đã resolve; dùng lại khóa này trên máy khác khi cộng tác>
- Repo điều phối: <repo>; mapping plan từng repo: <repo -> đường dẫn tương đối>
- Nơi công bố: <local-only | Orrery, space slug đã resolve, ntalab/<workspace-id>/<owner>/features/<plan-id>/>
- Đồng bộ: <local-only | chưa công bố | pending | conflict | đã công bố revision của gói được duyệt>
- Bộ đồng hành có mặt: <finolabs-vibecode, pstack, mattpocock-skills, skill AgentKit cụ thể, hoặc "không">
- Revision đã đọc: <chỉ với orrery; note: revision, ghi khi qua mỗi cửa>
- Luật duyệt đã đọc: <_workspace/rules.md, <repo>/rules.md của từng repo; ghi "mẫu" nếu chưa có>

## Công tắc

| Công tắc | Bật | Lý do |
|---|---|---|
| why | | |
| unclear | | |
| multi | | |
| cross | | |
| contest | | |
| state | | |
| sec | | |
| repo | | |

## Việc trong file luật bị chạm

<Việc nào, cửa nào bị khóa bật. "Không có" nếu không chạm.>

## Các cửa đã qua

| Cửa | Ngày | Kết quả | Tài liệu + note ID/revision hoặc hash local | Ghi chú |
|---|---|---|---|---|
| Chốt có làm | | | | |
| Duyệt spec | | | | |
| Chốt thiết kế | | | | |

Nội dung đổi thì mở lại cửa liên quan. Manifest công bố liệt kê đúng tập file
được duyệt; không đưa hash/revision của flow.md vào chính nó. Checkpoint và
pending request nằm trong .ntalab-sync.json local, không phải bằng chứng duyệt.

## MR

| Đơn vị | MR | Trạng thái | Rủi ro chấp nhận |
|---|---|---|---|
