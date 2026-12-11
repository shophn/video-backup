# Pilot "Tí và Văn Miếu" (Comic History, 57 s)

Video thử cho Task 4 (nhân vật nhất quán qua nhiều cảnh) và Task 5 (video 60 giây có giọng nhiều vai, nhạc nền theo
bối cảnh, hiệu ứng âm thanh, tự giảm nhạc khi có lời). Làm hoàn toàn offline trên CPU, không API trả phí.

| Phần | Công cụ | Kết quả |
|---|---|---|
| Giọng | vieneu-tts: người dẫn Thanh Bình, Tí do Quỳnh Anh | 54,04 s, 14 câu, QA PASS, độ khớp ASR 0,912 (`qa/voice_qa_report.md`) |
| Hình | sdcpp-image, FLUX.2 [klein] 4B: character sheet 1024×576 + 3 cảnh 768×432 có tham chiếu | Nhân vật giữ đúng mặt, tóc, áo chàm 3 cúc, khăn đỏ, quần kaki, dép (`images/`) |
| Chuyển động | film-studio `kenburns.sh` | 6 đoạn, 57,0 s |
| Nhạc | acestep-music, dân gian (đàn tranh, sáo trúc), seed 42 | 57,0 s, nhạc còn chạy tới 58,33 s nên có nhạc dưới thẻ kết (`qa/music_bed.json`) |
| Hiệu ứng | film-studio `sfx_track.py`, bộ SFX tự tổng hợp bằng FFmpeg | 7 tiếng: lật trang, chuông, gió lướt, chuông gió, bút lông (`sfx.json`) |
| Ghép | film-studio `assemble.sh`, nhạc −12 dB, ducking | −14,0 LUFS, true peak −1,7 dBTP, phụ đề mềm tiếng Việt |
| QA | film-studio `qa_film.py` | PASS 9/9 cho bản 1080p và 720p (`qa/`) |

- `Ti-va-Van-Mieu_pilot_16x9_720p.mp4`: bản 720p lưu trong repo (bản 1080p 23 MB đã gửi trực tiếp).
- `make_pilot.sh`: dựng lại toàn bộ từ `script.md` và `sfx.json` bằng các skill đã cài.
- Giới hạn: chữ thư pháp trên giấy đỏ ở cảnh 3 là chữ giả (model ảnh không viết được chữ thật); Khuê Văn Các do model
  vẽ chỉ gần đúng. Phim lịch sử phát hành nên ghi "hình minh hoạ".
- Ghi công: VieNeu-TTS (Apache-2.0), FLUX.2 [klein] 4B (Apache-2.0), ACE-Step 1.5 (MIT), Inter (OFL).
