#!/usr/bin/env python3
"""film_result.py: the result of one film made by the film-core workflow, for the queue (film_queue.py record).

  film_result.py KEY PLAN_DIR META_DIR OUT_DIR

Reads NEEDS (toJSON(needs) of the workflow's result job) and the GITHUB_* variables from the environment. Writes
OUT_DIR/result.json (stage results; status done, review (made, but some voice lines need a listen) or failed;
where it failed; title, QA, length, API usage, run link) and copies the small text files next to it: the plan (so a retry reuses it and pays nothing), script, usage, YouTube
kit, subtitles and QA report. Missing inputs are fine: a film that failed early still gets a result. Never fails.
"""
import datetime, json, os, shutil, sys

STAGES = ["plan", "voice", "sheet", "scenes", "music", "assemble"]
FROM_PLAN = ["plan.json", "usage.json", "images.json", "script.md", "request.json"]
FROM_META = ["report.md", "youtube.txt", "narration.srt", "qa.json", "film.json", "voice_qa.json"]


def read(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return {}


def main():
    key, plan_dir, meta_dir, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    needs = json.loads(os.environ.get("NEEDS") or "{}")
    stages = {s: (needs.get(s) or {}).get("result", "missing") for s in STAGES}
    name = ((needs.get("plan") or {}).get("outputs") or {}).get("name") or ""
    for d, files in ((plan_dir, FROM_PLAN), (meta_dir, FROM_META)):
        for f in files:
            if os.path.isfile(os.path.join(d, f)):
                shutil.copyfile(os.path.join(d, f), os.path.join(out, f))
    plan, usage, qa, film, vqa = (read(os.path.join(out, f)) for f in
                                  ("plan.json", "usage.json", "qa.json", "film.json", "voice_qa.json"))
    qa_result = qa.get("result")
    done = stages["assemble"] == "success" and qa_result == "PASS"
    review = [{"i": x.get("i"), "text": x.get("text"), "flags": x.get("flags")} for x in vqa.get("issues") or []]
    failed_at = None
    if not done:
        if stages["assemble"] in ("success", "failure") and qa_result == "FAIL":
            failed_at = "qa"
        else:
            failed_at = next((s for s in STAGES if stages[s] in ("failure", "cancelled")), None) or \
                        next((s for s in STAGES if stages[s] != "success"), "unknown")
    server, repo, run = (os.environ.get(k, "") for k in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID"))
    result = {
        "key": key, "status": ("review" if review else "done") if done else "failed", "failed_at": failed_at,
        "stages": stages, "title": plan.get("title"), "qa": qa_result, "voice_review": review,
        "total_s": film.get("total_s") or ((qa.get("checks") or {}).get("duration") or {}).get("value"),
        "artifact": f"{key}-{name}" if done or stages["assemble"] == "success" or failed_at == "qa" else None,
        "usage": usage, "plan_reused": bool(usage.get("plan_reused")),
        "run_id": int(run) if run.isdigit() else run, "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "run_url": f"{server}/{repo}/actions/runs/{run}" if run else None,
        "finished_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    json.dump(result, open(os.path.join(out, "result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{key}: {result['status']}" + (f" (lỗi ở bước {failed_at})" if failed_at else "") +
          (f" ({len(review)} câu cần nghe lại)" if review else "") +
          f" | {result['title']} | QA {qa_result} | {result['total_s']} s | "
          f"API {usage.get('est_cost_usd')} USD" + (" (dùng lại kịch bản)" if result["plan_reused"] else ""))


if __name__ == "__main__":
    main()
