# SKILLS_REGISTRY: skill sản xuất phim

Cập nhật: 2026-12-11. Trạng thái đầy đủ, giấy phép và benchmark nằm trong `MASTER_MATRIX.xlsx`.

## Cách skill được cài

- Mỗi phiên Claude Code trên cloud mở repo `shophn/video-backup` tự chạy `.claude/hooks/session-start.sh`. Hook chép các skill trong `skills/` của repo vào `~/.claude/skills/` và tải các skill bên thứ ba đã ghim commit. Người dùng không phải gõ lệnh nào.
- Hook chỉ chạy cho phiên mới **sau khi** nó nằm trên nhánh `main`.
- Engine và model nặng không cài sẵn. Mỗi skill có `scripts/install.sh`, Claude tự chạy lần đầu dùng (VieNeu ~3 GB, FLUX.2 klein 8,7 GB, ACE-Step 4,4 GB).
- **Sửa skill trong `skills/<tên>/` của repo, không sửa trong `~/.claude/skills/`.** Khi bản trong repo đổi, hook thay bản đã cài. Thư mục không do hook cài được chuyển sang `~/.claude/skills-backup/`, không bị xoá.

## Danh sách

| Skill | Dùng khi | Engine / model | Giấy phép | Trạng thái |
|---|---|---|---|---|
| `film-studio` | Làm phim, phim nhiều tập 8–30 phút, chọn style/công cụ | Điều phối các skill dưới, checkpoint, QA | Mã riêng; mẫu DirectorSKILL (MIT) | PASS |
| `vieneu-tts` | Giọng đọc tiếng Việt, nhiều nhân vật, SRT, mix nhạc có ducking | VieNeu-TTS v3 Turbo (vieneu 3.8.7), CPU | Apache-2.0 | PASS |
| `sdcpp-image` | Ảnh minh hoạ, nhân vật nhất quán, manga/comic, thay Codex cho Lemo | stable-diffusion.cpp master-1221-9e2415c + FLUX.2 [klein] 4B Q8_0 | MIT + Apache-2.0 | PASS |
| `acestep-music` | Nhạc nền không lời theo mô tả, đúng độ dài | acestep.cpp 973517b + ACE-Step 1.5 turbo | MIT | PASS |
| `manim-science` | Khoa học, công thức, đồ thị, vật lý | Manim Community 0.22.1 + Typst | MIT | PASS |
| `hyperframes-kinetic` | Video chữ động, Shorts 9:16, listicle, tiêu đề | HyperFrames CLI 0.10.33 + GSAP 3.15.0 + Inter | Apache-2.0, GSAP Standard (miễn phí), OFL | PASS |
| `whiteboard-vi` | Video vẽ tay tiếng Việt, autopilot | bọc `srt-whiteboard-animation` | MIT | PASS |
| `srt-whiteboard-animation` | Engine vẽ tay (gọi qua whiteboard-vi) | geeklee v1.0.0 / 696a724, nguyên bản | MIT | PASS |
| `remotion-*` (9 skill) | Dựng video bằng React, phụ đề, render | remotion-dev/skills 95b307d6 | Remotion License (miễn phí ≤ 3 người) | PASS |
| `lemo-opuscar` | Động cơ phim chính, 99 style | Plugin của tổ chức | theo style | Có sẵn, không sửa |

| `3d-animator` | Diễn xuất, rig, khẩu hình nhân vật 3D | studioigor/3d-animator-skill 16919e1 | MIT | PASS |
| `blender` | Blender Python headless, ánh sáng, vật liệu, render CPU | MartinRapcan/blender-claude-skill ae55304 | MIT | PASS |

### Kho nạp khi cần (`~/.claude/skill-library/`, không tự nạp)

Hook đặt các skill này vào kho riêng nên chúng không chiếm context mỗi phiên. Chỉ đọc `SKILL.md` của skill khi đúng việc cần nó; `skills/film-studio/CATALOG.md` ghi việc nào đọc skill nào.

| Skill | Dùng khi | Nguồn | Giấy phép | Trạng thái |
|---|---|---|---|---|
| `director-agent` | Viết, sửa, chẩn đoán kịch bản trước phân cảnh | 62656456/ai-film-skills 5fda574 | Apache-2.0 | PARTIAL (chưa dùng cho phim thật) |
| `social-short-production` | Hook 1–3 s, cấu trúc, vùng UI, phụ đề Shorts | calesthio/generative-media-skills 8c85352 | MIT | PARTIAL |
| `cinematic-shot-direction` | Ngôn ngữ máy quay, bố cục, nối cảnh | calesthio/generative-media-skills 8c85352 | MIT | PARTIAL |
| `retention-oracle` | Đo rủi ro người xem lướt qua một MP4 Shorts | qiyascc/ai-skills 828c376 | MIT | PASS (4 phim mẫu) |
| `earshot` | Hiệu ứng âm thanh, foley bằng CPU | Leonxlnx/earshot 7a7f7c5 (bản cơ bản) | MIT, dữ liệu CC0 | PASS (5 tiếng thử) |

Công cụ Python của `earshot` và `retention-oracle`: `skills/film-studio/scripts/install_extras.sh earshot|retention`.

Bộ Remotion bỏ qua `remotion-upgrade`, `remotion-license`, `remotion-elements`, `remotion-maps` và `remotion-saas`.

## Chọn skill theo loại phim

| Loại phim | Hình | Giọng | Nhạc |
|---|---|---|---|
| 2D, 3D, nhiều style | lemo-opuscar | vieneu-tts `lines` | acestep-music |
| Manga, Comic History | lemo-opuscar + sdcpp-image (nhân vật có `--ref`) hoặc sdcpp-image + `kenburns.sh` | vieneu-tts | acestep-music |
| Whiteboard | whiteboard-vi | vieneu-tts | nhạc nhẹ hoặc không |
| Khoa học | manim-science | vieneu-tts | nhạc nhẹ |
| Lịch sử, tài liệu | lemo-opuscar (dark-documentary, newsreel…) hoặc sdcpp-image + `kenburns.sh` | vieneu-tts | acestep-music |
| Shorts chữ động, top list | hyperframes-kinetic | vieneu-tts | acestep-music |
| Thay giọng phim đã xong | vieneu-tts `revoice` (không render lại hình) | | |

## Không cài (lý do trong Matrix)

ai-film-director, motion-video-director, video-creator-skills, vercel-labs/skills, code-motion-skill, ComfyUI, Kokoro (không có tiếng Việt), ACE-Step v1, whisper.cpp (đã có faster-whisper), generate-image-skill, chatterbox, pydub.

Đợt 2 (2026-12-11, `reports/2026-12-11-film-skills-audit-2.md`): không cài arjun988/blender-skills (cần Blender MCP không xác thực), everything-ai-filmmaking (hook riêng, nhà cung cấp trả phí), blender-cinematic-modeling-skill (trùng `blender`), awesome-short-drama-skills (danh sách link). Không cài RobLe3/cc-blender-skill, mromidev/claude-blender-skills, Griff2325/cartoon-motion (GPU, API trả phí hoặc không có mã).

Chỉ dùng tài liệu: DirectorSKILL (đã chép vào film-studio), media-production-skills, agents-video-editing-skills, animation-skills, black-forest-labs/flux, comfy-skills, soundbox (thư viện SFX Mirli), AIEV offline-voice.

## Không bao giờ dùng cho video phát hành

- Giọng VieNeu v2 (CC BY-NC).
- FLUX.1-dev, FLUX.1 Kontext-dev, FLUX.2 [klein] 9B, FLUX.2 [dev] (phi thương mại).
- MusicGen (CC BY-NC).
- Edge TTS (dịch vụ không chính thức).
- Piper VAIS-1000: chỉ nháp, giấy phép dữ liệu chưa rõ.
- Lệnh `hyperframes usage`, `share`, `publish` và các skill `/hyperframes` của HeyGen.

## Đạo diễn giọng nói (2026-12-11)
`voice-director/vdir.py` nằm trong repo riêng `shophn/ai-film-production-studio` (CP05): phân vai theo series, cảm xúc từng câu,
cache, khẩu hình Rhubarb, nhạc né lời. Tiếng Việt qua skill `vieneu-tts`, tiếng Anh qua Qwen3-TTS 1.7B (Apache-2.0, chậm trên CPU).
`rubykachu/agent-real-talk` không có giấy phép: chỉ tham khảo ý tưởng.
