#!/usr/bin/env python3
"""api_director.py: Claude (Anthropic API) writes a whole illustrated story film as a plan the film-studio tools run.

  api_director.py REQUEST.json OUT_DIR [--model claude-opus-5-5] [--effort high] [--max-tokens 32000]

REQUEST.json: {"topic": "...", "seconds": 60, "style": "comic-history", "notes": "..."}
OUT_DIR gets:
  plan.json      the director's plan (characters, scenes, paragraphs, music, end card, YouTube text, facts to check)
  script.md      narration in the vieneu-tts format (narrator, [vai: ...] roles, one paragraph per shot)
  images.json    the character sheet and scene prompts for sdcpp-image, in render order
  usage.json     tokens and the estimated cost of the call
One API call per film. Reads ANTHROPIC_API_KEY from the environment; the key is never printed or written.
Exit codes: 0 ok, 2 bad request file, 3 refused, 4 output cut by max_tokens, 5 API error.
"""
import argparse, json, os, re, sys

VOICES = {  # vieneu-tts v3 Turbo presets (Apache-2.0, speakers consented): name -> gender, region, style
    "Thanh Bình": "nam, Bắc, kể chuyện", "Thiện Minh": "nam, Bắc, kể chuyện", "Ngọc Linh": "nữ, Bắc, kể chuyện",
    "Quỳnh Anh": "nữ, Bắc, đọc truyện", "Ngọc Huyền": "nữ, Bắc, tự nhiên", "Trúc Ly": "nữ, Bắc, tự nhiên",
    "Đoan Trang": "nữ, Bắc, tự nhiên", "Hải Đăng": "nam, Bắc, tự nhiên", "Xuân Vĩnh": "nam, Bắc, tự nhiên",
    "Quốc Tuấn": "nam, Bắc, tự nhiên", "Thiền Tâm Đức": "nam, Bắc, kể chuyện (trầm)", "Mai Anh": "nữ, Bắc, tin tức",
    "Quang Sơn": "nam, Trung, tự nhiên", "Ngọc Trân": "nữ, Trung, tự nhiên", "Thái Sơn": "nam, Nam, kể chuyện",
    "Thục Đoan": "nữ, Nam, kể chuyện", "Mỹ Duyên": "nữ, Nam, đọc truyện", "Đức Trí": "nam, Nam, đọc truyện",
    "Kim Thanh": "nữ, Nam, đọc truyện",
}
STYLES = {  # one fixed style line per look, so every picture of a film matches
    "comic-history": "Flat 2D comic cartoon style, clean bold ink outlines, cel shading, soft pastel colours",
    "manga": "Black-and-white manga illustration, expressive ink lines, screentone shading, dynamic composition",
    "storybook": "Children's storybook watercolour illustration on textured paper, soft warm colours, gentle light",
    "documentary": "Painterly semi-realistic illustration, muted natural colours, soft cinematic light",
}
NO_TEXT = "No text, no letters, no writing, no signs, no watermark."
MOVES = ["in", "out", "left", "right"]
SFX = ["none", "page", "bell", "chime", "brush", "whoosh", "pop", "thud"]
NARRATOR = "Người dẫn"
PRICES = {  # USD per million tokens (input, output), Anthropic list prices; output includes thinking
    "claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50),
}
WORDS_PER_VOICE_SECOND = 3.5   # measured on the pilot: 193 words in 54.04 s of VieNeu speech
TAIL_SECONDS = 5.1             # 0.6 s after the last word + 4.5 s end card


def schema():
    s = lambda: {"type": "string"}
    voice = {"type": "string", "enum": list(VOICES)}
    obj = lambda props: {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}
    return obj({
        "title": s(), "summary": s(), "narrator_voice": voice,
        "main_character": obj({"name": s(), "voice": voice, "look": s()}),
        "side_characters": {"type": "array", "items": obj({"name": s(), "voice": voice, "look": s()})},
        "scenes": {"type": "array", "items": obj({"setting": s(), "main_character_in_shot": {"type": "boolean"}})},
        "paragraphs": {"type": "array", "items": obj({
            "scene": {"type": "integer"}, "move": {"type": "string", "enum": MOVES},
            "sfx": {"type": "string", "enum": SFX},
            "lines": {"type": "array", "items": obj({"speaker": s(), "text": s()})}})},
        "music": obj({"caption": s()}),
        "end_card": obj({"title": s(), "subtitle": s()}),
        "youtube": obj({"title": s(), "description": s(), "tags": {"type": "array", "items": s()}}),
        "facts_to_check": {"type": "array", "items": s()},
    })


SYSTEM = f"""You are the director and screenwriter of a Vietnamese YouTube channel that makes illustrated story films:
still pictures with slow camera moves, a narrator, short character dialogue, background music and a few sound effects.
You write the whole film as one plan. Everything the audience hears or reads is natural, correct Vietnamese with full
diacritics; image prompts and the music caption are in English.

Rules for the spoken text:
- Write for the ear: short sentences, concrete images, warm and clear. No lists, headings, emoji, symbols, URLs,
  English words or abbreviations. Write years and numbers as digits.
- The narrator's lines use the speaker "{NARRATOR}". A character's line uses the character's exact name and sounds like
  that character. Names never contain a colon.
- Only well-established facts. If unsure of a date, number or name, leave it out. Put every factual claim (dates,
  numbers, names, records) in facts_to_check so a person can verify it before upload.
- End with a friendly closing line that invites the viewer to the next episode.

Rules for pictures (each picture takes about 15 minutes to draw on the channel's computers):
- scenes are the distinct pictures; a paragraph's scene is the 0-based index into scenes. Reuse a scene in several paragraphs when the place stays the same.
- Each paragraph is one shot: 1 to 4 sentences, about 5 to 15 seconds of speech, shown over one scene picture with a
  camera move (in, out, left, right; vary them) and at most one sound effect at its start (or none).
- setting is an English image prompt for one scene: place, time of day, action, expression, shot size. When the main
  character is in the picture, write MAINCHAR where they appear (it is replaced by their reference description) and set
  main_character_in_shot. Never ask for text, letters, signs or writing in a picture; never name real living people.
- main_character.look is an English description precise enough to draw the same person every time: age, face, hair,
  clothes with colours, one distinctive accessory. Side characters appear only in the dialogue and in setting text.

Voices (choose by gender and region; the narrator is usually a storytelling voice):
{chr(10).join(f"- {k}: {v}" for k, v in VOICES.items())}

music.caption: an English description for an instrumental music generator: genre, 2-3 instruments, mood, tempo; no
vocals and no artist names. end_card: a short Vietnamese title and a one-line Vietnamese goodbye. youtube: a Vietnamese
title under 70 characters, a 2-4 sentence description, 5-10 tags."""


def brief(req):
    sec = int(req["seconds"])
    words = round(max(10, sec - TAIL_SECONDS) * WORDS_PER_VOICE_SECOND)
    scenes = max(2, min(24, round(sec / 20)))
    paras = max(3, round((sec - TAIL_SECONDS) / 10))
    return (f"Topic: {req['topic']}\n"
            f"Film length: {sec} seconds. Spoken text in total: about {words} Vietnamese words (syllables), "
            f"within ±10 %.\nAbout {paras} paragraphs and {scenes} distinct scenes.\n"
            f"Picture style (fixed by the channel): {req['style']}.\n"
            + (f"Notes from the channel owner: {req['notes']}\n" if req.get("notes") else ""))


def call_claude(req, model, effort, max_tokens):
    import anthropic
    client = anthropic.Anthropic()
    kw = dict(model=model, max_tokens=max_tokens, system=SYSTEM, thinking={"type": "adaptive"},
              output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema()}},
              messages=[{"role": "user", "content": brief(req)}])
    try:
        if model.startswith("claude-haiku"):          # Haiku has no server-side refusal fallback
            with client.messages.stream(**kw) as st:
                return st.get_final_message()
        with client.beta.messages.stream(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw) as st:
            return st.get_final_message()
    except anthropic.AuthenticationError:
        print("api_director: the API key was refused (check the ANTHROPIC_API_KEY secret)", file=sys.stderr); sys.exit(5)
    except anthropic.RateLimitError:
        print("api_director: rate limited after retries, try again later", file=sys.stderr); sys.exit(5)
    except anthropic.APIStatusError as e:
        print(f"api_director: API error {e.status_code}: {e.message}", file=sys.stderr); sys.exit(5)
    except anthropic.APIConnectionError:
        print("api_director: cannot reach the API", file=sys.stderr); sys.exit(5)


def clean(t):
    t = re.sub(r"\s+", " ", str(t)).strip()
    return re.sub(r"^[#*\-\s]+", "", t)


def validate(plan):
    """Repair what a schema cannot express, so the rest of the pipeline never trips on it."""
    ns = len(plan["scenes"])
    if ns == 0 or not plan["paragraphs"]:
        sys.exit("api_director: the plan has no scenes or no paragraphs")
    mc = plan["main_character"]
    mc["name"] = clean(mc["name"]).replace(":", "")[:40]
    cast = {mc["name"]: mc["voice"]}
    for c in plan["side_characters"]:
        c["name"] = clean(c["name"]).replace(":", "")[:40]
        cast[c["name"]] = c["voice"]
    used, idx = set(), [int(p["scene"]) for p in plan["paragraphs"]]
    one_based = min(idx) >= 1 and max(idx) == ns            # the model counted scenes from 1
    for p in plan["paragraphs"]:
        p["scene"] = min(max(int(p["scene"]) - one_based, 0), ns - 1)
        used.add(p["scene"])
        lines = []
        for ln in p["lines"]:
            text = clean(ln["text"])
            if not text:
                continue
            sp = clean(ln["speaker"]).replace(":", "")
            lines.append({"speaker": sp if sp in cast else NARRATOR, "text": text})
        p["lines"] = lines
    plan["paragraphs"] = [p for p in plan["paragraphs"] if p["lines"]]
    for i, sc in enumerate(plan["scenes"]):
        sc["id"] = f"sc{i + 1:02d}"
        sc["used"] = i in used
    return plan, cast


def write_outputs(plan, cast, req, out):
    st = STYLES.get(req["style"], STYLES["comic-history"])
    mc = plan["main_character"]
    ident = f"the same {mc['name']} as in the reference image: {mc['look'].rstrip('.')}"
    images = [{"id": "char", "size": "1024x576", "seed": 1001, "ref": False,
               "prompt": f"Character model sheet of one character. {st}. {mc['look'].rstrip('.')}. Three full-body "
                         f"poses side by side: front view, three-quarter view, back view. Plain white background. "
                         f"{NO_TEXT}"}]
    for sc in plan["scenes"]:
        if not sc["used"]:
            continue
        s = sc["setting"].strip()
        if sc["main_character_in_shot"]:
            s = s.replace("MAINCHAR", ident) if "MAINCHAR" in s else f"{s} In the picture: {ident}."
        else:
            s = s.replace("MAINCHAR", mc["name"])
        images.append({"id": sc["id"], "size": "768x432", "seed": 2024, "ref": sc["main_character_in_shot"],
                       "prompt": f"{st}. {s} {NO_TEXT}"})
    md = [f"# {clean(plan['title'])}", "", f"[giọng: {plan['narrator_voice']}]"]
    md += [f"[vai: {n} = {v}]" for n, v in cast.items()]
    for p in plan["paragraphs"]:
        md.append("")
        md += [ln["text"] if ln["speaker"] == NARRATOR else f"{ln['speaker']}: {ln['text']}" for ln in p["lines"]]
    json.dump(plan, open(os.path.join(out, "plan.json"), "w"), ensure_ascii=False, indent=1)
    json.dump(images, open(os.path.join(out, "images.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "script.md"), "w").write("\n".join(md) + "\n")
    return images


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("request"); ap.add_argument("out")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--max-tokens", type=int, default=32000)
    ap.add_argument("--plan", help="skip the API: rebuild the outputs from a stored plan.json (retries, tests)")
    a = ap.parse_args()
    try:
        req = json.load(open(a.request))
        req["topic"] = clean(req["topic"]); req["seconds"] = int(req.get("seconds") or 60)
        req["style"] = req.get("style") or "comic-history"
        assert req["topic"] and 20 <= req["seconds"] <= 1800 and req["style"] in STYLES
    except Exception as e:
        print(f"api_director: bad request file ({e}); need topic, seconds 20-1800, style in {list(STYLES)}",
              file=sys.stderr); sys.exit(2)
    os.makedirs(a.out, exist_ok=True)
    usage = {"model": a.model, "effort": a.effort}
    if a.plan:
        plan = json.load(open(a.plan))
        prev = os.path.join(os.path.dirname(os.path.abspath(a.plan)), "usage.json")
        if os.path.exists(prev):                  # a stored plan: keep what the first call cost, spend nothing now
            old = json.load(open(prev))
            usage.update({k: old[k] for k in ("model", "effort", "served_by", "request_id", "stop_reason",
                                              "input_tokens", "output_tokens", "est_cost_usd", "note") if k in old})
        usage["plan_reused"] = True
    else:
        msg = call_claude(req, a.model, a.effort, a.max_tokens)
        u = msg.usage
        pin, pout = PRICES.get(a.model, PRICES["claude-opus-5-5"])
        usage.update(served_by=msg.model, request_id=getattr(msg, "_request_id", None), stop_reason=msg.stop_reason,
                     input_tokens=u.input_tokens, output_tokens=u.output_tokens,
                     est_cost_usd=round(u.input_tokens * pin / 1e6 + u.output_tokens * pout / 1e6, 4),
                     note="estimate at list prices; output tokens include thinking")
        json.dump(usage, open(os.path.join(a.out, "usage.json"), "w"), indent=1)
        if msg.stop_reason == "refusal":
            d = getattr(msg, "stop_details", None)
            print(f"api_director: refused ({getattr(d, 'category', None)}): {getattr(d, 'explanation', '')}",
                  file=sys.stderr); sys.exit(3)
        if msg.stop_reason == "max_tokens":
            print("api_director: output cut by max_tokens; raise --max-tokens", file=sys.stderr); sys.exit(4)
        text = next(b.text for b in msg.content if b.type == "text")
        plan = json.loads(text)
    plan, cast = validate(plan)
    images = write_outputs(plan, cast, req, a.out)
    words = sum(len(ln["text"].split()) for p in plan["paragraphs"] for ln in p["lines"])
    usage.update(words=words, paragraphs=len(plan["paragraphs"]), pictures=len(images),
                 est_voice_s=round(words / WORDS_PER_VOICE_SECOND, 1))
    json.dump(usage, open(os.path.join(a.out, "usage.json"), "w"), indent=1)
    print(json.dumps({"title": plan["title"], **usage}, ensure_ascii=False))


if __name__ == "__main__":
    main()
