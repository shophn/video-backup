# Báo cáo cài đặt và kiểm thử: Claude Code Setup, Claude-Mem, Headroom

Ngày: 2026-12-11 · Môi trường: Claude Code 2.1.345, container cloud Linux (phiên tạm thời) · Python 3.13, Node 22, Bun 1.4.4, uv 0.11.32

## 1. Tóm tắt

| Công cụ | Phiên bản | Cài đặt | Trạng thái | Kết luận |
|---|---|---|---|---|
| Claude Code Setup (Anthropic) | 1.0.1-60e6c443233d | `claude plugin install claude-code-setup@anthropic-plugin-directory` (scope user) | Bật | **PASS** |
| Claude-Mem (thedotmack) | 17.3.5 | `npx claude-mem@17.3.5 install --provider claude` (không tài khoản, không cloud sync) | Bật, worker 127.0.0.1:37700 | **PASS** |
| Headroom (headroomlabs-ai) | 0.46.0 | `uv tool install --python 3.12 "headroom-ai[proxy]==0.46.0"` (môi trường riêng) | CLI và MCP chạy được, **không bật mặc định** | **PASS chức năng, không bật cho Claude Code** |

## 2. Kết quả kiểm thử thực tế

### Claude Code Setup
- Phiên Claude Code con, chỉ đọc, trong repo video-youtube: gọi đúng skill `claude-code-setup:claude-automation-recommender`, chỉ dùng Glob và Read, không sửa file nào.
- 11 lượt, 21,5 s, RAM đỉnh 205 MB, CPU 8,2%.

### Claude-Mem
| Phép thử | Kết quả |
|---|---|
| `claude-mem doctor` | Tất cả kiểm tra bắt buộc đạt |
| Cài đặt | 41 s, RAM đỉnh 965 MB (chỉ lúc cài) |
| Phiên A ghi nhớ (đọc ghi chú SEO mẫu) | 1 observation tiếng Việt. Đủ checkpoint, Post ID, URL, số liệu GSC, QA. 11,1 s, 352 MB |
| Phiên B nhớ lại (cấm mọi công cụ đọc file) | Nhớ đúng 9/9 dữ kiện: CP-2026-12-11-A, Post 4821, URL, 1.284 click, CTR 3,7%, vị trí 6,2, QA 16/16, Matrix hàng 412, việc tiếp theo. 3 lượt, 10,1 s, 370 MB |
| Lọc khóa bí mật | Anthropic key và WP application password được thay bằng `<redacted/>`. Token GitHub ngắn bị lọt ở lần đầu nên đã thêm mẫu lọc `github_token_loose` và `bearer_header`. Thử lại: cả 3 loại đều bị lọc. Đã xoá bản ghi thử còn chứa token giả. |

Cấu hình `~/.claude-mem/settings.json` (bản gốc đã sao lưu):
- `CLAUDE_MEM_TELEMETRY=false`
- `CLAUDE_MEM_REDACT_ENABLED=true`, cùng mẫu lọc riêng: `wp_application_password`, `github_token_loose`, `bearer_header`
- `CLAUDE_MEM_SKIP_BASH_PATTERNS` bỏ qua lệnh `env`, `printenv`, `.env`, `credentials`, `gh auth`, `secret`, `token`, `api_key`, `passw`
- `CLAUDE_MEM_MODE=code--vi`, `CLAUDE_MEM_CONTEXT_OBSERVATIONS=30`, Chroma tắt
- Provider `claude` (gói Claude sẵn có, không API trả phí)

Quy tắc trong `~/.claude/CLAUDE.md`: Master Matrix và checkpoint chính thức là nguồn sự thật, claude-mem chỉ để gợi nhớ.

### Headroom

**Thư viện (offline), cùng bộ dữ liệu audit SEO 56.379 token (400 trang crawl, 600 dòng log, điều khoản, bảng giá), 17 dữ kiện quan trọng:**

| Chế độ | Token sau nén | Tiết kiệm | Giữ đủ dữ kiện |
|---|---|---|---|
| Mặc định | 22.034 | 60,9% | **12/17**. Mất toàn bộ đoạn điều khoản (Điều 4.2, cọc 3.000.000 VNĐ, hoàn tiền 7 ngày, hotline, MST): bị thay bằng mã tham chiếu CCR |
| `mode="agent"` (lossless) | 56.379 | 0% | 17/17 |

**Proxy với Claude Code thật, cùng một tác vụ audit, cùng model claude-opus-5-5:**

| Chỉ số | Kết quả |
|---|---|
| Token đầu vào qua proxy (18 request) | 350.900 → 346.570, **tiết kiệm 1,23%** |
| Độ chính xác câu trả lời | 17/17 ở cả 3 lần đi thẳng và 3 lần qua Headroom |
| Thời gian (lần 2 và 3) | Đi thẳng 22,7 s và 25,7 s · Qua Headroom 18,9 s và 25,0 s |
| RAM của tiến trình proxy | khoảng 910 MB |
| MCP `headroom_compress`, `headroom_retrieve`, `headroom_stats` | Chạy được, lấy lại đúng bản gốc |

**Vì sao không bật mặc định:** Claude Code đã tự cắt output lớn và dùng prompt cache, nên Headroom chỉ bớt được khoảng 1–2% token. Đổi lại phải tốn thêm khoảng 0,9 GB RAM. Chế độ nén mạnh lại có thể giấu nội dung pháp lý. Theo yêu cầu "ưu tiên bảo toàn dữ liệu", mình giữ Headroom ở dạng công cụ dùng khi cần, không chuyển toàn bộ lưu lượng qua nó.

## 3. Xung đột đã kiểm tra
- Plugin sau cài: claude-code-setup, claude-mem, cùng các plugin built-in và đồng bộ tài khoản (lemo-opuscar, ponytail). Không xung đột.
- Hook của claude-mem: Setup, SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, PostToolUseFailure, Stop, SubagentStop, SessionEnd. Không có hook nào khác bị ghi đè.
- MCP `plugin:claude-mem:mcp-search` kết nối được. Headroom không đăng ký MCP vĩnh viễn.
- Auto-memory gốc của Claude Code vẫn giữ nguyên.

## 4. Hướng dẫn dùng
- Gợi ý tự động hoá cho một repo: trong Claude Code gõ "recommend automations for this project", hoặc gọi skill `claude-code-setup:claude-automation-recommender`.
- Tra lại công việc cũ: hỏi "phiên trước làm gì ở dự án X?". Claude sẽ dùng `mcp-search` (search, timeline, get_observations). Xem web UI tại http://127.0.0.1:37700.
- Nén một log hoặc file crawl rất lớn, không mất dữ liệu:
  ```python
  from headroom import compress, CompressConfig
  compress(messages, config=CompressConfig(mode="agent"))
  ```
- Chạy thử Headroom proxy cho một phiên (tắt telemetry):
  ```bash
  HEADROOM_BEACON=off HEADROOM_TELEMETRY=off DO_NOT_TRACK=1 headroom wrap claude
  ```

## 5. Rollback
```bash
claude plugin uninstall claude-code-setup@anthropic-plugin-directory
```
```bash
npx -y claude-mem@17.3.5 uninstall
```
```bash
rm -rf ~/.claude-mem ~/.claude/plugins/marketplaces/thedotmack
```
```bash
uv tool uninstall headroom-ai
```
Bản sao lưu cấu hình trước khi cài: `scratchpad/backup-*/claude-config.tgz` và `claude-mem-settings.orig.json`.

## 6. Việc vượt quyền, phát sinh chi phí hoặc có rủi ro bảo mật
1. **Repo `shophn/video-backup` đang PUBLIC.** Repo này chứa bản sao lưu toàn bộ mã nguồn video-youtube và video test. Quét 194 commit không thấy khóa bí mật, nhưng mã nguồn vẫn ai cũng xem được. Nên chuyển repo sang Private trong Settings → General → Danger Zone.
2. **Cài đặt không bền:** container cloud bị xoá khi phiên kết thúc, cả 3 công cụ sẽ mất. Muốn giữ lại thì cần một trong hai cách: thêm setup script vào môi trường cloud (cần bạn duyệt), hoặc cài trên máy Mac của bạn.
3. **claude-mem dùng hạn mức gói Claude:** mỗi lần dùng công cụ, nó gọi model haiku để tóm tắt. Không tốn API trả phí nhưng có tốn quota.
4. **claude-mem cloud sync (cmem.ai) đang TẮT.** Bật lên là lưu dữ liệu ở bên thứ ba, có trả phí hoặc dùng thử.
5. **Headroom proxy** viết lại mọi request gửi tới Anthropic, và beacon thống kê ẩn danh mặc định BẬT. Khi dùng phải đặt `HEADROOM_BEACON=off`.
