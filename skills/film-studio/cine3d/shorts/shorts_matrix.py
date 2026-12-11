#!/usr/bin/env python3
"""MASTER_MATRIX_60_SHORTS.xlsx and README_SEO_HANDOFF.md for the Drive folder, from the queue and the delivery state.

  shorts_matrix.py QUEUE.json STATE.json M211_ROWS.json OUT_DIR

STATE.json: {"drive": {"root": id, "TQ": id, ...}, "films": {"<ID>": {"status", "file", "duration", "qa", "cost_usd",
"yt_title", "mp4_url", "thumb_url", "srt_url", "meta_url", "qa_url", "script_url", "source_url_md", "updated"}}}
M211_ROWS.json: rows of the 211-tale Matrix v4 (for the HOLD rows of Thủ Thiệm, Trạng Lợn and Ba Giai – Tú Xuất).
"""
import json, os, sys, datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

SERIES = {"TQ": "Trạng Quỳnh", "XB": "Xiển Bột", "BP": "Bác Ba Phi", "BG": "Ba Giai – Tú Xuất", "TT": "Thủ Thiệm", "TL": "Trạng Lợn"}
AUD = "Thanh thiếu niên và người trưởng thành (không phải nội dung dành cho trẻ em)"
HOLD = {"TT": "HOLD — chưa có toàn văn từ nguồn hợp pháp: nguồn S08 chỉ có danh sách tên truyện (A02 cấm tự bịa)",
        "TL": "HOLD — nguồn S06 (Wikisource 1920) chỉ có Hồi 1 (không phải truyện cười), hồi 2–19 chưa có toàn văn; A02 cấm coi hồi là mẩu",
        "BG": "HOLD — nguồn S07 chỉ có 6 mẩu Ba Giai – Tú Xuất; không đủ 10 mẩu có nguồn"}


def main():
    qf, sf, mf, out = sys.argv[1:5]
    q = json.load(open(qf, encoding="utf-8")); st = json.load(open(sf, encoding="utf-8")); m211 = json.load(open(mf, encoding="utf-8"))
    films = st.get("films", {})
    rows = []
    for f in q:
        s = films.get(f["id"], {})
        rows.append({"no": f["no"], "id": f["id"], "series": SERIES[f["series"]], "title": f["title"], "source": f["source_url"],
                     "status": s.get("status", "CHỜ RENDER"), "pilot": "Có" if f.get("pilot") else "", **s})
    n = len(rows)
    for code, want in (("BG", 10), ("TT", 10), ("TL", 10)):
        have = sum(1 for f in q if f["series"] == code)
        cand = [r for r in m211 if r[0].startswith(code) and r[0] not in {f["id"] for f in q}]
        for r in cand[:want - have]:
            n += 1
            rows.append({"no": n, "id": r[0], "series": SERIES[code], "title": r[3] or "(chưa có tên trong nguồn)", "source": r[7],
                         "status": "HOLD", "note": HOLD[code]})
        for k in range(max(0, want - have - len(cand))):
            n += 1
            rows.append({"no": n, "id": f"{code}-?", "series": SERIES[code], "title": "(chưa có truyện có nguồn)", "source": "",
                         "status": "HOLD", "note": HOLD[code]})
    os.makedirs(out, exist_ok=True)
    wb = Workbook(); ws = wb.active; ws.title = "60 SHORTS"
    cols = [("Số phim", "no", 8), ("Episode ID", "id", 11), ("Series", "series", 18), ("Tên truyện (nguồn)", "title", 32),
            ("Phim mẫu", "pilot", 9), ("Trạng thái", "status", 14), ("Tên file MP4", "file", 44), ("Thời lượng (s)", "duration", 12),
            ("QA", "qa", 8), ("Gửi chat", "chat", 16), ("Lưu Drive", "drive", 16), ("Thư mục phim (Drive)", "folder_url", 40), ("Link MP4 (Drive)", "mp4_url", 40), ("Thumbnail", "thumb_url", 30), ("Phụ đề SRT", "srt_url", 30),
            ("Metadata SEO", "meta_url", 30), ("Kịch bản", "script_url", 30), ("Báo cáo QA", "qa_url", 30), ("Nguồn & giấy phép", "source_url_md", 30),
            ("Tiêu đề YouTube đề xuất", "yt_title", 50), ("Khán giả", "aud", 30), ("Nguồn truyện", "source", 50),
            ("Chi phí Claude API (USD)", "cost_usd", 12), ("Ghi chú", "note", 60), ("Cập nhật", "updated", 18)]
    head = Font(name="Arial", bold=True, color="FFFFFF"); fill = PatternFill("solid", fgColor="1F3A66")
    for c, (h, _, w) in enumerate(cols, 1):
        cell = ws.cell(row=1, column=c, value=h); cell.font = head; cell.fill = fill; cell.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(c)].width = w
    colors = {"QA PASS": "D9F2D0", "HOLD": "F8E0B0", "QA FAIL": "F6C8C8"}
    for r, row in enumerate(sorted(rows, key=lambda x: x["no"]), 2):
        row.setdefault("aud", AUD)
        for c, (_, k, _) in enumerate(cols, 1):
            v = row.get(k, "")
            cell = ws.cell(row=r, column=c, value=v); cell.font = Font(name="Arial")
            if isinstance(v, str) and v.startswith("https://"):
                cell.hyperlink = v; cell.font = Font(name="Arial", color="1155CC", underline="single")
        if row["status"] in colors:
            ws.cell(row=r, column=6).fill = PatternFill("solid", fgColor=colors[row["status"]])
    ws.freeze_panes = "C2"; ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(rows) + 1}"
    s2 = wb.create_sheet("Tổng hợp")
    s2.append(["Series", "Kế hoạch", "Có nguồn, trong hàng đợi", "QA PASS và đã lên Drive", "HOLD"])
    for code, name in SERIES.items():
        rs = [x for x in rows if x["series"] == name]
        s2.append([name, 10, sum(1 for x in rs if x["status"] != "HOLD"), sum(1 for x in rs if x["status"] == "QA PASS" and x.get("mp4_url")), sum(1 for x in rs if x["status"] == "HOLD")])
    s2.append(["Tổng", "=SUM(B2:B7)", "=SUM(C2:C7)", "=SUM(D2:D7)", "=SUM(E2:E7)"])
    for row in s2.iter_rows():
        for cell in row: cell.font = Font(name="Arial", bold=cell.row in (1, 8))
    s2.column_dimensions["A"].width = 22
    for c in "BCDE": s2.column_dimensions[c].width = 20
    s2.append([]); s2.append(["Nguồn số liệu: films/shorts/queue.json (repo shophn/video-backup) và kết quả QA của từng lần chạy Shorts 3D."])
    wb.save(os.path.join(out, "MASTER_MATRIX_60_SHORTS.xlsx"))

    done = [x for x in sorted(rows, key=lambda x: x["no"]) if x["status"] == "QA PASS"]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    md = [f"# README_SEO_HANDOFF — 60 SHORTS truyện cười dân gian Việt Nam\n",
          f"Cập nhật: {now}. Thư mục này do pipeline Shorts 3D tạo. Agent SEO đọc file này và MASTER_MATRIX_60_SHORTS.xlsx là đủ để đăng phim.\n",
          "## Nội dung\n",
          "- Phim hoạt hình 3D dọc (YouTube Shorts) 9:16, 1080×1920, 30 fps, 40–55 giây, tiếng Việt. Phụ đề tiếng Việt đã hiện sẵn trong hình; file .srt đi kèm "
          "để YouTube có phụ đề tìm kiếm được (bật hiển thị mặc định sẽ thành hai lớp chữ, nên để người xem tự bật).",
          "- Chuyển thể truyện cười dân gian (Trạng Quỳnh, Xiển Bột, Bác Ba Phi, Ba Giai – Tú Xuất; Thủ Thiệm và Trạng Lợn đang HOLD vì thiếu toàn văn có nguồn).",
          f"- Khán giả: {AUD}. Khi đăng chọn 'Không, nội dung này không dành cho trẻ em'.",
          "- Nhãn AI: hoạt hình dựng bằng code 3D, giọng đọc TTS, kịch bản viết bằng Claude. Bật 'Nội dung đã chỉnh sửa hoặc tổng hợp' nếu YouTube yêu cầu.\n",
          "## Cấu trúc thư mục\n",
          "- `01 - TRANG QUYNH`, `02 - XIEN BOT`, `03 - BAC BA PHI`, `04 - BA GIAI TU XUAT`, `05 - THU THIEM`, `06 - TRANG LON`.",
          "- Mỗi phim một thư mục con `Phim_NNN_<EpisodeID>_<Ten-Phim>` trong thư mục series, gồm: `Phim_NNN_<EpisodeID>_<Ten-Phim>.mp4`, `thumbnail.jpg` (1280×720), "
          "`poster_9x16.jpg`, `captions.vi.srt`, `metadata.md` (tiêu đề, mô tả, hashtag, từ khóa, playlist), `script.vi.md`, `qa_report.md`, `source_license.md`.",
          "- MP4 trên Drive là bản nén 2 lượt dưới 7 MB (giới hạn tải lên của connector Drive), cùng luồng âm thanh với bản gốc; SSIM so với bản gốc ghi trong "
          "`qa_report.md`. Bản gốc CRF 18 (18–27 MB) đã gửi qua chat cho chủ kênh; nếu cần chất lượng cao nhất khi đăng, hỏi chủ kênh bản gốc.\n",
          "## Quy trình đăng đề xuất cho Agent SEO\n",
          "1. Mở MASTER_MATRIX_60_SHORTS.xlsx, lọc Trạng thái = QA PASS, đăng theo Số phim tăng dần.",
          "2. Đọc `..._metadata.md`: nghiên cứu từ khóa thêm nếu cần, giữ #Shorts và tên series trong tiêu đề.",
          "3. Tải MP4 lên YouTube Studio, gắn thumbnail và phụ đề .srt (tiếng Việt), thêm vào playlist theo series.",
          "4. Không đăng phim có trạng thái HOLD hoặc QA FAIL. Ghi link YouTube vào cột Ghi chú của Matrix sau khi đăng.\n",
          f"## Phim đã sẵn sàng ({len(done)})\n"]
    for x in done:
        md.append(f"- Phim {x['no']} — {x['id']} «{x['title']}» ({x['series']}) · {x.get('duration', '')} s · QA {x.get('qa', '')} · MP4: {x.get('mp4_url', '')}")
    md.append("\n## HOLD và lý do\n")
    for code in ("BG", "TT", "TL"):
        md.append(f"- {SERIES[code]}: {HOLD[code]}")
    open(os.path.join(out, "README_SEO_HANDOFF.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"matrix: {len(rows)} dòng · QA PASS {len(done)} -> {out}")


if __name__ == "__main__":
    main()
