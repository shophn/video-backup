# Báo cáo: AI Film Production Studio (Task 2), ảnh (Task 4), âm thanh (Task 5)

Ngày 2026-12-11 · Máy: cloud container 4 vCPU (AVX-512 VNNI), RAM 16 GB, không GPU · Nhánh `claude/festive-tesla-65mj4b`

## 1. Kết quả chính

Đã cài **9 skill phim** (cộng 9 skill Remotion), tất cả chạy offline trên CPU, không dùng API trả phí. Mỗi skill có
`scripts/install.sh` tự cài engine và model (có kiểm SHA-256). Hook SessionStart tự chép skill vào `~/.claude/skills/`
ở mỗi phiên cloud, nên anh/chị không phải gõ lệnh nào. Riêng hook chỉ tự chạy sau khi được merge vào `main`.

| Skill | Dùng cho | Engine / model | Giấy phép | Kết quả thử thật |
|---|---|---|---|---|
| `film-studio` | Đạo diễn, chọn chuỗi công cụ theo loại phim, phim nhiều tập, checkpoint, QA, ghép, SFX | FFmpeg + các skill dưới | mã riêng + mẫu DirectorSKILL (MIT) | **PASS**: pilot 60 s "Tí và Văn Miếu" (mục 5) |
| `vieneu-tts` | Giọng tiếng Việt, nhiều vai, SRT, ducking | VieNeu-TTS v3 Turbo | Apache-2.0 | **PASS** (báo cáo riêng) |
| `sdcpp-image` | Ảnh, nhân vật nhất quán, manga/comic, thay Codex cho Lemo | stable-diffusion.cpp master-1221-9e2415c + FLUX.2 [klein] 4B Q8_0 | MIT + Apache-2.0 | **PASS**: character sheet + 3 cảnh giữ đúng nhân vật, 843–916 s/ảnh |
| `acestep-music` | Nhạc nền không lời đúng độ dài | acestep.cpp 973517b + ACE-Step 1.5 turbo | MIT | **PASS**: nhạc dân gian 57 s cho pilot, lo-fi 31 s cho Shorts |
| `manim-science` | Khoa học, công thức, đồ thị | Manim Community 0.22.1 + Typst | MIT | **PASS**: video 38,9 s 1080p30 render 26,97 s |
| `hyperframes-kinetic` | Chữ động, Shorts 9:16, listicle | HyperFrames CLI 0.10.33 + GSAP 3.15.0 | Apache-2.0, GSAP Standard (miễn phí) | **PASS**: 31,2 s 16:9 và 9:16, QA 9/9 |
| `whiteboard-vi` | Vẽ tay tiếng Việt (bọc skill gốc) | srt-whiteboard-animation 696a724 | MIT | **PASS**: QA 17/17 (báo cáo riêng) |
| `srt-whiteboard-animation` | Engine vẽ tay, giữ nguyên bản | geeklee v1.0.0 | MIT | **PASS** |
| `remotion-*` (9 skill) | Dựng video React, phụ đề | remotion-dev/skills 95b307d6, Remotion 4.0.549 | Remotion License (miễn phí ≤ 3 người) | **PASS**: 62,74 s render 55,74 s |

Tổng kết 39 hạng mục trong `MASTER_MATRIX.xlsx`: PASS 14, FAIL 1, BLOCKED 3, PARTIAL 1, SKIP 12, DOC-ONLY 8
(mỗi PASS có file, thời gian và số đo trong sheet Benchmarks).

## 2. Kiểm kê trước và sau khi cài

- **Trước Task 2:** plugin `claude-code-setup`, `claude-mem` (Task 1), Headroom CLI, plugin tổ chức `lemo-opuscar`
  (99 style, commit 439b98a), skill `vieneu-tts` (Task 6), `srt-whiteboard-animation` (Task 3), FFmpeg 6.1.1,
  Node 22, Python 3.13, Chromium của Playwright.
- **Sau:** thêm `film-studio`, `sdcpp-image`, `acestep-music`, `manim-science`, `hyperframes-kinetic`,
  `whiteboard-vi`, 9 skill `remotion-*`. Không skill nào trùng tên với skill có sẵn; không sửa file nào của
  Lemo-Opuscar; các thư mục skill cũ được hook chuyển vào `~/.claude/skills-backup/` thay vì xoá.
- **Engine và model đã tải** (ngoài repo, tự cài lại bằng `install.sh`): sd.cpp + model 9,7 GB, acestep.cpp +
  model 4,2 GB, VieNeu 1,1 GB, HyperFrames 126 MB, Manim (uv tool).
- **Tương thích:** Claude Code nhận đủ skill (kiểm tra trong danh sách skill của phiên). Codex đọc `AGENTS.md` và
  gọi thẳng các script trong `skills/*/scripts/` (không cần cơ chế skill riêng), nhưng Codex CLI không có trong
  container nên chưa chạy thử. Không tìm thấy công cụ tên "Dots" trong môi trường.

## 3. Đánh giá 26 repo (README, SKILL.md, LICENSE, mã cài đặt)

| Repo (commit) | Giấy phép | Quyết định | Lý do chính |
|---|---|---|---|
| DirectorSKILL (c65ae0d) | MIT | Dùng tài liệu | Chép 8 file mẫu bible, beat sheet, shot plan, QC vào `film-studio/references/` |
| ai-film-director (eeb6da7) | MIT | Không cài | Bắt buộc API trả phí (Gemini, GPT Image, Veo, Kling; 315–750 USD/phút) |
| media-production-skills (6ba4284) | MIT | Dùng tài liệu | Mặc định ElevenLabs, OpenAI, OpenRouter (trả phí) |
| agents-video-editing-skills (46b6dc3) | MIT | Dùng tài liệu | Trình cài `rm -rf` skill trùng tên và ghi đè CLAUDE.md |
| animation-skills (d2b562d) | MIT | Dùng tài liệu | `torch.hub trust_repo=True` (chạy mã từ xa), cần CUDA |
| motion-video-director (d8ce630) | Không có LICENSE | Không cài | Không có quyền dùng; điều khiển phiên Google AI Studio đã đăng nhập |
| video-creator-skills (14eff9f) | MIT + Apache-2.0 | Không cài | Đọc `~/.elevenlabs`, `.env`, `~/.claude.json`; binary macOS dựng sẵn |
| vercel-labs/skills (v1.10.1) | MIT | Không cài | Telemetry bật mặc định; chỉ là trình cài skill bên thứ ba |
| HyperFrames (CLI 0.10.33) | Apache-2.0 | **Cài** (`hyperframes-kinetic`) | Không cài skill `/hyperframes` của HeyGen: lệnh `usage` đọc token Claude |
| remotion-dev/skills (95b307d6) | Remotion License | **Cài** 9/14 skill | Bỏ upgrade, license, elements, maps, saas |
| code-motion-skill (c0215db) | MIT | Không cài | Chạy mã style dán từ web, quyền thương mại không rõ |
| Manim (0.22.1) | MIT | **Cài** (`manim-science`) | |
| FFmpeg (6.1.1) | LGPL/GPL | Giữ bản hệ thống | |
| ComfyUI (v0.48.0) | GPL-3.0 | Không cài | CPU quá chậm, bf16 vượt RAM, 57 node API trả phí, custom node chạy mã tuỳ ý |
| stable-diffusion.cpp (master-1221) | MIT | **Cài** (`sdcpp-image`) | |
| VieNeu-TTS (3.8.7) | Apache-2.0 | **Cài** (Task 6) | |
| Kokoro (0.9.4) | Apache-2.0 | Không cài | Không có tiếng Việt |
| ACE-Step v1 (1bee4c9) | Apache-2.0 | Không cài | Đã có 1.5 |
| ACE-Step 1.5 | MIT | **Cài** qua acestep.cpp | Bản Python cần 12–13 GB RAM và CUDA |
| whisper.cpp (v1.9.6) | MIT | Không cài | Chậm hơn faster-whisper int8 đã có (2m05s so với 1m42s trên 13 phút audio) |
| generate-image-skill (9fe50e3) | MIT | Không cài | Cần gói Codex/ChatGPT trả phí hoặc key; bản miễn phí chỉ chạy Apple Silicon |
| black-forest-labs/flux (802fb47) | Apache-2.0 (mã) | Dùng model qua sd.cpp | Chỉ FLUX.2 [klein] 4B là Apache-2.0; klein 9B, dev, FLUX.1-dev, Kontext-dev cấm thương mại |
| comfy-skills (d870a77) | MIT | Dùng tài liệu | Công thức nhân vật nhất quán; plugin cloud cần gói trả phí |
| chatterbox (v0.1.2) | MIT | Không cài | Không có tiếng Việt, đã ngừng phát triển |
| pydub (0.25.1) | MIT | Không cài | Trùng FFmpeg `mix.sh` |
| soundbox (v0.8.1) | MIT + Mirli Sound Licence | Dùng tài liệu | Thư viện 11.134 SFX dùng được sau; hiện dùng bộ SFX tự tổng hợp bằng FFmpeg |

## 4. Cài đặt và tự động hoá

- `.claude/hooks/session-start.sh` (đăng ký trong `.claude/settings.json`): chép `skills/*/` có `SKILL.md` vào
  `~/.claude/skills/` kèm dấu băm nội dung; tải `srt-whiteboard-animation` ghim commit 696a724 và bộ Remotion ghim
  95b307d6. Lần đầu khoảng 1,2 s, lần sau bỏ qua. Đã kiểm với HOME trống: cài đủ skill. Thư mục không do hook cài
  được chuyển vào `~/.claude/skills-backup/<tên>-<thời gian>`.
- Engine nặng không nằm trong hook (để phiên mở nhanh). Claude tự chạy `install.sh` của skill khi cần lần đầu.
- `install.sh` của `sdcpp-image` và `acestep-music` build từ mã nguồn ở commit ghim, tải model từ Hugging Face và
  dừng nếu SHA-256 sai.

## 5. Kiểm thử thực tế (video mẫu 30–60 s)

| Công cụ | Video mẫu | Thời lượng | Kết quả |
|---|---|---|---|
| film-studio + sdcpp-image + vieneu-tts + acestep-music + SFX | Pilot Comic History "Tí và Văn Miếu" 16:9 | 57,0 s | PASS 9/9 (`qa_film.py`), bản 1080p và 720p |
| hyperframes-kinetic | "Ba thói quen đọc sách" 16:9 và Shorts 9:16 | 31,2 s | PASS 9/9 cả hai khổ |
| manim-science | "Vì sao bầu trời màu xanh" 1080p30 | 38,9 s | PASS |
| whiteboard-vi | "Tại sao bầu trời có màu xanh?" 16:9 và 9:16 | 38,9 s | PASS 17/17 |
| Remotion + vieneu-tts | Mẫu 3 giọng 960×540 | 62,74 s | PASS |
| acestep-music | Nhạc lo-fi 45 s; nhạc dân gian 57 s cho pilot | 45 s; 57,0 s; 31,2 s | PASS (sau khi sửa lỗi nhạc tắt sớm) |

**Pilot "Tí và Văn Miếu"** (thử nhân vật nhất quán Task 4 và video 60 giây Task 5):
- Kịch bản 5 đoạn, 2 giọng: người dẫn Thanh Bình, Tí do Quỳnh Anh đọc. Nội dung: Văn Miếu xây năm 1070 thời Lý
  Thánh Tông, Quốc Tử Giám sáu năm sau, Khuê Văn Các, 82 bia tiến sĩ (1442–1779) được UNESCO công nhận.
- Giọng: QA PASS, 54,04 s, 14 câu, độ khớp ASR 0,912.
- Hình: character sheet 3 góc + 3 cảnh 768×432 có tham chiếu; nhân vật giữ đúng mặt, tóc, áo chàm 3 cúc gỗ, khăn đỏ,
  quần kaki, dép ở cả 3 cảnh. Cảnh 3: chữ thư pháp trên giấy đỏ là chữ giả (model không viết được chữ thật).
- Chuyển động máy quay: 6 đoạn, tổng 57,0 s, render 124 s.
- Âm thanh: nhạc nền dân gian (đàn tranh, sáo trúc) tạo bằng acestep-music, tự giảm khi có lời; 7 hiệu ứng (lật trang,
  chuông, gió lướt, chuông gió, bút lông) đặt vào chỗ nghỉ giữa câu; master −14,0 LUFS, true peak −1,7 dBTP, phụ đề mềm tiếng Việt.
- File: `deliverables/ti-va-van-mieu-pilot/` (bản 720p, kịch bản, ảnh, QA, `make_pilot.sh` dựng lại toàn bộ).
  Mẫu chữ động: `deliverables/hyperframes-doc-sach/`.

**Lỗi tìm ra khi chạy thử và đã sửa trong skill:**
- acestep.cpp gốc chỉ dùng 2/4 nhân (tưởng máy có hyper-threading). Bản vá một dòng lúc build (`ACESTEP_THREADS`)
  làm nhạc nhanh khoảng 2 lần: 4,6–4,9 s máy cho mỗi giây nhạc thay vì 9,6 s.
- Nhạc ACE-Step tự kết thúc sớm: bản nhạc pilot đầu tiên im từ giây 50 (−83 dB dưới thẻ kết). `music.py` nay tạo
  dư 15 %, cắt đúng độ dài, kiểm vài giây cuối còn nhạc (> −45 dB), thử seed khác, cuối cùng mới lặp có crossfade.
- Nhạc ở −20 dB gần như không nghe thấy (thấp hơn giọng khoảng 22 dB). Mặc định ghép nay là −12 dB: nhạc khoảng
  −31 dB, giọng −16,5 dB.
- Video chữ động trượt QA vì một tiêu đề đứng yên 4,4 s. `kinetic.py` nay đẩy chậm 4 % mỗi cảnh.
- Thêm `film-studio/scripts/qa_film.py`: QA gate tự động (thời lượng, khung hình, âm thanh, −14 ±1 LUFS, peak,
  đoạn đen, đứng hình, im lặng, phụ đề), ghi `FILM.qa.json`, chỉ thoát 0 khi tất cả PASS.
- Ảnh tham chiếu mặc định đổi thành 512 px, đúng mức đã dùng khi thử thật (nhân vật giữ đúng ở cả 3 cảnh); bật
  flash attention cho ảnh giống hệt và không nhanh hơn.

## 6. Benchmark (CPU 4 nhân, đo bằng wall clock, CPU %, RAM đỉnh)

| Việc | Đầu ra | Thời gian | CPU | RAM đỉnh |
|---|---|---|---|---|
| Giọng đọc VieNeu int8 | RTF 0,59–0,61 | 62,7 s audio: 188 s cả QA | | 0,9–1,9 GB |
| Ảnh 1024×576 không tham chiếu | 1 ảnh | 740,3 s | 370 % | 4 870 MB |
| Ảnh 768×432 + tham chiếu 512 | 1 ảnh | 843–916 s | 304–349 % | 5 111–5 117 MB |
| Ảnh 768×432 + tham chiếu, bật flash attention | 1 ảnh, giống hệt ảnh không bật | 816,2 s (không nhanh hơn) | 351 % | 5 102 MB |
| Build acestep.cpp | 2 binary | 50,66 s | 238 % | 1 061 MB |
| Nhạc 45 s, LM + DiT, 2 luồng (bản gốc) | 44,6 s | 34,54 s + 491,54 s | 166 % / 189 % | 3 411 MB |
| Nhạc 45 s, chỉ DiT, 2 luồng (bản gốc) | 47 s | 449,26 s | 194 % | 3 411 MB |
| Nhạc pilot, 4 luồng (sau bản vá) | tạo 66 s, cắt 57,0 s | 305,69 s | 376 % | 3 427 MB |
| Nhạc Shorts, 4 luồng (sau bản vá) | tạo 36 s, cắt 31,2 s | 174,92 s | 373 % | 3 230 MB |
| HyperFrames render 16:9 | 31,2 s video | 40,19 s | 269 % | 1 843 MB |
| HyperFrames render 9:16 | 31,2 s video | 37,1 s | 288 % | 1 805 MB |
| Ghép 6 đoạn + giọng + nhạc ducking + SFX + master + phụ đề | 57,0 s video | 8,82 s | 93 % | 0,1 GB |
| Manim 1080p30 | 38,9 s video | 26,97 s | 178 % | 698 MB |
| Whiteboard 1 cảnh 16:9 | 11,4 s video | 75,9 s | 99 % | 824 MB |
| Remotion 960×540 | 62,74 s video | 55,74 s | 113 % | 2 833 MB |
| Camera move (kenburns) 6 đoạn | 57,0 s video | 124 s (nice 19) | | |

**Ước tính cho phim 10 phút** (một máy 4 nhân): giọng khoảng 10–15 phút kể cả QA; nhạc khoảng 11 phút nếu lặp một bản 2 phút (khoảng 1 giờ nếu tạo 3 bản mới 3–4 phút); 20 ảnh khoảng
5 giờ (chạy đêm, mỗi lần một ảnh); whiteboard khoảng 50 phút; Manim khoảng 7 phút; ghép và master vài phút. Phim
30 phút nên chia 3 tập hoặc dùng lại ảnh với chuyển động máy quay.

## 7. Quy trình theo loại phim (chi tiết trong skill `film-studio`)

| Loại phim | Hình | Giọng | Nhạc / âm thanh |
|---|---|---|---|
| 2D, 3D và 99 style | lemo-opuscar (style 3D dùng three.js của Lemo) | vieneu-tts `lines` cho Lemo | acestep-music |
| Manga Panels, Comic History | sdcpp-image (character sheet + `--ref`) + `kenburns.sh`, hoặc style của Lemo với sdcpp-image thay Codex | vieneu-tts nhiều vai | acestep-music + SFX |
| Whiteboard | whiteboard-vi | vieneu-tts | nhạc nhẹ |
| Khoa học | manim-science | vieneu-tts | nhạc nhẹ |
| Lịch sử, tài liệu | sdcpp-image + `kenburns.sh`, hoặc style tài liệu của Lemo | vieneu-tts | acestep-music |
| Shorts chữ động, top list | hyperframes-kinetic | vieneu-tts | acestep-music |
| Phim nhiều tập 8–30 phút | bible series một lần (nhân vật, seed, giọng, palette); mỗi tập: beat sheet, cảnh 30–90 s, `checkpoint.py` theo từng cảnh, QA gate trước khi đăng | | |

QA gate bắt buộc trước khi đăng: thời lượng ±5 %, không đoạn đen hay đứng hình > 2 s ngoài ý muốn, QA giọng PASS,
−14 ±1 LUFS, peak ≤ −1 dBFS, phụ đề khớp, chữ tiếng Việt đúng, dòng ghi công model và nhạc.

## 8. Tích hợp Lemo-Opuscar (Task 4)

- `sdcpp-image/scripts/sd_image.py` nhận đúng tham số, đường dẫn ra và mã thoát (0/2/3/4) như
  `core/image/gen_image.py` của Lemo. Ba style cần tạo ảnh (`manga-panels`, `comic-history`, `text-flash-cuts`) gọi
  được nó thay cho Codex, không sửa file Lemo.
- **PARTIAL:** chưa render trọn một phim style của Lemo. Style `comic-history` của Lemo là phim dựng hoàn toàn bằng
  code (bản đồ in khắc, rối giấy ghim đồng tách từ ảnh nền xanh, camera đi giữa các khung), cần viết riêng một phim
  và vài giờ CPU cho ảnh. Pilot ở mục 5 dùng cùng thể loại nhưng dựng bằng `film-studio`.
- Codex CLI: BLOCKED (không có trong container, chưa đăng nhập).

## 9. Xung đột và giới hạn phát hiện

- Hai việc nặng cùng lúc làm chậm cả hai: một ảnh FLUX dùng hết 4 nhân và khoảng 5 GB RAM. Skill ghi rõ: mỗi lúc
  một ảnh; giọng, Manim, kiểm tra HyperFrames chạy song song được.
- Model ảnh không viết được chữ thật (chữ Hán, chữ Việt trên giấy, biển hiệu ra chữ giả): viết chữ bằng FFmpeg
  `drawtext` hoặc HyperFrames, không nhờ model.
- Kiến trúc di tích do model vẽ chỉ gần đúng (Khuê Văn Các trong pilot giống chứ không chính xác). Phim lịch sử cần
  ghi "hình minh hoạ" và tick ô "nội dung tổng hợp" của YouTube khi cảnh trông như thật.
- HyperFrames 9:16: chữ phải nằm trong vùng an toàn Shorts (y 288–1248, x 120–888); `kinetic.py` đã căn sẵn,
  `check` báo 0 cảnh báo.
- Nhạc ACE-Step: seed chỉ cố định phần DiT; giữ file WAV đã tạo cho cả series thay vì tạo lại.
- Repo `video-youtube` không truy cập được; mọi thứ nằm trong `shophn/video-backup`.

## 10. Hướng dẫn dùng (trên điện thoại)

Chỉ cần nhắn trong phiên Claude Code của repo này, ví dụ:
- "Làm phim hoạt hình 10 phút về lịch sử Văn Miếu, 3 tập, nhân vật Tí" → `film-studio` lập bible, chia tập, chạy.
- "Làm Shorts top 5 mẹo đọc sách" → `hyperframes-kinetic`.
- "Video vẽ tay giải thích vì sao trời mưa" → `whiteboard-vi`.
- "Thay giọng phim X bằng giọng nữ miền Bắc" → `vieneu-tts revoice`, không render lại hình.
Claude tự cài engine lần đầu, chạy nền, báo tiến độ và gửi video khi xong.

## 11. Rollback

- Gỡ một skill: xoá `skills/<tên>/` trong repo (hook sẽ không cài nữa) và `~/.claude/skills/<tên>/`.
- Khôi phục bản trước: thư mục trong `~/.claude/skills-backup/`, hoặc `git revert` commit tương ứng.
- Tắt tự cài: xoá khối `SessionStart` trong `.claude/settings.json`.
- Engine: xoá `~/.local/share/sdcpp`, `~/.local/share/acestep`, `~/.local/share/hyperframes`; Manim: `uv tool uninstall manim`.

## 12. Việc vượt quyền, có chi phí hoặc rủi ro (cần anh/chị quyết)

1. **Repo riêng tư cho Matrix và checkpoint: BLOCKED.** Quyền GitHub của phiên không cho tạo repo mới (HTTP 403).
   Tạm đặt ở repo `shophn/video-backup`, nhưng repo này **công khai**. Trong đó không có khóa hay số liệu kinh doanh.
   Nếu muốn riêng tư: tạo repo private trên github.com rồi mở phiên mới chọn repo đó, hoặc đổi `video-backup` sang
   private.
2. **Hook tự cài skill chỉ chạy cho phiên mới sau khi merge vào `main`.** Cần anh/chị đồng ý mở pull request.
3. **Container bị xoá khi phiên kết thúc:** engine và model (khoảng 15 GB) phải tải lại ở phiên mới (tự động,
   chưa đo trọn một lần; build acestep.cpp 51 s, phần lớn thời gian là tải khoảng 15 GB model). Muốn nhanh hơn: thêm setup script cho môi trường (không tốn phí).
4. **Remotion License:** miễn phí cho cá nhân và công ty ≤ 3 người; lớn hơn phải mua license.
5. **40 phim đang chạy và tải lên Google Drive: BLOCKED.** Các phim này không chạy trong container này nên không có
   file để tải. Repo `video-youtube` cũng không truy cập được.
6. **Codex CLI: BLOCKED** (chưa cài, chưa đăng nhập). Không ảnh hưởng vì đã có `sdcpp-image`.
7. **Lemo-Opuscar chưa render trọn style manga/comic** (mục 8).
8. **Nhân bản giọng:** chỉ dùng giọng preset có đồng ý thương mại; nhân bản giọng người thật cần văn bản đồng ý.
9. **Piper VAIS-1000:** chỉ dùng nháp (giấy phép dữ liệu chưa rõ, chất lượng trượt QA).
