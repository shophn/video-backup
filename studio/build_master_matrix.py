"""Build MASTER_MATRIX.xlsx: every repo/tool reviewed for the film studio, its decision, test status, benchmarks."""
import json, sys
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import CellIsRule

DATA = json.load(open(sys.argv[1], encoding="utf-8"))
OUT = sys.argv[2]
F = "Arial"
HEAD = PatternFill("solid", fgColor="1F2937"); HFONT = Font(name=F, bold=True, color="FFFFFF", size=10)
BODY = Font(name=F, size=10); BOLD = Font(name=F, size=10, bold=True)
THIN = Side(style="thin", color="D1D5DB"); BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical="top")
STATUS_FILL = {"PASS": "C6EFCE", "FAIL": "FFC7CE", "BLOCKED": "FFEB9C", "PARTIAL": "FCE4D6", "PENDING": "DDEBF7",
               "SKIP": "EDEDED", "DOC-ONLY": "E2EFDA"}

wb = Workbook()


def sheet(ws, headers, rows, widths):
    ws.append(headers)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=c); cell.fill = HEAD; cell.font = HFONT; cell.alignment = WRAP; cell.border = BOX
    for r in rows:
        ws.append(r)
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(headers)):
        for cell in row:
            cell.font = BODY; cell.alignment = WRAP; cell.border = BOX
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{ws.max_row}"


def status_colours(ws, col):
    rng = f"{col}2:{col}{ws.max_row}"
    for k, v in STATUS_FILL.items():
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{k}"'], fill=PatternFill("solid", fgColor=v)))
    dv = DataValidation(type="list", formula1='"' + ",".join(STATUS_FILL) + '"', allow_blank=False)
    ws.add_data_validation(dv); dv.add(rng)


# 1. Tools
ws = wb.active; ws.title = "Tools"
th = ["ID", "Task", "Nhóm", "Repo / công cụ", "URL", "Phiên bản / commit", "Giấy phép", "Thương mại + YouTube",
      "Quyết định", "Trạng thái", "Cài thành", "Kiểm thử thực tế", "Ghi chú", "Ngày kiểm"]
sheet(ws, th, [[t[k] for k in ("id", "task", "group", "name", "url", "version", "licence", "commercial", "decision",
                                "status", "installed", "test", "notes", "date")] for t in DATA["tools"]],
      [8, 7, 13, 26, 34, 22, 20, 16, 12, 11, 26, 40, 50, 11])
status_colours(ws, "J")

# 2. Skills (the registry)
ws2 = wb.create_sheet("Skills")
sh = ["Skill", "Loại", "Nguồn / bản ghim", "Cài engine", "Dung lượng / RAM", "Trạng thái", "Dùng để", "Hook tự cài"]
sheet(ws2, sh, [[s[k] for k in ("skill", "kind", "source", "engine", "size", "status", "use", "hook")] for s in DATA["skills"]],
      [24, 12, 34, 36, 18, 10, 50, 12])
status_colours(ws2, "F")

# 3. Benchmarks (measured; real-time factor is a formula)
ws3 = wb.create_sheet("Benchmarks")
bh = ["Công cụ", "Việc", "Độ dài đầu ra (s)", "Thời gian chạy (s)", "CPU %", "RAM đỉnh (MB)", "Thời gian / độ dài (x thời gian thực)",
      "Máy", "Bằng chứng"]
sheet(ws3, bh, [], [20, 46, 14, 12, 9, 13, 16, 22, 40])
for i, b in enumerate(DATA["benchmarks"], start=2):
    ws3.cell(row=i, column=1, value=b["tool"]); ws3.cell(row=i, column=2, value=b["job"])
    ws3.cell(row=i, column=3, value=b.get("out_s")); ws3.cell(row=i, column=4, value=b["wall_s"])
    ws3.cell(row=i, column=5, value=b.get("cpu")); ws3.cell(row=i, column=6, value=b.get("ram_mb"))
    ws3.cell(row=i, column=7, value=f'=IF(AND(ISNUMBER(C{i}),C{i}>0),D{i}/C{i},"")')
    ws3.cell(row=i, column=8, value="4 vCPU AVX-512 VNNI, 16 GB, không GPU"); ws3.cell(row=i, column=9, value=b["evidence"])
    for c in range(1, 10):
        cell = ws3.cell(row=i, column=c); cell.font = BODY; cell.alignment = WRAP; cell.border = BOX
    for c in (3, 4):
        ws3.cell(row=i, column=c).number_format = "0.0"; ws3.cell(row=i, column=c).font = Font(name=F, size=10, color="0000FF")
    for c in (5, 6):
        ws3.cell(row=i, column=c).number_format = "0"; ws3.cell(row=i, column=c).font = Font(name=F, size=10, color="0000FF")
    ws3.cell(row=i, column=7).number_format = "0.00"
ws3.auto_filter.ref = f"A1:I{ws3.max_row}"
ws3.cell(row=1, column=7).comment = Comment("Công thức: thời gian chạy / độ dài đầu ra. Nhỏ hơn 1 = nhanh hơn thời gian thực.", "film-studio")

# 4. Summary (formulas over Tools)
ws4 = wb.create_sheet("Summary", 0)
ws4["A1"] = "Film studio: Master Matrix"; ws4["A1"].font = Font(name=F, size=14, bold=True)
ws4["A2"] = DATA["subtitle"]; ws4["A2"].font = Font(name=F, size=10, italic=True)
ws4.append([])
ws4.append(["Trạng thái", "Số công cụ", "Tỉ lệ"])
for c in range(1, 4):
    cell = ws4.cell(row=4, column=c); cell.fill = HEAD; cell.font = HFONT; cell.border = BOX
n = len(DATA["tools"]) + 1
for i, k in enumerate(STATUS_FILL, start=5):
    ws4.cell(row=i, column=1, value=k)
    ws4.cell(row=i, column=2, value=f'=COUNTIF(Tools!$J$2:$J${n},A{i})')
    ws4.cell(row=i, column=3, value=f'=IF($B${5 + len(STATUS_FILL)}=0,0,B{i}/$B${5 + len(STATUS_FILL)})')
    ws4.cell(row=i, column=1).fill = PatternFill("solid", fgColor=STATUS_FILL[k])
    ws4.cell(row=i, column=3).number_format = "0.0%"
t = 5 + len(STATUS_FILL)
ws4.cell(row=t, column=1, value="Tổng"); ws4.cell(row=t, column=2, value=f"=SUM(B5:B{t - 1})")
ws4.cell(row=t, column=3, value=f'=IF(B{t}=0,0,B{t}/B{t})'); ws4.cell(row=t, column=3).number_format = "0.0%"
ws4.cell(row=t + 1, column=1, value="Số dòng trong Tools"); ws4.cell(row=t + 1, column=2, value=f"=COUNTA(Tools!$A$2:$A${n})")
ws4.cell(row=t + 2, column=1, value="Kiểm tra: mọi dòng có trạng thái hợp lệ")
ws4.cell(row=t + 2, column=2, value=f'=IF(B{t}=B{t + 1},"OK","CHECK")')
for row in ws4.iter_rows(min_row=5, max_row=t + 2, max_col=3):
    for cell in row:
        cell.font = BOLD if cell.row >= t else BODY; cell.border = BOX
ws4.column_dimensions["A"].width = 34; ws4.column_dimensions["B"].width = 12; ws4.column_dimensions["C"].width = 10
r = t + 4
ws4.cell(row=r, column=1, value="Chú giải").font = BOLD
for k, v in DATA["legend"].items():
    r += 1; ws4.cell(row=r, column=1, value=k).font = BOLD; ws4.cell(row=r, column=2, value=v).font = BODY
    ws4.cell(row=r, column=1).fill = PatternFill("solid", fgColor=STATUS_FILL.get(k, "FFFFFF"))
r += 2
ws4.cell(row=r, column=1, value="Cách cập nhật").font = BOLD
for line in DATA["howto"]:
    r += 1; ws4.cell(row=r, column=1, value=line).font = BODY

wb.save(OUT)
print("saved", OUT, len(DATA["tools"]), "tools,", len(DATA["skills"]), "skills,", len(DATA["benchmarks"]), "benchmarks")
