# Làm phim hàng loạt (Film batch)

Mỗi phim: Claude API viết kịch bản (một lần gọi), máy miễn phí của GitHub đọc giọng, vẽ ảnh, tạo nhạc, ghép và QA.
Không dùng quota Claude Code. Chi phí duy nhất là tiền Claude API, nằm trong ngân sách chủ repo duyệt.

## Dùng nhanh (trên điện thoại, gõ trong phiên Claude Code)

| Câu lệnh | Claude làm gì |
|---|---|
| Gửi file Excel + "Làm phim theo file này" | Đọc file, báo số phim, tổng phút, chi phí API ước tính; bạn duyệt số tiền một lần là chạy |
| "Báo cáo phim" | Bảng tiến độ: phim xong, phim lỗi, chi phí đã dùng, chỗ tải phim |
| "Dừng làm phim" / "Chạy tiếp" | Dừng sau lô đang chạy / chạy tiếp từ phim chưa làm |
| "Xuất Excel kết quả" | File Excel mới có trạng thái, tiêu đề, QA, link từng phim |

File Excel chỉ cần cột **Chủ đề** (nên có **Thời lượng**). Mẫu: `films/MAU-DANH-SACH-PHIM.xlsx`.

## Chi tiết các bước (Claude tự làm)

1. **Nhập danh sách** (Claude Code làm khi bạn gửi file Excel vào phiên):
   `python3 skills/film-studio/scripts/film_queue.py import danh-sach.xlsx films/queue/<tên>.json`
   Tự nhận cột tiếng Việt hoặc tiếng Anh: Chủ đề / Tên phim / Tiêu đề, Thời lượng (`8 phút`, `8-10`, `08:30`),
   Thể loại / Kiểu, Ghi chú, Series, Tập, Trạng thái (dòng "Đã xong" được bỏ qua). Cột khác thành ghi chú cho đạo diễn.
2. **Ước tính và duyệt ngân sách**: `film_queue.py estimate ...` cho chi phí API (Opus, Sonnet, Haiku) và số giờ máy.
   Hàng đợi mới có ngân sách 0 USD: không phim nào gọi API cho tới khi chủ repo duyệt (`film_queue.py budget ... 50`).
3. **Chạy**: đẩy `films/batches/active.json`, ví dụ
   `{"queue": "films/queue/<tên>.json", "count": 3, "parallel": 3, "per_job": 4, "chain": true, "retry": true}`
   - `count`: số phim mỗi lô; `parallel`: số phim làm cùng lúc; `per_job`: số ảnh mỗi máy vẽ;
   - `chain`: xong lô tự chạy lô tiếp; `retry`: phim lỗi được làm lại một lần (dùng lại kịch bản, không tốn tiền).
4. **Lấy phim**: mỗi lô là một lần chạy của workflow `Film batch` (tab Actions). Phim nằm ở mục Artifacts, tên
   `<key>-<tên phim>` (ví dụ `f001-Su-tich-Ho-Guom`), giữ 30 ngày. Kèm `youtube.txt` (tiêu đề, mô tả có ghi công,
   thẻ, dữ kiện cần kiểm tra), phụ đề `.srt`, báo cáo QA.
5. **Theo dõi**: `films/queue/<tên>.json` ghi trạng thái từng phim; `films/out/<tên>/<key>/` giữ kịch bản, phụ đề,
   gói YouTube và QA. `film_queue.py status` hoặc `export` (ra file Excel mới) để xem tổng.

## Trạng thái phim

- `todo`: chưa làm. `done`: xong, QA đạt. `review`: xong, QA đạt, nhưng vài câu giọng đọc máy nghe không khớp:
  nghe lại các câu ghi trong `report.md` trước khi đăng. `failed`: lỗi (ghi bước lỗi), được làm lại nếu `retry`.
- `skip`, `hold`: không làm (đánh dấu bằng `film_queue.py mark`).

## Dừng

`"chain": false` trong `active.json`, hoặc `"paused": true` trong file hàng đợi, hoặc `film_queue.py mark ... hold`.

## Giới hạn

- Kiểu hình qua API: comic-history, storybook, manga, documentary. Whiteboard, 3D, khoa học có công thức chưa có
  trong quy trình này (dùng skill riêng trong phiên Claude Code).
- Repo đang công khai: hàng đợi và kịch bản trong `films/` ai cũng đọc được.
