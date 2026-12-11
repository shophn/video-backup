# Kiểm tra 8 bộ skill Blender / hoạt hình 3D (2026-12-11)

Đọc mã nguồn, không chạy script của repo. Clone ngày 2026-12-11. Môi trường đích: bpy 5.3.1 (Python 3.13), CPU 4 nhân, không GPU,
Cycles CPU + OpenImageDenoise, nhân vật MPFB2 2.0.18, tài nguyên Poly Haven (CC0), Rhubarb Lip Sync 1.14.0.

| Repo | Commit | Giấy phép | Bảo mật | Chỉ CPU | Phụ thuộc trả phí | Kết luận |
|---|---|---|---|---|---|---|
| studioigor/3d-animator-skill | 16919e1 (2026-10-14) | MIT | Chỉ tải mạng khi chạy `scripts/fetch_library.py`; dữ liệu phi thương mại cần cờ `--accept-noncommercial` (không bao giờ dùng) | Có | Không | **CÀI** (skill `3d-animator`) |
| MartinRapcan/blender-claude-skill | ae55304 (2026-11-13) | MIT | Sạch | Có (CI chạy pip bpy 5.0.1, 5.2.3) | Không | **CÀI** (skill `blender`) |
| EL4CTEO/blender-skills | 6a3a46f (2026-12-07) | MIT | Sạch khi chạy | Có (có nhánh CPU) | Không | **THAM KHẢO** (trùng nền tảng bpy với MartinRapcan) |
| DisturbedMediaGroup/claude-animation-skill | f7db48f (2026-08-31) | MIT | Sạch | Có, nhưng script dùng `action.fcurves` đã bị bỏ ở Blender 5.x | Không | **THAM KHẢO** (góc máy, nhịp chuyển động) |
| JCaraballo113/agent-skills `skills/blender-character` | bb9c9dc (2026-12-10) | **Không có file giấy phép** | `tools/gate.py` chạy mã trong file .blend; `tools/*.sh` ghép tham số vào mã Python | Một phần (cần Blender MCP, EEVEE) | ElevenLabs (tùy chọn) | **CHỈ Ý TƯỞNG**, không sao chép |
| RobLe3/cc-blender-skill | a2634b5 (2026-10-12) | MIT | Chỉ cho phép công cụ `mcp__blender__*` | Không (`cycles.device='GPU'`) | Hyper3D, Sketchfab qua MCP | **LOẠI** |
| mromidev/claude-blender-skills | 567116b (2026-10-25) | MIT | `tools/bridge.py` mở cổng 127.0.0.1:9876 chạy mã bất kỳ, không xác thực | Không (cần NVIDIA OptiX) | ElevenLabs | **LOẠI** |
| Griff2325/cartoon-motion | 96ea1b0 (2026-11-02) | MIT | Không có script | Không áp dụng (giả định MCP + tạo ảnh) | Không | **LOẠI** |

## Cách cài

`.claude/hooks/session-start.sh` tải hai skill ở đúng commit đã kiểm tra, mỗi phiên cloud, vào `~/.claude/skills/3d-animator` và
`~/.claude/skills/blender`. Bản cũ được chuyển sang `~/.claude/skills-backup/`, không xóa. Mã của hai repo không được chép vào repo này.

## Dùng phần nào

- `3d-animator`: `references/facial-animation.md` (đồng phát âm, biên độ hàm, lớp cảm xúc, mắt và đầu), `references/facial-rig.md`
  (có mục cho đầu MPFB), `references/performance.md` §7 (nói và nghe), `references/procedural.md` (look-at, IK), `references/qa.md`,
  `scripts/apply_face_curves.py` (đã dùng API channelbag của Blender 5.x).
- `blender`: quy tắc dùng data API thay vì operator khi chạy headless, `references/gotchas.md` (các thay đổi API 5.x),
  `scripts/lighting_presets.py` (studio, high/low key, golden hour, trời âm u, đêm; năng lượng theo kích thước chủ thể, màu AgX).
- Tham khảo (MIT, có thể trích kèm ghi công): EL4CTEO `blender-rendering` (adaptive sampling, OIDN với albedo+normal),
  `blender-lighting-lookdev` (ánh sáng ba điểm, ống kính 85–135 mm, độ sâu trường ảnh); DisturbedMediaGroup `references/cinematography.md`,
  `camera-moves.md`, `motion-principles.md`.
- Ý tưởng (không sao chép): JCaraballo `research/cartoon-mouth.md` (tách hàm và môi như JALI), `research/eye-animation.md` (giật mắt, chớp mắt).

## Chưa kiểm tra

Chưa đọc từng dòng `lipsync.py` (159 KB) của 3d-animator và thư mục `knowledge/` của RobLe3. Giấy phép bộ dữ liệu chuyển động lấy theo
metadata của repo, chưa đối chiếu nguồn gốc. Chưa chạy bộ test của hai skill trên bpy 5.3.1.
