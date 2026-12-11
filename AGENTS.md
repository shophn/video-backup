# AGENTS.md: quy tắc chung cho mọi agent sản xuất phim (Claude Code, Codex, agent khác)

## Nguồn sự thật

- `MASTER_MATRIX.xlsx`: công cụ, quyết định, trạng thái, benchmark. Sửa dữ liệu trong `studio/matrix_data.py` rồi chạy
  `bash studio/build.sh`, không sửa tay file xlsx.
- `checkpoints/`: tiến độ chính thức của từng việc, từng phim, từng tập (`skills/film-studio/scripts/checkpoint.py`).
- Bộ nhớ (claude-mem, ghi chú phiên) chỉ để gợi nhớ. Trước khi làm, đối chiếu với Matrix và checkpoint; nếu lệch thì Matrix và checkpoint thắng.
- `SKILLS_REGISTRY.md`: skill nào dùng cho việc gì.

## Repo này đang công khai

`shophn/video-backup` là repo public. Chỉ commit tài liệu, script, checkpoint và file mẫu nhỏ. Không commit key, token,
dữ liệu khách hàng, số liệu kinh doanh hay file media lớn. Khi có repo riêng tư cho xưởng phim, chuyển Matrix và
checkpoint sang đó.

## Người dùng làm việc trên điện thoại

- Tự chạy mọi lệnh cài đặt, render, QA. Không bảo người dùng gõ lệnh.
- Chỉ hỏi khi việc vượt quyền, phát sinh chi phí hoặc có rủi ro bảo mật. Gom các câu hỏi đó vào cuối báo cáo.
- Báo cáo bằng tiếng Việt, ngắn, có số liệu thật và đường dẫn file.

## Bắt buộc

1. Chỉ dùng công cụ, model, giọng, nhạc, font có quyền thương mại cho YouTube. Không dùng API trả phí, không tạo chi phí khi chưa được duyệt.
   Ngoại lệ chủ repo đã duyệt (2026-12-11): Claude API (secret `ANTHROPIC_API_KEY`) viết kịch bản trong workflow
   `.github/workflows/film-api.yml`, một lần gọi mỗi phim, chi phí ghi trong `usage.json` của từng phim.
   Chủ repo duyệt thêm trong chat ngày 2026-12-11 ("bạn cứ dùng API", chỉ Claude API, không API hay AI khác):
   Claude API viết kịch bản cho `.github/workflows/film-3d.yml` và `.github/workflows/toon-api.yml`
   (toon-api: một lần viết, tối đa một lần sửa lỗi, tối đa một lần chỉnh độ dài; chi phí ghi ở step summary;
   kết quả để công khai theo ý chủ repo).
   Chủ repo yêu cầu trong chat ngày 2026-12-11 ("Nhớ dùng APi claude thôi nhé", AUTOPILOT – SẢN XUẤT 60 PHIM SHORTS 3D):
   Claude API viết kịch bản trong `.github/workflows/shorts-3d.yml` (mỗi phim một lần viết, tối đa một lần sửa độ dài;
   chi phí ghi trong `usage.json` và step summary của từng phim).
2. Không ghi mật khẩu, API key, token hay thông tin đăng nhập vào file, checkpoint, commit hoặc bộ nhớ. Key chỉ nằm trong secret của môi trường.
3. Không sửa file của Lemo-Opuscar; mở rộng qua điểm nối của nó (công cụ tạo ảnh khác, `lines.json` giọng đọc). Không phá 99 style hiện có.
4. Sao lưu trước khi sửa (skill, cấu hình). Không ghi đè dữ liệu cũ: phiên bản mới đặt tên mới, bản cũ chuyển vào thư mục backup.
5. Giữ nguyên văn URL, Post ID, số liệu, nội dung pháp lý, giá và kết quả QA. Không làm tròn.
6. Chỉ đánh PASS khi đã chạy thử thực tế; ghi bằng chứng (file, thời gian, số đo) vào Matrix.
7. Thay giọng đọc thì không render lại hình (`vieneu-tts revoice`). Không sửa nội dung phim gốc khi không được yêu cầu.
8. Headroom không bật mặc định. Chỉ dùng cho log hoặc dữ liệu crawl rất lớn, và với dữ liệu pháp lý hay kinh doanh thì dùng `mode="agent"` (lossless).

## Quy trình phim (tóm tắt, chi tiết trong skill `film-studio`)

1. Bible của series (một lần): nhân vật kèm character sheet và seed, giọng từng nhân vật, palette, style, intro/outro.
2. Mỗi tập: beat sheet, danh sách cảnh 30–90 s, tạo checkpoint.
3. Giọng đọc trước (vieneu-tts, QA PASS), hình theo mốc giọng.
4. Hình từng cảnh trong hàng đợi, mỗi lúc một việc nặng (tạo ảnh: một ảnh một lúc).
5. Ghép, nhạc nền có ducking, −14 LUFS, phụ đề mềm.
6. QA gate trước khi đăng: thời lượng ±5 %, không đoạn đen hoặc đứng hình > 2 s ngoài ý muốn, QA giọng PASS, −14 ±1 LUFS, peak ≤ −1 dBFS, phụ đề khớp, chữ tiếng Việt đúng chính tả, dòng ghi công model và nhạc, đánh dấu nội dung tổng hợp khi cảnh trông như thật.
7. Cập nhật checkpoint sau mỗi cảnh; commit checkpoint, script và file nhỏ (không commit media lớn).

## Máy chạy (cloud mặc định)

4 vCPU (AVX-512 VNNI), 16 GB RAM, không GPU. Số đo thực tế ở sheet Benchmarks của Matrix. Container bị xoá khi phiên kết thúc: việc nào chưa commit, push là mất.

## Skill

Danh sách và cách chọn: `SKILLS_REGISTRY.md`. Skill nằm trong `skills/` của repo `shophn/video-backup`; hook SessionStart tự cài chúng mỗi phiên cloud. Sửa skill trong repo, không sửa bản đã cài.

Skill bên thứ ba không bật cùng lúc: hook đặt chúng vào `~/.claude/skill-library/` (không tự nạp). Chỉ đọc `SKILL.md`
của đúng skill một việc cần, theo `skills/film-studio/CATALOG.md`, để tiết kiệm context và quota. Skill mới phải qua
kiểm tra giấy phép và mã (báo cáo trong `reports/`), chạy thử thật, rồi mới ghi PASS vào Matrix.
