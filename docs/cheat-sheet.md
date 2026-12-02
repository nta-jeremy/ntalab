# Cheat-sheet: làm một tính năng

Mọi lệnh có tiền tố tên plugin (`/ntalab:…`, và `/pstack:…`, `/mattpocock-skills:…`, `/finolabs-vibecode:…` khi đã cài bộ đồng hành). Skill của plugin chạy dưới dạng `/<plugin>:<skill>`, nên luôn gõ đủ tiền tố.

## 0. Lần đầu

```
/ntalab:setup
```

Kiểm cấu hình, plan local, Orrery, luật duyệt và bộ đồng hành; tạo luật từ mẫu khi được duyệt. Không tạo cấu hình ntalab trong repo. Chạy lại được.

Cấu hình (`/config`, mục plugin `ntalab`):

- `workspace_root`: thư mục chứa các repo, ví dụ `~/code`. Mọi repo git trong đó là một workspace.
- `docs_backend`: `local` chỉ dùng file; `orrery` thêm bản công bố có revision. Plan luôn là file trong worktree.
- `orrery_space`: mặc định `personal`.
- `workspace_id`: đặt cùng khóa trên các máy cộng tác; bỏ trống thì khóa theo đường dẫn workspace.

## 1. Bắt đầu

Mở phiên trong repo của tính năng. Tính năng chạm nhiều repo thì mở ở một trong các repo đó, hoặc ở thư mục workspace; flow hỏi chạm repo nào.

```
/ntalab:flow <small|medium|large> <mô tả>
```

Agent đọc luật, chọn công tắc, ghi biên lai, rồi trình chuỗi bước. Đồng ý thì đi tiếp.

Tài liệu tính năng cạnh `plan.md` và `phase-*.md` trong `plans/<plan-id>/` của
worktree (tôn trọng paths.plans đã có). Skill nhận đường dẫn plan tuyệt đối,
spec chỉ khi có. Repo không commit plan thì exclude local đúng thư mục mới;
không ignore/untrack plan tracked. Checkpoint `.ntalab-sync.json` luôn private.

Orrery công bố dưới `ntalab/<workspace-id>/<owner>/features/<plan-id>/`;
owner là repo hoặc `_workspace` cho gói điều phối nhiều repo. Luật/glossary/ADR
dùng cùng namespace, không sửa bản snapshot context để đổi luật.

Mất kết nối vẫn giữ file local. Helper đối chiếu hai phía với checkpoint;
hai phía đổi khác nhau thì dừng. Không xóa local sau đồng bộ, không tự gửi lại
request mất response, không lấy trạng thái changeset open làm đã duyệt.
Hướng dẫn đầy đủ: [lưu trữ tài liệu](document-storage.md).

## 2. Chọn quy mô

| Tính năng | Preset |
|---|---|
| Sửa nhỏ, một chỗ, dễ quay lại | small |
| Vài module, yêu cầu chưa thật rõ | medium |
| Mới, tốn công, cần duyệt, có trạng thái hoặc nhiều repo | large |

## 3. Công tắc

| Bật khi | Công tắc | Thêm bước (mặc định / có bộ đồng hành) |
|---|---|---|
| Cần chứng minh giá trị | `why` | `ntalab:why`, đọc chỉ số sau ra mắt |
| Yêu cầu mơ hồ | `unclear` | agent hỏi theo vòng / `/mattpocock-skills:grill-with-docs` |
| Nhiều phiên, người, MR | `multi` | agent viết spec / `/mattpocock-skills:to-spec`; rồi `spec-check` |
| Vượt biên hàm | `cross` | agent viết thiết kế / `/pstack:architect` |
| Khó đảo ngược | `contest` | agent tự phản biện / `/pstack:interrogate` |
| Có máy trạng thái | `state` | bảng trạng thái × sự kiện / `/pstack:statechart`, trước khi code |
| Tiền, quyền, dữ liệu cá nhân | `sec` | `security-review` / `security-review-gate` của finolabs |
| Nhiều repo | `repo` | điểm khôi phục mỗi repo, merge bên cung cấp trước |

**Bỏ bước Why khi**: sửa bug, refactor, việc nhỏ đã rõ, việc kỹ thuật thuần.

## 4. Bốn lần dừng

1. **Chốt có làm**: đọc `why.md`. Chọn không làm thì dừng.
2. **Duyệt spec**: đọc spec và `spec-check.md`.
3. **Chốt thiết kế**: thiết kế, phản biện, kết quả máy trạng thái.
4. **Duyệt và merge** mỗi MR: kiểm, review, phạm vi ảnh hưởng, rủi ro đã chấp nhận. Người làm tự merge.

## 5. Mỗi MR

Code → phạm vi ảnh hưởng → kiểm → review (+ security khi bật `sec`) → duyệt và merge.

Khi đã cài bộ đồng hành:

```
/finolabs-vibecode:restore-point create
/pstack:poteto-mode <mục tiêu>. Cách kiểm: <…>. Một MR mỗi đơn vị kiểm được. Dùng thiết kế đã chốt, bắt đầu từ throughput checkpoint. Spec: <đường dẫn>
/pstack:blast-radius
```

## 6. Khi kẹt

- **Không biết dùng gì**: `/ntalab:help <câu hỏi>`.
- **Review hết 2 vòng mà vẫn còn lỗi chặn**: quay lại thiết kế, hoặc chấp nhận rủi ro và ghi `review-risk` vào `decisions.md`.
- **Muốn đổi quyết định cũ**: thêm mục `supersede` vào `decisions.md`, không sửa mục cũ.
- **Tính năng chạm việc trong luật**: cửa duyệt đó không tắt được. Muốn đổi luật thì sửa `_workspace/rules.md` hoặc `<repo>/rules.md` có người duyệt.

## 7. Không làm

- Không dùng `/mattpocock-skills:implement` của Matt.
- Không để agent merge.
