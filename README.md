# ntalab

Luồng làm tính năng cho Claude Code, đóng gói thành một plugin. Không cần repo trung tâm, không ghi cấu hình ntalab vào repo, không bắt buộc cài bộ đồng hành. Plan và tài liệu tính năng là file trong worktree để AgentKit dùng trực tiếp; Orrery là bản công bố có revision khi được chọn. Lệnh gõ `/ntalab:<skill>`.

| Skill | Dùng khi |
|---|---|
| `/ntalab:flow` | Bắt đầu hoặc làm tiếp một tính năng: điều phối, có nên làm, hiểu yêu cầu, thiết kế, lặp từng MR, sau ra mắt |
| `/ntalab:why` | Chốt tính năng có đáng làm không, làm để đạt gì, lấy gì để biết là đúng |
| `/ntalab:spec-check` | Soát spec trước khi thiết kế, chấm checklist sẵn sàng |
| `/ntalab:setup` | Kiểm cấu hình, Orrery, luật duyệt và bộ đồng hành; tạo luật từ mẫu |
| `/ntalab:help` | Hỏi đang ở bước nào, gõ gì tiếp, dùng skill nào |

## Cài đặt

```bash
claude plugin marketplace add nta-jeremy/ntalab
```

```bash
claude plugin install ntalab@ntalab
```

Khi bật plugin, Claude Code hỏi cấu hình (sửa lại trong `/config`, mục plugin `ntalab`):

| Khoá | Ý nghĩa | Mặc định |
|---|---|---|
| `workspace_root` | Thư mục chứa các repo làm việc chung, ví dụ `~/code`. Mọi repo git trong đó là một workspace | thư mục cha của repo đang mở |
| `docs_backend` | `local`: dùng file; `orrery`: công bố thêm lên Orrery. Plan luôn là file trong worktree | `local` |
| `orrery_space` | Space Orrery; setup resolve slug và quyền thật | `personal` |
| `workspace_id` | Khóa dùng chung giữa các máy, một segment chữ thường/số/`-`/`_`. Để trống thì mỗi đường dẫn workspace có khóa riêng | khóa theo đường dẫn chuẩn hóa |

Rồi mở phiên Claude Code mới trong một repo và gõ `/ntalab:setup` để kiểm và tạo luật duyệt từ mẫu. Plugin tự cập nhật khi repo này tăng `version`.

## Luồng

```
0  Điều phối         /ntalab:flow     cấu hình, repo chạm tới, luật, preset + công tắc, biên lai
1  Có nên làm không? ntalab:why       (tuỳ chọn)  ── Dừng: chốt có làm
2  Hiểu yêu cầu      hỏi làm rõ → spec → ntalab:spec-check
                                         (tuỳ chọn)  ── Dừng: duyệt spec
3  Thiết kế          thiết kế (+ phản biện, máy trạng thái)
                                         (tuỳ chọn)  ── Dừng: chốt thiết kế
   Trước code        điểm khôi phục
4  Mỗi MR            code → phạm vi ảnh hưởng → kiểm → review (+ security)
                                                     ── Dừng: duyệt và merge
5  Sau ra mắt        đọc chỉ số so với mục tiêu và ngưỡng dừng   (khi đã chạy bước 1)
```

**Bốn cửa dừng duyệt**: chốt có làm, duyệt spec, chốt thiết kế, duyệt và merge mỗi MR. Ngoài bốn cửa, agent trình kết quả rồi đi tiếp. Việc ghi trong luật duyệt thì không được tắt cửa duyệt.

**Preset**:

- small: bỏ giai đoạn 1 đến 3;
- medium: bật `unclear`, `cross`;
- large: bật `why`, `unclear`, `multi`, `cross`, `contest`, `state`, `repo`.

Người làm vẫn chỉnh từng công tắc. Chi tiết trong [`plugins/ntalab/skills/flow/SKILL.md`](plugins/ntalab/skills/flow/SKILL.md); bảng tóm tắt ở [`docs/cheat-sheet.md`](docs/cheat-sheet.md).

```
/ntalab:flow large mở lại kỳ đã khóa
```

**Tính năng nhiều repo**: mở phiên ở một repo, hoặc ở thư mục `workspace_root`; flow hỏi tính năng chạm repo nào. Repo nằm ngoài thư mục phiên thì thêm bằng `/add-dir <đường dẫn>`.

## Nơi lưu tài liệu và AgentKit

**File local là bản thực thi; Orrery là bản công bố.** Trong mỗi worktree:

```text
plans/<date>-<issue>-<slug>/
  plan.md, phase-01-<slug>.md
  flow.md, why.md, spec.md, spec-check.md, decisions.md
  issues/, reports/, handoffs/, context/
  .ntalab-sync.json
```

Tôn trọng `paths.plans` và cách đặt tên đã có. Skill nhận đường dẫn tuyệt đối
tới `plan.md`, cùng spec khi có. Dùng `ak plan use` để pin theo worktree;
index/task runtime chỉ dựng từ file. `ak-handoff --output` ghi trong thư mục plan.
Không dùng symlink ra kho ngoài repo. Không có AgentKit vẫn dùng cùng file.

Repo không commit plan thì exclude local đúng thư mục plan mới, không ignore
toàn bộ plans hay untrack file có sẵn. Checkpoint chứa bản nền và pending request,
không được commit/công bố. Helper tự exclude checkpoint/lock/file tạm bằng
info/exclude local dù repo commit plan; đã tracked thì dừng để xử lý riêng,
không tự đổi index. Gỡ plugin không xóa plan trong worktree.

Với Orrery, note nằm dưới
`ntalab/<workspace-id>/<repo hoặc _workspace>/features/<plan-id>/`. Plan nhiều repo
có một repo điều phối và plan thực thi riêng trong từng repo. Luật dùng chung,
glossary và ADR nằm dưới `ntalab/<workspace-id>/_workspace/` hoặc `<repo>/`;
local-only lưu phần dùng chung trong dữ liệu plugin với cùng namespace.

Checkpoint v2 bind đích riêng cho từng file: flow/spec điều phối dưới
`_workspace`, plan/phase dưới repo tương ứng. Vẫn chặn đổi đích của cùng file;
đọc được v1 và giữ baseline/pending khi nâng định dạng.

Helper trong plugin so sánh với checkpoint: local đổi thì công bố bằng CAS
revision; remote đổi thì nhận về khi local chưa đổi; hai bên đổi khác nhau thì
dừng đối chiếu. Chỉ checkpoint sau response thành công; mất kết nối không tạo
lại note, không xóa file local sau sync. Shared/org sửa luật và glossary/ADR qua
changeset; agent không tự duyệt. Bản personal dùng ngoại lệ được người làm xác nhận.

Thiết kế, lệnh, migration không xóa nguồn và giới hạn chứng minh ở
[`docs/document-storage.md`](docs/document-storage.md). Khi cài từ marketplace,
skill flow đã chứa toàn bộ giao thức cần chạy, không phụ thuộc thư mục docs này.

Chưa có luật nào thì flow dùng mẫu 6 việc luôn cần người duyệt: sửa hoặc xoá dữ liệu đã chốt, công thức ảnh hưởng tới tiền, phân quyền, AI ra quyết định thay người, xuất dữ liệu cá nhân, gửi thông báo hàng loạt.

## Bộ đồng hành (tuỳ chọn)

Không cài bộ nào luồng vẫn chạy đủ: mỗi bước có cách làm mặc định dựa trên những gì Claude Code có sẵn (agent tự phỏng vấn và viết spec, `code-review`, `security-review`, chạy test của repo). Cài bộ nào thì flow dùng bộ đó cho bước nó làm tốt hơn:

| Bộ | Bước | Cài |
|---|---|---|
| `finolabs-vibecode` | chọn path, điểm khôi phục, kiểm, review, security, cửa merge | `claude plugin marketplace add finolabs/finolabs-vibecode` rồi `claude plugin install finolabs-vibecode@finolabs-vibecode` |
| `pstack` | thiết kế, phản biện, máy trạng thái, code, phạm vi ảnh hưởng | `claude plugin marketplace add cursor/plugins` rồi `claude plugin install pstack@cursor-plugins` |
| `mattpocock-skills` | hỏi làm rõ, spec, ticket, thuật ngữ | `claude plugin marketplace add mattpocock/skills` rồi `claude plugin install mattpocock-skills@mattpocock` |

Nguồn, giấy phép và skill luồng dùng của từng bộ ghi trong [`UPSTREAM.md`](UPSTREAM.md).

## Sửa plugin

Fork repo này, sửa trong `plugins/ntalab/`, rồi thử bằng `claude --plugin-dir plugins/ntalab`. Sửa xong thì tăng `version` trong `plugins/ntalab/.claude-plugin/plugin.json`, để máy cài từ GitHub nhận bản mới.

Kiểm chứng local:

```bash
uv venv .venv
uv pip install --python .venv/bin/python -r requirements-dev.txt
.venv/bin/python -m pytest tests -q
claude plugin validate plugins/ntalab
```

Property tests và kiểm hết các lớp tương đương nội dung của bộ quyết định chạy
offline. Chúng không thay integration test server Orrery hay chứng minh LLM luôn
tuân thủ prompt. Danh mục lỗi lịch sử: [`docs/verification.md`](docs/verification.md).

## Còn treo

- Giấy phép vibebiz: làm rõ trước khi lấy thêm bất kỳ phần nào trực tiếp từ code gốc.
- Repo trên GitLab: `merge_check.py` của finolabs chỉ gọi `gh` (GitHub), nên cửa merge cứng không chạy ở GitLab.

## Giấy phép

MIT, xem [`LICENSE`](LICENSE). Bộ đồng hành có giấy phép riêng, xem [`UPSTREAM.md`](UPSTREAM.md).
