# Báo cáo: SRT Whiteboard Animation (geeklee/srt-whiteboard-animation)

Ngày: 2026-12-11 · Môi trường: Claude Code 2.1.345 trên container cloud Linux (4 CPU, 16 GB RAM, không GPU)

## 1. Kết quả chính

| Hạng mục | Kết quả |
|---|---|
| Cài đặt global skill | **PASS**: `~/.claude/skills/srt-whiteboard-animation/`, tag `v1.0.0`, commit `696a7243c0e6ffb6827676e539c2ca5ebae2bf6b` |
| Bảo mật mã nguồn | **PASS**: không có lệnh gọi mạng trong scripts; chỉ gọi `ffmpeg` và `pip install` (lúc cài) |
| Giấy phép | **PASS**: MIT, được dùng thương mại, cần giữ thông báo bản quyền |
| Claude Code nhận và gọi skill | **PASS**: một phiên Claude Code lồng nhau tự gọi `Skill srt-whiteboard-animation`, rồi chạy `parse_srt.py` |
| Video thử 16:9 | **PASS**: 1920×1080, 30 fps, 38,909 s, có giọng đọc và phụ đề mềm tiếng Việt |
| Video thử 9:16 (Shorts) | **PASS**: 1080×1920, 30 fps, 38,909 s, có giọng đọc và phụ đề đốt vào hình |
| QA tự động | **17/17 PASS** (`qa/qa_whiteboard.json`) |
| Chi phí | **0 đồng**: mọi bước chạy cục bộ trên CPU, không dùng API trả phí |

Chủ đề: "Tại sao bầu trời có màu xanh?". Video gồm 3 cảnh: ánh sáng Mặt Trời; tán xạ Rayleigh; bầu trời xanh và hoàng hôn.

File nằm trong `deliverables/srt-whiteboard-animation/`:
- `bau-troi-xanh_whiteboard_16x9.mp4` (3,2 MB)
- `bau-troi-xanh_whiteboard_9x16_shorts.mp4` (3,5 MB)
- `narration.srt`, `narration_9x16.srt`, `narration.mp3`, `script.md`
- `scenes/`: line art PNG và `annotation.json` của từng cảnh, cho cả hai tỉ lệ
- `tools/`: các script đã dùng
- `assets/drawing-hand-vi.png`: bàn tay vẽ đã xoá chữ
- `qa/`: QA, benchmark, ảnh kiểm tra

## 2. Kiểm tra bảo mật và giấy phép

- **Nguồn:** repo có đúng một commit, gắn tag `v1.0.0` (2026-07-28). Mình cài đúng tag này, không theo nhánh `main`.
- **Scripts:**
  - `parse_srt.py`, `render_annotation_preview.py`, `render_stream_whiteboard.py`, `stream_render.py`, `merge_scenes.py`: không có `requests`, `urllib`, `socket` hay `http`.
  - `prepare_env.py` chỉ chạy `pip install` vào `.venv` riêng của skill.
  - Không đọc biến môi trường nhạy cảm, không ghi ra ngoài thư mục output.
- **`assets/preview.html`:** không tải script hay font từ bên ngoài.
- **Dependencies:** `prepare_env.py` không ghim phiên bản (opencv-python, numpy, av, Pillow). Bản đã cài:
  - opencv-python 5.1.0.95, numpy 2.5.5, av 19.0.2, Pillow 13.0.0, Python 3.13.18.
  - Muốn cài lại ra kết quả giống hệt thì cần ghim các phiên bản này.
- **Giấy phép:** code MIT. Asset `drawing-hand.png` nằm trong repo nên cũng theo MIT. Lưu ý về asset này ở mục 5.

## 3. Cài đặt

| Mục | Giá trị |
|---|---|
| Đường dẫn | `~/.claude/skills/srt-whiteboard-animation/` (Global/User Skill, dùng chung mọi dự án) |
| Môi trường Python | `.venv` riêng trong thư mục skill (Python 3.13), ~591 MB; dựng mất 8 giây |
| FFmpeg | dùng `ffmpeg` 6.1.1 của hệ thống |
| Bản gốc | không sửa file nào: `git status` sạch. Mọi chỉnh sửa nằm ngoài thư mục skill |
| Xung đột với skill khác | không có: tên riêng, venv riêng, không hook, không MCP |

## 4. Quy trình đã chạy thử

1. **Giọng đọc** (skill `vieneu-tts`, VieNeu-TTS v3 Turbo int8, giọng "Thiện Minh"):
   - Kết quả: 38,909 s, 10 đoạn, −16 LUFS, QA giọng đọc PASS, độ tương đồng ASR trung bình 0,954.
   - Lexicon dự án: `Rayleigh → Rây-lây`.
   - Đầu ra: `narration.srt` và `segments.json`, có mốc thời gian từng câu.
2. **Chia cảnh theo ý:**
   - Mỗi đoạn văn là một cảnh: 0–11,40 s; 11,40–25,78 s; 25,78–38,91 s.
   - Ranh giới cảnh nằm giữa khoảng lặng giữa hai đoạn, nên không cắt giữa câu.
3. **Hình minh hoạ:**
   - Chưa có công cụ tạo ảnh (đây là phần của Task 4), nên `tools/make_scenes.py` vẽ line art bằng SVG theo đúng quy định hình ảnh của skill: nền giấy `#F5EBD7`, nét xám đậm, chỉ ba màu nhấn đỏ/cam/xanh, không có chữ trong hình.
   - 12 phần tử trên 3 cảnh: người quan sát, mây, Mặt Trời, chùm sáng, lăng kính, sóng dài/ngắn, khí quyển, phân tử khí, tán xạ, tia đỏ đi thẳng, vòm trời với con mắt, hoàng hôn.
   - Chuyển SVG sang PNG bằng Chromium (Playwright).
4. **Gắn annotation:**
   - Mỗi phần tử có vùng vẽ (`region`), thứ tự và thời điểm vẽ (`reveal.startMs`/`durationMs`) trải theo các câu thoại của đoạn.
   - Trường `subtitle` lưu đúng câu đang được đọc trong lúc phần tử hiện ra.
   - Đã xem preview vùng vẽ (`qa/preview16.png`, `qa/preview916.png`): mọi vùng nằm trong khung. Vùng chồng nhau được renderer tự trừ đi.
5. **Render:**
   - `render_stream_whiteboard.py --fps 30 --cap-long-edge 1920`, kiểu nét `grid` và tô màu `contour-wipe`, dùng bàn tay đã xoá chữ.
   - Ghép cảnh bằng `merge_scenes.py` (nối không nén lại).
6. **Âm thanh:**
   - Nhạc nền là một pad hợp âm A trưởng do FFmpeg tự tổng hợp (sóng sine), nên không vướng bản quyền.
   - Mix bằng `vieneu-tts/scripts/mix.sh`: nhạc −24 dB, tự giảm khi có lời (sidechain ducking), master −14 LUFS.
7. **Phụ đề:**
   - 16:9: track phụ đề mềm `mov_text` (tiếng Việt), kèm file `.srt` để tải lên YouTube.
   - 9:16: đốt phụ đề vào hình (font Inter Bold, hộp nền trắng mờ), xuống dòng ở 30 ký tự, đặt trong dải 1500–1800 px mà bố cục chừa trống.

### Benchmark render (CPU, 3 cảnh chạy song song)

| Cảnh | Thời lượng | 16:9: thời gian / CPU / RAM đỉnh | 9:16: thời gian / CPU / RAM đỉnh |
|---|---|---|---|
| 1: ánh sáng Mặt Trời (6 phần tử) | 11,40 s | 75,9 s / 99 % / 824 MB | 82,3 s / 100 % / 824 MB |
| 2: tán xạ Rayleigh (4 phần tử) | 14,37 s | 55,4 s / 106 % / 830 MB | 60,9 s / 107 % / 830 MB |
| 3: bầu trời xanh, hoàng hôn (2 phần tử) | 13,13 s | 61,4 s / 102 % / 832 MB | 63,9 s / 107 % / 833 MB |
| Cả 6 cảnh, chạy 3 song song | | **140 s** tổng | |

- Đốt phụ đề và mã hoá lại bản 9:16: 12,4 s (283 % CPU, 649 MB).
- Mỗi tiến trình render dùng khoảng 1 nhân CPU, nên máy 4 nhân chạy được 3 cảnh cùng lúc mà còn RAM dư (~2,5 GB cho 3 cảnh).
- Tốc độ khoảng **5 giây render cho 1 giây video**, mỗi tỉ lệ. Video 10 phút ước tính khoảng 17 phút trên máy 4 nhân, khi chạy 3 cảnh song song.

## 5. QA

| Kiểm tra | 16:9 | 9:16 |
|---|---|---|
| Thời lượng 30–60 s | PASS (38,9 s) | PASS (38,9 s) |
| Hình lệch giọng đọc < 0,1 s | PASS (lệch 0,009 s) | PASS (lệch 0,009 s) |
| Âm thanh phủ hết lời đọc | PASS | PASS |
| Khung đầu là giấy trắng, chưa có nét | PASS | PASS (không tính dải phụ đề) |
| Cuối mỗi cảnh đã vẽ đủ hình (tỉ lệ nét mực khớp ảnh gốc ≥ 0,99) | PASS (1,00 / 1,00 / 1,00) | PASS (1,00 / 1,00 / 1,00) |
| Loudness −14 ±1 LUFS | PASS (−13,9) | PASS (−13,9) |
| Peak ≤ −1 dBFS | PASS (−2,3) | PASS (−2,3) |
| Phụ đề mềm tiếng Việt | PASS | (đốt vào hình) |
| SRT: 13 cue, mỗi cue nằm trong 1 trong 10 câu đọc, không chồng nhau | PASS | PASS |

**Kiểm tra bằng mắt** (`qa/sheet16.png`, `qa/sheet9.png`):
- Dấu tiếng Việt trong phụ đề hiển thị đúng.
- Phần tử hiện ra đúng lúc câu tương ứng được đọc: "Hãy bắt đầu từ Mặt Trời" → vẽ Mặt Trời; "bảy sắc cầu vồng" → vẽ lăng kính; "phân tử khí" → vẽ các phân tử.
- Bàn tay không còn chữ, và phụ đề 9:16 không đè lên hình.

## 6. Xung đột và giới hạn phát hiện (đã có cách xử lý, bản gốc giữ nguyên)

1. **Skill gốc bắt buộc trả lời tiếng Trung và dừng chờ xác nhận ở mỗi bước** (chiến lược hình → line art → annotation → render).
   - Khi người dùng yêu cầu tiếng Việt, Claude vẫn trả lời tiếng Việt (đã thử).
   - Các bước chờ xác nhận không hợp với autopilot, nên cần một skill bọc ngoài (mục 9).
2. **`render_annotation_preview.py` ghi cứng font Windows** `C:/Windows/Fonts/msyh.ttc`, nên lỗi trên Linux/macOS (`OSError: cannot open resource`).
   - Cách xử lý: `tools/preview_linux.py` chạy script gốc nguyên vẹn, chỉ đổi font sang DejaVu Sans.
3. **`parse_srt.py` chia cảnh theo thời lượng** (25–35 s), không theo ý.
   - Với video 39 s, nó đề xuất 2 cảnh, trong đó một cảnh chỉ 6,4 s.
   - Dùng mốc từng câu của vieneu-tts để chia theo đoạn văn thì hợp lý hơn.
4. **Renderer luôn giữ ảnh hoàn chỉnh ≥ 0,5 s ở cuối cảnh**, nên cảnh bị dài hơn dự kiến (lần đầu dư 0,2 s/cảnh).
   - Cách xử lý: xếp lịch vẽ xong trước khi cảnh kết thúc ≥ 0,8 s. Sau khi sửa, tổng hình khớp giọng đọc trong 9 ms.
5. **Ảnh bàn tay đi kèm (`assets/drawing-hand.png`) có dòng chữ Trung Quốc trên thân bút** ("江哥是老登啊", một câu đùa đặt biệt danh), không hợp với kênh tiếng Việt.
   - Cách xử lý: `tools/clean_hand.py` tạo bản sao `assets/drawing-hand-vi.png`, tô lại thân bút theo dải sáng tối của chính nó.
   - Ảnh gốc giữ nguyên. Truyền bản sao vào renderer qua tham số `hand`.
6. **Skill không có bộ tạo hình.** Lần thử này dùng line art SVG vẽ bằng code. Muốn có hình minh hoạ phong phú cần Task 4 (stable-diffusion.cpp và model có giấy phép thương mại).
7. **Trùng một phần với Lemo-Opuscar:** thư viện có style #15 "Whiteboard Explainer" và các style marker-paper, sketchnote, chalkboard.
   - Hai bên **bổ sung cho nhau**, không trùng: Lemo vẽ bằng code (nét vector, bút bay, *không có tay*); srt-whiteboard "lộ dần" ảnh line art có sẵn với bàn tay cầm bút, kiểu VideoScribe.
   - Điểm nối chung là giọng đọc và SRT: `vieneu-tts lines` tạo đúng định dạng `lines.json → voices/*.wav + dur.json` mà Lemo dùng.
   - Dependencies của Lemo-Opuscar chưa cài trong container này, nên chưa render thử style #15.
8. **Phụ đề 9:16:** SRT gốc ngắt dòng ở ~42 ký tự, quá rộng cho khung dọc.
   - `tools/rewrap_srt.py` ngắt lại ở 30 ký tự, giữ nguyên mốc thời gian.
   - Bố cục 9:16 phải chừa trống dải dưới (`tools/make_scenes.py` đã làm).

## 7. Hướng dẫn sử dụng nhanh

```bash
SK=~/.claude/skills/srt-whiteboard-animation; PY=$SK/.venv/bin/python
VNTTS="$HOME/.local/share/vieneu-tts/venv/bin/python $HOME/.claude/skills/vieneu-tts/scripts/vntts.py"
$VNTTS narrate script.md voice/ --voice "Thiện Minh" --lexicon lexicon.json        # giọng đọc + SRT + segments.json
# vẽ line art PNG cho từng cảnh + <tên>.annotation.json (mẫu: tools/make_scenes.py)
$PY tools/preview_linux.py $SK/scripts/render_annotation_preview.py canh.png canh.annotation.json preview.png
$PY $SK/scripts/render_stream_whiteboard.py canh.png canh.annotation.json canh.mp4 assets/drawing-hand-vi.png --fps 30 --cap-long-edge 1920
$PY $SK/scripts/merge_scenes.py --inputs canh1.mp4 canh2.mp4 canh3.mp4 --output ghep.mp4
sh ~/.claude/skills/vieneu-tts/scripts/mix.sh voice/narration.wav nhac.wav mix.wav -24 -14   # nhạc nền tự giảm khi có lời
$PY -I tools/qa_whiteboard.py <thư mục làm việc>                                              # QA, exit 0 = PASS
```

Trong Claude Code chỉ cần nói: "dùng skill srt-whiteboard-animation làm video từ file narration.srt, trả lời bằng tiếng Việt".

## 8. Rollback

- **Gỡ skill:** xoá thư mục `~/.claude/skills/srt-whiteboard-animation/`. Skill không cài hook, MCP hay cấu hình chung nào.
- **Cập nhật bản gốc:** chạy `git -C ~/.claude/skills/srt-whiteboard-animation fetch --tags` rồi checkout tag mới. Mọi bản vá nằm ngoài thư mục skill nên không bị ghi đè.
- **Hoàn tác phần QA trong `vieneu-tts/SKILL.md`** (cập nhật cùng đợt): bản trước được lưu tạm ở scratchpad của phiên này.

## 9. Đề xuất: WHITEBOARD ANIMATION AUTOPILOT ULTRA

Một global skill tiếng Việt bọc ngoài skill gốc. Skill gốc giữ nguyên để dễ cập nhật.

1. **Đầu vào:** kịch bản `.md` (hoặc SRT có sẵn) và tỉ lệ (16:9, 9:16 hoặc cả hai).
2. **Giọng đọc:** `vieneu-tts narrate`, nhiều giọng, có lexicon và QA.
3. **Chia cảnh theo ý:** theo đoạn văn hoặc Claude tự chia, mỗi cảnh 8–30 s. Ranh giới đặt giữa khoảng lặng.
4. **Kịch bản hình:** Claude viết danh sách phần tử cho từng cảnh (đối tượng, vai trò, câu thoại gắn kèm), giữ quy định hình ảnh thống nhất cho cả phim.
5. **Tạo line art:**
   - Ưu tiên stable-diffusion.cpp chạy CPU với model có giấy phép thương mại (Task 4), dùng prompt "line art + nền giấy", sau đó tự tách nét và chuẩn hoá màu.
   - Dự phòng bằng thư viện SVG dựng sẵn (biểu tượng khoa học, lịch sử, con người).
6. **Annotation tự động:** lấy bbox từng phần tử, tự xếp thời điểm vẽ theo câu thoại, chừa ≥ 0,8 s cuối cảnh, tự kiểm tra tràn khung và chồng vùng.
7. **Render hàng loạt:** chạy song song N = số nhân − 1, có cache theo hash cảnh. Cảnh nào đã render thì bỏ qua, chạy lại sau khi lỗi được ngay.
8. **Âm thanh:** nhạc nền có giấy phép (ACE-Step, hoặc nhạc CC0/YouTube Audio Library), ducking, −14 LUFS, hiệu ứng âm thanh lúc vẽ (tiếng bút).
9. **Phụ đề:** SRT mềm cho 16:9, phụ đề đốt vào hình cho Shorts. Có thumbnail và metadata YouTube.
10. **QA tự động:** dùng bộ kiểm tra như `tools/qa_whiteboard.py`, thêm ASR toàn bài và kiểm tra hình rỗng hoặc lỗi. Cảnh nào FAIL thì tự render lại tối đa 2 lần.
11. **Checkpoint:** `checkpoint.json` theo từng tập và từng cảnh, để phim 8–30 phút chạy tiếp được sau gián đoạn.

**Ước tính:** phim 10 phút gồm 60 cảnh. Render khoảng 17 phút/tỉ lệ trên máy 4 nhân, giọng đọc khoảng 6 phút (int8). Không tốn chi phí API.

## 10. Việc vượt quyền, có chi phí hoặc rủi ro (cần anh/chị quyết)

- **Lưu trữ lâu dài:** container cloud sẽ bị xoá khi phiên kết thúc. Skill đã cài (`~/.claude/skills/...`), venv và model sẽ mất, trừ khi lưu vào một environment setup script (cần anh/chị duyệt).
- **Nơi đẩy sản phẩm lên GitHub:** repo duy nhất truy cập được là `shophn/video-backup`, và repo này đang **public**. Sản phẩm và báo cáo hiện chỉ nằm trong thư mục làm việc, **chưa commit**, chờ anh/chị chọn: chuyển repo sang private, hoặc tạo repo private mới.
- **Quota khi kiểm tra skill:** bước kiểm tra Claude Code gọi skill dùng một phiên Claude lồng nhau, tính vào hạn mức gói Claude (CLI báo tương đương ~0,26 USD). Không phát sinh API trả phí.
- **Asset bàn tay:** dòng chữ đùa trên bút đã được xoá trong bản dùng cho video. Nếu đăng lại bản gốc của skill thì cần lưu ý điều này.
