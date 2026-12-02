---
name: setup
description: "Kiểm cấu hình ntalab, plan local cho AgentKit, Orrery và luật duyệt; tạo luật từ mẫu khi được duyệt. Chạy lại được, chỉ làm phần còn thiếu. Dùng khi gõ /ntalab:setup."
disable-model-invocation: true
---

# setup

Đưa máy về trạng thái dùng được `/ntalab:flow`. Kiểm tra trước, báo cáo, hỏi duyệt, rồi mới làm. Chạy lại bao nhiêu lần cũng được.

Nói với người dùng bằng ngôn ngữ họ đang dùng. Giữ nguyên tên lệnh, tên plugin, đường dẫn.

## Nguyên tắc

- **Không tạo cấu hình ntalab trong repo.** Plan và tài liệu tính năng là file trong worktree; luật dùng chung ở namespace Orrery hoặc dữ liệu plugin, theo `ntalab:flow`.
- **Không ghi gì khi chưa được duyệt.** Một câu "làm hết đi" chỉ duyệt đúng danh sách vừa trình.
- **Không cài hay gỡ plugin.** Bộ đồng hành là tuỳ chọn; chỉ in lệnh cài cho người dùng tự chạy.
- Cấu hình, bố cục nơi lưu và luật duyệt theo mục "Cấu hình", "Nơi lưu tài liệu" và "Luật duyệt" của skill `ntalab:flow` (file `../flow/SKILL.md` cạnh file này).

## 1. Kiểm tra (chỉ đọc)

**Cấu hình** (giá trị trong phiên này; trống hoặc còn dạng `${...}` là chưa đặt):

| Khoá | Giá trị |
|---|---|
| `workspace_root` | `${user_config.workspace_root}` |
| `docs_backend` | `${user_config.docs_backend}` |
| `orrery_space` | `${user_config.orrery_space}` |
| `workspace_id` | `${user_config.workspace_id}` |

- `workspace_root`: thư mục có tồn tại không; liệt kê các repo git là thư mục con trực tiếp. Chưa đặt thì dùng thư mục cha của repo đang mở và nói rõ.
- `docs_backend`: `local` hay `orrery`.

**Nơi lưu**:

- Resolve workspace_id theo flow; chưa đặt thì dùng khóa theo đường dẫn. Máy khác muốn cộng tác phải dùng cùng khóa đã chốt. Không tự ghép workspace chỉ vì trùng tên repo.
- `orrery`: `orientation` và `space_list` resolve slug/loại space; kiểm quyền folder cần dùng, không suy quyền ghi mọi folder từ quyền cao nhất của space.
- `local`: tài liệu dùng chung ở `${CLAUDE_PLUGIN_DATA}/ntalab/<workspace-id>/`; plan ở `paths.plans` của worktree, mặc định `plans/`.
- Kiểm thư mục plan không thoát worktree hay symlink ra ngoài; chính sách Git đã có; không ignore/untrack plan đang tracked. AgentKit là tùy chọn, chỉ kiểm skill và CLI thực sự có.
- Với plan đang làm: đọc `flow.md`, checkpoint và pending; không chỉ tìm một dòng marker offline. Liệt kê cả tài liệu legacy ở dữ liệu plugin cũ để đề xuất migration, không tự xóa.
- Checkpoint/lock không được tracked dù plan được commit. Helper tự exclude artifact riêng khi chạy; nếu đã tracked thì báo để người làm xử lý, không tự untrack. Checkpoint v2 có target từng file; v1 được kế thừa target cũ khi nâng định dạng.

**Luật duyệt** dưới namespace `ntalab/<workspace-id>/`: `_workspace/rules.md` có chưa; với mỗi repo trong workspace, `<repo>/rules.md` có chưa. Còn đúng nội dung mẫu thì ghi "còn mẫu".

**Bộ đồng hành** (tuỳ chọn): danh sách skill của phiên có skill mang tiền tố `finolabs-vibecode:`, `pstack:`, `mattpocock-skills:` không. Với pstack: `command -v mise` (cần cho `/pstack:statechart`).

**Dấu vết bản cũ** (trước 0.6.0): repo đang mở hay các repo trong workspace còn `.claude/ntalab.json`, `.claude/feature-workflow.json`, `docs/flow-rules.md`, `workspace.json` không. Bản này không đọc các file đó nữa.

## 2. Báo cáo

Một bảng:

| Mục | Trạng thái | Việc cần làm |
|---|---|---|

Trạng thái chỉ dùng: `đã có`, `thiếu`, `chưa rõ`, `tuỳ chọn`. Việc cần làm ghi rõ ai làm: agent (sau khi được duyệt) hay người dùng.

Mọi mục bắt buộc đều `đã có` thì nói là đã sẵn sàng, gợi ý `/ntalab:flow`, và dừng.

## 3. Hỏi duyệt

Gửi trong một lần hỏi, chỉ những câu đang cần:

- **Luật duyệt cần tạo** (chọn nhiều): `_workspace/rules.md` từ mẫu `../flow/templates/rules-common.md`; `<repo>/rules.md` từ mẫu `../flow/templates/rules-repo.md` cho từng repo còn thiếu.
- **Soạn luật từ code** (có hoặc để sau): đọc code các repo để đề xuất luật chung và luật riêng.
- **Đồng bộ lên Orrery** khi có plan chờ công bố và phiên có Orrery; trình space/folder/tập file, giữ cửa duyệt.
- **Migration legacy**: trình từng nguồn/đích/workspace_id. Chép vào plan local và namespace mới khi được duyệt; không xóa hoặc move nguồn, không ghi đè khác nội dung. Đổi backend/space cũng cần đối chiếu mapping.
- **Dọn dấu vết bản cũ** khi bước 1 thấy file cũ: liệt kê từng file, trạng thái git của nó (chưa commit hay đã commit), và đề xuất xoá. File đã commit thì chỉ xoá trong working tree để người dùng tự commit.

Cấu hình sai hoặc thiếu: không hỏi ở đây; hướng dẫn người dùng mở `/config` và sửa mục của plugin `ntalab`.

## 4. Làm phần đã duyệt

Lệnh nào lỗi thì dừng mục đó, ghi lỗi nguyên văn, làm tiếp các mục khác.

1. **Tạo luật**: theo "Tạo lần đầu" trong mục "Tạo và sửa luật" của `ntalab:flow`. Đã có thì không ghi đè.
2. **Soạn luật từ code** (khi được duyệt):
   1. Đọc code để tìm chỗ thuộc các loại việc trong mẫu: sửa hoặc xoá dữ liệu đã chốt, công thức ảnh hưởng tiền, phân quyền, AI ra quyết định, xuất dữ liệu cá nhân, gửi thông báo hàng loạt. Ghi chỗ tìm được (repo, file, module).
   2. Hỏi một vòng, tối đa 4 câu: loại việc nào áp cho mọi repo; việc nào chỉ một repo có; việc nhạy cảm khác không có trong mẫu; cửa bắt buộc và security review cho các việc đã chọn. Mỗi câu có phương án đề xuất theo code tìm được.
   3. Ghi bảng vào `_workspace/rules.md` và `<repo>/rules.md`. Bỏ dòng không áp dụng, thêm dòng mới, giữ phần chú thích đầu. Luật riêng không lặp lại việc đã có trong luật chung. Note hay file chưa có thì tạo như mục 1; đã có thì sửa theo "Sửa luật đã có" trong mục "Tạo và sửa luật" của `ntalab:flow` (Orrery: qua changeset).
3. **Đồng bộ/migration**: theo mục "Công bố và nhận thay đổi từ Orrery" và "Tiếp tục, migration và bàn giao" của `ntalab:flow`. Không coi changeset open hay request pending là đã đồng bộ.
4. **Dọn dấu vết bản cũ**: xoá đúng các file đã duyệt; thư mục rỗng sau khi xoá thì xoá luôn. Luật trong `docs/flow-rules.md` đã sửa khác mẫu thì chép nội dung sang `<repo>/rules.md` ở nơi lưu trước khi xoá.

## 5. Bộ đồng hành (tuỳ chọn)

Không có bộ nào luồng vẫn chạy đủ. Muốn dùng thì người dùng tự cài, ví dụ:

```bash
claude plugin marketplace add finolabs/finolabs-vibecode
claude plugin install finolabs-vibecode@finolabs-vibecode
claude plugin marketplace add cursor/plugins
claude plugin install pstack@cursor-plugins
claude plugin marketplace add mattpocock/skills
claude plugin install mattpocock-skills@mattpocock
```

Sau khi cài: `/pstack:setup-pstack` để chọn model cho các vai của pstack (bỏ qua được). Thiếu `mise` thì cài theo hướng dẫn của mise trước khi dùng `/pstack:statechart`. Không tự cài gói hệ thống. Plugin mới cài có hiệu lực ở phiên Claude Code mới hoặc sau `/reload-plugins`.

## 6. Báo cáo cuối

Bảng như bước 2, cập nhật trạng thái, thêm cột "đã làm gì". Kết thúc bằng một dòng việc tiếp theo: gõ `/ntalab:flow <small|medium|large> <mô tả>` trong repo của tính năng, hoặc việc còn thiếu và ai làm.
