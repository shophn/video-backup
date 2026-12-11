# Kiểm tra 8 repo skill bổ sung cho Shorts 3D tiếng Việt (2026-12-11)

Chỉ đọc mã nguồn. Clone `--depth 1` ngày 2026-12-11, không chạy mã nào của repo trong lúc kiểm.
Môi trường đích: CPU 4 nhân, không GPU, không API trả phí (trừ Claude API viết kịch bản).
Khán giả: thiếu niên và người lớn.
Đã quét regex tìm khóa bí mật (`sk-`, `AKIA`, `ghp_`, `AIza`, `xox`, private key): không thấy.

## Kết luận

| Repo | SHA | Giấy phép | Kết luận | Đưa vào kho |
|---|---|---|---|---|
| arjun988/blender-skills | 7b6c2b12b00c9774d4e504f785db32ce9761f250 | MIT | THAM KHẢO; `meshy-3d` LOẠI | Không |
| MRCalderon3D/everything-ai-filmmaking | b1901fb8e9ea79640bb47bdd00fb0eda35e14a31 | MIT | THAM KHẢO | Không |
| 62656456/ai-film-skills | 5fda5740853969c3dcb690b5b386dd1acc4c5f02 | Apache-2.0 | CÀI `director-agent`; còn lại THAM KHẢO/LOẠI | `skills/director-agent/` |
| Leonxlnx/earshot | 7a7f7c5c70d4a763a1eca4b3666af7c77e313f97 | MIT; dữ liệu học từ 692 bản ghi CC0 | CÀI `earshot` (bản cơ bản); `real-sound` THAM KHẢO | `skills/earshot/` + gói pip ghim SHA |
| Evan1108-Coder/blender-cinematic-modeling-skill | 526d4a975a0fc5af7f1dbf2678978cc1482df9d0 | MIT | THAM KHẢO | Không |
| qiyascc/ai-skills | 828c3760da3185e5d21b177af1df1dc9bf7b8a03 | MIT | CÀI `retention-oracle`; còn lại THAM KHẢO/LOẠI | `skills/retention-oracle/` |
| calesthio/generative-media-skills | 8c85352d5d75d4dcbe58480bd138e37b9742bab1 | MIT | CÀI 2 skill production; 88 skill provider LOẠI | `social-short-production`, `cinematic-shot-direction` (không chép `EVAL.md`) |
| UnderleveledBuilder/awesome-short-drama-skills | 8f2168fd8a1d51b1457c21b441281cba0281de01 | CC0-1.0 | LOẠI | Không |

Lý do từng repo:
- **arjun988/blender-skills:** 95 skill cho asset game, skill nào cũng cần Blender MCP, nội dung mỏng, trùng skill `blender`. `meshy-3d` dùng API trả phí.
- **everything-ai-filmmaking:** khung làm phim gắn chặt với schema, script và hook riêng, trùng `film-studio`. Có 8 nhà cung cấp trả phí.
- **ai-film-skills:** `director-agent` là skill biên kịch tự đủ, không có script.
- **earshot:** 922 mẫu hiệu ứng âm thanh tạo bằng CPU, không tải model, không dùng mạng.
- **blender-cinematic-modeling-skill:** mỏng (78 dòng), trùng `blender`.
- **qiyascc/ai-skills:** `retention-oracle` đo hook, đoạn chết, độ dài shot, vùng UI và loudness của Shorts, chạy cục bộ.
- **generative-media-skills:** hai skill production độc lập nhà cung cấp, lấp đúng chỗ trống: hook và nhịp Shorts, ngôn ngữ máy quay.
- **awesome-short-drama-skills:** chỉ là danh sách link và một skill tải dữ liệu từ xa.

## Cách cài (đã làm)

- **Kho nạp khi cần.** Hook `.claude/hooks/session-start.sh`, mục 5, tải đúng commit đã kiểm bằng sparse checkout. Skill được đặt vào `~/.claude/skill-library/<tên>` kèm LICENSE của repo, không đặt vào `~/.claude/skills`, nên mô tả không chiếm context mỗi phiên.
- **Danh mục.** `skills/film-studio/CATALOG.md` ghi việc nào thì đọc skill nào.
- **Công cụ Python** nằm trong venv riêng (`~/.local/share/film-extras/`):
  - `scripts/install_extras.sh earshot`: bản cơ bản ghim SHA, không cài extra `listen` (torch, 1,1 GB) và `llm` (gửi âm thanh lên Gemini, trái quy tắc chỉ dùng Claude API).
  - `scripts/install_extras.sh retention`: numpy, Pillow, opencv-python-headless.

## Chạy thử thực tế (2026-12-11, máy 4 vCPU)

- **retention-oracle** trên 4 phim mẫu, mỗi phim 13–17 s, không mạng, chưa có tesseract nên phần kiểm chữ trên hình bị bỏ qua:

  | Phim | Điểm | Rủi ro bỏ xem cao nhất | Cảnh báo chính |
  |---|---|---|---|
  | TQ-013 | 69/100 | giây 1 | |
  | XB-001 | 54/100 | giây 2 | đoạn chết 28,7–31,1 s; shot dài 3–6 s |
  | BP-001 | 61/100 | giây 7 | shot trung bình 2,45 s |
  | BG-001 | 61/100 | giây 2 | |

  "Hook 2,5 s" là báo nhầm một phần: tựa phim đã hiện ở giây 0, nhưng thiếu OCR nên công cụ chỉ thấy lần cắt đầu tiên.
  Áp dụng cho phim sau: shot ≤ 2,5 s, đổi góc hoặc đẩy máy trong shot dài, không để đoạn đứng yên quá 2 s.
- **earshot `make`**, mỗi tiếng 2–7 s, tất cả `clean`:
  - "a wooden door creaks open" → `door/opening`, 2,20 s
  - "footsteps on a dirt path" → `step/floorboard`, 3,87 s
  - "a crowd of villagers laughing" → `laugh/crowd`, 3,05 s
  - "a heavy clay jar set down…" → `glass/set`, 0,35 s, công cụ tự ghi là đoán gần đúng
  - "an old wooden cart creaking past" → `door/open`, 1,16 s, gần đúng
- **director-agent, social-short-production, cinematic-shot-direction:** chỉ có văn bản, đã cài vào kho và đọc thử. Kiểm thật khi viết kịch bản và danh sách shot cho phim kế tiếp.

## Rủi ro bảo mật

- **blender-skills:** `.mcp.json` chạy `uvx blender-mcp` không ghim phiên bản. Addon mở cổng localhost:9876 chạy Python bất kỳ, không xác thực. Tài liệu cài uv bằng `curl … | sh`.
- **everything-ai-filmmaking:** `.claude/settings.json` đăng ký 4 hook node, không mở repo này làm dự án Claude Code. Render mặc định dùng GPU OPTIX.
- **ai-film-skills:** `scripts/semantic_review.py` gửi dữ liệu tới api.typesafe.ai. Không chép `fcml-motion-library.json`, vì chính repo ghi rằng chưa xác minh quyền phân phối lại.
- **earshot:**
  - extra `llm` gửi âm thanh lên Gemini;
  - extra `listen` tải khoảng 1,1 GB từ Hugging Face;
  - `real-sound` tải từ Freesound và Mixkit; Mixkit cấm đăng ký Content ID.
- **qiyascc:**
  - `rule-of-six-judge` và `cut-point-finder` tải Haar cascade lúc chạy, không ghim phiên bản;
  - `trading-desk` đặt lệnh giao dịch thật.
- **awesome-short-drama:** tải `data.json` từ xa.

## Đáng đọc để tham khảo (không cài)

- **arjun988/blender-skills:**
  - `camera-cinematography/references/lens-and-composition.md`
  - `lighting/references/cinematic-light-rigs.md`
  - `stylized-style/references/npr-shaders.md`
- **everything-ai-filmmaking** (MIT, ghi công khi chép ý):
  - `performance-direction`: diễn bằng động từ, cường độ "contained";
  - `shot-sequencing`: trục 180°, quy tắc 30°;
  - `render-budgeting`: benchmark khung đầu, giữa, cuối, hệ số 1,10;
  - `frame-review`;
  - `providers/audio/synth/`: SFX bằng numpy, limiter true-peak.
- **generative-media-skills:** `lighting-direction`, `performance-direction`, `character-design-continuity`, `sound-design-foley`, `editing-montage`, `color-grading-finishing`.
- **qiyascc:** `rhythm-architect`, hợp với tập 8–30 phút.
