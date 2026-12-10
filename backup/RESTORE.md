# Khôi phục video-youtube

Bản sao của `thuexemayhanoi/video-youtube` tại commit `5485dc6eb22706c0b6af0b8b5fbae191d5236289` trên `main` (2026-12-10 12:54:55 UTC). Gói Git giữ nguyên cây thư mục, nội dung, quyền thực thi, mã commit, 194 commit, 3 nhánh và 30 tag. Định dạng gói giữ các workflow dưới dạng dữ liệu cho đến khi khôi phục. Bản này gồm gói cơ sở trong `backup/` và gói cập nhật trong `backup/latest/`. Cần cả hai để khôi phục commit đã nêu.

- [REFS.txt](latest/REFS.txt) ghi nhánh, tag và mã commit cần đối chiếu.
- [FILES-main.txt](latest/FILES-main.txt) liệt kê 206 đường dẫn trên `main`.
- [FILES-history.txt](latest/FILES-history.txt) liệt kê 253 đường dẫn xuất hiện trong lịch sử các nhánh/tag được sao lưu.
- Gitleaks đã quét toàn bộ lịch sử và không phát hiện bí mật. Rà soát bổ sung không thấy file `.env`, private key hoặc Git LFS. `toon/keys/toon-pub.pem` là khóa công khai dùng để mã hóa đầu ra.

## Khôi phục cây Git

Từ một máy đã xác thực GitHub và có quyền đọc repo dự phòng, chạy lệnh sau trong một thư mục cha trống.

```bash
git clone https://github.com/shophn/video-backup.git
cat video-backup/backup/video-youtube.bundle.part-* > video-youtube.bundle
sha256sum -c video-backup/backup/video-youtube.bundle.sha256
git -C video-backup bundle verify "$PWD/video-youtube.bundle"
git clone --mirror video-youtube.bundle video-youtube-restored.git
cat video-backup/backup/latest/video-youtube-update.bundle.part-* > video-youtube-update.bundle
sha256sum -c video-backup/backup/latest/video-youtube-update.bundle.sha256
git -C video-youtube-restored.git bundle verify "$PWD/video-youtube-update.bundle"
git -C video-youtube-restored.git fetch "$PWD/video-youtube-update.bundle" \
  '+refs/heads/*:refs/heads/*' '+refs/tags/*:refs/tags/*'
git -C video-youtube-restored.git fsck --full --strict
git -C video-youtube-restored.git show-ref | diff -u video-backup/backup/latest/REFS.txt -
git clone video-youtube-restored.git video-youtube-restored
python -m unittest discover -v -s video-youtube-restored/tests -t video-youtube-restored
```

Trên repo GitHub khôi phục, tắt Actions trong lúc nạp nhánh để tránh các tác vụ kích hoạt khi push. Dùng repo khôi phục trống hoặc repo nguồn đã xác minh các ref. Đặt biến `RESTORE_REPO_URL` thành URL HTTPS hoặc SSH của repo đó. Tài khoản đẩy cần quyền ghi nội dung và workflow.

```bash
git -C video-youtube-restored.git push --atomic "$RESTORE_REPO_URL" \
  'refs/heads/*:refs/heads/*' 'refs/tags/*:refs/tags/*'
```

## GitHub Actions

Trong repo khôi phục, mở **Settings → Secrets and variables → Actions** và nhập giá trị từ nơi lưu trữ bảo mật.

| Repository secret | Workflow | Khi cần |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | `task.yml`, `toon.yml` | Dùng Claude API bằng khóa. Nếu dùng OIDC, cấu hình liên kết danh tính và các Variables bên dưới. |
| `PEXELS_API_KEY` | `task.yml` | Tìm ảnh minh họa Pexels. |
| `GOOGLE_TTS_API_KEY` | `render.yml`, `task.yml` | Kênh chọn Google Cloud Text-to-Speech. |
| `GDRIVE_RCLONE_TOKEN` | `render.yml`, `task.yml` | Tải video tự động lên Google Drive qua rclone. |
| `RCLONE_CONF` | `toon.yml` | Nội dung cấu hình rclone cho bước tải phim Toon lên Google Drive. |

- **Variables cho OIDC** gồm `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_ORGANIZATION_ID`, `ANTHROPIC_SERVICE_ACCOUNT_ID` và `ANTHROPIC_WORKSPACE_ID` khi cần. Cập nhật subject prefix `repo:OWNER/REPO:` và claim `repository_owner` trong quy tắc Anthropic theo repo khôi phục.
- **Variables tùy chọn** gồm `GDRIVE_FOLDER_ID`, `CLAUDE_MODEL` và `TOON_MODEL`. Xác nhận tài khoản Drive có quyền với thư mục đích. GitHub tự cấp `GITHUB_TOKEN` trong Actions theo quyền của từng job.
- **Giải mã bản render Toon** cần khôi phục riêng khóa riêng tư tương ứng từ nơi lưu trữ bảo mật, đặt đường dẫn qua `TOON_KEY` và trỏ `TOON_REPO` đến repo lưu release thực tế. Nếu dùng repo riêng tư, tải tài sản release bằng phiên GitHub đã xác thực.
- Gói Git giữ 30 tag. 30 bản phát hành GitHub và 90 tài sản đính kèm được quan sát tại thời điểm kiểm tra, cùng với lịch sử Actions, secrets, tệp chưa được Git theo dõi và dữ liệu Drive, nằm ngoài gói. Khi khôi phục sản xuất, cấp lại quyền cho các dịch vụ đó và khôi phục tài sản release từ nơi lưu trữ tương ứng.

## Kết quả kiểm tra

Đã ghép lại gói cơ sở gồm 15 phần và gói cập nhật gồm 17 phần, đối chiếu SHA-256, thử clone và nạp gói cập nhật, chạy `git fsck --full --strict` và xác nhận cả 33 ref khớp ảnh chụp repo nguồn. Cả 12 bài kiểm thử Python đều đạt. Đã kiểm tra cú pháp 9 script shell, 39 file JSON và 6 file YAML. Kiểm tra có gọi dịch vụ thật, chạy GitHub Actions và render sản xuất cần môi trường đã được cấu hình lại.
