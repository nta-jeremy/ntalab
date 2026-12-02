# Kiểm chứng lưu trữ và hồi quy

Phạm vi: mã plugin ntalab trong workspace, 32 commit không merge có thể đọc từ
Git tại HEAD `ea8a06c`, changelog và thay đổi lưu trữ hiện tại. Không thể suy ra
mọi bug chưa được ghi trong repo hoặc chứng minh hành vi LLM từ câu chữ prompt.

## Chạy lại

```bash
uv venv .venv
uv pip install --python .venv/bin/python -r requirements-dev.txt
.venv/bin/python -m pytest tests -q
claude plugin validate plugins/ntalab
```

Runtime helper chỉ dùng thư viện chuẩn Python 3. Dev dependencies phục vụ test,
không cài vào môi trường toàn cục. Test AgentKit chạy CLI thật trong Git repo
tạm; thiếu `ak` thì báo skip có lý do, không giả lập CLI.

## Những gì được kiểm

- Hypothesis tạo nội dung Unicode, JSON có BOM, đường dẫn và chuỗi hành động
  sửa local/remote/offline/sync. Hàm và thao tác file production được gọi thật.
- Protocol model tạo response CAS cho các chuỗi sinh; nó không được trình bày
  như integration test Orrery thật. Ngoài ra có các ca request/ack, mất response,
  lock, checkpoint hỏng, symlink, đích khác và decision append-only.
- Kiểm hợp đồng prompt/manifest: YAML, namespace, placeholder khai báo, link,
  đóng gói script trong plugin, cửa bắt buộc, điều kiện spec, giới hạn GitHub.
  Các kiểm này chứng minh thuộc tính của artifact, không chứng minh agent tuân thủ.
- Lịch sử ở [history-regressions.json](../tests/history-regressions.json): 22
  lỗi/rủi ro từ commit messages, patch và changelog, cộng ba lỗi từ review
  2026-12-02 về Git exclude, binding nhiều repo và checkpoint khác hoa/thường. Mỗi
  dòng có nguồn, check hiện hành và trạng thái active hoặc retired-boundary.

## Chứng minh trên phép trừu tượng hóa nội dung

Gọi `BL`, `BR` là nội dung local/remote tại checkpoint đã xác nhận, `L`, `R` là
nội dung hiện tại; note ID phải khớp, `r` là revision remote và `b` là revision
checkpoint. Với note tồn tại và nội dung hợp lệ, hàm production `decide` chỉ
quan sát đẳng thức giữa bốn chuỗi và thứ tự `r` so với `b`.

Bốn giá trị có đúng Bell(4) = 15 phân hoạch đẳng thức. Revision có ba lớp
`r < b`, `r = b`, `r > b`. Test
`test_all_content_equality_classes_preserve_one_sided_write_safety` gọi **hàm
production**, duyệt đủ 15 × 3 = 45 lớp và kiểm:

1. `action = push` kéo theo `R = BR` và `r >= b`.
2. `action = pull` kéo theo `L = BL` và `r >= b`.
3. `r < b` kéo theo `action = stale`.

Đây là kiểm toàn bộ không gian trừu tượng, không phải 45 chuỗi được chọn ngẫu
nhiên. Phạm vi chứng minh là hàm quyết định với hai tài liệu hiện hữu và note ID
khớp. Các guard absence/identity/partial response được kiểm riêng; không nâng
kết quả thành chứng minh filesystem, transport hay toàn bộ workflow.

Lập luận bảo toàn nội dung: ở trạng thái checkpoint, cặp bản nền ghi đúng nội
dung đã gửi và response đã xác nhận. Pull chỉ thay local chưa đổi; push chỉ đề
xuất CAS khi remote chưa đổi so với nền. Nếu remote đổi sau lúc đọc, CAS server
phải từ chối. Nếu local đổi trong lúc request chờ, ack không ghi file nên sửa
đó còn nguyên. Hai phía cùng đổi khác nhau thì không có write tự động. Suy diễn
này giữ qua từng bước được phép, với các giả thiết dưới đây.

Các mệnh đề còn lại có chứng minh theo cấu trúc thao tác, với JSON/checkpoint
hợp lệ và syscall tuân thủ hợp đồng của hệ điều hành:

- **Offline không tạo request:** guard offline kết thúc `decide`; `sync` không
  thuộc tập action có write, trả về trước save/request. Trường hợp missing có
  baseline cũng vậy. Do đó lỗi đọc không thể tự dẫn tới create qua helper.
- **Ack không mất draft:** tập đường gọi của ack chỉ đọc checkpoint, kiểm token /
  đích / revision rồi save checkpoint; không gọi writer của document. Với mọi
  nội dung file `L` trước ack, file sau ack vẫn là `L` nếu không có writer ngoài.
- **Ack một lần:** ack thành công thay record bằng base, loại pending. Lần ack
  cùng token sau đó vi phạm tiền điều kiện pending, ném lỗi trước save. Không có
  đường từ duplicate ack tới một revision checkpoint mới.
- **Pending không tự retry:** sync kiểm pending trước phân loại và trả pending
  mà không có trường request. Helper không có network call; việc agent bỏ qua
  giao thức là phản ví dụ ngoài ranh giới, không được coi là bất khả thi.
- **Rebase không công bố:** chỉ đọc draft và ghi tổ tiên trong checkpoint, không
  gọi writer document hoặc MCP. Nếu `L != R`, sau rebase thì `BL = BR = R`, nên
  quyết định kế tiếp là push CAS tại revision vừa chốt; nếu `L = R` thì noop.
- **Đường dẫn tương đối bị chặn:** từ chối absolute, thành phần ẩn/`..`, dấu
  phân cách Windows và symlink; quy nạp theo từng thành phần giữ đường dưới
  root khi không có tác nhân đổi cấu trúc cây giữa các syscall.
- **Tài liệu quản trị không đi qua đường ghi feature:** predicate feature_path
  từ chối trước lock/request. Đây chỉ là chứng minh cho helper; không phải
  chứng minh quyền editor của MCP bị thu hẹp.
- **Hai helper không cùng sửa checkpoint:** dưới giả thiết O_EXCL nguyên tử và
  không ai phá lock đang hoạt động, chỉ một tiến trình tạo được lock. Các thao
  tác save hoàn tất trước khi unlock. Editor không tuân thủ lock không được
  suy vào mệnh đề này.

Đây là các chứng minh có tiền điều kiện cụ thể, cùng model check thực thi bên
trên; không phải xác minh hình thức toàn bộ Python runtime hoặc LLM.

## Giả thiết và phản ví dụ cho các khẳng định mạnh hơn

| Bất biến/khẳng định | Bằng chứng hoặc phản ví dụ | Ranh giới |
|---|---|---|
| Push không ghi đè remote đã đổi từ baseline | Chứng minh 45 lớp + CAS revision; stale write đã bị Orrery thật từ chối | Giả thiết server thực hiện CAS nguyên tử |
| Pull không thay local đã đổi từ baseline | Chứng minh 45 lớp + kiểm lại nội dung trước replace | Writer/editor phải tạm dừng khi pull |
| Không mất sửa local khi chờ ack | Property chuỗi hành động + test file thật; ack không ghi file | Không bao gồm editor tự xóa dữ liệu |
| Offline không đồng nghĩa note chưa có | Property missing/offline độc lập | Agent phân loại lỗi tool đúng |
| Note mất/ẩn không bị tự tạo lại | Có baseline thì trả remote-missing | Liveness cần người xác minh quyền/vị trí |
| Snapshot cùng revision không đổi nội dung | Guard revision-conflict | Response phải đầy đủ và trung thực |
| Không dùng response cho sai đích | Kiểm space/path/name/ID/token và revision kế tiếp | JSON giả mạo không phải cơ chế xác thực |
| Request chưa biết kết quả không tự gửi lại | Pending ghi trước; process mới trả pending | Crash cần người xác minh rồi phục hồi |
| Retry/ack lặp không tự tăng checkpoint | Token dùng một lần, duplicate ack bị từ chối | Không hứa tự hoàn tất khi mất response |
| Bản gộp đã duyệt có thể tiếp tục sau conflict | Rebase giữ local, đổi tổ tiên đã đối chiếu, sync kế tiếp vẫn CAS; property nội dung bất kỳ | Rebase là hành động giải quyết được duyệt, không tự chạy sau conflict |
| Local và remote khác metadata vẫn sạch | Cặp baseline riêng, property + test ghi Orrery thật | Không strip frontmatter bằng regex |
| Cả hai sửa không bị chọn theo timestamp | Property ba nội dung khác nhau luôn conflict | Giải quyết nội dung cần người/agent đối chiếu |
| Decision đã xác nhận chỉ append qua helper | Prefix baseline trước push/pull; rewrite trả append-conflict | Không khóa công cụ MCP khác hay editor |
| D-### giống nhau là cùng quyết định | Phản ví dụ: hai máy cùng thêm D-001, một bản chọn A, một bản chọn B | Không tự merge theo mã |
| Repo cùng tên không đụng namespace giữa workspace | Workspace key khác cho đường dẫn khác; explicit ID để cộng tác | SHA-256 không có chứng minh tuyệt đối không va chạm; explicit ID trùng là người dùng gộp namespace |
| Đường dẫn document không thoát root | Property absolute/traversal/hidden/Windows; từ chối symlink thành phần | Không có writer độc hại đổi filesystem trong syscall window |
| Checkpoint ghi nguyên file hoặc chưa ghi | Atomic replace; checkpoint hỏng giữ nguyên, lock không bị phá | Không hứa độ bền khi mất điện hoặc filesystem không chuẩn |
| Checkpoint không lọt vào stage toàn bộ thông thường | Test Git thật: helper exclude artifact riêng, plan vẫn stage được, checkpoint/lock đã tracked bị chặn | Không ngăn force-add chủ động, không xóa lịch sử Git đã có |
| Alias khác hoa/thường không bỏ qua bảo vệ Git | Test filesystem thật cho file/thư mục/both và core.ignorecase true/false; hardlink identity; offline với rule literal cũ | Ca hai file riêng biệt chỉ chạy trên filesystem phân biệt hoa/thường; biến thể tracked đã mất bị chặn an toàn |
| Gói điều phối và plan repo cùng thư mục dùng đích riêng | Property chuỗi sync/ack/cancel/rebase với binding từng file; v1 migration giữ baseline/pending | Cùng file không tự rebind; người dùng vẫn phải chọn space/đích đúng |
| Kế hoạch local là nguồn tiến độ | AgentKit thật parse lại checkbox sau sửa và pin plan trong worktree | Index/task không phải bản chính |
| Symlink ngoài repo vẫn tương thích AgentKit | Phản ví dụ: CLI thật từ chối pin outside/symlink outside | Dùng plan bên trong worktree |
| Thêm helper tự ngăn mọi sửa luật không duyệt | Phản ví dụ: agent có quyền editor vẫn có thể gọi note_update trực tiếp | Helper chặn đường riêng của nó; review policy/server governance vẫn cần thiết |
| Changeset open đã là luật mới | Phản ví dụ theo API: submit chỉ tạo đề xuất, note chưa đổi trước approval | Chỉ dùng luật đã applied; draft có nhãn riêng |
| Một lần sync là giao dịch cả gói plan | Phản ví dụ: file A thành công, file B lỗi CAS | Manifest đầy đủ trước cửa duyệt; không đánh dấu cả gói xong |
| Duyệt tự áp cho mọi revision sau đó | Phản ví dụ: duyệt spec A rồi đổi điều kiện quyền thành B | Mở lại cửa khi nội dung liên quan đổi |
| Flow receipt có thể tự chứa hash cuối của chính nó | Phản ví dụ: ghi hash làm thay đổi chính bytes cần băm | Manifest gói không tự hash flow; biên lai ghi sau cùng |
| Chỉ có lock helper là đủ chống mọi editor | Phản ví dụ TOCTOU: kiểm L, editor ghi L2, helper replace bằng R | Single-writer là tiền điều kiện; không tuyên bố chứng minh race ngoài ranh giới |
| Migration theo tên repo luôn đúng | Phản ví dụ: hai workspace đều có api/features/login | Mapping được xác nhận, giữ nguồn, không tự rebind |
| Uninstall plugin xóa mọi plan | Plan ở worktree, không ở dữ liệu plugin; kiểm cấu trúc | Xóa worktree vẫn có thể xóa plan untracked, cần backup/công bố trước |
| Review/đồng bộ xong cho phép agent merge | Flow giữ cửa người làm tự merge | Đây là chính sách prompt, không phải sandbox |

Không chứng minh liveness của mạng hỏng mãi, độ đúng nghiệp vụ của quyết định,
LLM luôn đọc đủ file, quyền truy cập tương lai, hoặc một test mô hình thay thế
server thật. Những giới hạn này là một phần hợp đồng vận hành.

## Hồi quy lịch sử

Các lỗi installer đã bị loại cùng code ở bản 0.6 không được dựng lại chỉ để
tạo test xanh. Ca retired-boundary xác nhận installer/vendor không còn được
đóng gói và setup không tự cài/gỡ/đổi cấu hình. Điều đó ngăn đúng đường gây lỗi
quay lại; nó **không phải** chứng minh installer cũ chạy đúng trên Windows.

Các lỗi còn áp dụng có property/check trên artifact hiện hành: BOM, LF, YAML,
namespace, link, gate, spec có điều kiện, manifest, script đóng gói, quy tắc
tạo/sửa luật, snapshot khác cô lập worktree và settings riêng không tracked.
Commit feature/refactor/release không được tự gọi là bug nếu không có bằng chứng.

## Bằng chứng integration ngày 2026-12-01

- AgentKit thật: parse/validate plan mới; repo tạm kiểm checkbox trước/sau sửa,
  pin plan hợp lệ và từ chối plan/symlink ngoài worktree, từ chối phase trùng số.
- Orrery thật qua MCP client đã verified: tạo note tạm Unicode, server thêm ID;
  ack revision 1 và sync lại ra noop; update/ack revision 2 giữ sửa local phát
  sinh khi request chờ; update với base_revision 1 bị conflict và nội dung cũ
  không lọt vào note; remote đổi revision 3 trong khi local còn sửa thì helper
  trả conflict, exit 3, không ghi đè.
- Note fixture đã đưa vào trash bằng revision hiện hành, đọc lại trả not_found;
  thư mục smoke local do lượt này tạo đã được xóa. Không đưa tài liệu nghiệp vụ,
  credential hay dữ liệu cá nhân vào fixture. Đây là smoke trực tiếp ghi nhận
  trong phiên, không phải test tự động sẽ gọi mạng mỗi lần pytest chạy.
