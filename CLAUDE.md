# CLAUDE.md

@AGENTS.md

## Riêng cho Claude Code

- Skill phim đã có sẵn trong `~/.claude/skills/` nhờ hook SessionStart. Nếu thiếu, chạy `bash .claude/hooks/session-start.sh` với `CLAUDE_CODE_REMOTE=true` trong repo `shophn/video-backup`.
- Engine và model chưa có thì chạy `scripts/install.sh` của skill đó. Đừng hỏi người dùng.
- Việc dài (render, tạo ảnh, nhạc) chạy nền và báo tiến độ ngắn gọn, không ngồi chờ im lặng.
- Trước khi kết thúc phiên: cập nhật checkpoint và Matrix, quét secret, commit và push lên nhánh làm việc.
