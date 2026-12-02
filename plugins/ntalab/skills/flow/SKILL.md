---
name: flow
description: Dẫn một tính năng qua luồng đã chốt (điều phối, có nên làm, hiểu yêu cầu, thiết kế, lặp từng MR, sau ra mắt). Dùng khi gõ /ntalab:flow hoặc khi bắt đầu làm một tính năng mới.
---

# flow

Dẫn một tính năng qua luồng làm tính năng. Luồng có một xương sống cố định và các giai đoạn tuỳ chọn bật theo đặc điểm tính năng. Phần làm và kiểm lặp lại cho từng MR.

Cách gọi: `/ntalab:flow <small|medium|large> <mô tả tính năng>`. Thiếu quy mô thì hỏi.

## Cấu hình

Plugin không ghi cấu hình ntalab vào repo dự án. Cấu hình là `userConfig` của plugin, người dùng đặt khi bật plugin hoặc trong `/config`; thư mục plan tôn trọng `paths.plans` của AgentKit/repo nếu đã có:

| Khoá | Giá trị trong phiên này | Khi chưa đặt |
|---|---|---|
| `workspace_root` | `${user_config.workspace_root}` | thư mục cha của repo đang mở |
| `docs_backend` | `${user_config.docs_backend}` | `local` |
| `orrery_space` | `${user_config.orrery_space}` | `personal` |
| `workspace_id` | `${user_config.workspace_id}` | khóa từ đường dẫn workspace chuẩn hóa, theo mục "Nơi lưu tài liệu" |

Thư mục dữ liệu của plugin trên máy này: `${CLAUDE_PLUGIN_DATA}`.

Ô nào trống, hoặc còn nguyên dạng `${...}`, là chưa đặt: dùng cột "Khi chưa đặt". `docs_backend` khác `local` và `orrery` thì nói một câu và dùng `local`.

## Nguyên tắc

- **Bốn cửa dừng duyệt**: chốt có làm, duyệt spec, chốt thiết kế, duyệt và merge mỗi MR. Ở bốn cửa này, dừng và chờ người làm trả lời. Ngoài bốn cửa, trình kết quả rồi đi tiếp.
- **Một bản làm việc bằng file thật.** Tài liệu tính năng và plan nằm cùng thư mục plan trong worktree để AgentKit đọc trực tiếp. Orrery giữ bản công bố có revision; không phải nơi agent sửa checkbox song song với file. Luật dùng chung vẫn ở Orrery hoặc dữ liệu plugin. Không tự thêm cấu hình ntalab vào repo.
- **Bộ đồng hành là tuỳ chọn.** finolabs-vibecode, pstack và skill của Matt Pocock làm một số bước tốt hơn, nhưng luồng chạy đủ khi không có bộ nào. Một bộ có mặt khi danh sách skill của phiên có skill mang tiền tố của nó (`finolabs-vibecode:`, `pstack:`, `mattpocock-skills:`). Mỗi bước dùng bộ đồng hành nếu có, không thì làm theo cách mặc định trong mục "Bước và công cụ".
- **Ai chạy skill nào**:
  - Skill chỉ người gõ được (tắt model-invocation): mọi skill pstack luồng này dùng, `grill-with-docs`, `to-spec`, `to-tickets` của Matt, `restore-point` của finolabs. In đúng câu lệnh có tiền tố plugin để người làm gõ, kèm đường dẫn spec, thiết kế và nơi ghi kết quả. Không giả lập skill đó bằng cách tự làm thay; bộ không có mặt thì dùng cách mặc định.
  - Skill agent tự chạy được: `coding-router`, `checks`, `review-gate`, `security-review-gate` của finolabs; `code-review`, `security-review` có sẵn của Claude Code; `ntalab:why` và `ntalab:spec-check`.
- **Không merge thay người làm.** Không tắt cửa duyệt mà luật bắt buộc.
- **Mọi lệnh thực thi kèm đường dẫn tuyệt đối tới `plan.md`; kèm spec khi có.** Không có spec thì dùng mục tiêu, nghiệm thu và `decisions.md`, không bịa đường dẫn spec.
- Không dùng `/mattpocock-skills:implement` hay `none.md implement` của finolabs.

## Workspace

Repo đang mở là gốc git của thư mục phiên (`git rev-parse --show-toplevel`). Workspace là thư mục `workspace_root`; mọi thư mục con trực tiếp có `.git` là một repo của workspace. Không có danh sách repo nào phải khai.

Tính năng có thể chạm nhiều repo. Ở giai đoạn 0, hỏi tính năng chạm repo nào trong số repo tìm thấy (chọn nhiều, đề xuất repo đang mở). Phiên mở ở chính thư mục workspace (không phải một repo) thì luôn hỏi.

Đọc, sửa repo khác repo đang mở bằng đường dẫn tuyệt đối. Công cụ bị chặn vì thư mục nằm ngoài phiên thì nhắc người làm gõ `/add-dir <đường dẫn repo>`.

## Nơi lưu tài liệu

### Bản làm việc và bản công bố

File local là nguồn thực thi của AgentKit ở cả hai backend. `docs_backend: local`
không cần Orrery; `orrery` thêm bản công bố để chia sẻ, duyệt và tiếp tục trên máy
khác. Một chỉnh sửa trong Orrery là đề xuất thay đổi đối với bản làm việc; phải
đối chiếu checkpoint trước khi nhận về. Không chọn bản thắng bằng thời gian sửa.

`<plan-id>` theo quy ước repo/AgentKit (`<date>-<issue>-<slug>`, bỏ issue khi
không có). `<repo>` là tên thư mục repo; `<owner>` là repo đó, hoặc `_workspace`
khi nhiều repo. Chọn một repo điều phối; không tạo repo trung tâm mới.

Trong worktree của repo điều phối, dùng `paths.plans` đã cấu hình, mặc định `plans/`:

```
plans/<plan-id>/
├─ plan.md                        mục tiêu, ràng buộc, ngoài phạm vi, nghiệm thu, chỉ mục phase
├─ phase-01-<slug>.md             bước làm, file, kiểm, trạng thái; thêm phase khi cần
├─ flow.md  why.md  spec.md  spec-check.md  decisions.md
├─ issues/  reports/  handoffs/   chỉ tạo phần thực sự dùng
├─ context/                      bản đọc luật/ADR có nguồn và revision; không tự công bố
└─ .ntalab-sync.json              checkpoint/pending của helper, không công bố hoặc commit
```

`plan.md` và phase dùng frontmatter AgentKit (`title`, `status`, `priority`,
`effort`; phase có `phase`, `dependencies`) và checkbox thật. Plan nhỏ chỉ cần
một phase ngắn, không bắt tạo spec. Không đổi plan đã có chỉ để khớp template.
Thư mục phải ở trong worktree, không symlink ra ngoài: `ak plan use` và reindex
không hỗ trợ đường thoát repo. Nếu không có thư mục hợp lệ, dừng riêng phần
AgentKit, không tuyên bố tương thích. Dùng `ak plan ... --help` thật trước khi gọi.

Tôn trọng chính sách commit plan của repo. Helper luôn bảo vệ checkpoint, lock
và file tạm của chính nó bằng exclude local trong Git (`git rev-parse --git-path
info/exclude`), kể cả repo commit plan. Nếu checkpoint/lock đã tracked hoặc rule
khác làm exclude không có hiệu lực thì dừng trước khi ghi; trình đường dẫn để
người làm xử lý, không tự untrack, đổi index hay sửa `.gitignore` của repo.
Kiểm tracked bao gồm alias khác hoa/thường của file và thư mục qua danh tính
filesystem; có biến thể tracked đã mất không xác minh được thì dừng an toàn.
Nếu repo không lưu tài liệu tính năng trong Git, thêm đúng thư mục plan mới
vào exclude local, không ignore toàn bộ `plans/`, không ignore hay untrack
file đã tracked, không stage `context/` hoặc checkpoint.
Plan đã tracked theo chính sách repo thì không tự đổi chính sách. Chỉ mục
`plans.db` và task runtime của AgentKit là dữ liệu có thể dựng lại, không thay file.

### Namespace và tài liệu dùng chung

`<workspace-id>` dùng `workspace_id` khi người dùng đã đặt (một segment chữ thường,
số, `-`, `_`); mặc định chạy `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/document-store.py"
workspace-key "<workspace_root>"`. Khóa mặc định phân biệt các workspace trên một
máy; máy khác muốn dùng chung phải đặt cùng `workspace_id`. Không lấy URL có
credential làm khóa hoặc ghi URL đó vào biên lai. Cùng workspace không được có
hai repo trùng tên; repo thêm ngoài workspace bị trùng tên thì chốt alias trước.

Luật và tài liệu dùng chung nằm dưới namespace `ntalab/<workspace-id>/`:

```
_workspace/rules.md
<repo>/rules.md
<repo>/GLOSSARY.md, GLOSSARY-MAP.md, contexts/, adr/
<owner>/features/<plan-id>/        bản công bố của thư mục plan, khi dùng Orrery
```

Với `orrery`, đây là folder/note trong space đã resolve bằng `orientation` và
`space_list`; không coi chuỗi mặc định `personal` là slug chắc chắn tồn tại.
Với `local`, chỉ tài liệu dùng chung ở
`${CLAUDE_PLUGIN_DATA}/ntalab/<workspace-id>/`. Mọi đường dẫn luật/ADR tương đối
bên dưới đều tính từ namespace này. Bản `context/` chỉ để đọc, ghi rõ note ID,
revision và nguồn; sửa bản đó không sửa luật gốc hay làm nó được duyệt.

Tính năng nhiều repo: mỗi worktree có một plan thực thi riêng, trỏ tới spec và
`flow.md` duy nhất ở repo điều phối. Orrery công bố gói điều phối dưới `_workspace`,
plan repo dưới `<repo>`, cùng `<plan-id>`. Không để AgentKit sửa phase của repo
khác bằng CWD sai. Trong thư mục plan điều phối, `flow.md`/spec chung có thể bind
đích `_workspace`, còn `plan.md`/phase bind đích repo: mỗi file có binding riêng
trong checkpoint v2. Đổi đích của chính file đã bind vẫn bị chặn. Checkpoint v1
được đọc tương thích, kế thừa đích cũ cho từng record và lưu v2 khi có thay đổi
checkpoint tiếp theo; baseline và pending token được giữ nguyên. Không chạy
helper bản cũ trên checkpoint v2. Đường dẫn tuyệt đối chỉ dùng lúc gọi tool; link trong tài liệu
công bố phải là link tương đối hoặc URI Orrery, không chứa đường dẫn riêng trên máy.

| File | Ai ghi | Nội dung |
|---|---|---|
| `plan.md`, phase | AgentKit khi có; không thì agent | Nguồn thực thi bằng file, không dùng spec thay kế hoạch kỹ thuật |
| `flow.md` | ntalab:flow | Biên lai: plan local, namespace, cấu hình, preset, công tắc, các cửa và revision công bố |
| `why.md` | `ntalab:why` | Kết quả bước Why |
| `spec.md`, `issues/` | `to-spec`, `to-tickets` của Matt; không có thì agent | Spec và ticket |
| `spec-check.md` | `ntalab:spec-check` | Kết quả soát spec |
| `decisions.md` | mọi bước | Sổ quyết định, chỉ ghi thêm |
| `GLOSSARY.md`, `adr/` | bước hỏi làm rõ, cửa chốt thiết kế | Thuật ngữ và ADR của repo, dùng chung cho mọi tính năng |

Tài liệu ntalab có frontmatter `type`, `repo`, `feature`, `status` khi có;
không ép schema này thay schema plan/phase của AgentKit. Ticket có dòng `Status:`
gần đầu; nhãn triage: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`.

Mẫu `flow.md`, `decisions.md` và hai mẫu luật nằm trong `templates/` cạnh file SKILL.md này. Mẫu `why.md` nằm cạnh skill `ntalab:why`.

### Luật duyệt

Luật áp cho tính năng là hợp của `_workspace/rules.md` và `<repo>/rules.md` của **mỗi repo tính năng chạm tới**. Luật riêng chỉ thêm việc hoặc siết cửa, không bỏ được việc của luật chung; hai nơi ghi khác nhau về cùng một việc thì lấy cửa chặt hơn.

Note hay file luật chưa có: dùng nội dung mẫu `templates/rules-common.md` (chung) và `templates/rules-repo.md` (riêng), nói một câu rằng đang dùng luật mẫu và gợi ý `/ntalab:setup` để tạo luật thật.

**Tạo và sửa luật** (`ntalab:setup` theo đúng quy tắc này, trong namespace workspace):

- **Tạo lần đầu**: chỉ qua `/ntalab:setup`, sau khi người dùng duyệt danh sách. Orrery: `note_create` từ mẫu, frontmatter `type: rules`, `repo: _workspace` hoặc tên repo. Local: ghi file từ mẫu. Note hay file đã có thì không ghi đè.
- **Sửa luật đã có**: agent chỉ sửa khi người làm yêu cầu. Orrery shared/org: `changeset_submit` (`op: note.update`) để người khác tác giả duyệt; space personal hoặc không có người duyệt thứ hai thì chỉ `note_update` với `base_revision` sau khi người làm xác nhận ngoại lệ. Local: sửa file đã đọc theo nội dung được duyệt. Sửa trong một tính năng thì ghi `rules-change` vào `decisions.md` (thêm `review-risk` khi ghi thẳng không qua người duyệt thứ hai); sửa qua `/ntalab:setup` thì nêu trong báo cáo cuối.

### Công bố và nhận thay đổi từ Orrery

Helper `scripts/document-store.py` trong plugin dùng Python 3 chuẩn, không đọc
credential và không tự gọi mạng. Agent dùng MCP của phiên để đọc/ghi, truyền đúng
`structuredContent` note đầy đủ, không truyền wrapper hay kết quả bị cắt do budget.
Helper chỉ áp cho tài liệu tính năng; không dùng nó để ghi luật, glossary, ADR hay context.

1. Đọc note theo ID đã ghi, hoặc space/path/name khi chưa có checkpoint. Đọc đủ
   content và revision; chỉ đánh dấu `missing` sau `not_found` ở đúng đích và đã
   kiểm quyền folder. Lỗi kết nối/quyền/timeout là `offline`, không phải note trống.
2. Chạy helper, truyền JSON note hoặc `{"status":"missing"}` / `{"status":"offline"}`
   qua file JSON private hoặc stdin (không nội suy nội dung vào shell):

   ```text
   python3 "${CLAUDE_PLUGIN_ROOT}/scripts/document-store.py" sync --root "<plan-dir>" --file "plan.md" --space "<slug đã resolve>" --prefix "ntalab/<workspace-id>/<owner>/features/<plan-id>" --remote "<snapshot.json>"
   ```

3. Helper so với cặp baseline local/remote đã xác nhận: chỉ local đổi thì đề
   xuất `push`; chỉ remote đổi thì `pull`; cả hai khác nhau thì `conflict`.
   Chưa có baseline mà hai bản khác nhau cũng là conflict. Note đã bind bị mất,
   đổi ID hoặc revision lùi đều dừng; không tạo lại hay xóa bên còn lại.
4. `pull` nhận đúng snapshot vào file khi local chưa đổi, `adopt` chỉ ghi
   checkpoint. Dừng writer/editor của file đó trong lúc pull; lock chỉ điều
   phối các lần chạy helper, không khóa được editor hay AgentKit.
5. `create`/`push` ghi pending token trước, rồi trả `request` với tool và args.
   Kiểm nội dung sắp công bố (bí mật, dữ liệu cá nhân, đường dẫn riêng), gọi
   đúng MCP đó; update luôn có `base_revision`. Chỉ sau response thành công
   của chính request ấy mới chạy `ack --root ... --file ... --token ...
   --remote <response.json>`. Ack không sửa file local; sửa trong khi chờ
   response vẫn còn nguyên và là thay đổi chưa công bố của lần sau.
6. Conflict từ MCP: giữ checkpoint/pending, đọc lại và đối chiếu. Request
   timeout hay mất response có thể đã ghi thành công: không tự gửi lại, không
   ack bằng một note mới đọc tùy ý. Chỉ `cancel --root ... --file ... --token ...`
   sau khi xác minh kết quả để đối chiếu lại; cancel không hoàn tác write remote.
   Lock tồn tại sau crash: kiểm chủ sở hữu trước khi gỡ, không tự phá lock.
   Khi conflict nội dung: lưu hai bản trước khi sửa, trình bản gộp để người làm
   duyệt. Ghi bản gộp vào file local rồi chạy `rebase --root ... --file ...
   --remote <latest-note.json>` để chấp nhận revision đã đối chiếu làm nền mới;
   không công bố ngay. Chạy lại sync để tạo CAS request. Decision log gộp phải
   giữ toàn bộ remote làm prefix, nối quyết định local bằng mã mới/supersede.
   Rebase không bỏ pending và không đổi ID/đích của note đã bind.
7. Đồng bộ từng file là các thao tác riêng, không có transaction cho cả plan.
   Chỉ mở cửa duyệt khi đã công bố đủ danh mục file + note ID + revision của
   đúng gói; lỗi một file giữ cửa mở. Không coi `ack` là duyệt. Ghi biên lai
   công bố vào `flow.md` sau cùng; sửa biên lai sẽ cần lần công bố tiếp theo,
   không đưa hash của chính `flow.md` vào chính nó.

`decisions.md` chỉ append. Hai nhánh cùng có `D-001` nhưng nội dung khác phải
được đối chiếu, không gộp theo mã rồi bỏ một bên. Muốn thay quyết định dùng
`supersede`. Shared/org dùng `changeset_submit` cho glossary/ADR và sửa luật,
ghi id/version changeset, không coi `open` là đã áp dụng.
Agent không bao giờ tự duyệt changeset.
Space personal không hỗ trợ changeset: ghi thẳng chỉ theo quy tắc ngoại lệ đã
được người làm xác nhận, kèm `review-risk`.

Mất Orrery vẫn làm tiếp bằng file và ghi trạng thái chưa công bố; không xóa
file sau sync. Cửa yêu cầu revision công bố chưa đủ bằng chứng thì chưa qua.
Local-only ghi bằng chứng nội dung local. Duyệt gắn với đúng tập tài liệu đã
trình: nội dung thay đổi mở lại cửa liên quan; code đổi mở lại kiểm/review bị
ảnh hưởng. Không dùng ngày duyệt hay status completed thay bằng chứng này.

### Tiếp tục, migration và bàn giao

- Bắt đầu/resume bằng đường dẫn plan tuyệt đối; đọc file và checkpoint trước
  chỉ mục runtime. `ak plan use` pin plan theo worktree; reindex theo help thật
  khi cần. Với `ak-handoff`, dùng `--output <plan-dir>/handoffs/<name>.md` trong
  worktree và yêu cầu file giữ nguyên schema handoff. Không công bố handoff thô.
- Máy mới: chọn đúng workspace_id/space/plan-id; nhận note đầy đủ thành file,
  dựng checkpoint, kiểm plan và source hiện tại rồi mới hydrate task. Không có
  snapshot đầy đủ thì không coi kết quả search bị cắt là toàn bộ plan.
- Bản cũ dưới `${CLAUDE_PLUGIN_DATA}/<repo>/features/<slug>/` hoặc note không
  namespace: liệt kê nguồn/đích và chủ sở hữu, xác nhận mapping trước khi chép.
  Không đoán theo tên repo hay append D-### tự động, không ghi đè file đích đã
  khác, không xóa/move nguồn. Giữ link legacy và trạng thái migration trong
  `flow.md`. Đổi backend/space/workspace_id cũng là migration, không rebind
  checkpoint của gói đang làm. Backup trước khi có bước di chuyển/xóa được duyệt.

### Từ repo về nơi lưu

`domain-modeling` của Matt (qua `grill-with-docs`) có thể ghi `GLOSSARY.md` và
`docs/adr/` vào repo. So với nguồn dùng chung trong namespace; đề xuất thay đổi
theo đúng cửa của nguồn đó. File repo đã tracked hay do người khác sở hữu không
tự xóa. Không coi bản mới tạo trong repo là luật/ADR đã được duyệt.

## Bước và công cụ

| Bước | Mặc định (luôn có) | Có bộ đồng hành thì dùng |
|---|---|---|
| Chọn path và độ sâu | agent tự chọn theo preset | `coding-router` của finolabs (agent load) |
| Hỏi làm rõ (`unclear`) | agent phỏng vấn theo vòng bằng công cụ hỏi của phiên, mỗi câu có phương án đề xuất; chốt thuật ngữ vào `GLOSSARY.md` | `/mattpocock-skills:grill-with-docs` |
| Spec (`multi`) | agent viết `spec.md` (mục tiêu, phạm vi, ngoài phạm vi, luật nghiệp vụ, tiêu chí nghiệm thu đo được) và `issues/` nếu người làm muốn tách ticket | `/mattpocock-skills:to-spec`, `/mattpocock-skills:to-tickets` |
| Thiết kế (`cross`) | agent đọc code liên quan, viết thiết kế (module chạm tới, hợp đồng, dữ liệu, phương án đã loại) rồi dừng ở cửa; gợi ý người làm bật plan mode (Shift+Tab) nếu muốn duyệt kế hoạch trước khi agent đọc sâu | `/pstack:architect` |
| Phản biện (`contest`) | agent tự phản biện thiết kế: liệt kê cách nó hỏng, mỗi cách một cách kiểm chạy lại được | `/pstack:interrogate` |
| Máy trạng thái (`state`) | agent lập bảng trạng thái × sự kiện, liệt kê chuyển trạng thái thiếu và đường lỗi | `/pstack:statechart` (cần `mise`) |
| Điểm khôi phục | cô lập bằng nhánh/worktree trong mỗi repo; giữ thay đổi chưa commit của người dùng. Nhánh/worktree không phải snapshot working tree hay backup dữ liệu | `/finolabs-vibecode:restore-point create` (snapshot working tree, không thay backup database) |
| Code | agent code từng đơn vị kiểm được, mỗi đơn vị một MR | `/pstack:poteto-mode` |
| Phạm vi ảnh hưởng | agent tìm mọi nơi gọi tới code đã đổi và ghi rủi ro | `/pstack:blast-radius` |
| Kiểm | chạy test, lint, type check của repo; đọc output thật, gán PASS, FAIL hoặc PENDING có biên lai | `checks` của finolabs (agent load) |
| Review | skill `code-review` có sẵn của Claude Code; không gọi được thì in `/code-review` cho người làm | `review-gate` của finolabs (agent load) |
| Security (`sec`) | skill `security-review` có sẵn của Claude Code; không gọi được thì in `/security-review` | `security-review-gate` của finolabs |
| Cửa merge | người làm tự đối chiếu gói kiểm và review rồi merge | `merge_check.py` của `review-gate` (chỉ pull request GitHub, vì gọi `gh`) |

Lệnh của bộ đồng hành chạy trên repo đang mở của phiên. Với repo khác, in `/cd <đường dẫn repo>` trước lệnh, và nhắc `/cd` về lại sau.

Khi in lệnh `to-spec`, `to-tickets` hay `grill-with-docs`, truyền đường dẫn local
tuyệt đối của thư mục plan; ghi spec vào `spec.md`, ticket vào `issues/` cùng
thư mục. Không đưa URI Orrery vào tham số đòi file. Nếu có `ak-plan`/`ak-cook`,
truyền plan đó và các quyết định đã chốt, giữ cửa ntalab; không tạo một plan khác,
không phỏng vấn lại và không tự merge. Sau khi AgentKit cập nhật file thì mới
công bố theo checkpoint. Không tự sửa cài đặt AgentKit toàn cục.

## Giai đoạn 0: Điều phối

1. **Cấu hình và bộ đồng hành**: đọc bảng "Cấu hình"; ghi bộ đồng hành và skill AgentKit cụ thể có mặt. Với `orrery`, dùng `orientation`/`space_list` để resolve space và quyền, không dùng lỗi kết nối làm bằng chứng note chưa có.
2. **Chọn path**: có finolabs và chưa có biên lai của `coding-router` cho tính năng này thì load `coding-router`. Path luôn là luồng này.
3. **Repo chạm tới**: theo mục "Workspace". Chạm hơn một repo thì bật `repo`.
4. **Luật**: đọc theo mục "Luật duyệt".
5. **Preset và công tắc**: bắt đầu từ preset, rồi chỉnh từng công tắc theo tính năng thật.

   | Công tắc | Bật khi | Bật bước | S | M | L |
   |---|---|---|---|---|---|
   | `why` | tính năng mới tốn công, cần sếp hoặc nghiệp vụ duyệt, có AI, chạm dữ liệu nhạy cảm | giai đoạn 1 và 5 | | | ✓ |
   | `unclear` | yêu cầu còn mơ hồ, luật nghiệp vụ hoặc thuật ngữ mới | hỏi làm rõ | | ✓ | ✓ |
   | `multi` | làm qua nhiều phiên, nhiều người hoặc nhiều MR | spec, `spec-check` | | | ✓ |
   | `cross` | code vượt biên hàm, chạm nhiều module hoặc hợp đồng | thiết kế | | ✓ | ✓ |
   | `contest` | thiết kế có tranh cãi hoặc khó đảo ngược (schema, migration) | phản biện | | | ✓ |
   | `state` | có máy trạng thái | máy trạng thái | | | ✓ |
   | `sec` | đụng tiền, quyền, dữ liệu cá nhân | security | | | |
   | `repo` | chạm nhiều repo | điểm khôi phục mỗi repo, thứ tự merge | | | ✓ |

   Hỏi những công tắc chưa rõ từ mô tả, tối đa 4 câu trong một lần hỏi. Đọc code liên quan nếu cần để trả lời thay vì hỏi.
6. **Khóa theo luật**: tính năng chạm một việc trong luật thì cửa duyệt việc đó yêu cầu không được tắt, và bật `sec` nếu việc đó cần security review. Cửa chỉ chạy khi giai đoạn chứa nó chạy, nên bật công tắc của cửa đó, kể cả khi preset tắt:

   | Cửa bắt buộc | Bật công tắc |
   |---|---|
   | chốt có làm | `why` |
   | duyệt spec | `multi` |
   | chốt thiết kế | `cross` |

   Ghi rõ việc nào bị chạm, đến từ luật chung hay luật riêng của repo nào, và công tắc nào bị khóa bật.
7. **Plan và biên lai**: resume plan đã chỉ định hoặc tạo thư mục plan local
   theo mục "Nơi lưu tài liệu". Đọc mọi file scaffold trước khi sửa. Tạo plan
   ngắn và phase nếu chưa có, ghi `flow.md` từ mẫu bên cạnh. Ghi workspace_id,
   repo điều phối, đường dẫn local, namespace Orrery, mapping từng repo và trạng
   thái đồng bộ. Nếu đụng nguồn legacy thì làm migration trước, không ghi đè.
8. **Kế hoạch**: trình chuỗi bước sẽ chạy theo công tắc đã bật, ghi rõ bước nào dùng bộ đồng hành, bước nào dùng mặc định. Chờ người làm đồng ý (xác nhận nhanh, không phải cửa).

Preset small chỉ bỏ giai đoạn 1, 2, 3 khi công tắc cuối cùng của chúng đều tắt;
công tắc bị luật khóa bật vẫn chạy. Plan thực thi ngắn luôn có.

## Giai đoạn 1: Có nên làm không (khi bật `why`)

1. Load skill `ntalab:why`. Nó phỏng vấn, phản biện và ghi `why.md`.
2. **Cửa: chốt có làm.** Trình tóm tắt `why.md` và hỏi làm hay không.
3. Chọn không làm, hoặc phương án được chọn là sửa quy trình hay không làm gì: ghi quyết định vào `decisions.md`, cập nhật `flow.md`, dừng luồng.
4. Áp các gợi ý công tắc trong `why.md` vào `flow.md` nếu người làm đồng ý.

## Giai đoạn 2: Hiểu yêu cầu (khi bật `unclear` hoặc `multi`)

1. Khi bật `unclear`: chạy bước hỏi làm rõ. Có `why.md` thì chỉ hỏi phần `why.md` chưa chốt.
2. Khi bật `multi`: chạy bước spec. Ghi đường dẫn spec vào `flow.md`.
3. Khi bật `unclear` mà không bật `multi`: ghi các quyết định đã chốt vào `decisions.md` thay cho spec.
4. Khi đã có spec: load `ntalab:spec-check`. Có phát hiện mức nghiêm trọng hoặc cao thì quay lại hỏi làm rõ hoặc spec với đúng các câu hỏi `spec-check` nêu.
5. **Cửa: duyệt spec.** Có spec thì trình spec cùng kết quả `spec-check`. Không có spec thì trình các quyết định vừa ghi.

## Giai đoạn 3: Thiết kế (khi bật `cross`, `contest` hoặc `state`)

1. Khi bật `cross` hoặc `contest`: chạy bước thiết kế. Với pstack, in
   `/pstack:architect with checkpoint. stop and show me before implementing.`
   kèm `Plan: <đường dẫn plan.md tuyệt đối>`, và `Spec: <đường dẫn>` khi có;
   không có thì trỏ `decisions.md`. Mở đầu checkpoint bằng mục tiêu tính năng.
2. Khi bật `contest`: chạy bước phản biện trên thiết kế vừa ra. Chỉ giữ finding kiểm lại được.
3. Khi bật `state`: chạy bước máy trạng thái **trước khi viết code**. Đường lỗi tìm ra thì sửa thiết kế ngay ở giai đoạn này.
4. **Cửa: chốt thiết kế.** Gộp thiết kế, phản biện và kết quả máy trạng thái thành một lần duyệt. Ghi quyết định thiết kế vào `decisions.md`.
5. **ADR**: với mỗi quyết định khó đảo ngược, sẽ gây thắc mắc nếu không ghi lý do, và là lựa chọn thật giữa các phương án, ghi một ADR vào `<repo>/adr/` ở nơi lưu (bối cảnh, quyết định, phương án đã loại, hệ quả; có Matt thì theo `ADR-FORMAT.md` của `domain-modeling`). Lấy số tiếp theo sau số lớn nhất đã có. Tính năng nhiều repo ghi ADR vào repo cung cấp hợp đồng. Mục `design` trong `decisions.md` trỏ tới ADR.

## Trước khi code

Chạy bước điểm khôi phục cho repo đang mở, hoặc cho từng repo khi bật `repo`.

## Giai đoạn 4: Lặp cho từng MR

Chia việc thành các đơn vị kiểm được; mỗi đơn vị một MR. Với mỗi đơn vị, đi hết các bước dưới rồi mới sang đơn vị tiếp theo.

1. **Code**. Truyền plan local tuyệt đối và spec khi có. Với pstack: đã qua
   giai đoạn 3 thì `/pstack:poteto-mode <mục tiêu>. Cách kiểm: <…>. Một MR mỗi
   đơn vị kiểm được. Dùng thiết kế đã chốt, bắt đầu từ throughput checkpoint.`;
   chưa qua giai đoạn 3 thì bỏ câu cuối. Với AgentKit, chỉ giao đơn vị MR đang
   làm, cập nhật đúng phase local; kết quả kiểm đã khớp revision thì tái sử dụng,
   không chạy lại cả chuỗi chỉ vì đổi skill.
2. **Phạm vi ảnh hưởng** trên MR. Khi bật `state`: phát lại đường lỗi của bước máy trạng thái trên code thật.
3. **Kiểm**.
4. **Review**; khi bật `sec` thêm **security**. Tối đa 2 vòng sửa. Hết 2 vòng mà vẫn còn lỗi chặn: dừng và hỏi người làm chọn quay lại giai đoạn 3, hoặc chấp nhận rủi ro. Chấp nhận thì ghi `review-risk` vào `decisions.md` kèm lý do.
5. **Cửa merge**: với finolabs, `merge_check.py` chỉ chạy với pull request trên GitHub. Repo trên GitLab hay forge khác thì nói rõ MR này không có cửa cứng.
6. **Cửa: duyệt và merge.** Trình gói: kết quả kiểm, review, phạm vi ảnh hưởng và rủi ro đã chấp nhận. Người làm tự merge. Khi bật `repo`, merge repo cung cấp hợp đồng trước, repo dùng hợp đồng sau.
7. Cập nhật `flow.md` (MR nào đã merge), sang đơn vị tiếp theo.

Trong mô tả mỗi MR, dán tóm tắt biên lai: preset, công tắc đã bật, nơi lưu `flow.md`.

## Giai đoạn 5: Sau ra mắt (khi bật `why`)

1. Lấy ngày đọc chỉ số từ `why.md` (thời hạn của mục tiêu, hoặc mốc kiểm của ngưỡng dừng). Nhắc người làm đặt lịch nhắc nếu cần.
2. Đến hạn: đọc chỉ số, so với mục tiêu, chỉ số không được xấu đi và ngưỡng dừng.
3. Ghi `launch-review` vào `decisions.md`: giữ, chỉnh hay gỡ tính năng, kèm số liệu và nguồn.

## Hoàn thành khi

- Mọi MR của tính năng đã merge hoặc được ghi lý do bỏ.
- `flow.md` ghi đủ các cửa đã qua.
- Với Orrery: gói tài liệu cần duyệt đã công bố đủ revision, không còn request
  pending hoặc conflict chưa xử lý; local-only ghi rõ chưa có bản công bố.
- Khi bật `why`: đã có ngày đọc chỉ số sau ra mắt.
