#!/usr/bin/env python3
"""film_queue.py: a production queue of many films (for example 211 rows of an Excel sheet) for the
"Film batch" workflow, which makes the films a few at a time with the Claude API and free GitHub runners.

  film_queue.py import  SHEET.xlsx QUEUE.json [--sheet NAME] [--map field=Header ...] [--seconds 600]
                        [--style comic-history] [--model opus]
  film_queue.py status  QUEUE.json
  film_queue.py estimate QUEUE.json [--model opus]
  film_queue.py next    QUEUE.json COUNT [--retry]        JSON list for the workflow matrix (within the budget)
  film_queue.py record  QUEUE.json RESULTS_DIR OUT_DIR    store the results of a batch run
  film_queue.py mark    QUEUE.json KEYS STATUS [--note ...]   KEYS: f001,f002 or all; STATUS todo|skip|hold|done
  film_queue.py budget  QUEUE.json USD                    the total API spend allowed for this queue
  film_queue.py export  QUEUE.json OUT.xlsx               results as a new Excel file (never overwrites)

The queue file is JSON: settings, the column mapping that was used, and one entry per film with its request
(topic, seconds, style, model, notes), status (todo, done, review, failed, skip, hold; review = made, but some
voice lines need a listen before upload) and every attempt (run, stage reached,
QA, length, API cost). Nothing here calls the API. "next" never returns films that would take the spend past
budget_usd, and a film whose plan is already stored is free to run again (the plan is reused, not re-bought).
A new queue starts with budget_usd 0: films only run after the owner approves a budget ("budget").
"""
import argparse, datetime, json, os, re, sys, unicodedata

MODELS = {"opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5", "haiku": "claude-haiku-5-5"}
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-sonnet-5-5": (2.00, 10.00), "claude-haiku-5-5": (0.10, 0.50)}
STYLES = ["comic-history", "storybook", "manga", "documentary"]
STYLE_WORDS = [  # normalised words in the sheet -> look of the pictures
    ("manga", "manga"), ("anime", "manga"), ("truyen tranh nhat", "manga"),
    ("co tich", "storybook"), ("thieu nhi", "storybook"), ("storybook", "storybook"), ("mau nuoc", "storybook"),
    ("tai lieu", "documentary"), ("documentary", "documentary"), ("khoa hoc", "documentary"),
    ("thuc te", "documentary"), ("chan thuc", "documentary"),
    ("comic", "comic-history"), ("lich su", "comic-history"), ("hoat hinh", "comic-history"),
    ("2d", "comic-history"), ("cartoon", "comic-history"), ("truyen tranh", "comic-history"),
]
FIELDS = {  # field -> normalised header names (longest match wins; each field takes one column)
    "id": ["id", "#", "stt", "ma", "ma phim", "ma video", "so thu tu", "no", "code"],
    "topic": ["chu de", "tieu de", "ten phim", "ten video", "topic", "title", "de tai", "y tuong", "ten",
              "phim", "cau chuyen", "story", "subject", "tieu de phim", "ten tap"],
    "seconds": ["thoi luong", "do dai", "duration", "length", "thoi gian", "so phut", "runtime", "phut", "giay"],
    "style": ["kieu", "style", "phong cach", "the loai", "loai phim", "hinh thuc", "genre", "kieu hinh", "loai"],
    "notes": ["ghi chu", "notes", "note", "mo ta", "description", "yeu cau", "brief", "tom tat", "noi dung",
              "chi tiet", "dan y", "outline", "huong dan", "synopsis", "kich ban"],
    "series": ["series", "bo phim", "loat phim", "chuyen muc", "playlist", "nhom"],
    "episode": ["tap", "episode", "so tap", "ep", "tap so"],
    "status": ["trang thai", "status", "tinh trang", "tien do"],
    "model": ["model"],
}
DONE_WORDS = ["xong", "done", "da lam", "hoan thanh", "da dang", "published", "complete", "roi"]
HOLD_WORDS = ["hoan", "tam dung", "hold", "bo qua", "skip", "khong lam", "huy"]
WORDS_PER_SECOND = 3.5
OUT_TOKENS = (2500, 14.0)   # output tokens ~ a + b * words, from the first real film (185 words -> 5167 tokens)
IN_TOKENS = 4000
PICTURE_MIN = 15.0          # minutes per picture on a 4-core machine (sheet Benchmarks of the Matrix)


def norm(s):
    s = unicodedata.normalize("NFD", str(s or "")).replace("đ", "d").replace("Đ", "D")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9#]+", " ", s).strip()


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(path):
    return json.load(open(path, encoding="utf-8"))


def save(q, path):
    tmp = path + ".tmp"
    json.dump(q, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)


# ---------------------------------------------------------------- import

def unit_of(header):
    h = norm(header)
    if re.search(r"\b(giay|sec|seconds|s)\b", h):
        return "sec"
    if re.search(r"\b(phut|min|minutes|minute|p)\b", h):
        return "min"
    return ""


def parse_seconds(v, unit):
    """Seconds from a duration cell; returns (seconds or None, note)."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None, ""
    if isinstance(v, datetime.timedelta):
        return int(v.total_seconds()), ""
    if isinstance(v, datetime.time):          # 08:30 typed in Excel: hours:minutes, almost always meant mm:ss
        if v.hour:
            return v.hour * 60 + v.minute, f"đọc {v.strftime('%H:%M')} là {v.hour} phút {v.minute} giây"
        return v.minute * 60 + v.second, ""
    if isinstance(v, datetime.datetime):
        return None, f"ô ngày tháng {v} không phải thời lượng"
    if isinstance(v, (int, float)):
        x = float(v)
        if unit == "sec":
            return int(x), ""
        if unit == "min" or x <= 30:
            return int(round(x * 60)), ("" if unit == "min" else f"số {v} hiểu là phút")
        return int(x), f"số {v} hiểu là giây"
    raw = str(v).replace("'", " phút ").replace('"', " giây ")
    t = norm(raw)
    lite = re.sub(r"\s+", " ", unicodedata.normalize("NFD", raw.lower()).replace("đ", "d"))
    lite = "".join(c for c in lite if not unicodedata.combining(c)).strip()   # keeps - and ~ for ranges
    m = re.match(r"^(\d+)\s*:\s*(\d{1,2})(?:\s*:\s*(\d{1,2}))?$", str(v).strip())
    if m:                                       # 8:30 -> 8 min 30 s; 1:20:00 -> 1 h 20 min
        if m.group(3) is not None:
            return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)), ""
        return int(m.group(1)) * 60 + int(m.group(2)), ""
    rng = re.match(r"^(?:khoang\s*)?(\d+(?:[.,]\d+)?)\s*(?:-|–|den|toi|~)\s*(\d+(?:[.,]\d+)?)\s*(phut|giay|sec|min|p|s)?",
                   lite)
    if rng:                                     # "8-10 phút" -> the middle
        lo, hi = float(rng.group(1).replace(",", ".")), float(rng.group(2).replace(",", "."))
        u = rng.group(3) or ""
        mult = 1 if u in ("giay", "s", "sec") or (not u and unit == "sec") else 60
        return int((lo + hi) / 2 * mult), f"khoảng '{v}' lấy giữa"
    total, found = 0.0, False
    for num, u in re.findall(r"(\d+(?:[.,]\d+)?)\s*(tieng|gio|phut|giay|sec|min|h|p|m|s)?(?![a-z])", t):
        x = float(num.replace(",", "."))
        if u in ("gio", "h", "tieng"):
            total += x * 3600
        elif u in ("phut", "p", "min", "m"):
            total += x * 60
        elif u in ("giay", "s", "sec"):
            total += x
        else:
            continue
        found = True
    if found:
        return int(total), ""
    m = re.match(r"^(\d+(?:[.,]\d+)?)$", t)
    if m:
        return parse_seconds(float(m.group(1).replace(",", ".")), unit)
    return None, f"không đọc được thời lượng '{v}'"


def style_of(v, default):
    t = norm(v)
    if not t:
        return default, ""
    for s in STYLES:
        if norm(s) in t:
            return s, ""
    for word, s in STYLE_WORDS:
        if word in t:
            return s, ""
    return default, f"kiểu '{v}' chưa có trong quy trình API, dùng {default}"


def model_of(v, default):
    t = norm(v)
    return next((m for k, m in MODELS.items() if k in t), default)


def map_headers(headers, forced):
    """Column index for each field, from the header names (or --map field=Header)."""
    found, used = {}, set()
    for f, h in forced.items():
        idx = next((i for i, x in enumerate(headers) if norm(x) == norm(h)), None)
        if idx is None:
            sys.exit(f"film_queue: no column named '{h}' for {f}; columns: {headers}")
        found[f] = idx
        used.add(idx)
    for exact in (True, False):
        for f, names in FIELDS.items():
            if f in found:
                continue
            best = None
            for i, h in enumerate(headers):
                hn = norm(h)
                if i in used or not hn:
                    continue
                for n in names:
                    hit = hn == n if exact else (re.search(rf"\b{re.escape(n)}\b", hn) is not None)
                    if hit and (best is None or len(n) > best[1]):
                        best = (i, len(n))
            if best:
                found[f] = best[0]
                used.add(best[0])
    return found


def find_table(ws):
    """(header row number, header values) of the first row that names a topic column."""
    rows = list(ws.iter_rows(min_row=1, max_row=15, values_only=True))
    for r, row in enumerate(rows, 1):
        names = [norm(x) for x in row if x is not None and str(x).strip()]
        if len(names) >= 2 and any(n in FIELDS["topic"] or any(re.search(rf"\b{t}\b", n) for t in FIELDS["topic"])
                                   for n in names):
            return r, [("" if x is None else str(x).strip()) for x in row]
    return 1, [("" if x is None else str(x).strip()) for x in (rows[0] if rows else [])]


def cmd_import(a):
    import openpyxl
    if os.path.exists(a.queue):
        sys.exit(f"film_queue: {a.queue} exists; import into a new file name (old data is never overwritten)")
    wb = openpyxl.load_workbook(a.sheet_file, data_only=True)
    names = [a.sheet] if a.sheet else wb.sheetnames
    best = None
    for n in names:
        ws = wb[n]
        r, headers = find_table(ws)
        cols = map_headers(headers, dict(x.split("=", 1) for x in a.map))
        rows = sum(1 for row in ws.iter_rows(min_row=r + 1, values_only=True) if any(c is not None for c in row))
        guide = re.search(r"\b(huong dan|guide|readme|help|ghi chu)\b", norm(n))
        score = (not guide, len(cols), rows)        # the sheet that looks most like a film list
        if "topic" in cols and rows and (best is None or score > best[5]):
            best = (n, r, headers, rows, cols, score)
    if not best:
        sys.exit("film_queue: no sheet has a topic column (Chủ đề, Tiêu đề, Tên phim...); use --map topic=<Header>")
    sheet, hrow, headers, _, cols, _ = best
    ws = wb[sheet]
    default_model = MODELS.get(a.model, a.model)
    films, notes, skipped = [], [], []
    extra = [i for i, h in enumerate(headers) if h and i not in cols.values()]
    sec_unit = unit_of(headers[cols["seconds"]]) if "seconds" in cols else ""
    keys = set()
    for rnum, row in enumerate(ws.iter_rows(min_row=hrow + 1, values_only=True), hrow + 1):
        row = list(row) + [None] * (len(headers) - len(row))
        cell = lambda f: row[cols[f]] if f in cols else None
        topic = re.sub(r"\s+", " ", str(cell("topic") or "")).strip()
        if not topic:
            if any(c is not None and str(c).strip() for c in row):
                skipped.append(rnum)
            continue
        if "xoa dong nay" in norm(cell("notes")):     # the example row of films/MAU-DANH-SACH-PHIM.xlsx
            notes.append(f"dòng {rnum}: dòng ví dụ của file mẫu, bỏ qua")
            continue
        sec, note = parse_seconds(cell("seconds"), sec_unit)
        if note:
            notes.append(f"dòng {rnum}: {note}")
        if sec is None:
            sec = a.seconds
        if not 20 <= sec <= 1800:
            notes.append(f"dòng {rnum}: {sec} giây ngoài 20-1800, đã kẹp lại")
            sec = max(20, min(1800, sec))
        style, note = style_of(cell("style"), a.style)
        if note:
            notes.append(f"dòng {rnum}: {note}")
        rid = str(cell("id") or "").strip()
        key = f"f{len(films) + 1:03d}"
        if re.fullmatch(r"[A-Za-z0-9_-]{1,20}", rid) and rid.lower() not in keys and not rid.isdigit():
            key = rid
        keys.add(key.lower())
        brief = []
        if cell("series"):
            brief.append(f"Phim thuộc loạt \"{str(cell('series')).strip()}\"" +
                         (f", tập {cell('episode')}." if cell("episode") not in (None, "") else "."))
        elif cell("episode") not in (None, ""):
            brief.append(f"Tập {cell('episode')}.")
        if cell("notes"):
            brief.append(str(cell("notes")).strip())
        for i in extra:
            if row[i] is not None and str(row[i]).strip():
                brief.append(f"{headers[i]}: {str(row[i]).strip()}")
        st_raw = norm(cell("status"))
        status = "todo"
        if st_raw and any(w in st_raw for w in DONE_WORDS) and "chua" not in st_raw:
            status = "skip"
        elif st_raw and any(w in st_raw for w in HOLD_WORDS):
            status = "hold"
        films.append({
            "key": key, "row": rnum, "id": rid, "status": status,
            "sheet_status": str(cell("status") or "").strip(),
            "request": {"topic": topic[:300], "seconds": int(sec), "style": style,
                        "model": model_of(cell("model"), default_model), "notes": " ".join(brief)[:2000]},
            "attempts": [],
        })
    if not films:
        sys.exit("film_queue: no film rows found")
    q = {
        "name": os.path.splitext(os.path.basename(a.queue))[0],
        "source": os.path.basename(a.sheet_file), "sheet": sheet, "header_row": hrow, "imported": now(),
        "columns": {f: headers[i] for f, i in cols.items()},
        "notes_from_columns": [headers[i] for i in extra],
        "budget_usd": 0.0, "max_attempts": 2, "paused": False,
        "import_notes": notes, "skipped_rows": skipped, "films": films,
    }
    os.makedirs(os.path.dirname(os.path.abspath(a.queue)), exist_ok=True)
    save(q, a.queue)
    print(f"Đã nhập {len(films)} phim từ sheet \"{sheet}\" (dòng tiêu đề {hrow}) vào {a.queue}")
    print("Cột dùng: " + ", ".join(f"{f} = \"{h}\"" for f, h in q["columns"].items()))
    if extra:
        print("Cột đưa vào ghi chú cho đạo diễn: " + ", ".join(f"\"{headers[i]}\"" for i in extra))
    if skipped:
        print(f"Bỏ qua {len(skipped)} dòng không có chủ đề: {skipped[:20]}")
    groups = {}
    for n in notes:                              # "dòng 8: kiểu 'X' ..." -> one line per message
        row, _, msg = n.partition(": ")
        groups.setdefault(re.sub(r"khoảng '[^']*' lấy giữa", "thời lượng ghi khoảng, lấy số giữa", msg), []).append(row.replace("dòng ", ""))
    for msg, rows in groups.items():
        shown = ", ".join(rows[:12]) + (f"... ({len(rows)} dòng)" if len(rows) > 12 else "")
        print(f"  - dòng {shown}: {msg}")
    status_lines(q)


# ---------------------------------------------------------------- estimates and status

def est_film(req, model=None):
    model = model or req["model"]
    sec = req["seconds"]
    words = max(10, sec - 5.1) * WORDS_PER_SECOND
    out = OUT_TOKENS[0] + OUT_TOKENS[1] * words
    pin, pout = PRICES.get(model, PRICES["claude-opus-5-5"])
    pics = max(2, min(24, round(sec / 20))) + 1
    return {"usd": IN_TOKENS * pin / 1e6 + out * pout / 1e6, "pictures": pics,
            "runner_h": (pics * PICTURE_MIN + 15 + sec / 60 * 3 + 25) / 60}


def spent(q):
    return sum(t.get("cost_usd") or 0 for f in q["films"] for t in f["attempts"] if not t.get("plan_reused"))


def has_plan(f):
    return any(t.get("plan_saved") for t in f["attempts"])


def status_lines(q):
    count = {}
    for f in q["films"]:
        count[f["status"]] = count.get(f["status"], 0) + 1
    secs = sum(f["request"]["seconds"] for f in q["films"])
    print(f"Hàng đợi {q['name']}: {len(q['films'])} phim, tổng {secs / 60:.1f} phút. " +
          ", ".join(f"{k} {v}" for k, v in sorted(count.items())))
    print(f"Ngân sách API: {q['budget_usd']:.2f} USD, đã dùng {spent(q):.4f} USD"
          + (" (TẠM DỪNG)" if q.get("paused") else ""))


def cmd_status(a):
    q = load(a.queue)
    status_lines(q)
    for f in q["films"]:
        if f["status"] in ("failed", "done", "review") and f["attempts"]:
            t = f["attempts"][-1]
            print(f"  {f['key']} {f['status']:6} {t.get('title') or f['request']['topic'][:50]} | QA {t.get('qa')} | "
                  f"{t.get('total_s')} s | {t.get('failed_at') or ''} | {t.get('run_url')}")


def cmd_estimate(a):
    q = load(a.queue)
    todo = [f for f in q["films"] if f["status"] in ("todo", "failed")]
    model = MODELS.get(a.model, a.model) if a.model else None
    usd = sum(0 if has_plan(f) else est_film(f["request"], model)["usd"] for f in todo)
    pics = sum(est_film(f["request"])["pictures"] for f in todo)
    rh = sum(est_film(f["request"])["runner_h"] for f in todo)
    mins = sum(f["request"]["seconds"] for f in todo) / 60
    print(f"{len(todo)} phim chưa làm, {mins:.0f} phút phim, khoảng {pics} ảnh.")
    names = {v: k for k, v in MODELS.items()}
    for m in ([model] if model else sorted({f["request"]["model"] for f in todo})):
        sub = [f for f in todo if model or f["request"]["model"] == m]
        u = sum(0 if has_plan(f) else est_film(f["request"], m)["usd"] for f in sub)
        print(f"  Claude API ({names.get(m, m)}): khoảng {u:.2f} USD cho {len(sub)} phim "
              f"(ước tính theo phim thử đầu tiên, có thể lệch ±50 %)")
    for m in MODELS.values():
        if m != model:
            alt = sum(0 if has_plan(f) else est_film(f["request"], m)["usd"] for f in todo)
            print(f"    nếu dùng {names[m]}: {alt:.2f} USD")
    print(f"  Máy GitHub: khoảng {rh:.0f} giờ máy; chạy 20 máy song song thì khoảng {rh / 20:.0f} giờ "
          f"({rh / 20 / 24:.1f} ngày).")
    print(f"  Tổng ước tính hiện chọn: {usd:.2f} USD; ngân sách còn {q['budget_usd'] - spent(q):.2f} USD.")


# ---------------------------------------------------------------- batch: next and record

def cmd_next(a):
    q = load(a.queue)
    if q.get("paused"):
        print("[]"); print("film_queue: queue paused", file=sys.stderr); return
    left = q["budget_usd"] - spent(q)
    out, skipped_budget = [], 0
    pool = [f for f in q["films"] if f["status"] == "todo"]
    if a.retry:                                   # retries first: their stored plans cost nothing
        pool = [f for f in q["films"] if f["status"] == "failed" and len(f["attempts"]) < q.get("max_attempts", 2)] + pool
    for f in pool:
        if len(out) >= a.count:
            break
        cost = 0 if has_plan(f) else est_film(f["request"])["usd"]
        if cost > 0 and cost > left:              # a stored plan runs whatever the budget
            skipped_budget += 1
            continue
        left -= cost
        req = dict(f["request"], key=f["key"], queue=q["name"])
        out.append({"key": f["key"], "request": json.dumps(req, ensure_ascii=False),
                    "plan": f"{a.out_dir}/{f['key']}" if has_plan(f) and a.out_dir else ""})
    if skipped_budget:
        print(f"film_queue: {skipped_budget} film(s) wait for budget (left {left:.2f} USD)", file=sys.stderr)
    print(json.dumps(out, ensure_ascii=False))


KEEP = ["plan.json", "usage.json", "images.json", "script.md", "request.json", "youtube.txt", "report.md",
        "narration.srt", "qa.json", "film.json", "voice_qa.json", "result.json"]


def cmd_record(a):
    import shutil
    q = load(a.queue)
    by_key = {f["key"]: f for f in q["films"]}
    n = 0
    for d in sorted(os.listdir(a.results)):
        p = os.path.join(a.results, d, "result.json")
        if not os.path.exists(p):
            continue
        r = load(p)
        f = by_key.get(r.get("key"))
        if not f:
            print(f"film_queue: result for unknown key {r.get('key')}", file=sys.stderr); continue
        if any(t.get("run_id") == r.get("run_id") and t.get("run_attempt") == r.get("run_attempt")
               for t in f["attempts"]):
            continue                              # recorded already (record runs again after a push race)
        dest = os.path.join(a.out_dir, f["key"])
        os.makedirs(dest, exist_ok=True)
        for name in KEEP:
            src = os.path.join(a.results, d, name)
            if os.path.exists(src):
                shutil.copyfile(src, os.path.join(dest, name))
        u = r.get("usage") or {}
        f["attempts"].append({
            "run_id": r.get("run_id"), "run_url": r.get("run_url"), "run_attempt": r.get("run_attempt"),
            "at": r.get("finished_at"), "status": r.get("status"), "failed_at": r.get("failed_at"),
            "stages": r.get("stages"), "title": r.get("title"), "qa": r.get("qa"), "total_s": r.get("total_s"),
            "artifact": r.get("artifact"), "voice_review": r.get("voice_review") or [],
            "model": u.get("served_by") or u.get("model"),
            "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
            "cost_usd": u.get("est_cost_usd"), "plan_reused": bool(r.get("plan_reused")),
            "plan_saved": os.path.exists(os.path.join(dest, "plan.json")),
        })
        f["status"] = r.get("status") if r.get("status") in ("done", "review") else "failed"
        n += 1
    save(q, a.queue)
    print(f"Đã ghi {n} kết quả vào {a.queue}")
    status_lines(q)


def cmd_mark(a):
    q = load(a.queue)
    keys = None if a.keys == "all" else set(a.keys.split(","))
    n = 0
    for f in q["films"]:
        if keys is None or f["key"] in keys:
            f["status"] = a.status
            if a.note:
                f.setdefault("log", []).append(f"{now()} {a.status}: {a.note}")
            n += 1
    save(q, a.queue)
    print(f"Đã đặt {n} phim thành {a.status}")


def cmd_budget(a):
    q = load(a.queue)
    q["budget_usd"] = float(a.usd)
    q.setdefault("log", []).append(f"{now()} budget {a.usd} USD")
    save(q, a.queue)
    status_lines(q)


def cmd_export(a):
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    if os.path.exists(a.xlsx):
        sys.exit(f"film_queue: {a.xlsx} exists; choose a new name (old files are never overwritten)")
    q = load(a.queue)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Phim"
    head = ["Key", "Dòng gốc", "ID", "Chủ đề", "Thời lượng yêu cầu (giây)", "Kiểu", "Model", "Trạng thái",
            "Tiêu đề phim", "QA", "Độ dài thật (giây)", "Chi phí API (USD)", "Số lần chạy", "Lỗi ở bước",
            "Lần chạy (URL)", "Artifact", "Câu cần nghe lại"]
    ws.append(head)
    for f in q["films"]:
        t = f["attempts"][-1] if f["attempts"] else {}
        cost = sum(x.get("cost_usd") or 0 for x in f["attempts"] if not x.get("plan_reused"))
        r = f["request"]
        ws.append([f["key"], f["row"], f["id"], r["topic"], r["seconds"], r["style"], r["model"], f["status"],
                   t.get("title"), t.get("qa"), t.get("total_s"), round(cost, 4) if f["attempts"] else None,
                   len(f["attempts"]), t.get("failed_at"), t.get("run_url"), t.get("artifact"),
                   " | ".join(f"#{x['i']} {x['text']}" for x in t.get("voice_review") or []) or None])
    n = len(q["films"]) + 1
    font, bold = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True)
    for row in ws.iter_rows():
        for c in row:
            c.font = font
    for c in ws[1]:
        c.font, c.fill = bold, PatternFill("solid", fgColor="DDEBF7")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCDEFGHIJKLMNOPQ", [7, 8, 8, 50, 12, 14, 18, 10, 40, 7, 10, 10, 8, 12, 50, 30, 60]):
        ws.column_dimensions[col].width = w
    for r in range(2, n + 1):
        ws[f"L{r}"].number_format = "0.0000"
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(head))}{n}"
    s = wb.create_sheet("Tổng")
    s.append(["Mục", "Giá trị", "Cách tính"])
    rows = [
        ("Số phim", f"=COUNTA(Phim!A2:A{n})", "đếm cột Key"),
        ("Đã xong (done)", f'=COUNTIF(Phim!H2:H{n},"done")', "Trạng thái = done"),
        ("Xong, cần nghe lại vài câu (review)", f'=COUNTIF(Phim!H2:H{n},"review")', "Trạng thái = review"),
        ("Lỗi (failed)", f'=COUNTIF(Phim!H2:H{n},"failed")', "Trạng thái = failed"),
        ("Chưa làm (todo)", f'=COUNTIF(Phim!H2:H{n},"todo")', "Trạng thái = todo"),
        ("Tổng phút yêu cầu", f"=SUM(Phim!E2:E{n})/60", "cột E / 60"),
        ("Tổng phút đã làm", f"=SUM(Phim!K2:K{n})/60", "cột K / 60"),
        ("Chi phí API (USD)", f"=SUM(Phim!L2:L{n})", "cột L, ước tính theo giá niêm yết"),
        ("Ngân sách duyệt (USD)", q["budget_usd"], "từ film_queue.py budget (chủ repo duyệt)"),
    ]
    for r in rows:
        s.append(list(r))
    for row in s.iter_rows():
        for c in row:
            c.font = font
    for c in s[1]:
        c.font = bold
    s["B7"].number_format = s["B8"].number_format = "0.0"
    s["B9"].number_format = s["B10"].number_format = "0.0000"
    s["B10"].font = Font(name="Arial", size=10, color="0000FF")
    s.column_dimensions["A"].width, s.column_dimensions["B"].width, s.column_dimensions["C"].width = 34, 14, 40
    wb.save(a.xlsx)
    print(f"Đã xuất {len(q['films'])} phim ra {a.xlsx}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("import"); p.add_argument("sheet_file"); p.add_argument("queue")
    p.add_argument("--sheet"); p.add_argument("--map", action="append", default=[])
    p.add_argument("--seconds", type=int, default=600); p.add_argument("--style", default="comic-history")
    p.add_argument("--model", default="opus")
    p = sp.add_parser("status"); p.add_argument("queue")
    p = sp.add_parser("estimate"); p.add_argument("queue"); p.add_argument("--model")
    p = sp.add_parser("next"); p.add_argument("queue"); p.add_argument("count", type=int)
    p.add_argument("--retry", action="store_true"); p.add_argument("--out-dir", default="")
    p = sp.add_parser("record"); p.add_argument("queue"); p.add_argument("results"); p.add_argument("out_dir")
    p = sp.add_parser("mark"); p.add_argument("queue"); p.add_argument("keys")
    p.add_argument("status", choices=["todo", "skip", "hold", "done", "review", "failed"]); p.add_argument("--note", default="")
    p = sp.add_parser("budget"); p.add_argument("queue"); p.add_argument("usd")
    p = sp.add_parser("export"); p.add_argument("queue"); p.add_argument("xlsx")
    a = ap.parse_args()
    {"import": cmd_import, "status": cmd_status, "estimate": cmd_estimate, "next": cmd_next, "record": cmd_record,
     "mark": cmd_mark, "budget": cmd_budget, "export": cmd_export}[a.cmd](a)


if __name__ == "__main__":
    main()
