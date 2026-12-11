# Báo cáo: Global Skill `vieneu-tts` (VieNeu-TTS v3 Turbo, offline CPU)

Ngày 2026-12-11 · Kết luận: **PASS**, đã cài, đã chạy thật, Claude Code tự gọi được skill.

## 1. Kiểm tra nguồn

| Hạng mục | VieNeu-TTS (pnnbao97, commit e5013a1, PyPI `vieneu` 3.8.7) | AIEV `offline-voice` (notivn, commit e40fe03) |
|---|---|---|
| Giấy phép code | Apache-2.0 | MIT |
| Giấy phép model | v3 Turbo `pnnbao-ump/VieNeu-TTS-v3-Turbo`: Apache-2.0, không bị khoá truy cập. Codec MOSS-Audio-Tokenizer-Nano và bản ONNX: Apache-2.0 | n/a |
| Giọng preset | 25 giọng v3 Turbo. Model card ghi người nói đã đồng ý cho dùng giọng tổng hợp, kể cả thương mại | n/a |
| **Bẫy giấy phép** | File `voices.json` (bản v2: Binh, Tuyen, Vinh, Doan, Ly, Ngoc) là **CC BY-NC 4.0, cấm thương mại**. Skill chặn cứng các giọng này | Đã cảnh báo đúng bẫy này |
| Dependencies | Lõi không cần torch: onnxruntime, sea-g2p (Rust), soundfile, soxr, tokenizers, huggingface_hub, librosa, gradio | Skill gắn chặt với server của AIEV, không chạy độc lập được |
| Kết nối mạng | Chỉ tải model từ Hugging Face lần đầu. `vieneu-serve` gọi api.ipify.org để lấy IP công khai, nhưng skill **không** dùng serve | Không có |
| Telemetry | Gradio analytics và HF telemetry: skill đã tắt cả hai | Không có |
| Rủi ro | `save_voices()` hoặc `add_voice(save=True)` ghi đè file preset trong site-packages. Skill không gọi hai hàm này | Không có |

**Quyết định:** không dùng lại nguyên skill AIEV vì nó phụ thuộc vào server riêng của AIEV. Thay vào đó mình xây Global Skill mới `~/.claude/skills/vieneu-tts`, dùng lại các bài học đã kiểm chứng của AIEV (có ghi công trong NOTICE.md).

## 2. Đã cài
- Môi trường Python riêng `~/.local/share/vieneu-tts/venv` (Python 3.12): `vieneu==3.8.7`, `faster-whisper==1.2.1`, `av<19`. Không có torch. Dung lượng 763 MB, cài mất 3,8 s.
- Model trong cache HF khoảng 0,9 GB. Whisper small (~480 MB) và medium (~1,5 GB) dùng cho QA. Sau lần tải đầu, skill tự bật `HF_HUB_OFFLINE=1`.
- Skill gồm: `SKILL.md`, `scripts/vntts.py` (narrate, lines, qa, voices), `scripts/mix.sh`, `scripts/install.sh`, `lexicon.vi.json`, `templates/remotion/`, `NOTICE.md`.

## 3. Benchmark (CPU 4 nhân có VNNI, RAM 16 GB)

| Chế độ | Nạp model | RTF | RAM đỉnh |
|---|---|---|---|
| fp32 | 21 s (lần đầu, kèm tải model) | 0,90 | 1,48 GB |
| **int8 (mặc định khi CPU có VNNI)** | 2–9 s | **0,59–0,61** | 0,89 GB |

Một kịch bản 62,7 s (13 đoạn, 3 giọng) chạy trọn quy trình mất 188 s, gồm tổng hợp 38 s, ASR nghe lại và tạo lại 3 đoạn. RAM đỉnh 1,9 GB. Chạy lại từ cache mất 120 s, gần hết là thời gian ASR.

## 4. Kiểm thử thực tế

| Phép thử | Kết quả |
|---|---|
| Kịch bản dài: chia câu, ngắt đoạn, hội thoại 3 vai, `[nghỉ]` | PASS: 13 đoạn, timeline khớp ffprobe (62,669 s và 62,67 s) |
| Chuẩn hoá phát âm | sea-g2p đọc đúng: 120.000đ/ngày, 25%, 01/12/2026, TP.HCM, 1.700 km, 35°C, thế kỷ XIX, 7h30, 1,5 triệu USD. Từ điển riêng: "Rent Bike Hanoi" thành "Ren Bai Hà Nội", phụ đề vẫn giữ chữ gốc |
| QA tự động | Lần đầu gắn cờ 3 đoạn (ASR 0,68–0,77), tự tạo lại và đạt. Độ khớp ASR trung bình 0,906 |
| Loudness và true peak | −16,0 LUFS cho stem giọng, −14,0 LUFS cho bản mix, TP −1,5 dBFS |
| WAV và MP3 | WAV 48 kHz PCM16 mono, MP3 192 kbps |
| SRT | 2 dòng mỗi cue, khớp timeline |
| Lemo-Opuscar `lines.json` → `<id>.wav` + `dur.json` | PASS: 3 dòng, 48 kHz |
| Chặn giọng CC BY-NC (`Binh`) | PASS: báo lỗi và dừng |
| FFmpeg ducking | Nhạc khoảng −38 dB lúc nghỉ, xuống −50 đến −55 dB khi có lời (giảm 11–16 dB) |
| Remotion 4.0.549, `remotion.json` → MP4 | PASS: 62,74 s, h264 + aac 48 kHz, phụ đề đúng người nói. 56 s render ở 960×540 |
| Claude Code tự gọi skill | PASS: phiên mới gọi `Skill vieneu-tts`, chạy narrate, QA PASS |

Sản phẩm mẫu ở `deliverables/vieneu-tts/`: video Remotion, narration.mp3, SRT, QA report và kịch bản.

## 5. Giới hạn
- Whisper small hay nghe sai dấu tiếng Việt. QA bằng ASR bắt được lỗi thiếu chữ, đọc lảm nhảm hoặc sai số, nhưng **không** bắt được lỗi dấu. Các đoạn bị gắn cờ vẫn cần người nghe lại.
- Cập nhật sau thử nghiệm Whiteboard:
  - Trước khi so sánh, QA gộp các phụ âm đầu mà Whisper hay nhầm (gi/r→d, tr→ch, s→x).
  - Đoạn nào trượt thì được Whisper medium nghe lại lần hai. Đoạn chỉ bị gắn cờ khi cả hai model đều trượt.
  - Tên nước ngoài (vd. Rayleigh) nên thêm vào lexicon (`Rây-lây`).
  - Bài 39 s đạt QA ngay lần đầu, độ khớp ASR trung bình 0,954.
- Cue cảm xúc `[cười]` và `[thở dài]` còn thử nghiệm.
- RTF khoảng 0,6 nghĩa là phim 30 phút cần khoảng 18–20 phút tổng hợp, chưa tính ASR.
- **Remotion** chỉ miễn phí cho cá nhân hoặc công ty tối đa 3 nhân viên. Công ty lớn hơn phải mua license.

## 6. Rollback
```bash
rm -rf ~/.claude/skills/vieneu-tts ~/.local/share/vieneu-tts
```
Muốn xoá thêm model đã tải: `~/.cache/huggingface/hub/models--pnnbao-ump--VieNeu-TTS-v3-Turbo`, `models--OpenMOSS-Team--MOSS-Audio-Tokenizer-Nano*` và `models--Systran--faster-whisper-small`, `models--Systran--faster-whisper-medium`.
