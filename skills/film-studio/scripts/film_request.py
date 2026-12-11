#!/usr/bin/env python3
"""film_request.py: turn a GitHub event (Run workflow form, an issue "Phim: ...", or a pushed request file) into the
request.json that api_director.py reads. Values come from environment variables, never from the command line.

  film_request.py OUT.json

Issue form (phone friendly): title "Phim: <chủ đề>", body lines such as
  thời lượng: 90 giây     (or "2 phút")
  kiểu: storybook         (comic-history | storybook | manga | documentary)
  model: sonnet           (opus | sonnet | haiku)
  anything else           -> notes for the director
"""
import json, os, re, sys

MODELS = {"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}
STYLES = ["comic-history", "storybook", "manga", "documentary"]


def model_of(v):
    v = (v or "").strip().lower()
    return next((m for k, m in MODELS.items() if k in v), "claude-opus-5-5")


def seconds_of(text, default=60):
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(phút|phut|min)", text, re.I)
    if m:
        return int(float(m.group(1).replace(",", ".")) * 60)
    m = re.search(r"(\d+)\s*(giây|giay|s\b|sec)", text, re.I)
    return int(m.group(1)) if m else default


def from_issue():
    title, body = os.environ.get("ISSUE_TITLE", ""), os.environ.get("ISSUE_BODY", "") or ""
    topic = re.sub(r"^\s*phim\s*:\s*", "", title, flags=re.I).strip()
    req, notes = {"topic": topic, "seconds": 60, "style": "comic-history", "model": "claude-opus-5-5"}, []
    for line in body.splitlines():
        k, _, v = line.partition(":")
        key = k.strip().lower()
        if key in ("thời lượng", "thoi luong", "độ dài", "do dai", "giây", "phút", "length"):
            req["seconds"] = seconds_of(f"{v} {key}")
        elif key in ("kiểu", "kieu", "style", "phong cách"):
            req["style"] = next((s for s in STYLES if s in v.lower()), "comic-history")
        elif key == "model":
            req["model"] = model_of(v)
        elif line.strip():
            notes.append(line.strip())
    req["notes"] = " ".join(notes)[:2000]
    return req


def main():
    ev = os.environ.get("EVENT", "")
    if ev == "issues":
        req = from_issue()
    elif ev == "push":
        path = os.environ.get("REQUEST_FILE", "")
        if not path:
            sys.exit("film_request: no request file in this push")
        req = json.load(open(path))
        req["model"] = model_of(req.get("model"))
    else:  # workflow_dispatch
        req = {"topic": os.environ.get("IN_TOPIC", ""), "seconds": seconds_of(os.environ.get("IN_SECONDS", "60") + " s"),
               "style": os.environ.get("IN_STYLE") or "comic-history", "model": model_of(os.environ.get("IN_MODEL")),
               "notes": os.environ.get("IN_NOTES", "")}
    req["seconds"] = max(20, min(1800, int(req.get("seconds") or 60)))
    if req.get("style") not in STYLES:
        req["style"] = "comic-history"
    if not req.get("topic"):
        sys.exit("film_request: empty topic")
    json.dump(req, open(sys.argv[1], "w"), ensure_ascii=False, indent=1)
    print(json.dumps(req, ensure_ascii=False))


if __name__ == "__main__":
    main()
