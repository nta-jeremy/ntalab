# Tài liệu, plan và Orrery

Hợp đồng thực thi nằm đầy đủ trong mục **Nơi lưu tài liệu** của
[flow](../plugins/ntalab/skills/flow/SKILL.md). Tài liệu này giải thích quyết định,
cách kiểm chứng và giới hạn; plugin cài từ marketplace không cần đọc file này.

## Quyết định

File trong worktree là bản làm việc của AgentKit. Orrery là bản công bố có
revision và là nguồn luật dùng chung khi chọn backend Orrery. Không có hai
writer tự động sửa cùng một tài liệu qua hai nguồn độc lập.

`docs_backend` chọn có công bố lên Orrery hay không, không chọn định dạng plan.
`plan.md` và `phase-*.md` luôn là Markdown thật, dùng schema AgentKit. Spec là
yêu cầu nghiệp vụ riêng, không dùng nó thay kế hoạch kỹ thuật. Công việc nhỏ
vẫn có plan ngắn; không bắt tạo spec khi `multi` tắt.

Đã kiểm live CLI `ak 3.3.0-beta.3`: `plan create --basedir` cho đổi nơi scaffold,
nhưng `plan use` từ chối plan ngoài worktree và `plan reindex` bỏ qua symlink /
đường thoát repo. `ak-handoff --output` cũng yêu cầu đầu ra trong workspace.
Vì vậy, đặt mọi file ở dữ liệu plugin rồi symlink vào repo không đáp ứng đầy đủ
AgentKit. Không thay cài đặt toàn cục để né ràng buộc này.

Thay đổi chính sách có chủ ý so với bản 0.6: cho phép tài liệu tính năng trong
thư mục plan của worktree. Repo muốn commit plan giữ nguyên chính sách đó; repo
không commit thì exclude local đúng thư mục mới. Không untrack file cũ, không
ignore cả `plans/`, không commit checkpoint hoặc snapshot chứa dữ liệu riêng.

Helper tự thêm exclude local cho đúng checkpoint, lock và các file tạm
`.ntalab-tmp-*` của thư mục đang đồng bộ, ngay cả khi repo commit plan. Nó dùng
Git để resolve repo và đường dẫn info/exclude thật (hỗ trợ linked worktree),
escape ký tự đặc biệt trong tên thư mục, giữ các rule sẵn có và kiểm lại hiệu lực.
Không sửa `.gitignore`, không stage/untrack file. Checkpoint/lock đã tracked,
không kiểm được index hoặc rule cấp cao hơn vô hiệu hóa exclude đều làm helper
dừng trước khi ghi tài liệu/checkpoint. Ngoài Git vẫn dùng được helper, không
có thao tác exclude. Ignore không chặn `git add -f` chủ động hoặc xóa nội dung
đã nằm trong lịch sử; file đã tracked cần người làm xử lý riêng.

Kiểm tracked tìm cả biến thể hoa/thường trong Git index rồi so danh tính file
thực tế, bao gồm thư mục cha khác hoa/thường. Hai file đang tồn tại riêng biệt
trên filesystem phân biệt hoa/thường không bị coi là cùng checkpoint. Nếu có
biến thể trong index nhưng file đã mất nên không xác minh được danh tính, helper
dừng an toàn trước khi ghi; không tự tạo lại, untrack hoặc đổi index.
Rule exclude cũng bao phủ alias hoa/thường của artifact riêng và thư mục, kể
cả `core.ignorecase=false` và lần sync offline không viết lại checkpoint. Rule
literal cũ được giữ và bổ sung khi chưa đủ bảo vệ; plan/spec vẫn theo chính sách Git của repo.

## Các nguồn có thẩm quyền

| Dữ liệu | Nguồn có thẩm quyền | Bản phụ |
|---|---|---|
| Tiến độ triển khai, checkbox, phase | File plan trong worktree | Index AgentKit và task runtime có thể dựng lại |
| Tài liệu trình duyệt một cửa | Đúng nội dung đã trình, kèm note ID/revision hoặc hash local | Không tự chuyển sang revision mới |
| Luật/glossary/ADR đã áp dụng | Nguồn dùng chung đã được duyệt | `context/` chỉ đọc, có provenance |
| Công bố Orrery | Note ID và revision server trả về | Checkpoint ghi quan hệ với bản local |
| Request chưa có kết quả chắc chắn | Pending token local | Không được suy thành thành công hoặc thất bại |

Hai giá trị `local` và `remote` trong baseline có thể khác nhau: server có thể
thêm frontmatter. So sánh mỗi phía với bản nền của chính nó, không strip YAML
bằng regex, không sửa schema của plan để khớp schema note.

## Địa chỉ và vòng đời

- Plan: `<worktree>/<paths.plans>/<plan-id>/`, mặc định `plans/`.
- Công bố: `ntalab/<workspace-id>/<owner>/features/<plan-id>/` trong space đã resolve.
- Luật chung: `ntalab/<workspace-id>/_workspace/rules.md`.
- Luật riêng/glossary/ADR: `ntalab/<workspace-id>/<repo>/...`.
- Local-only: luật dùng chung ở dữ liệu plugin với cùng namespace; plan không
  nằm trong dữ liệu plugin nên uninstall plugin không xóa plan.

`workspace_id` là khóa ổn định mà các máy cộng tác cùng đặt. Nếu chưa đặt, helper
băm SHA-256 đường dẫn workspace chuẩn hóa, không băm URL có token. Khóa mặc định
không di động: đổi máy/thư mục là namespace khác. Đây là giới hạn được công bố,
không tự đoán hai workspace là một. Tên repo phải duy nhất trong workspace;
repo thêm ngoài cây bị trùng tên cần alias được chốt.

Tính năng nhiều repo giữ một bộ yêu cầu/flow ở repo điều phối và plan thực thi
riêng trong từng worktree. Cùng plan-id kết nối các gói; consumer không ghi
phase của provider bằng CWD sai. Chuyển máy phải nhận đủ các file đã công bố,
không dùng kết quả search bị cắt làm manifest đầy đủ.

Checkpoint v2 lưu `target: {space, prefix}` trong từng record `files[<đường-dẫn>]`.
Vì vậy `flow.md`/spec ở repo điều phối có thể công bố dưới `_workspace`, còn
plan/phase trong cùng thư mục công bố dưới tên repo đó. Binding của một file
không được tự đổi sau khi xác lập, kể cả sau cancel; ack/rebase dùng đúng target
của file. Đích khác cho file khác không làm mất baseline hay pending đang có.

Checkpoint v1 được đọc tương thích: target cấp thư mục được kế thừa cho từng
record cũ, giữ nguyên baseline/pending. Khi helper cần lưu checkpoint tiếp theo,
nó ghi v2; noop không bắt buộc viết lại file. Không dùng helper cũ với checkpoint
v2. Đây là nâng định dạng local, không phải di chuyển/rebind note trên Orrery.

## Giao thức đồng bộ

Helper tại [document-store.py](../plugins/ntalab/scripts/document-store.py) không
gọi mạng hay đọc token. Nó nhận JSON note đầy đủ từ MCP của phiên. Agent thực
hiện request mà helper trả về, giữ nguyên args dạng dữ liệu, không nội suy
Markdown hoặc JSON vào shell.

| Tình trạng | Hành động |
|---|---|
| Offline/timeout/không đọc được | Giữ mọi bản và checkpoint; chưa công bố |
| Chưa bind, local có, đích xác nhận chưa có | Chuẩn bị create |
| Chưa bind, cả hai có và khác | Conflict, không đoán bản thắng |
| Chỉ local khác baseline | Chuẩn bị update với base_revision vừa đọc |
| Chỉ remote khác baseline | Pull nếu local vẫn chưa đổi; dừng writer khi pull |
| Cả hai đổi, nội dung khác nhau | Conflict |
| Hai nội dung hội tụ | Adopt sau khi kiểm revision và identity |
| Note đã bind bị mất/ẩn hoặc đổi ID | Dừng; không tạo lại |
| Revision lùi, hoặc cùng revision nhưng nội dung khác | Dừng; không tin snapshot |

Ví dụ (snapshot JSON do tool của phiên trả về, không phải file credential):

```text
python3 "<plugin-root>/scripts/document-store.py" workspace-key "<workspace-root>"
python3 "<plugin-root>/scripts/document-store.py" sync --root "<plan-dir>" --file "phase-01-start.md" --space "<resolved-space>" --prefix "ntalab/<workspace-id>/<owner>/features/<plan-id>" --remote "<snapshot.json>"
python3 "<plugin-root>/scripts/document-store.py" ack --root "<plan-dir>" --file "phase-01-start.md" --token "<returned-token>" --remote "<successful-write-response.json>"
```

`sync` có thể ghi local khi pull/adopt hoặc chuẩn bị request. Không phải dry-run.
Exit 0 là hoàn tất thao tác local (có thể chỉ là `offline` hoặc chuẩn bị request);
3 là bị chặn/pending/conflict; 1 là lỗi dữ liệu/I/O; 2 là sai tham số argparse.
Luôn đọc trường `action`, không dùng exit 0 để tuyên bố đã công bố.

Request được lưu trước khi agent gọi MCP. Ack yêu cầu đúng token, đúng đích,
đúng note ID khi update và revision kế tiếp; phải truyền **response thật của
chính request**, không một note tùy ý đọc sau đó. Ack chỉ sửa checkpoint, không
sửa file đang được AgentKit/editor cập nhật. Tool response bị cắt thiếu content
không phải note rỗng, phải đọc đủ lại.

Create đụng note có sẵn phải đọc/đối chiếu, không đổi sang update ghi đè. Update
gặp CAS conflict giữ pending và checkpoint. Timeout có thể đã ghi: đọc revision
history để xác minh trước khi cancel/reconcile; không tự retry. Cancel chỉ bỏ
pending, không xóa baseline, không rollback remote. Giữ dữ liệu để xử lý thủ
công khi không thể xác minh; không ưu tiên liveness hơn an toàn dữ liệu.

Sau conflict nội dung, lưu cả hai bản trước khi sửa rồi trình bản gộp cho người
làm duyệt. Khi file local đã chứa bản gộp, chạy:

```text
python3 "<plugin-root>/scripts/document-store.py" rebase --root "<plan-dir>" --file "plan.md" --remote "<latest-note.json>"
```

Rebase chỉ chấp nhận remote đã đối chiếu làm tổ tiên để so sánh, không sửa file
local và không công bố. Sync tiếp theo tạo request CAS với revision đó; remote
lại đổi thì vẫn bị chặn. Không dùng rebase cho kết quả pending chưa biết, đổi
note ID hay đổi đích. Decision log gộp phải giữ toàn bộ remote làm prefix rồi
nối các quyết định local với mã mới/supersede. Tài liệu chưa công bố vẫn chưa
được duyệt chỉ vì đã rebase.

Checkpoint dùng atomic replace và lock độc quyền giữa các lần chạy helper.
Crash trước replace giữ checkpoint cũ; sau replace giữ checkpoint mới. Crash
giữa ghi file pull và ghi checkpoint có thể cần đối chiếu lại, không mất bản
remote. Lock sau crash cần xác minh chủ sở hữu trước khi gỡ. Helper không khóa
editor, không fsync thư mục, không hứa chống mất điện hay writer không hợp tác.

## Duyệt, tài liệu chung và bảo mật

Đồng bộ từng file không phải giao dịch cả plan. Trước cửa duyệt, ghi manifest
đủ file và note ID/revision của gói được trình; chưa đủ thì cửa chưa qua.
Flow receipt được cập nhật sau cùng, không tự chứa hash của chính nó. Approval
và sync là hai việc khác nhau. Sửa nội dung đã trình mở lại cửa liên quan.

Helper từ chối rules/glossary/ADR/context để tránh bỏ qua review policy. Shared
và org dùng changeset cho cập nhật tài liệu chung; personal không hỗ trợ
changeset nên phải đi qua ngoại lệ được người dùng xác nhận và ghi review-risk.
Draft changeset không phải luật đã áp dụng. Không tự duyệt thay người khác.

Agent kiểm nội dung xuất ra trước mỗi công bố: bí mật, dữ liệu cá nhân, đường
dẫn riêng, quyền đọc của đích. Không tự công bố mọi Markdown tìm được trong
repo; helper chỉ nhận file được chỉ định. Không công bố handoff/report thô.
Checkpoint/pending chứa bản nền nội dung nên phải private và không commit.
Đây không phải bộ quét bí mật; sự trung thực của response MCP và lựa chọn đích
phụ thuộc tool/agent, không được chứng minh chỉ bằng helper.

Decision log chỉ append; sửa quyết định bằng supersede. Không gộp theo D-###:
hai máy đều có D-001 không chứng minh cùng quyết định. Khi có xung đột, giữ cả
bản và yêu cầu đối chiếu; helper còn từ chối xóa/sửa phần nền của decisions.md.

## Migration và khôi phục

Không tự động đổi địa chỉ note legacy theo tên. Trình mapping nguồn/đích,
workspace_id, space, repo và plan-id; chỉ chép sau khi xác nhận. Không xóa/move
nguồn, không ghi đè đích đã khác, giữ URI nguồn trong flow receipt. Thay backend,
space hay workspace_id phải đối chiếu như migration, không sửa binding cũ.

Repo có plan tracked không bị chuyển thành cache. Nếu bỏ worktree chứa plan
untracked, phải kiểm bản công bố/backup trước; không coi dữ liệu plugin là backup
của plan. Thao tác xóa hay di chuyển thật ngoài phạm vi helper.

## Kiểm chứng

Xem [verification.md](verification.md) cho danh mục lịch sử, invariant, chứng
minh trên lớp tương đương và các phản ví dụ. Có smoke CLI AgentKit thật trong
repo tạm; không khẳng định đã thử ghi Orrery thật khi chỉ thử protocol model.
