"""Data for MASTER_MATRIX.xlsx. Edit here, then: python3 matrix_data.py > matrix.json && build_master_matrix.py."""
import json

D = "2026-12-11"
T = []


def t(id_, task, group, name, url, version, licence, commercial, decision, status, installed, test, notes):
    T.append(dict(id=id_, task=task, group=group, name=name, url=url, version=version, licence=licence,
                  commercial=commercial, decision=decision, status=status, installed=installed, test=test,
                  notes=notes, date=D))


# Task 1: Claude Code plugins
t("T1-01", "1", "Plugin", "Claude Code Setup (Anthropic)", "https://claude.com/plugins/claude-code-setup",
  "1.0.1-60e6c443233d", "Anthropic", "Có", "INSTALL", "PASS", "plugin claude-code-setup@anthropic-plugin-directory",
  "Cài và bật, gọi được trong phiên thử", "Nguồn chính thức của Anthropic")
t("T1-02", "1", "Plugin", "Claude-Mem", "https://github.com/thedotmack/claude-mem", "17.3.5", "AGPL-3.0",
  "Dùng nội bộ", "INSTALL", "PASS", "plugin claude-mem@thedotmack, worker 127.0.0.1:37700",
  "Phiên B nhớ đúng 9/9 dữ kiện của phiên A; lọc khóa bí mật hoạt động",
  "Chỉ để gợi nhớ: Master Matrix và checkpoint là nguồn sự thật")
t("T1-03", "1", "Plugin", "Headroom", "https://github.com/headroomlabs-ai/headroom", "0.46.0", "Apache-2.0",
  "Có", "INSTALL", "PASS", "uv tool headroom-ai[proxy]==0.46.0 (CLI + MCP)",
  "Chế độ mặc định giữ 12/17 dữ kiện (mất điều khoản); mode=agent giữ 17/17; proxy tiết kiệm 1,23%",
  "Không bật mặc định; chỉ dùng mode=\"agent\" cho dữ liệu pháp lý/kinh doanh")

# Task 2: director skills
t("T2-01", "2", "Đạo diễn", "DirectorSKILL", "https://github.com/wuwangzhang1216/DirectorSKILL", "c65ae0d", "MIT", "Có",
  "DOC-ONLY", "DOC-ONLY", "film-studio/references/directorskill (8 file, nguyên văn)",
  "Dùng làm mẫu bible, beat sheet, shot plan, QC trong film-studio", "Chỉ Markdown, không mã chạy")
t("T2-02", "2", "Đạo diễn", "ai-film-director", "https://github.com/dunkeyyfong/ai-film-director", "eeb6da7", "MIT",
  "Có", "SKIP", "SKIP", "-", "-", "Bắt buộc API trả phí (Gemini, GPT Image, Veo, Kling; 315–750 USD/phút)")
t("T2-03", "2", "Đạo diễn", "media-production-skills", "https://github.com/salomonMuriel/media-production-skills",
  "6ba4284", "MIT", "Có", "DOC-ONLY", "DOC-ONLY", "-", "Đọc tham khảo",
  "Mặc định dùng ElevenLabs, OpenAI, OpenRouter (trả phí); trigger quá rộng")
t("T2-04", "2", "Đạo diễn", "agents-video-editing-skills", "https://github.com/iamaanahmad/agents-video-editing-skills",
  "46b6dc3", "MIT", "Có", "DOC-ONLY", "DOC-ONLY", "-", "Đọc tham khảo",
  "Trình cài xoá skill trùng tên (rm -rf) và ghi router vào CLAUDE.md")
t("T2-05", "2", "Đạo diễn", "animation-skills", "https://github.com/madhavsomani/animation-skills", "d2b562d", "MIT",
  "Có", "DOC-ONLY", "DOC-ONLY", "-", "Đọc tham khảo", "torch.hub trust_repo=True (chạy mã từ xa), CUDA cứng")
t("T2-06", "2", "Đạo diễn", "motion-video-director", "https://github.com/MuhammadaliMS/motion-video-director",
  "d8ce630", "Không có LICENSE", "Không", "SKIP", "SKIP", "-", "-",
  "Không giấy phép (giữ mọi quyền); điều khiển phiên Google AI Studio đã đăng nhập")
t("T2-07", "2", "Đạo diễn", "video-creator-skills", "https://github.com/jdjf39/video-creator-skills", "14eff9f",
  "MIT + Apache-2.0", "Một phần", "SKIP", "SKIP", "-", "-",
  "install.sh chạy npx skills add -g; đọc ~/.elevenlabs, .env, ~/.claude.json; binary macOS dựng sẵn")
t("T2-08", "2", "Đạo diễn", "vercel-labs/skills", "https://github.com/vercel-labs/skills", "d6a9216 (v1.10.1)", "MIT",
  "Có", "SKIP", "SKIP", "-", "-", "Telemetry bật mặc định; khuyến khích cài skill bên thứ ba")
# Task 2: motion
t("T2-09", "2", "Dựng/hoạt hình", "HyperFrames (HeyGen)", "https://github.com/heygen-com/hyperframes",
  "CLI 0.10.33", "Apache-2.0", "Có", "INSTALL", "PASS", "skill hyperframes-kinetic (CLI ghim, telemetry tắt)",
  "Shorts 9:16 và 16:9 31,2 s: render 26–41 s, RAM 1,8 GB; QA PASS 9/9 sau khi thêm chuyển động chậm (bản đầu đứng hình 4,4 s)", "Không cài skill /hyperframes của họ (lệnh usage đọc token Claude); chặn usage/share/publish")
t("T2-10", "2", "Dựng/hoạt hình", "Remotion skills", "https://github.com/remotion-dev/skills", "95b307d6",
  "Remotion License", "Miễn phí cho cá nhân/công ty ≤ 3 người", "INSTALL", "PASS",
  "9 skill remotion-* (bỏ upgrade, license, elements, maps, saas)",
  "Remotion 4.0.549 render video 62,74 s (960×540) trong 55,74 s", "Công ty > 3 người phải mua license")
t("T2-11", "2", "Dựng/hoạt hình", "code-motion-skill", "https://github.com/savepong/code-motion-skill", "c0215db",
  "MIT (repo)", "Không rõ", "SKIP", "SKIP", "-", "-", "Chạy mã style dán từ Futurepedia; giấy phép thương mại không rõ")
t("T2-12", "2", "Dựng/hoạt hình", "Manim Community", "https://github.com/ManimCommunity/manim", "0.22.1", "MIT", "Có",
  "INSTALL", "PASS", "skill manim-science (uv tool manim[typst])",
  "Video 'Bầu trời xanh' 38,9 s 1080p30: render 26,97 s, RAM 698 MB; QA giọng PASS", "Công thức bằng Typst, không cần LaTeX")
t("T2-13", "2", "Dựng/hoạt hình", "FFmpeg", "https://github.com/FFmpeg/FFmpeg", "6.1.1 (Ubuntu)", "LGPL/GPL", "Có",
  "KEEP", "PASS", "hệ thống", "Dùng trong mọi pipeline: ghép, ducking, −14 LUFS, phụ đề", "Không ràng buộc với video đầu ra")
# Task 2: image, voice, music
t("T2-14", "2", "Hình ảnh", "ComfyUI", "https://github.com/Comfy-Org/ComfyUI", "c21722a (v0.48.0)", "GPL-3.0", "Có",
  "SKIP", "SKIP", "-", "-", "CPU quá chậm, trọng số bf16 vượt RAM, 57 node API trả phí, custom node chạy mã tuỳ ý")
t("T2-15", "2", "Hình ảnh", "stable-diffusion.cpp", "https://github.com/leejet/stable-diffusion.cpp",
  "master-1221-9e2415c", "MIT", "Có", "INSTALL", "PASS", "skill sdcpp-image + FLUX.2 [klein] 4B Q8_0",
  "Character sheet + 3 cảnh 768×432 giữ đúng nhân vật Tí; 740–916 s mỗi ảnh, RAM ~5,1 GB; dùng trong pilot 57 s", "Thay thế Codex cho Lemo (cùng tham số, mã thoát)")
t("T2-16", "2", "Giọng đọc", "VieNeu-TTS", "https://github.com/pnnbao97/VieNeu-TTS", "vieneu 3.8.7, v3 Turbo",
  "Apache-2.0", "Có", "INSTALL", "PASS", "skill vieneu-tts", "Nhiều mẫu 30–63 s, QA PASS; RTF ≈ 0,6 (int8)",
  "Không dùng giọng v2 (CC BY-NC)")
t("T2-17", "2", "Giọng đọc", "Kokoro", "https://github.com/hexgrad/kokoro", "dfb907a (0.9.4)", "Apache-2.0", "Có",
  "SKIP", "SKIP", "-", "-", "Không có tiếng Việt")
t("T2-18", "2", "Âm nhạc", "ACE-Step (v1)", "https://github.com/ACE-Music/ACE-Step", "1bee4c9", "Apache-2.0", "Có",
  "SKIP", "SKIP", "-", "-", "Đã có bản 1.5 thay thế")
t("T2-19", "2", "Nhận dạng giọng", "whisper.cpp", "https://github.com/ggml-org/whisper.cpp", "1cffd26 (v1.9.6)", "MIT",
  "Có", "SKIP", "SKIP", "-", "So sánh trên 13 phút audio",
  "Chậm hơn faster-whisper int8 đã có trong vieneu-tts (2m05s so với 1m42s)")
# Task 3
t("T3-01", "3", "Whiteboard", "srt-whiteboard-animation", "https://github.com/geeklee/srt-whiteboard-animation",
  "v1.0.0 / 696a724", "MIT", "Có", "INSTALL", "PASS", "skill gốc (nguyên bản) + skill bọc whiteboard-vi",
  "Video 38,9 s 16:9 và 9:16: QA 17/17 PASS; ~5 s render cho 1 s video", "Bản vá nằm ngoài skill gốc")
# Task 4
t("T4-01", "4", "Hình ảnh", "generate-image-skill", "https://github.com/ethanplusai/generate-image-skill", "9fe50e3",
  "MIT", "Có", "SKIP", "SKIP", "-", "-", "Cần gói Codex/ChatGPT trả phí hoặc key OpenAI/Gemini; đường miễn phí chỉ chạy Apple Silicon")
t("T4-02", "4", "Hình ảnh", "black-forest-labs/flux", "https://github.com/black-forest-labs/flux", "802fb47",
  "Apache-2.0 (mã)", "Model tuỳ bản", "DOC-ONLY", "DOC-ONLY", "-",
  "Model FLUX.2 [klein] 4B (Apache-2.0) chạy qua sd.cpp",
  "Mã PyTorch/GPU; không dùng FLUX.1-dev, Kontext-dev, FLUX.2 klein 9B, FLUX.2 dev (phi thương mại)")
t("T4-03", "4", "Hình ảnh", "comfy-skills", "https://github.com/Comfy-Org/comfy-skills", "d870a77", "MIT", "Có",
  "DOC-ONLY", "DOC-ONLY", "-", "Công thức nhân vật nhất quán dùng lại trong sdcpp-image", "Plugin cloud cần gói trả phí")
t("T4-04", "4", "Hình ảnh", "Codex CLI (gen_image.py của Lemo)", "-", "-", "-", "-", "-", "BLOCKED", "-", "-",
  "Container không có Codex và chưa đăng nhập; đã thay bằng sdcpp-image")
t("T4-05", "4", "Tích hợp", "Lemo-Opuscar + sdcpp-image", "/root/lemo-opuscar", "439b98a", "Lemo", "Theo style",
  "INTEGRATE", "PARTIAL", "sd_image.py thay gen_image.py (cùng CLI, mã thoát 0/2/3/4)",
  "CLI tương thích đã kiểm; chưa render style manga/comic của Lemo vì dependency Lemo chưa cài trong container",
  "Không sửa file Lemo")
t("T4-06", "4", "Sản xuất", "40 phim đang chạy + tải Google Drive", "-", "-", "-", "-", "-", "BLOCKED", "-", "-",
  "40 phim không chạy trong container này nên không có file để tải lên")
# Task 5
t("T5-01", "5", "Giọng đọc", "chatterbox", "https://github.com/resemble-ai/chatterbox", "ab55923 (v0.1.2)", "MIT",
  "Có (watermark)", "SKIP", "SKIP", "-", "-", "Không có tiếng Việt; dự án đã ngừng")
t("T5-02", "5", "Âm nhạc", "ACE-Step 1.5 (qua acestep.cpp)", "https://github.com/ACE-Music/ACE-Step-1.5",
  "1.5 / acestep.cpp 973517b", "MIT", "Có", "INSTALL", "PASS", "skill acestep-music", "Nhạc 57 s cho pilot và 31 s cho Shorts, 4,6–4,9 s mỗi giây nhạc sau bản vá luồng (trước 9,6 s); sửa lỗi nhạc kết thúc sớm",
  "Bản Python cần 12–13 GB RAM và CUDA; bản C++ chạy CPU")
t("T5-03", "5", "Âm thanh", "pydub", "https://github.com/jiaaro/pydub", "505ea50 (0.25.1)", "MIT", "Có", "SKIP",
  "SKIP", "-", "-", "Trùng với ffmpeg mix.sh đã có")
t("T5-04", "5", "Âm thanh", "soundbox (Mirli)", "https://github.com/HamSanders/soundbox", "76880c8 (v0.8.1)", "MIT",
  "Thư viện SFX: có, không Content ID", "DOC-ONLY", "DOC-ONLY", "-", "-",
  "Thư viện 11.134 hiệu ứng (Mirli Sound Licence v1) dùng được cho SFX sau này")
t("T5-05", "5", "Âm thanh", "Nhạc nền tự giảm khi có lời (ducking)", "-", "vieneu-tts mix.sh", "-", "Có", "INSTALL",
  "PASS", "vieneu-tts/scripts/mix.sh", "Nhạc giảm ~8–10 dB khi có giọng, master −14 LUFS", "-")
t("T5-06", "5", "Kiểm thử", "Pilot 60 s 'Tí và Văn Miếu' (Comic History)", "deliverables/ti-va-van-mieu-pilot",
  "-", "-", "Có", "TEST", "PASS", "film-studio + sdcpp-image + vieneu-tts + acestep-music + SFX",
  "57,0 s 1080p: 2 giọng, nhân vật nhất quán 3 cảnh, nhạc ducking, 7 SFX, −14,0 LUFS, peak −1,7 dB; qa_film.py PASS 9/9",
  "Chữ thư pháp trên giấy đỏ là chữ giả; kiến trúc Khuê Văn Các gần đúng")
# Task 6 and voice extras
t("T6-01", "6", "Giọng đọc", "AIEV offline-voice", "https://github.com/notivn/AIEV", "e40fe03", "-", "-", "DOC-ONLY",
  "DOC-ONLY", "-", "Bài học dùng lại trong vieneu-tts (ghi công trong NOTICE)", "Gắn chặt với server riêng của AIEV")
t("T6-02", "6", "Giọng đọc", "sherpa-onnx + Piper vi_VN-vais1000", "https://github.com/k2-fsa/sherpa-onnx",
  "2.0.4 / 4d40f91", "Apache-2.0 / model chưa rõ", "Chưa chắc", "DRAFT", "FAIL", "vieneu-tts --voice VAIS-1000 (chỉ nháp)",
  "3 truyện 33–36 s: lỗi âm tiết 17,2% (VieNeu 10,0%); 3/3 trượt QA",
  "Chỉ dùng nháp: giọng gốc fine-tune từ dữ liệu nghiên cứu")
# Repo / storage
t("X-01", "2", "Lưu trữ", "Repo video-youtube", "-", "-", "-", "-", "-", "BLOCKED", "-", "-",
  "Không truy cập được từ phiên này; bản sao lưu nằm trong shophn/video-backup")
t("X-02", "2", "Lưu trữ", "Hook tự cài skill (SessionStart)", "shophn/video-backup/.claude", "-", "-", "-", "INSTALL",
  "PASS", ".claude/hooks/session-start.sh",
  "Chạy lần đầu 1,2 s, lần sau bỏ qua; HOME trống cài đủ skill", "Chỉ tự chạy cho phiên mới sau khi merge vào main")

# Task 7: Blender skills for 3D (2026-12-11, reports/2026-12-11-blender-skills-audit.md)
t("T7-01", "7", "3D", "studioigor/3d-animator-skill", "https://github.com/studioigor/3d-animator-skill", "16919e1", "MIT", "Có", "INSTALL",
  "PASS", "~/.claude/skills/3d-animator (hook)", "Claude Code nhận skill; hướng dẫn rig, khẩu hình dùng cho bl_shorts.py", "Diễn xuất, rig, khẩu hình")
t("T7-02", "7", "3D", "MartinRapcan/blender-claude-skill", "https://github.com/MartinRapcan/blender-claude-skill", "ae55304", "MIT", "Có", "INSTALL",
  "PASS", "~/.claude/skills/blender (hook)", "Claude Code nhận skill; Blender 5.3 bpy chạy headless", "Blender Python, render headless")
t("T7-03", "7", "3D", "EL4CTEO/blender-skills", "https://github.com/EL4CTEO/blender-skills", "-", "-", "-", "DOC-ONLY", "-", "-", "-", "Tham khảo")
t("T7-04", "7", "3D", "DisturbedMediaGroup/claude-animation-skill", "https://github.com/DisturbedMediaGroup/claude-animation-skill", "-", "-", "-",
  "DOC-ONLY", "-", "-", "-", "action.fcurves hỏng trên Blender 5.x")
t("T7-05", "7", "3D", "JCaraballo113/agent-skills blender-character", "https://github.com/JCaraballo113/agent-skills", "-", "Không có", "Không",
  "IDEAS", "-", "-", "-", "Không giấy phép: chỉ lấy ý")
t("T7-06", "7", "3D", "RobLe3/cc-blender-skill", "https://github.com/RobLe3/cc-blender-skill", "-", "-", "-", "REJECT", "-", "-", "-", "Cần GPU, MCP Hyper3D/Sketchfab")
t("T7-07", "7", "3D", "mromidev/claude-blender-skills", "https://github.com/mromidev/claude-blender-skills", "-", "-", "-", "REJECT", "-", "-", "-",
  "OptiX GPU, ElevenLabs, bridge.py mở cổng 9876 không xác thực")
t("T7-08", "7", "3D", "Griff2325/cartoon-motion", "https://github.com/Griff2325/cartoon-motion", "-", "-", "-", "REJECT", "-", "-", "-", "Không có mã; cần MCP và tạo ảnh")

# Task 8: 8 more film skill repos (2026-12-11, reports/2026-12-11-film-skills-audit-2.md); kept on the shelf ~/.claude/skill-library
t("T8-01", "8", "Biên kịch", "62656456/ai-film-skills director-agent", "https://github.com/62656456/ai-film-skills", "5fda574", "Apache-2.0", "Có",
  "INSTALL", "PARTIAL", "~/.claude/skill-library/director-agent (hook)", "Đã đọc; kiểm thật khi viết kịch bản phim kế tiếp",
  "Không chép fcml-motion-library.json (chưa rõ quyền phân phối); semantic_review.py gửi tới api.typesafe.ai: không dùng")
t("T8-02", "8", "Âm thanh", "Leonxlnx/earshot (bản cơ bản)", "https://github.com/Leonxlnx/earshot", "7a7f7c5", "MIT; dữ liệu CC0", "Có", "INSTALL",
  "PASS", "~/.claude/skill-library/earshot + ~/.local/share/film-extras/earshot",
  "5 tiếng (cửa, bước chân, đám đông cười, đặt vò, xe gỗ) 2–7 s mỗi tiếng, CPU, offline", "Không cài extra llm (Gemini) và listen (1,1 GB)")
t("T8-03", "8", "QA Shorts", "qiyascc/ai-skills retention-oracle", "https://github.com/qiyascc/ai-skills", "828c376", "MIT", "Có", "INSTALL",
  "PASS", "~/.claude/skill-library/retention-oracle + film-extras/retention",
  "4 phim mẫu: TQ 69, XB 54, BP 61, BG 61 /100; 13–17 s mỗi phim", "Không có OCR tiếng Việt; mốc shot 1,2–1,6 s chỉ là cảnh báo")
t("T8-04", "8", "Shorts", "calesthio/generative-media-skills social-short-production", "https://github.com/calesthio/generative-media-skills",
  "8c85352", "MIT", "Có", "INSTALL", "PARTIAL", "~/.claude/skill-library/social-short-production (hook)", "Đã đọc; kiểm thật ở phim kế tiếp", "Hook, cấu trúc, vùng UI")
t("T8-05", "8", "Máy quay", "calesthio/generative-media-skills cinematic-shot-direction", "https://github.com/calesthio/generative-media-skills",
  "8c85352", "MIT", "Có", "INSTALL", "PARTIAL", "~/.claude/skill-library/cinematic-shot-direction (hook)", "Đã đọc; kiểm thật ở phim kế tiếp", "Ngôn ngữ máy quay")
t("T8-06", "8", "3D", "arjun988/blender-skills", "https://github.com/arjun988/blender-skills", "7b6c2b1", "MIT", "Có", "DOC-ONLY", "-", "-", "-",
  "Cần Blender MCP không xác thực; meshy-3d dùng API trả phí")
t("T8-07", "8", "Điều phối", "MRCalderon3D/everything-ai-filmmaking", "https://github.com/MRCalderon3D/everything-ai-filmmaking", "b1901fb", "MIT", "Có",
  "DOC-ONLY", "-", "-", "-", "Hook riêng, 8 nhà cung cấp trả phí; chép ý có ghi công")
t("T8-08", "8", "3D", "Evan1108-Coder/blender-cinematic-modeling-skill", "https://github.com/Evan1108-Coder/blender-cinematic-modeling-skill",
  "526d4a9", "MIT", "Có", "DOC-ONLY", "-", "-", "-", "Mỏng, trùng skill blender")
t("T8-09", "8", "Danh mục", "UnderleveledBuilder/awesome-short-drama-skills", "https://github.com/UnderleveledBuilder/awesome-short-drama-skills",
  "8f2168f", "CC0-1.0", "Có", "REJECT", "-", "-", "-", "Danh sách link, tải dữ liệu từ xa")
t("T9-01", "9", "Nhân vật 3D", "makehumancommunity/mpfb2 + MakeHuman system assets", "https://github.com/makehumancommunity/mpfb2",
  "3dd4b20", "GPL-3.0 (add-on); tài sản và nhân vật xuất ra CC0", "Có", "INSTALL", "PASS", "setup_blender.sh (cache GitHub Actions)",
  "A/B XB-001: run 48839021514 lỗi khăn, ria; run 48851634097 QA 9/9, mỹ thuật đạt (còn 2 chấm tóc lộ đỉnh khăn)",
  "Mặt người, da SSS, viseme, tóc; tránh đầu ma-nơ-canh")
t("T9-02", "9", "Chất liệu", "Poly Haven (vải, gỗ, tường, đất)", "https://polyhaven.com", "API 2026-12", "CC0", "Có", "INSTALL", "PASS",
  "ph.py, cache ~/.cache/polyhaven", "Dùng thật trong A/B XB-001 (run 48839021514)", "Vải, gỗ, tường, đất, bầu trời")
t("T9-03", "9", "Khẩu hình", "DanielSWolf/rhubarb-lip-sync", "https://github.com/DanielSWolf/rhubarb-lip-sync", "1.14.0", "MIT", "Có", "INSTALL", "PASS",
  "rhubarb_visemes.py", "XB-001: 11 câu, 218 cue trong 4,3 s; nhận dạng phonetic dùng được cho tiếng Việt", "Viseme theo lời thoại thật")
t("T9-04", "9", "Render", "Blender 5.3.1 bpy Cycles CPU + OIDN", "https://pypi.org/project/bpy/", "5.3.1", "GPL-3.0; ảnh render thuộc người dùng", "Có",
  "INSTALL", "PASS", ".github/workflows/shorts-3d-blender.yml",
  "run 48851634097: 17,0–45,5 s/khung (720×1280, 16 spp, 4 vCPU); RAM đỉnh 3.797.244–4.226.660 kB; 19 job, 661 phút máy, 54 phút 39 giây",
  "Dùng cho phim 3D tiếp theo; shorts-3d.yml giữ làm dự phòng")
t("T10-01", "10", "Thoại", "voice-director (vdir.py, repo riêng ai-film-production-studio)", "-", "a429064", "của studio", "Có", "INSTALL", "PASS",
  "voice-director/ trong repo riêng", "Việt 60 s 20 câu 4 vai QA 7/7; Anh 20 s 3 vai QA 7/7", "Phân vai theo series, cảm xúc, cache, khẩu hình, mix")
t("T10-02", "10", "Thoại Anh", "QwenLM/Qwen3-TTS 1.7B CustomVoice", "https://github.com/QwenLM/Qwen3-TTS", "022e286 / 0c0e305", "Apache-2.0",
  "Có", "INSTALL", "PASS", "~/.local/share/qwen3-tts (ngoài Git)", "RTF 9,8 lượt đầu; RSS 5.084.444 kB; nhận dạng lời 0,975",
  "Chậm trên CPU; không có tiếng Việt")
t("T10-03", "10", "Thoại", "rubykachu/agent-real-talk", "https://github.com/rubykachu/agent-real-talk", "f474d00", "Không có giấy phép", "Không rõ",
  "DOC-ONLY", "-", "-", "-", "Chỉ tham khảo ý tưởng kiến trúc")

SK = [
 dict(skill="film-studio", kind="Điều phối", source="repo skills/film-studio + DirectorSKILL c65ae0d (MIT)",
      engine="-", size="< 1 MB", status="PASS", use="Chọn chuỗi công cụ theo loại phim, phim nhiều tập, checkpoint, QA", hook="Có"),
 dict(skill="vieneu-tts", kind="Giọng đọc", source="repo skills/vieneu-tts; vieneu 3.8.7, v3 Turbo",
      engine="install.sh (venv ~3 GB)", size="~3 GB / 1 GB", status="PASS", use="Giọng tiếng Việt, SRT, timeline, QA, mix nhạc", hook="Có"),
 dict(skill="sdcpp-image", kind="Hình ảnh", source="repo skills/sdcpp-image; sd.cpp master-1221-9e2415c",
      engine="install.sh (build + 8,7 GB model, SHA-256)", size="8,7 GB / ~5 GB", status="PASS",
      use="Nhân vật nhất quán, cảnh, manga/comic, thay Codex cho Lemo", hook="Có"),
 dict(skill="acestep-music", kind="Âm nhạc", source="repo skills/acestep-music; acestep.cpp 973517b",
      engine="install.sh (build + 4,4 GB model, SHA-256)", size="4,4 GB", status="PASS",
      use="Nhạc nền không lời theo mô tả, đúng độ dài", hook="Có"),
 dict(skill="manim-science", kind="Hoạt hình", source="repo skills/manim-science; manim 0.22.1",
      engine="install.sh (uv tool + cairo/pango)", size="~300 MB / 0,7 GB", status="PASS",
      use="Video khoa học, công thức, đồ thị", hook="Có"),
 dict(skill="hyperframes-kinetic", kind="Chữ động", source="repo skills/hyperframes-kinetic; hyperframes 0.10.33",
      engine="install.sh (npm, ~28 MB)", size="~30 MB / 1,5 GB mỗi worker", status="PASS",
      use="Shorts dạng chữ, listicle, tiêu đề, 9:16 an toàn", hook="Có"),
 dict(skill="whiteboard-vi", kind="Whiteboard", source="repo skills/whiteboard-vi (bọc srt-whiteboard-animation)",
      engine="prepare_env.py của skill gốc (~590 MB)", size="~590 MB / 0,8 GB mỗi cảnh", status="PASS",
      use="Video vẽ tay tiếng Việt, autopilot, QA", hook="Có"),
 dict(skill="srt-whiteboard-animation", kind="Whiteboard", source="geeklee v1.0.0 / 696a724 (nguyên bản)",
      engine="prepare_env.py", size="~590 MB", status="PASS", use="Engine vẽ tay (gọi qua whiteboard-vi)", hook="Có"),
 dict(skill="remotion-* (9 skill)", kind="Dựng", source="remotion-dev/skills 95b307d6",
      engine="npm theo dự án", size="theo dự án", status="PASS", use="Dựng video React, phụ đề, render", hook="Có"),
 dict(skill="lemo-opuscar", kind="Phim (99 style)", source="plugin của tổ chức, /root/lemo-opuscar 439b98a",
      engine="theo style", size="-", status="PASS", use="Động cơ phim chính; không sửa file", hook="Không (plugin tổ chức)"),
]

BM = [
 dict(tool="voice-director (VieNeu)", job="'Món mầm đá' 20 câu 4 vai, không cache, có mix và khẩu hình", out_s=58.9, wall_s=54.7, cpu=None, ram_mb=872,
      evidence="RTF tổng hợp 0,56; RSS 893.388 kB; runs/CP05-voice-director (repo riêng)"),
 dict(tool="voice-director (Qwen3-TTS 1.7B)", job="'The Lantern' 5 câu 3 vai, lượt đầu", out_s=23.93, wall_s=239.9, cpu=None, ram_mb=4965,
      evidence="RTF 9,797; RSS 5.084.444 kB"),
 dict(tool="Blender Cycles (Shorts A/B)", job="XB-001 1306 khung 720×1280 16 spp, 18 máy GitHub 4 vCPU", out_s=43.533, wall_s=3366, cpu=384, ram_mb=4119,
      evidence="run 48839021514: 628 phút máy; 15,7–34,8 s/khung; RAM đỉnh 4.217.604 kB"),
 dict(tool="three.js cine3d (Shorts cũ)", job="XB-001 cả phim (kịch bản, giọng, nhạc, render, ghép)", out_s=43.533, wall_s=1252, cpu=None, ram_mb=None,
      evidence="run 48817415710: 13 job, 86 phút máy"),
 dict(tool="vieneu-tts", job="Giọng đọc 'Ba thói quen đọc sách' (12 câu, có cache)", out_s=30.879, wall_s=2.6, cpu=None, ram_mb=None,
      evidence="qa_report.md: RTF 0.084 khi dùng lại cache 11 câu"),
 dict(tool="manim-science", job="Render 'Bầu trời xanh' 1080p30", out_s=38.9, wall_s=26.97, cpu=178, ram_mb=698,
      evidence="manim/render_measure.json"),
 dict(tool="srt-whiteboard", job="Cảnh 1 (6 phần tử) 16:9", out_s=11.40, wall_s=75.9, cpu=99, ram_mb=824,
      evidence="reports/2026-12-11-srt-whiteboard-report.md"),
 dict(tool="srt-whiteboard", job="Cảnh 2 (4 phần tử) 16:9", out_s=14.37, wall_s=55.4, cpu=106, ram_mb=830,
      evidence="reports/2026-12-11-srt-whiteboard-report.md"),
 dict(tool="Remotion", job="Video vieneu mẫu 960×540", out_s=62.74, wall_s=55.74, cpu=113, ram_mb=2833,
      evidence="vieneu-qa/remotion.time.json"),
 dict(tool="sdcpp-image", job="Character sheet 1024×576, 4 bước, không tham chiếu", out_s=None, wall_s=740.3, cpu=370, ram_mb=4870,
      evidence="sd/out/bench1.json"),
 dict(tool="sdcpp-image", job="Cảnh 768×432 + tham chiếu 512 (sc01, máy đang bận)", out_s=None, wall_s=916.05, cpu=304, ram_mb=5111,
      evidence="sd/out/bench_sc01.json"),
 dict(tool="sdcpp-image", job="Cảnh 768×432 + tham chiếu 512 (sc02, 2 giọng đọc chạy song song)", out_s=None, wall_s=843.21, cpu=349, ram_mb=5112,
      evidence="sd/out/bench_sc02.json"),
 dict(tool="sdcpp-image", job="Cảnh 768×432 + tham chiếu 512 (sc03, máy gần rảnh)", out_s=None, wall_s=851.34, cpu=321, ram_mb=5117,
      evidence="sd/out/bench_sc03.json"),
 dict(tool="sdcpp-image", job="sc01 lặp lại với --attn-type flash (ảnh giống hệt, không nhanh hơn)", out_s=None, wall_s=816.23, cpu=351, ram_mb=5102,
      evidence="sd/out/bench_sc01_flash.json"),
 dict(tool="vieneu-tts", job="Pilot 'Tí và Văn Miếu' 2 giọng, 14 câu, QA ASR", out_s=54.037, wall_s=345.26, cpu=None, ram_mb=None,
      evidence="pilot/voice/qa_report.md (máy đang tạo ảnh song song)"),
 dict(tool="film-studio kenburns", job="6 đoạn chuyển động máy quay 1280×720 (nice 19)", out_s=57.0, wall_s=124.14, cpu=None, ram_mb=None,
      evidence="pilot/parts"),
 dict(tool="acestep-music", job="Nhạc 45 s chỉ DiT, 2 luồng (bản gốc)", out_s=47, wall_s=449.26, cpu=194, ram_mb=3411,
      evidence="music/bench_dit.json"),
 dict(tool="acestep-music", job="Nhạc 45 s, LM 0.6B rồi DiT, 2 luồng (bản gốc)", out_s=44.64, wall_s=526.08, cpu=None, ram_mb=3411,
      evidence="music/bench_lm.json + bench_synth.json (34,54 + 491,54 s)"),
 dict(tool="acestep-music", job="Nhạc dân gian pilot (tạo 66 s), 4 luồng (đã vá)", out_s=66, wall_s=305.69, cpu=376, ram_mb=3427,
      evidence="pilot/bench_bed2.json"),
 dict(tool="acestep-music", job="Nhạc lo-fi Shorts (tạo 36 s), 4 luồng (đã vá)", out_s=36, wall_s=174.92, cpu=373, ram_mb=3230,
      evidence="hf/bench_bed.json"),
 dict(tool="film-studio assemble", job="Ghép 6 đoạn + giọng + nhạc ducking + SFX + master + phụ đề", out_s=57.0, wall_s=8.82, cpu=93, ram_mb=96,
      evidence="pilot/bench_assemble.json"),
 dict(tool="hyperframes-kinetic", job="Render Shorts 9:16 có chuyển động chậm, 2 worker", out_s=31.2, wall_s=37.1, cpu=288, ram_mb=1805,
      evidence="hf/bench_v2render916.json"),
 dict(tool="hyperframes-kinetic", job="Render 16:9 có chuyển động chậm, 2 worker", out_s=31.2, wall_s=40.19, cpu=269, ram_mb=1843,
      evidence="hf/bench_v2render169.json"),
]

LEG = {"PASS": "Đã cài và chạy thử thực tế đạt", "FAIL": "Chạy thử nhưng không đạt chất lượng sản xuất",
       "BLOCKED": "Không làm được trong môi trường này (thiếu quyền, tài khoản hoặc dữ liệu)",
       "PARTIAL": "Một phần đã kiểm, phần còn lại chưa chạy được", "PENDING": "Đang chạy thử",
       "SKIP": "Không cài: trùng chức năng, trả phí, rủi ro hoặc giấy phép", "DOC-ONLY": "Không cài, chỉ dùng tài liệu"}
HOW = ["Sửa dữ liệu trong studio/matrix_data.py rồi chạy studio/build.sh: file xlsx được dựng lại, không sửa tay ô công thức.",
       "Trạng thái chỉ PASS khi đã chạy thử thực tế; ghi bằng chứng vào cột Kiểm thử thực tế.",
       "Không ghi mật khẩu, API key, token vào file này."]

print(json.dumps(dict(tools=T, skills=SK, benchmarks=BM, legend=LEG, howto=HOW,
                      subtitle=f"Cập nhật {D}. Nguồn sự thật cho công cụ sản xuất phim; checkpoint ở checkpoints/."),
                 ensure_ascii=False, indent=1))
