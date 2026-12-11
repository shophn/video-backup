# Nâng cấp phim 3D Shorts bằng Blender (CPU): so sánh A/B trên XB-001

Ngày 2026-12-11. Cùng kịch bản, cùng giọng và nhạc của PHIM 2 "Xin Đất Làm Nhà" (Xiển Bột). Chỉ thay phần hình.

- **Bản cũ (A):** workflow `shorts-3d.yml`, three.js cine3d kit, render trong Chromium.
- **Bản nâng cấp (B):** workflow thử nghiệm `shorts-3d-blender.yml`, Blender 5.3.1 (bpy) Cycles CPU với
  MPFB2 + tài sản MakeHuman CC0, chất liệu Poly Haven CC0, khẩu hình Rhubarb Lip Sync.

## Công cụ và giấy phép

| Công cụ | Phiên bản | Giấy phép | Dùng thương mại | Vai trò |
|---|---|---|---|---|
| Blender `bpy` | 5.3.1 (PyPI) | GPL-3.0; ảnh render thuộc người dùng | Có | Dựng cảnh, Cycles CPU, OIDN khử nhiễu |
| MPFB2 | `3dd4b20` | GPL-3.0 (add-on); tài sản và nhân vật xuất ra CC0 | Có | Thân người, mặt, da SSS, rig, viseme |
| MakeHuman system assets, visemes01, faceunits01, hair01 | gói 2026 | CC0 | Có | Da, mắt, lông mày, răng, tóc |
| Poly Haven | API 2026-12 | CC0 | Có | Vải, gỗ, tường, đất |
| Rhubarb Lip Sync | 1.14.0 | MIT | Có | Viseme từ file giọng (nhận dạng phonetic) |

Không dùng API trả phí, không GPU, không thuê máy. Render chạy trên máy GitHub Actions miễn phí của repo công khai.

## Lần render 1: run 48839021514

| Hạng mục | Bản cũ (three.js) | Bản nâng cấp (Blender) |
|---|---|---|
| QA kỹ thuật (9 mục) | PASS 9/9 | PASS 9/9 |
| Thời lượng, khung | 43,53 s, 1306 khung | 43,53 s, 1306 khung |
| Âm lượng, đỉnh | −14,0 LUFS, −1,4 dBFS | −14,0 LUFS, −1,4 dBFS (cùng âm thanh) |
| Đoạn đen, đứng hình | 0, 0 | 0, 0 |
| Retention-oracle | 54/100 | 55/100 |
| Thời gian render hình | cả phim 21 phút, 13 job, 86 phút máy (gồm kịch bản, giọng, nhạc) | 56 phút, 18 máy, 628 phút máy (chỉ hình) |
| Tốc độ | (Chromium, không đo riêng) | 15,7–34,8 s/khung ở 720×1280, 16 spp, 4 vCPU |
| RAM đỉnh | (không đo) | 3.759.080–4.217.604 kB mỗi máy |

Nhận xét mỹ thuật lần 1 (xem từng khung):

- **Nhân vật:** mặt người thật thay đầu ma-nơ-canh gỗ, da có tán xạ, có tuổi và nét mặt khác nhau. Tốt hơn rõ.
- **Ánh sáng:** bóng mềm, có chiều sâu và nhoè hậu cảnh. Tốt hơn rõ.
- **Khẩu hình:** miệng mở theo lời (thấy răng, môi). Bản cũ chỉ đóng mở đơn giản.
- **Chất liệu:** vải có sợi, tường, đất, mái ngói có vân. Tốt hơn.
- **Lỗi:**
  - Khăn xếp quá to, đặt thấp, che lông mày và mắt.
  - Ria là sợi mảnh, nhìn nghiêng chọc ra ngoài má.
  - Phụ đề và tiêu đề đốt vào hình chỉ bằng khoảng 2/3 bản cũ (cỡ chữ ASS tính cả hộp dòng).
  - Áo quan thiếu miếng bổ tử hình hạc.

Kết luận lần 1: **chưa PASS mỹ thuật**, chưa áp dụng.

## Sửa sau lần 1 (commit `531c2c5`)

- Khăn xếp: ống vải mảnh hơn (0,0085 m), vòng thấp nhất nằm trên chân tóc, đỉnh khăn có lớp vải đậy kín.
- Ria: bắt đầu dưới mũi, ôm theo mặt về phía sau, dày hơn, ngắn hơn.
- Phụ đề: nhân cỡ chữ ASS với tỉ lệ hộp dòng của font (Be Vietnam Pro 1,526; Cormorant 1,38) để bằng bản cũ.

Đã kiểm bằng ảnh tĩnh trên máy trước khi render lại (540×960, 16 spp, dựng cảnh 23,5 s, 4 ảnh trong 74 s).

## Lần render 2: run 48851634097

| Hạng mục | Bản cũ (three.js) | Bản nâng cấp lần 2 (Blender) |
|---|---|---|
| QA kỹ thuật (9 mục) | PASS 9/9 | PASS 9/9 |
| Thời lượng, khung | 43,53 s, 1306 khung | 43,53 s, 1306 khung |
| Âm lượng, đỉnh | −14,0 LUFS, −1,4 dBFS | −14,0 LUFS, −1,4 dBFS (cùng âm thanh) |
| Retention-oracle | 54/100 | 55/100 |
| Thời gian | 21 phút cả phim | 54 phút 39 giây (18:50:05 → 19:44:44 UTC), 19 job, 661 phút máy |
| Tốc độ | (không đo riêng) | 17,0–45,5 s/khung ở 720×1280, 16 spp, 4 vCPU |
| RAM đỉnh | (không đo) | 3.797.244–4.226.660 kB mỗi máy |

Mỹ thuật lần 2 (6 khung 4, 9, 15, 21, 27, 33 s): khăn xếp ôm đầu, đỉnh kín, lộ trán, mắt và lông mày; ria gọn dưới mũi,
nhìn nghiêng không chọc ra ngoài; phụ đề bằng cỡ bản cũ. Còn lại: hai chấm tóc đen lộ qua đỉnh khăn màu nâu của
một nhân vật; áo quan chưa có bổ tử.

**Kết luận: PASS** (kỹ thuật 9/9, mỹ thuật đạt, lỗi nhỏ đã ghi). Áp dụng cho phim 3D tiếp theo bằng
`shorts-3d-blender.yml`; workflow cũ giữ làm dự phòng. Chi phí: 0 USD (máy GitHub của repo công khai), đổi lại thời
gian render dài gấp khoảng 2,6 lần và gấp khoảng 7,7 lần phút máy.

## Cách dùng

```bash
# 1. Viseme từ giọng của phim (cần timeline.json, segments.json của phim)
python3 skills/film-studio/cine3d/shorts/blender/rhubarb_visemes.py FILM_DIR
# 2. Render trên GitHub (18 máy), tag là tên lần chạy
gh api -X POST repos/shophn/video-backup/actions/workflows/shorts-3d-blender.yml/dispatches \
  -f ref=<nhánh> -f "inputs[film_b64]=$(tar -C FILM_DIR -czf - timeline.json segments.json visemes.json | base64 -w0)" -f "inputs[tag]=<tag>"
# 3. Tiêu đề, phụ đề, thẻ kết đốt vào hình
python3 skills/film-studio/cine3d/shorts/blender/ass_overlay.py FILM_DIR --fonts <thư mục font của kit>
```

Ghép: nối các đoạn `bl-<tag>-rN` theo thứ tự `segments.json`, đốt `overlay.ass`, lấy âm thanh của bản master,
mã hoá H.264 High CRF 18, BT.709. Ảnh tĩnh kiểm tra trên máy:
`python bl_shorts.py FILM_DIR OUT --pack series/XB.json --stills 4,9,15 --w 540 --h 960`.

## Rollback

Workflow cũ `shorts-3d.yml` không bị sửa. Bỏ bản nâng cấp: không gọi `shorts-3d-blender.yml`. Bản sao lưu trước khi sửa
`bl_shorts.py` và `ass_overlay.py` nằm trong lịch sử git (commit trước `531c2c5`).
