#!/usr/bin/env python3
"""film_package.py: the upload kit of a film made by api_director.py, and a short Vietnamese report.

  film_package.py PLAN_DIR FILM.mp4 OUT_DIR [VOICE_QA.json]

Writes OUT_DIR/youtube.txt (title, description with credits and the AI disclosure, tags, facts to verify) and prints a
Markdown report (QA result, length, API cost) for the job summary and the issue comment. VOICE_QA.json (the
vieneu-tts qa_report.json) adds the narration lines the speech check flagged, to listen to before upload.
"""
import json, os, sys

CREDITS = ("Hình minh hoạ tạo bằng AI: FLUX.2 [klein] 4B (Apache-2.0). Giọng đọc: VieNeu-TTS (Apache-2.0). "
           "Nhạc nền: ACE-Step 1.5 (MIT). Kịch bản có sự hỗ trợ của Claude (Anthropic).")


def main():
    plan_dir, film, out = sys.argv[1:4]
    vqa = json.load(open(sys.argv[4])) if len(sys.argv) > 4 and os.path.exists(sys.argv[4]) else {}
    listen = "\n".join(f"  - câu {x['i']}: {x['text']}" for x in vqa.get("issues") or [])
    plan = json.load(open(os.path.join(plan_dir, "plan.json")))
    usage = json.load(open(os.path.join(plan_dir, "usage.json"))) if os.path.exists(
        os.path.join(plan_dir, "usage.json")) else {}
    qa_path = os.path.splitext(film)[0] + ".qa.json"
    qa = json.load(open(qa_path)) if os.path.exists(qa_path) else {}
    yt = plan["youtube"]
    facts = "\n".join(f"- {f}" for f in plan.get("facts_to_check", [])) or "- (không có)"
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "youtube.txt"), "w").write(
        f"TIÊU ĐỀ\n{yt['title']}\n\nMÔ TẢ\n{yt['description']}\n\n{CREDITS}\n\nTHẺ\n{', '.join(yt['tags'])}\n\n"
        "TRƯỚC KHI ĐĂNG\n- Kiểm tra các dữ kiện dưới đây.\n- YouTube Studio: bật \"Nội dung đã chỉnh sửa hoặc tạo "
        "bằng công nghệ\" nếu cảnh trông như thật.\n"
        + (f"- Nghe lại các câu máy kiểm tra giọng gắn cờ:\n{listen}\n" if listen else "")
        + "\nDỮ KIỆN CẦN KIỂM TRA\n" + facts + "\n")
    checks = qa.get("checks", {})
    status = qa.get("result", "chưa chạy")
    passed = sum(1 for c in checks.values() if c.get("result") == "PASS")
    cost = usage.get("est_cost_usd")
    print(f"### {plan['title']}\n")
    print(f"- QA: **{status}** ({passed}/{len(checks)})" if checks else f"- QA: {status}")
    if "duration" in checks:
        print(f"- Thời lượng: {checks['duration']['value']} s")
    for name, c in checks.items():
        if c.get("result") != "PASS":
            print(f"- QA {name}: {c.get('result')} {c.get('value')} (cần {c.get('want')})")
    if cost is not None:
        print(f"- Claude API: {usage.get('served_by', usage.get('model'))}, {usage.get('input_tokens')} token vào, "
              f"{usage.get('output_tokens')} token ra, ước tính {cost} USD")
    if listen:
        print(f"- Giọng đọc: cần nghe lại {len(vqa['issues'])} câu máy nghe không khớp:\n{listen}")
    print(f"- Tiêu đề YouTube: {yt['title']}")
    print(f"- Dữ kiện cần kiểm tra trước khi đăng:\n{facts}")


if __name__ == "__main__":
    main()
