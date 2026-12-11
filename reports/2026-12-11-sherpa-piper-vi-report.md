# Báo cáo: giọng Piper tiếng Việt (sherpa-onnx) — cài đặt, QA và tích hợp

Ngày: 2026-12-11 · Máy: container Linux 4 CPU (AVX-512 VNNI), 16 GB RAM, không GPU · Chạy hoàn toàn offline (mạng bị tắt bằng `unshare -n` khi tổng hợp).

## Kết luận

| Hạng mục | Kết quả |
|---|---|
| Cài đặt và chạy offline trên CPU | **PASS** |
| Chất lượng giọng để làm phim phát hành | **FAIL**: phát âm kém rõ hơn VieNeu rõ rệt, 3/3 đoạn trượt cổng QA |
| Dấu thanh | **PASS**: 96,4 % so với 96,5 % của VieNeu |
| Tốc độ tổng hợp | **PASS**: nhanh hơn VieNeu 7–8 lần |
| Giấy phép thương mại | **CHƯA RÕ**: giọng được tinh chỉnh từ một giọng tiếng Anh mà dữ liệu chỉ cho phép nghiên cứu |
| Tích hợp vào pipeline | Chỉ làm **giọng nháp** (tùy chọn, không mặc định). Giọng chính vẫn là VieNeu. |
| Thay giọng phim đã dựng mà không render lại hình | **PASS**: lệnh `revoice` mới, hình giữ nguyên từng bit |

Vì giọng chưa đạt chuẩn và giấy phép chưa rõ, mình **không** đưa Piper thành giọng sản xuất. Nó có sẵn dưới tên `VAIS-1000` để dựng nháp, canh thời lượng và xem trước, sau đó lồng lại bằng VieNeu qua `revoice`.

## 1. Tải về và kiểm tra

Nguồn: GitHub Releases của k2-fsa/sherpa-onnx (tag `tts-models`), không qua Hugging Face.

| File | Kích thước (byte) | sha256 |
|---|---|---|
| vits-piper-vi_VN-vais1000-medium.tar.bz2 | 67,154,040 | fa1367710767d36ed5cf13b4a449e20c35ffd12791c2e47c2e64142bfa55551a |
| lexicon-vi.txt | 403,469 | c9ba2697952d3bc68d3edb4faa83e6ba93d1d7ec799ee18db1c7b89d4163cddb |
| vietnamese-tn.tar.bz2 | 67,428 | 64c95ca7fe1f1f2800bc0c03aac0c70e268f53f314ea00bc9bf6e74cf8361737 |

- Model `vi_VN-vais1000-medium.onnx`: 63,149,198 byte, 22.050 Hz, 1 giọng nữ miền Bắc, piper 1.0.0.
- `lexicon-vi.txt`: 17.725 âm tiết, sinh bằng espeak-ng giọng `vi`.
- `vietnamese_tn.fst`: chuẩn hóa số, ngày, tiền, phần trăm.
- sherpa-onnx 2.0.4 (PyPI; tag v2.0.4 = commit 4d40f91e0ddedf4bc7937aee5a2ca5862785a745), Apache-2.0, © 2023-2025 Xiaomi Corporation.

## 2. Giấy phép và ghi công

- **MODEL_CARD** trong gói: dataset VAIS-1000, giấy phép CC BY 4.0, "Finetuned from U.S. English lessac voice (medium quality)".
- **Không có file LICENSE** trong gói tải về.
- Bộ sưu tập rhasspy/piper-voices gắn nhãn MIT. Mã Piper (rhasspy/piper) là MIT.
- **VAIS-1000**: Truong Do (VAIS), IEEE DataPort, DOI 10.21227/H2B887, CC BY 4.0. Bắt buộc ghi công. Dòng ghi công đề xuất cho mô tả video:
  > Giọng đọc tổng hợp huấn luyện trên bộ dữ liệu VAIS-1000 (Truong Do, VAIS, CC BY 4.0, DOI 10.21227/H2B887).
- **Rủi ro**: giọng gốc Piper `en_US lessac medium` "Trained from scratch" trên dữ liệu Blizzard 2013 Lessac. Giấy phép của dữ liệu này (https://www.cstr.ed.ac.uk/projects/blizzard/2013/lessac_blizzard2013/license.html) chỉ cho "Research Purposes only" và loại trừ "any commercial purpose". Chưa có kết luận pháp lý về việc hạn chế này có áp dụng cho giọng tinh chỉnh từ trọng số đó hay không.
- Ghi công đầy đủ: `skills/vieneu-tts/NOTICE.md` và `~/.local/share/sherpa-tts/models/ATTRIBUTION.md`.

## 3. Hai phát hiện kỹ thuật quan trọng

1. **Chế độ lexicon bỏ qua im lặng mọi từ không có trong từ điển.** Ví dụ: "nitơ", "oxy", "Rayleigh", "VieNeu", "TP.HCM" và cách viết có gạch nối như "Diu-túp" bị bỏ, không báo lỗi. Cách xử lý trong `vntts.py`:
   - đổi gạch nối thành khoảng trắng;
   - tách từ lạ thành các âm tiết có trong từ điển ("nitơ" → "ni tơ", "oxy" → "o xy");
   - từ còn lại thì cảnh báo trước khi đọc và QA gắn cờ `oov_…`.
   Lexicon dùng chung có thêm: `TP.HCM`, `TP. HCM` → "Thành phố Hồ Chí Minh", `COVID-19` → "Cô-vít mười chín". `Wi-Fi` đổi thành "Oai-phai", đọc như cũ nhưng là âm tiết Piper biết.
2. **sherpa-onnx 2.0.4 không còn frontend espeak-ng.** Thử chế độ `data_dir=espeak-ng-data` thì báo "no lexicon, and no frontend available" và trả về âm thanh rỗng. Vì vậy lexicon là chế độ duy nhất.

## 4. Thử nghiệm: 3 đoạn kể chuyện 33–36 giây

Kịch bản (trong `deliverables/sherpa-piper-vi/scripts/`):
1. Sự tích hồ Hoàn Kiếm: truyện cổ, nhiều từ cổ và dấu thanh.
2. Gánh xôi của bà Tư: số, ngày, giờ, tiền và phần trăm (15/03/2026, 5h30, 500đ, 25.000đ, 20%, 6h).
3. Vì sao lá cây đổi màu: khoa học, câu hỏi, `[nghỉ: 0.5]`, hai từ mượn qua lexicon dự án (carotenoid, anthocyanin).

Đối chứng: cùng kịch bản đọc bằng VieNeu v3 Turbo giọng **Ngọc Linh** (nữ, Bắc, kể chuyện), cùng pipeline, cùng QA.

Chấm điểm bằng `tools/compare_voice.py`: faster-whisper **medium** nghe lại từng câu, so với kịch bản đã chuẩn hóa, giữ nguyên dấu và phụ âm đầu.

| Đoạn | Giọng | Thời lượng | Tổng hợp | RTF | Lỗi âm tiết | Đúng dấu thanh | Nghỉ ở dấu phẩy (trung vị) | Âm tiết/giây | Biên độ cao độ | Cổng QA |
|---|---|---|---|---|---|---|---|---|---|---|
| 01 Hồ Hoàn Kiếm | Piper VAIS-1000 | 32,93 s | 4,2 s | 0,128 | 22,3 % | 93,5 % | 80 ms | 4,44 | 10,0 st | FAIL (4 câu) |
| 01 Hồ Hoàn Kiếm | VieNeu Ngọc Linh | 35,97 s | 31,2 s | 0,867 | 13,1 % | 95,0 % | 140 ms | 4,00 | 8,6 st | FAIL (1 câu) |
| 02 Gánh xôi | Piper VAIS-1000 | 33,77 s | 2,8 s | 0,083 | 14,5 % | 97,5 % | 100 ms | 4,48 | 11,2 st | FAIL (1 câu) |
| 02 Gánh xôi | VieNeu Ngọc Linh | 35,06 s | 22,2 s | 0,633 | 8,0 % | 96,9 % | 180 ms | 4,24 | 9,0 st | PASS |
| 03 Lá đổi màu | Piper VAIS-1000 | 33,92 s | 2,8 s | 0,083 | 14,7 % | 98,3 % | 100 ms | 4,59 | 12,5 st | FAIL (1 câu) |
| 03 Lá đổi màu | VieNeu Ngọc Linh | 35,16 s | 20,9 s | 0,594 | 8,8 % | 97,6 % | 120 ms | 4,39 | 9,0 st | PASS |
| **Trung bình** | **Piper** | | | **0,098** | **17,2 %** | **96,4 %** | | **4,50** | | **0/3** |
| **Trung bình** | **VieNeu** | | | **0,698** | **10,0 %** | **96,5 %** | | **4,21** | | **2/3** |

Ghi chú:
- "Lỗi âm tiết" = (thay + xóa + chèn) / số âm tiết của kịch bản, theo whisper-medium. Whisper cũng nghe nhầm giọng tốt, nên chỉ có ý nghĩa khi so sánh tương đối. Đoạn 01 trượt cả hai giọng vì Whisper khó với từ cổ.
- "Biên độ cao độ" = khoảng P5–P95 của F0 tính bằng semitone (librosa pyin).
- Chỉ tổng hợp (không QA), đoạn 02: Piper **4,8 s, 0,4 GB RAM**; VieNeu **22,7 s, 1,0 GB RAM**. Có QA thì RAM đỉnh khoảng 3,3–4,0 GB, phần lớn do whisper.

### Theo từng tiêu chí

- **Phát âm**: Piper yếu ở phụ âm cuối và một số vần. Ví dụ (kịch bản → nghe được): giặc → "giặt", gươm → "gương/cơm", chuôi → "chuối", hôm → "hùng", gánh → "cánh", gói → "khói", lục → "luộc", diệp → "diệt", chục → "chuột". VieNeu cũng bị Whisper nghe nhầm vài từ cổ (gươm → "gơm", chuôi → "chuối") nhưng ít hơn khoảng 40 %.
- **Dấu thanh**: ngang nhau (96,4 % so với 96,5 % số âm tiết đúng phần vần mà vẫn đúng dấu).
- **Số, ngày, tiền**: FST đọc đúng. Whisper nghe lại thành "ngày 15 tháng 3 năm 2026", "5 giờ 30", "500 đồng", "20%", "6 giờ".
- **Ngắt nghỉ**: nghỉ giữa câu do pipeline quyết định nên như nhau. Nghỉ ở dấu phẩy của Piper ngắn (80–100 ms so với 120–180 ms), nghe hơi vội.
- **Tốc độ đọc**: Piper nhanh hơn khoảng 7 % (4,5 so với 4,2 âm tiết/giây). Vẫn nằm trong ngưỡng 2,5–8,5.
- **Độ tự nhiên**: không có cách đo khách quan đáng tin. Cao độ của Piper dao động rộng hơn (10–12,5 so với 8,6–9 semitone), không đều đều. Cần người nghe trực tiếp file mẫu để chấm.

### Thử tinh chỉnh (không cải thiện)

| Thiết lập (noise / noise_w / length) | Lỗi âm tiết đoạn 01 | Dấu thanh |
|---|---|---|
| 0,667 / 0,8 / 1,0 (mặc định model card) | 22,3 % | 93,5 % |
| 0,4 / 0,6 / 1,1 | 26,9 % | 90,6 % |
| 0,333 / 0,5 / 1,15 | 22,3 % | 93,5 % |

- `length_scale` gần như không đổi tốc độ (1,2 chỉ dài thêm 5 %).
- `silence_scale` không ảnh hưởng tới model VITS.
- Tách câu tại dấu phẩy làm cụm ngắn đọc kém hơn ("Một hôm," → "thua thủ").
- Kết luận: giữ thông số mặc định.

## 5. Tích hợp

Skill `vieneu-tts` (sao lưu trước khi sửa: `~/.local/share/vieneu-tts/backups/vieneu-tts-skill-20261211T090411Z.tar.gz`):

- **Giọng `VAIS-1000`**: dùng được ở mọi lệnh (`narrate`, `lines`, `qa`) và trộn được với giọng VieNeu trong cùng kịch bản. Mỗi engine chỉ nạp khi cần. Mặc định vẫn là VieNeu "Hải Đăng"; lệnh cũ chạy y như trước. Đã kiểm tra lại `narrate` với Ngọc Linh và Thiện Minh, `lines` với một câu VieNeu và một câu Piper.
- **Lệnh `revoice`**: thay giọng phim đã dựng mà không render lại hình.
  - Mỗi câu mới bắt đầu đúng chỗ câu cũ (vì hình đã cắt theo mốc đó).
  - Câu nào dài tới mức lấn câu sau thì được tăng tốc, tối đa 1,12×.
  - Luồng video được chép nguyên (QA so md5), rồi ghép tiếng mới, nhạc nền ducking và phụ đề làm lại.
  - Không bao giờ ghi đè file gốc.
- `install.sh --piper`: cài sherpa-onnx 2.0.4 vào venv có sẵn và tải 3 file từ GitHub Releases, kiểm tra sha256 rồi mới giải nén. Chạy lại không tải lại. Đã thử cài mới vào thư mục trống: mã băm khớp.
- Không cài trùng thư viện: sherpa-onnx dùng chung venv với VieNeu (numpy, soundfile, soxr). Venv riêng tạo lúc đầu đã xóa. Hai bản ONNX Runtime (của VieNeu 1.32.0 và trong sherpa) chạy chung một tiến trình không lỗi.

### Demo thay giọng

Phim `bau-troi-xanh_whiteboard_16x9.mp4` (giọng Thiện Minh) → `revoice-demo/bau-troi-xanh_16x9_giong-VAIS1000.mp4`:
- Hình giữ nguyên từng bit (md5 luồng video trùng).
- Thời lượng 38,909 s / gốc 38,909 s.
- −13,9 LUFS, peak −3,0 dBFS.
- 0 câu lấn; 2 câu tăng tốc, tối đa 1,003×.
- Mất 8,3 s, RAM 166 MB.
- File gốc không đổi: md5 d49ed37665b9cfce21d2960bfbae2dde trước và sau.
- Giọng mới qua QA: PASS, ASR trung bình 0,895.

## 6. Lưu model để dùng lại

- Máy này: `~/.local/share/sherpa-tts/models/` (82 MB), kèm `SHA256SUMS`, `SHA256SUMS.downloads` và `ATTRIBUTION.md`.
- Container sẽ bị thu hồi, nên **model không đưa lên repo**: repo đang public và giấy phép trọng số chưa rõ. Thay vào đó `install.sh --piper` tải lại đúng phiên bản và kiểm tra sha256.
- Bản sao skill đã sửa: `skills/vieneu-tts/` trong repo. Muốn cài lại trên máy mới:

```bash
cp -a skills/vieneu-tts ~/.claude/skills/
```
```bash
sh ~/.claude/skills/vieneu-tts/scripts/install.sh models
```
```bash
sh ~/.claude/skills/vieneu-tts/scripts/install.sh --piper
```

## 7. Cách dùng

```bash
VNTTS="$HOME/.local/share/vieneu-tts/venv/bin/python $HOME/.claude/skills/vieneu-tts/scripts/vntts.py"
```
```bash
$VNTTS narrate kich-ban.md nhap/ --voice VAIS-1000          # bản nháp nhanh để canh hình
```
```bash
$VNTTS narrate kich-ban.md that/ --voice "Ngọc Linh"        # bản phát hành
```
```bash
$VNTTS revoice phim-nhap.mp4 nhap/ that/ phim.mp4 --music nhac.wav --music-db -24
```

Kịch bản có `[giọng: …]` thì dòng đó thắng `--voice`. Khi đổi giọng, sửa cả dòng này.

## 8. Rollback

Khôi phục skill:
```bash
rm -rf ~/.claude/skills/vieneu-tts
```
```bash
tar -C ~/.claude/skills -xzf ~/.local/share/vieneu-tts/backups/vieneu-tts-skill-20261211T090411Z.tar.gz
```

Gỡ sherpa-onnx và model:
```bash
uv pip uninstall --python ~/.local/share/vieneu-tts/venv/bin/python sherpa-onnx sherpa-onnx-core
```
```bash
rm -rf ~/.local/share/sherpa-tts
```

Danh sách gói venv trước khi sửa: `~/.local/share/vieneu-tts/backups/venv-freeze-20261211T090411Z.txt`.

## 9. File trong repo

- `deliverables/sherpa-piper-vi/samples/`: 3 đoạn Piper và 3 đoạn VieNeu đối chứng (MP3).
- `deliverables/sherpa-piper-vi/qa/`: báo cáo QA từng đoạn, `compare_whisper-medium.json` (kèm danh sách lỗi), `compare_tuning.json`, số đo thời gian/CPU/RAM.
- `deliverables/sherpa-piper-vi/revoice-demo/`: phim đã thay giọng, báo cáo revoice, phụ đề mới.
- `deliverables/sherpa-piper-vi/tools/compare_voice.py`
- `skills/vieneu-tts/`: bản sao skill đã cập nhật.

## Việc vượt quyền, phát sinh chi phí hoặc có rủi ro

1. **Giấy phép giọng VAIS-1000 chưa rõ cho mục đích thương mại** (gốc lessac chỉ cho nghiên cứu). Đừng đăng video kiếm tiền dùng giọng này cho tới khi bạn chấp nhận rủi ro hoặc có ý kiến pháp lý. Nếu vẫn dùng, phải ghi công VAIS-1000 (CC BY 4.0).
2. **Repo `shophn/video-backup` đang public.** File mẫu và bản sao skill trong repo ai cũng xem được. Không có khóa hay token nào trong đó (đã quét).
3. **Container tạm thời**: model trong `~/.local/share` sẽ mất khi phiên kết thúc. Phải chạy lại `install.sh --piper` (khoảng 70 MB tải từ GitHub).
4. Chi phí: 0 đồng. Không dùng API trả phí. Lượt nghe lại bằng Whisper chạy local.
5. Độ tự nhiên chỉ đo gián tiếp. Cần người nghe 6 file mẫu để chốt.
