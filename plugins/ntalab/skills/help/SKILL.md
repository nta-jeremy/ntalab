---
name: help
description: "Trả lời câu hỏi về luồng ntalab: giai đoạn, lệnh tiếp theo, plan local cho AgentKit, bản công bố Orrery và luật duyệt. Khi câu hỏi chỉ thuộc một bộ đồng hành, trỏ sang trợ giúp của bộ đó. Chỉ đọc. Dùng khi gõ /ntalab:help."
---

# ntalab:help: hỏi về luồng

Trả lời câu hỏi của người làm về luồng làm tính năng, bằng lời thường, và kết thúc bằng đúng lệnh cần gõ tiếp. Skill này **chỉ đọc**: không ghi file, không ghi note, không chạy skill khác thay người làm.

Nói với người làm bằng ngôn ngữ họ đang dùng. Giữ nguyên tên lệnh, tên plugin, đường dẫn.

## Nguồn sự thật

Trả lời từ các file này, không từ trí nhớ. Hai nguồn nói khác nhau thì nói ra cả hai.

1. `skills/flow/SKILL.md` của plugin này: giai đoạn, cửa, preset, công tắc, nơi lưu tài liệu.
2. Luật duyệt áp cho repo đang mở: `_workspace/rules.md` và `<repo>/rules.md` ở nơi lưu (mục "Luật duyệt" của `ntalab:flow`).
3. README của plugin: https://github.com/nta-jeremy/ntalab.

## 1. Xác định người làm đang ở đâu

Chỉ làm khi câu hỏi gắn với một tính năng cụ thể ("tôi làm tiếp gì", "tính năng X tới đâu rồi").

- Resolve plan từ đường dẫn người dùng đưa hoặc current-plan pointer/`ak plan resolve` nếu có; đọc `flow.md` cạnh `plan.md` trong worktree. File là trạng thái thực thi, chỉ mục task không thay file.
- Chưa có local và dùng Orrery: tìm trong namespace `ntalab/<workspace-id>/<owner>/features/` của đúng space; search chỉ là danh mục, phải đọc đủ note trước khi đề xuất nhận về. Trùng tên hoặc thiếu mapping thì hỏi, không chọn ngầm.
- Đọc preset, công tắc đã bật, các cửa đã qua, MR đã merge, và id changeset còn chờ duyệt.
- Đọc pending/conflict trong checkpoint; suy ra bước tiếp theo. Ghi rõ nguồn là file local hay note ID/revision; không bịa revision cho file local.

Không tìm thấy ở nguồn đã kiểm thì nói chưa tìm thấy, không kết luận chưa bắt
đầu nếu Orrery đang lỗi hay kết quả bị cắt. Nguồn legacy cần migration theo flow.

## 2. Chọn câu trả lời

| Người làm muốn | Trả lời bằng lệnh |
|---|---|
| Bắt đầu một tính năng | `/ntalab:flow <small\|medium\|large> <mô tả>` |
| Kiểm cấu hình, Orrery, tạo luật duyệt, xem bộ đồng hành nào có mặt | `/ntalab:setup` |
| Đổi thư mục workspace, nơi lưu tài liệu, space Orrery | `/config`, mục của plugin `ntalab` |
| Biết tính năng có đáng làm không | `/ntalab:why`, hoặc bật `why` trong `ntalab:flow` |
| Soát một spec đã có | `/ntalab:spec-check` |
| Chọn preset | bảng công tắc ở giai đoạn 0 của `ntalab:flow` |
| Làm tiếp tính năng đang dở | lệnh của bước tiếp theo theo mục 1 |

Câu hỏi về một bước cụ thể trong luồng thì trả lời theo `ntalab:flow` trước, kể cả khi bước đó dùng skill của bộ khác. Ví dụ: "khi nào chạy `/pstack:statechart`" trả lời theo công tắc `state`. Bộ đồng hành chưa cài thì trả lời theo cột "Mặc định" của bảng "Bước và công cụ".

## 3. Trỏ sang trợ giúp của từng bộ

Chỉ trỏ khi bộ đó đã cài, và câu hỏi nằm trong bộ đó mà không đổi luồng (cách skill đó chạy, tham số, lỗi của nó):

| Câu hỏi về | Lệnh |
|---|---|
| Kiểm, review, cửa merge, restore-point, setup (finolabs) | `/finolabs-vibecode:help <câu hỏi>` |
| Thiết kế, code, poteto-mode, statechart (pstack) | `/pstack:poteto-help <câu hỏi>` |
| Grill, spec, ticket, ADR, thuật ngữ (Matt) | `/mattpocock-skills:ask-matt <câu hỏi>` |

Khi trỏ, nhắc một câu: trợ giúp của bộ đó không biết luồng này; gợi ý nào trái với "Không dùng" ở dưới thì bỏ qua và quay lại `/ntalab:help`.

## Không dùng

Luồng này không dùng các lệnh dưới. Người làm hỏi tới thì nói lý do và đưa lệnh thay thế.

- `/mattpocock-skills:implement` và `none.md implement` của finolabs: phần code đi qua bước code ở giai đoạn 4.
- `/pstack:how` chạy riêng trước `architect`: Phase A của `/pstack:architect` đã chạy `how`.
- Agent merge thay người làm, hoặc agent tự duyệt changeset của Orrery: người làm tự merge, người khác tác giả duyệt changeset.
- Tắt cửa duyệt mà luật duyệt bắt buộc.

## Đầu ra

- Một đến ba câu trả lời đúng câu hỏi, có nguồn (file hoặc note kèm revision).
- Một khối lệnh để gõ tiếp, đủ tiền tố plugin. Lệnh chạy ở repo khác thì thêm `/cd <đường dẫn repo>` trước.
- Câu hỏi có nhiều cách hiểu thì hỏi lại một câu, phương án đề xuất đứng đầu, thay vì đoán.
