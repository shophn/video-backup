#!/usr/bin/env python3
"""Episode checkpoint for long autopilot runs: one JSON per episode, safe to commit (no secrets ever).

  checkpoint.py init  <ckpt.json> --series "<name>" --episode 3 --title "<title>" --scenes 12
  checkpoint.py set   <ckpt.json> <scene|episode> <field> <value>     e.g.  set ck.json 4 status rendered
  checkpoint.py show  <ckpt.json>                                     summary + the next thing to do

Scene status moves planned → voiced → rendered → qa_pass (or qa_fail) → assembled; the episode status moves
planning → producing → qa_pass → uploaded. Every change is time-stamped. The Master Matrix and this file are the
source of truth after a crash or a new session; memory tools only point here.
"""
import json, sys, time

ORDER = ["planned", "voiced", "rendered", "qa_fail", "qa_pass", "assembled"]
SECRET_HINTS = ("token", "password", "api_key", "apikey", "secret", "bearer", "sk-ant", "ghp_", "authorization")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def load(p):
    return json.load(open(p, encoding="utf-8"))


def save(p, d):
    blob = json.dumps(d, ensure_ascii=False, indent=1)
    if any(h in blob.lower() for h in SECRET_HINTS):
        sys.exit("refused: the checkpoint would contain something that looks like a credential")
    open(p, "w", encoding="utf-8").write(blob + "\n")


def main(a):
    if len(a) < 2:
        sys.exit(__doc__)
    cmd, p = a[0], a[1]
    if cmd == "init":
        kv = dict(zip(a[2::2], a[3::2]))
        n = int(kv.get("--scenes", "1"))
        save(p, {"series": kv.get("--series", ""), "episode": int(kv.get("--episode", "1")),
                 "title": kv.get("--title", ""), "status": "planning", "updated": now(),
                 "scenes": [{"n": i + 1, "status": "planned", "file": "", "seconds": None, "notes": ""} for i in range(n)],
                 "log": [f"{now()} init"]})
    elif cmd == "set":
        d = load(p); target, field, value = a[2], a[3], " ".join(a[4:])
        try:
            value = json.loads(value)
        except ValueError:
            pass
        if target == "episode":
            d[field] = value
        else:
            d["scenes"][int(target) - 1][field] = value
        d["updated"] = now(); d["log"].append(f"{now()} {target}.{field}={value}")
        save(p, d)
    elif cmd != "show":
        sys.exit(__doc__)
    d = load(p)
    counts = {s: sum(1 for x in d["scenes"] if x["status"] == s) for s in ORDER}
    nxt = next((x for x in d["scenes"] if x["status"] not in ("qa_pass", "assembled")), None)
    print(f'{d["series"]} · tập {d["episode"]}: {d["title"]} · {d["status"]} · ' +
          ", ".join(f"{k} {v}" for k, v in counts.items() if v))
    print("next:", f'scene {nxt["n"]} ({nxt["status"]})' if nxt else "assemble / upload the episode")


if __name__ == "__main__":
    main(sys.argv[1:])
