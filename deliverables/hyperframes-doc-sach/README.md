# Mẫu hyperframes-kinetic: "Ba thói quen đọc sách" (31,2 s)

Dựng bằng một lệnh `kinetic.py` từ giọng đọc vieneu-tts và `scenes.json`, render bằng HyperFrames CLI 0.10.33
(offline, telemetry tắt), nhạc lo-fi từ acestep-music, master −14 LUFS bằng `finish.sh`.

| File | Khổ | Render | QA (`qa_film.py`) |
|---|---|---|---|
| `Ba-thoi-quen-doc-sach_916.mp4` | 1080×1920 (Shorts, theme night) | 37,1 s | PASS 9/9, −13,9 LUFS, peak −2,8 dBTP |
| `Ba-thoi-quen-doc-sach_169.mp4` | 1920×1080 (theme paper) | 40,2 s | PASS 9/9, −13,9 LUFS, peak −2,8 dBTP |

Bản dựng đầu trượt QA vì đứng hình 4,4 s (giây 7,3–11,7). `kinetic.py` nay cho mỗi cảnh chuyển động đẩy chậm 4 %,
chữ vẫn trong vùng an toàn Shorts (check báo 0 cảnh báo safe-area).
