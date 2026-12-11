# Yêu cầu làm phim qua Claude API

Mỗi file `.json` mới trong thư mục này (trên nhánh làm việc) chạy workflow `Film via Claude API`:

```json
{"topic": "Chủ đề phim", "seconds": 60, "style": "comic-history", "model": "opus", "notes": "ghi chú cho đạo diễn"}
```

- `seconds`: 20–1800. `style`: comic-history, storybook, manga, documentary. `model`: opus, sonnet, haiku.
- Sau khi workflow có trên nhánh `main`, cách dễ nhất trên điện thoại là mở issue tiêu đề `Phim: <chủ đề>`
  (chỉ chủ repo mới kích hoạt được); các dòng `thời lượng: 2 phút`, `kiểu: storybook`, `model: sonnet` trong phần mô
  tả là tuỳ chọn.
