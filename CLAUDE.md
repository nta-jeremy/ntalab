# ntalab: mã nguồn plugin

Repo này là marketplace và mã nguồn của plugin `ntalab` (luồng làm tính năng cho Claude Code). Người dùng cài thẳng từ GitHub; repo này không phải nơi chứa cấu hình hay tài liệu của dự án nào.

- `plugins/ntalab/`: plugin. `skills/` gồm `flow`, `why`, `spec-check`, `setup`, `help`; mẫu file nằm trong `templates/` của từng skill.
- `plugins/ntalab/.claude-plugin/plugin.json`: manifest, có `userConfig` (`workspace_root`, `docs_backend`, `orrery_space`, `workspace_id`). Đổi gì trong plugin thì tăng `version`, để máy cài từ GitHub nhận bản mới.
- `.claude-plugin/marketplace.json`: marketplace trỏ tới `plugins/ntalab`. Mô tả plugin ở đây phải giống `plugin.json`.
- `UPSTREAM.md`: ba bộ đồng hành tuỳ chọn (finolabs-vibecode, pstack, mattpocock-skills) và phần tham khảo từ vibebiz.
- Plan và tài liệu tính năng là file thật trong worktree; Orrery là bản công bố revision, không phải bản làm việc thứ hai. Luật/glossary/ADR dùng namespace workspace, nằm ngoài repo trừ snapshot chỉ đọc. Xem `docs/document-storage.md` và mục "Nơi lưu tài liệu" trong flow.
- Helper đồng bộ nằm trong plugin tại `plugins/ntalab/scripts/document-store.py`, không phụ thuộc script ngoài gói. Chỉ đề xuất MCP request, không đọc credential hay tự gọi mạng. Test bằng `.venv/bin/python -m pytest tests -q`; không biến test mô hình thành tuyên bố đã thử Orrery thật.

Khi sửa plugin:

- Thử bằng `claude --plugin-dir plugins/ntalab`, và `claude plugin validate plugins/ntalab` trước khi commit.
- Ghi thay đổi vào mục `[Unreleased]` của `CHANGELOG.md`.
- Repo public: không đưa tên repo, URL hay dữ liệu nội bộ vào ví dụ.
