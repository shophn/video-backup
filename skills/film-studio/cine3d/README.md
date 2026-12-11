# Phim 3D Trạng Quỳnh ngắn (cine3d)

Workflow `.github/workflows/film-3d.yml` làm một cảnh 3D 8–40 giây từ một yêu cầu `films/3d/requests/*.json`
(`{"brief": "...", "seconds": 15, "style": "stylized"}`) hoặc chạy tay trong tab Actions.

| File | Việc |
|---|---|
| `plan3d.py` | Claude API viết kịch bản (một lần gọi, JSON: người nói, lời, nét mặt, động tác), ghi chi phí vào `usage.json` |
| `prep3d.py` | Giọng từng vai (VieNeu: dẫn chuyện Thiện Minh, chúa Thiền Tâm Đức, Quỳnh Hải Đăng) → thời điểm câu, khẩu hình 24 fps, shot đúng khung, phụ đề, cue tiếng động |
| `index.html`, `scene.js` | Cảnh 3D dựng bằng kit `cine3d/opus3d` (repo thuexemayhanoi/video-youtube, ghim commit): trang sách mở đầu lật sang gian nhà Trạng, chúa ngồi sập ăn cơm, Quỳnh đứng hầu; 5 góc máy |
| `render3d.sh` | Render từng shot bằng Lemo-Opuscar (`core/render/video.mjs`), SwiftShader trên CPU |
| `mix3d.py` | Lời thoại + nhạc ACE-Step (giảm 10 dB khi có lời) + tiếng động tổng hợp (lật sách, bát, đũa, áo, sập, chiêng) + không khí phòng |
| `finish3d.sh` | Ghép shot, master −14 LUFS / −1,5 dBTP, tag BT.709, bản ≤ 7 MB, poster, QA (`qa.json`) |

Kịch bản, giọng và phim chỉ nằm trong artifact của lần chạy (giữ 3 ngày), không commit vào repo công khai.
Ghi công: three.js (MIT), Lemo-Opuscar (code MIT), kit cine3d/opus3d (tài sản CC0 Poly Haven, font OFL),
VieNeu-TTS v3 Turbo (Apache-2.0), ACE-Step 1.5 qua acestep.cpp (MIT). Tiếng động tạo bằng code, không dùng mẫu thu âm.
