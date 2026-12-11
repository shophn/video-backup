#!/usr/bin/env python3
"""Script for one 3D YouTube Short (9:16, 40–55 s) adapted from a sourced Vietnamese folk tale, written by the Claude API.

  plan_shorts.py REQUEST.json OUT_DIR [--model claude-opus-5-5] [--effort high]

REQUEST.json: {"id": "BP-001", "series": "BP", "title": "Con trăn rồng", "source_url": "https://...", "source_ref": "..."}
The source page is fetched here (never committed), cleaned to text and given to the model, which retells the tale in its
own words (AGENT & QA A02–A04). One call; at most one more call if the script is too short or too long for 40–55 s.
OUT_DIR gets script.json, usage.json and source.txt (the fetched text, kept only in the run's artifact).
"""
import argparse, html, json, os, re, sys, unicodedata, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PRICES = {"claude-opus-5-5": (4.0, 20.0), "claude-sonnet-5-5": (2.0, 10.0), "claude-haiku-5-5": (.1, .5)}
ACTIONS = {
    "stand": "đứng yên, thở nhẹ", "talk": "nói kèm cử chỉ tay", "point": "chỉ tay", "bow": "cúi chào, khúm núm",
    "offer": "đưa vật bằng tay phải", "take": "đưa tay nhận vật", "laugh": "cười lớn, ôm bụng", "shocked": "giật mình, lùi lại",
    "think": "tay chống cằm suy nghĩ", "angry": "tức giận, nắm tay, nhoài người", "shrug": "nhún vai, xoè tay",
    "wave": "vẫy tay", "proud": "chống nạnh, ưỡn ngực", "whisper": "ghé tai nói nhỏ",
}
FACES = {"neutral": "bình thường", "impatient": "bực, sốt ruột", "hungry": "thèm thuồng", "humble": "khiêm nhường",
         "sly": "ranh mãnh", "savor": "khoái chí", "curious": "tò mò", "stunned": "sững sờ", "sheepish": "ngượng, bẽ mặt"}
PROPS = {"none": "không cầm gì", "jar": "lọ, hũ, vò", "bowl": "bát", "cup": "chén", "scroll": "tờ giấy, đơn, sách",
         "purse": "túi tiền", "fish": "con cá", "basket": "cái giỏ, thúng", "fruit": "quả", "stick": "gậy, roi, cần câu",
         "fan": "quạt", "rope": "sợi dây", "bottle": "chai rượu, bầu rượu"}


def fold(s):
    s = unicodedata.normalize("NFD", s.replace("Đ", "D").replace("đ", "d").replace("Ð", "D"))
    return re.sub(r"\s+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn")).lower().strip()


def fetch_text(url, title):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (folk-tale shorts pipeline)"})
    raw = urllib.request.urlopen(req, timeout=60).read()
    if url.lower().endswith(".pdf") or raw[:5] == b"%PDF-":
        import subprocess, tempfile
        with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
            f.write(raw); f.flush()
            s = subprocess.run(["pdftotext", "-layout", f.name, "-"], capture_output=True, text=True, check=True).stdout
    else:
        s = raw.decode("utf-8", "ignore")
        s = re.sub(r"<(script|style|nav|header|footer|noscript)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
        s = re.sub(r"<br\s*/?>|</p>|</div>|</h\d>", "\n", s, flags=re.I)
        s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    s = "\n".join(re.sub(r"[ \t]+", " ", ln).strip() for ln in s.splitlines())
    s = re.sub(r"\n{2,}", "\n", s)
    # start at the last heading-like occurrence of the title that is followed by real prose
    ft, fs = fold(title), fold(s)
    starts = [m.start() for m in re.finditer(re.escape(ft), fs)] or [0]
    best = max(starts, key=lambda i: len(re.findall(r"[.!?…]", fs[i:i + 3000])))
    lines = s[best:best + 9000].strip().splitlines()
    prose = [k for k, ln in enumerate(lines) if len(ln) > 60 and re.search(r"[.!?…:]", ln)]
    return "\n".join(lines[:prose[-1] + 1] if prose else lines)        # drop menus and link spam after the last paragraph


def schema(speakers):
    line = {"type": "object", "additionalProperties": False,
            "required": ["speaker", "text", "action", "face", "prop", "listener"],
            "properties": {"speaker": {"type": "string", "enum": speakers},
                           "text": {"type": "string"},
                           "action": {"type": "string", "enum": list(ACTIONS)},
                           "face": {"type": "string", "enum": list(FACES)},
                           "prop": {"type": "string", "enum": list(PROPS)},
                           "listener": {"type": "string", "enum": speakers + ["none"]}}}
    return {"type": "object", "additionalProperties": False,
            "required": ["suitable", "suitable_note", "title", "hook_overlay", "source_summary", "adaptation_note", "lines", "seo"],
            "properties": {
                "suitable": {"type": "boolean"}, "suitable_note": {"type": "string"},
                "title": {"type": "string"}, "hook_overlay": {"type": "string"},
                "source_summary": {"type": "string"}, "adaptation_note": {"type": "string"},
                "lines": {"type": "array", "items": line},
                "seo": {"type": "object", "additionalProperties": False,
                        "required": ["yt_title", "description", "hashtags", "keywords", "playlist", "thumbnail_text"],
                        "properties": {"yt_title": {"type": "string"}, "description": {"type": "string"},
                                       "hashtags": {"type": "array", "items": {"type": "string"}},
                                       "keywords": {"type": "array", "items": {"type": "string"}},
                                       "playlist": {"type": "string"}, "thumbnail_text": {"type": "string"}}}}}


def system_prompt(P):
    cast = "\n".join(f"- {k}: {c['name']}{' (nhân vật chính, đẹp trai/xinh, cuốn hút)' if c.get('hero') or c.get('pretty') else ''}"
                     for k, c in P["cast"].items())
    return (f"Bạn là biên kịch phim hoạt hình hài cho kênh YouTube truyện cười dân gian Việt Nam, series «{P['name']}».\n"
            f"{P['rules']}\nVùng miền, bối cảnh: {P['region']}. {P['style_note']}\n"
            f"Nhân vật có sẵn (mã: tên). Chỉ dùng các mã này; vai phụ không có trong danh sách thì để người dẫn chuyện (narrator) kể lại:\n{cast}\n"
            "- narrator: người dẫn chuyện (không xuất hiện trên hình)\n"
            "Mỗi phim dùng tối đa ba nhân vật xuất hiện trên hình, cộng narrator. Nhân vật chính nói nhiều nhất và nói câu chốt.\n"
            f"action (cử chỉ của người nói): {json.dumps(ACTIONS, ensure_ascii=False)}\n"
            f"face (nét mặt của người nói): {json.dumps(FACES, ensure_ascii=False)}\n"
            f"prop (vật người nói cầm trong câu đó; 'none' nếu không): {json.dumps(PROPS, ensure_ascii=False)}\n"
            "listener: người được nói tới (narrator thì 'none').")


def brief(req, src, extra=""):
    return (f"Truyện: {req['id']} – «{req['title']}» (series {req['series']}).\nNguồn: {req.get('source_ref') or req['source_url']}\n\n"
            f"BẢN KỂ NGUỒN (chỉ để đọc hiểu, chuyển thể bằng lời của bạn):\n<<<\n{src}\n>>>\n\n"
            "Viết kịch bản Shorts 40–55 giây: 10–15 câu, tổng cộng khoảng 125–160 tiếng (âm tiết). "
            "Câu 1 là hook ≤ 3 giây (có thể do nhân vật chính hoặc narrator nói). Có cao trào và cú chốt gây cười ở câu cuối hoặc gần cuối. "
            "hook_overlay: 2–6 chữ in lên màn hình ở giây đầu. title: tên phim ngắn gọn. "
            "source_summary: tóm tắt cốt truyện gốc 2–3 câu bằng lời của bạn. adaptation_note: những gì đã rút gọn hay đổi khi chuyển thể. "
            "suitable=false nếu bản nguồn không phải truyện này, thiếu cốt truyện, hoặc nội dung không phù hợp khán giả (giải thích ở suitable_note). "
            "seo: yt_title ≤ 90 ký tự có từ khóa chính và #Shorts; description 3–5 câu (giới thiệu, ghi nguồn truyện dân gian, "
            "ghi 'Phim hoạt hình tạo bằng công cụ AI và 3D'), 6–10 hashtags, 8–12 keywords, playlist = tên series, thumbnail_text ≤ 5 chữ."
            + (f"\n\nSỬA LẠI: {extra}" if extra else ""))


def syllables(t):
    return len(re.findall(r"[^\W\d_]+", t, flags=re.UNICODE))


def call(model, effort, system, content, speakers):
    import anthropic
    client = anthropic.Anthropic()
    kw = dict(model=model, max_tokens=20000, system=system, thinking={"type": "adaptive"},
              output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema(speakers)}},
              messages=[{"role": "user", "content": content}])
    try:
        with client.beta.messages.stream(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw) as st:
            return st.get_final_message()
    except anthropic.AuthenticationError:
        sys.exit("plan_shorts: the API key was refused (check the ANTHROPIC_API_KEY secret)")
    except anthropic.APIStatusError as e:
        sys.exit(f"plan_shorts: API error {e.status_code}: {e.message}")
    except anthropic.APIConnectionError:
        sys.exit("plan_shorts: cannot reach the API")


def clean(p, P):
    lines = []
    for L in p["lines"]:
        t = re.sub(r"\s+", " ", L["text"]).strip().strip('"“”')
        if t:
            lines.append({**L, "text": t, "listener": L["listener"] if L["speaker"] != "narrator" else "none"})
    p["lines"] = lines
    p["syllables"] = sum(syllables(L["text"]) for L in lines)
    p["cast"] = [k for k in P["cast"] if any(L["speaker"] == k or L["listener"] == k for L in lines)]
    return p


def problems(p):
    out = []
    if not 10 <= len(p["lines"]) <= 16: out.append(f"cần 10–15 câu (đang có {len(p['lines'])})")
    if p["syllables"] < 118: out.append(f"quá ngắn: {p['syllables']} tiếng, cần 125–160")
    if p["syllables"] > 172: out.append(f"quá dài: {p['syllables']} tiếng, cần 125–160")
    if len(p["cast"]) > 3: out.append(f"quá nhiều nhân vật trên hình ({', '.join(p['cast'])}), tối đa ba")
    if not p["cast"]: out.append("không có nhân vật nào trên hình")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("request"); ap.add_argument("out")
    ap.add_argument("--model", default="claude-opus-5-5"); ap.add_argument("--effort", default="high")
    ap.add_argument("--source-file", help="use this text instead of fetching source_url (tests)")
    a = ap.parse_args()
    req = json.load(open(a.request, encoding="utf-8"))
    P = json.load(open(os.path.join(HERE, "series", f"{req['series']}.json"), encoding="utf-8"))
    os.makedirs(a.out, exist_ok=True)
    src = open(a.source_file, encoding="utf-8").read() if a.source_file else fetch_text(req["source_url"], req["title"])
    if len(re.findall(r"[.!?…]", src)) < 6:
        sys.exit(f"plan_shorts: the source page has no readable tale text ({len(src)} chars) — HOLD, check {req['source_url']}")
    open(os.path.join(a.out, "source.txt"), "w", encoding="utf-8").write(src)
    speakers = ["narrator"] + list(P["cast"])
    system = system_prompt(P)
    calls, extra, plan = [], "", None
    for attempt in range(2):
        msg = call(a.model, a.effort, system, brief(req, src, extra), speakers)
        calls.append(msg)
        if msg.stop_reason in ("refusal", "max_tokens"):
            sys.exit(f"plan_shorts: stop_reason={msg.stop_reason}")
        plan = clean(json.loads(next(b.text for b in msg.content if b.type == "text")), P)
        if not plan["suitable"]:
            break
        issues = problems(plan)
        if not issues:
            break
        extra = "; ".join(issues) + ". Giữ nguyên cốt truyện và cú chốt."
        print(f"plan_shorts: lần {attempt + 1}: {extra}", file=sys.stderr)
    pin, pout = PRICES.get(a.model, PRICES["claude-opus-5-5"])
    it = sum(m.usage.input_tokens for m in calls); ot = sum(m.usage.output_tokens for m in calls)
    cost = round((it * pin + ot * pout) / 1e6, 4)
    plan.update({"id": req["id"], "series": req["series"], "series_name": P["name"], "source_url": req["source_url"],
                 "source_ref": req.get("source_ref", ""), "tale_title": req["title"]})
    json.dump(plan, open(os.path.join(a.out, "script.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump({"model": a.model, "served_by": calls[-1].model, "effort": a.effort, "calls": len(calls),
               "input_tokens": it, "output_tokens": ot, "est_cost_usd": cost,
               "note": "estimate at list prices; output tokens include thinking"},
              open(os.path.join(a.out, "usage.json"), "w"), indent=1)
    print(f"plan_shorts: {req['id']} «{plan['title']}» · {len(plan['lines'])} câu · {plan['syllables']} tiếng · "
          f"cast {plan['cast']} · {len(calls)} lần gọi · {it}+{ot} token ≈ {cost} USD")
    for L in plan["lines"]:
        print(f"  {L['speaker']:9} [{L['face']}/{L['action']}/{L['prop']}] {L['text']}")
    if not plan["suitable"]:
        sys.exit(f"plan_shorts: not suitable — {plan['suitable_note']}")
    left = problems(plan)
    if left:
        sys.exit("plan_shorts: " + "; ".join(left))


if __name__ == "__main__":
    main()
