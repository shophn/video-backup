#!/usr/bin/env python3
"""Write a short 3D scene (Trạng Quỳnh by default, or a story pack given with --story) with the Claude API: one call, JSON out, cost in usage.json.

  plan3d.py OUT_DIR [--brief "..."] [--seconds 15] [--model claude-opus-5-5] [--effort high] [--story stories/NAME]

OUT_DIR/script.json  {title, story, lines[{speaker, text, face, react, action}]}
OUT_DIR/usage.json   tokens and the estimated cost at list prices

The scene template (scene.js) has two actors in Trạng Quỳnh's house: chúa sitting on the plank bed with a tray of
rice and a jar of tương, Quỳnh standing in front of him. Speakers, faces and actions are limited to what the
template can play, so whatever the model writes can be staged. ANTHROPIC_API_KEY comes from the environment.
"""
import argparse, json, os, re, sys

SPEAKERS = ["narrator", "chua", "quynh"]
FACES = ["neutral", "impatient", "hungry", "humble", "sly", "savor", "curious", "stunned", "sheepish"]
ACTIONS = {"chua": ["rest", "eat", "lean"], "quynh": ["stand", "bow", "offer", "lean"], "narrator": ["none"]}
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50)}
ACTION_NOTE = ("action của chua chỉ là rest, eat hoặc lean; của quynh chỉ là stand, bow, offer hoặc lean; "
               "của narrator là none.")
TITLE_HINT = "Trạng Quỳnh: ..."
SYLLABLES_PER_SECOND = 3.8      # VieNeu v3 Turbo dialogue, measured 3.9 syllables/s; leaves room for pauses

SYSTEM = """Bạn là biên kịch phim hoạt hình 3D cổ trang Việt Nam cho người lớn, chuyển thể truyện dân gian Trạng Quỳnh.
Viết một cảnh rất ngắn, tiếng Việt chuẩn, có dấu đầy đủ, câu ngắn dễ đọc to. Không dùng chữ số, viết số bằng chữ.
Không dùng từ ngữ thô tục, không xúc phạm tôn giáo hay dân tộc, không nhại lại lời thoại của phim hay truyện tranh có bản quyền.
Bối cảnh cố định: gian giữa nhà Trạng Quỳnh thời Lê Trung Hưng. Chúa Trịnh ngồi xếp bằng trên sập gụ, trước mặt là mâm
son có bát cơm trắng, đĩa rau và lọ tương có nhãn chữ "大風" (Đại Phong). Quỳnh đứng hầu trước sập.
Truyện "Mầm đá": chúa ăn của ngon mãi phát chán, hỏi Quỳnh món lạ; Quỳnh bày ra "mầm đá" phải ninh rất lâu, để chúa
đói lả từ sáng tới chiều, rồi dọn cơm với lọ tương. Chúa đói nên ăn ngon miệng, khen lọ tương. Quỳnh tâu: "Đại phong"
là "gió to", gió to thì đổ chùa, đổ chùa thì tượng lo, tượng lo là lọ tương; ý nói đói thì ăn gì cũng ngon.
Cảnh này là đoạn cuối: chúa đang ăn cơm với tương và khen ngon, Quỳnh giải nghĩa lọ tương.
Vai: narrator (người dẫn chuyện), chua (chúa Trịnh), quynh (Trạng Quỳnh). Mỗi câu ghi người nói, lời, nét mặt người nói
(face), nét mặt người nghe (react) và động tác người nói (action). Câu đầu tiên của người dẫn chuyện, câu cuối là của Quỳnh
hoặc người dẫn chuyện và phải có cái kết bật cười."""


def schema():
    s = {"type": "string"}
    line = {"type": "object", "additionalProperties": False,
            "required": ["speaker", "text", "face", "react", "action"],
            "properties": {"speaker": {"type": "string", "enum": SPEAKERS}, "text": s,
                           "face": {"type": "string", "enum": FACES}, "react": {"type": "string", "enum": FACES},
                           "action": {"type": "string", "enum": sorted({a for v in ACTIONS.values() for a in v})}}}
    return {"type": "object", "additionalProperties": False, "required": ["title", "story", "lines"],
            "properties": {"title": s, "story": s, "lines": {"type": "array", "items": line}}}


def brief(sec, extra):
    syl = int((sec - 3.4) * SYLLABLES_PER_SECOND)
    return (f"Độ dài phim: {sec} giây, trong đó trang sách mở đầu 1,8 giây và khoảng lặng cuối 1 giây.\n"
            f"Tổng số âm tiết được đọc (tất cả các câu cộng lại): khoảng {syl}, không quá {syl + 4}.\n"
            f"Từ bốn đến sáu câu. Tiêu đề (title) ngắn, dạng '{TITLE_HINT}'. story: một câu tóm tắt truyện gốc.\n"
            f"{ACTION_NOTE}\n" + (f"Ghi chú của chủ kênh: {extra}\n" if extra else ""))


def load_story(path):
    """Another story pack (stories/<name>/story.json): its prompt, roles and actions replace Trạng Quỳnh's."""
    global SYSTEM, SPEAKERS, FACES, ACTIONS, ACTION_NOTE, TITLE_HINT
    st = json.load(open(os.path.join(path, "story.json"), encoding="utf-8"))
    SYSTEM, SPEAKERS, ACTIONS = st["system"], st["speakers"], st["actions"]
    FACES = st.get("faces", FACES)
    ACTION_NOTE, TITLE_HINT = st["action_note"], st["title_hint"]


def syllables(t):
    return len(re.findall(r"[^\W\d_]+", t, flags=re.UNICODE))


def validate(p, sec):
    lines = []
    for L in p["lines"]:
        sp = L["speaker"]
        text = re.sub(r"\s+", " ", L["text"]).strip().strip('"“”')
        if not text:
            continue
        act = L["action"] if L["action"] in ACTIONS[sp] else ACTIONS[sp][0]
        lines.append({"speaker": sp, "text": text, "face": L["face"], "react": L["react"], "action": act})
    if len(lines) < 2:
        sys.exit("plan3d: the script has fewer than two usable lines")
    p["lines"] = lines
    p["syllables"] = sum(syllables(L["text"]) for L in lines)
    p["seconds"] = sec
    return p


def call(model, effort, sec, extra):
    import anthropic
    client = anthropic.Anthropic()
    kw = dict(model=model, max_tokens=16000, system=SYSTEM, thinking={"type": "adaptive"},
              output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema()}},
              messages=[{"role": "user", "content": brief(sec, extra)}])
    try:
        if model.startswith("claude-haiku"):
            with client.messages.stream(**kw) as st:
                return st.get_final_message()
        with client.beta.messages.stream(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw) as st:
            return st.get_final_message()
    except anthropic.AuthenticationError:
        sys.exit("plan3d: the API key was refused (check the ANTHROPIC_API_KEY secret)")
    except anthropic.APIStatusError as e:
        sys.exit(f"plan3d: API error {e.status_code}: {e.message}")
    except anthropic.APIConnectionError:
        sys.exit("plan3d: cannot reach the API")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--brief", default=""); ap.add_argument("--seconds", type=float, default=15.0)
    ap.add_argument("--model", default="claude-opus-5-5"); ap.add_argument("--effort", default="high")
    ap.add_argument("--story", default="", help="story pack directory (default: Trạng Quỳnh)")
    a = ap.parse_args()
    if a.story:
        load_story(a.story)
    os.makedirs(a.out, exist_ok=True)
    msg = call(a.model, a.effort, a.seconds, a.brief)
    if msg.stop_reason == "refusal":
        sys.exit("plan3d: the model declined this brief")
    if msg.stop_reason == "max_tokens":
        sys.exit("plan3d: the reply was cut off (max_tokens)")
    text = next(b.text for b in msg.content if b.type == "text")
    plan = validate(json.loads(text), a.seconds)
    json.dump(plan, open(os.path.join(a.out, "script.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    u = msg.usage
    pin, pout = PRICES.get(a.model, PRICES["claude-opus-5-5"])
    cost = (u.input_tokens * pin + u.output_tokens * pout) / 1e6
    json.dump({"model": a.model, "served_by": msg.model, "effort": a.effort, "stop_reason": msg.stop_reason,
               "input_tokens": u.input_tokens, "output_tokens": u.output_tokens, "est_cost_usd": round(cost, 4),
               "note": "estimate at list prices; output tokens include thinking"},
              open(os.path.join(a.out, "usage.json"), "w"), indent=1)
    print(f"plan3d: {plan['title']} · {len(plan['lines'])} câu · {plan['syllables']} âm tiết · "
          f"{u.input_tokens}+{u.output_tokens} token ≈ {cost:.4f} USD")
    for L in plan["lines"]:
        print(f"  {L['speaker']:8} [{L['face']}/{L['action']}] {L['text']}")


if __name__ == "__main__":
    main()
