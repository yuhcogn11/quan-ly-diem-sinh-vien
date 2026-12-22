"""
Xuất báo cáo ra Excel (openpyxl) và PDF (reportlab, có font tiếng Việt) - phần việc TV4.

Excel:
    export_bang_diem_excel()   bảng điểm một lớp học phần (+ sheet thống kê có biểu đồ)
    export_thong_ke_excel()    thống kê nhiều lớp học phần (+ biểu đồ phổ điểm)
PDF:
    export_phieu_diem_pdf()    phiếu điểm cá nhân của một sinh viên
    export_bang_diem_pdf()     bảng điểm một lớp học phần
    export_bao_cao_thong_ke_pdf()  báo cáo thống kê có biểu đồ
Tiện ích:
    open_file()                mở file vừa xuất bằng phần mềm mặc định của máy
"""

import os
import subprocess
import sys
from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

import chart_utils

SCHOOL_NAME = "TRƯỜNG ĐẠI HỌC THĂNG LONG"
SCHOOL_UNIT = "PHÒNG ĐÀO TẠO"
CITY = "Hà Nội"
PASS_SCORE = 4.0


# ======================================================================
# Tiện ích chung
# ======================================================================

def _num(value):
    """Đổi điểm từ API (float, str hoặc None) sang float; trả về None nếu trống."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _fmt(value, digits=2):
    """Hiển thị điểm gọn: 8.50 -> 8.5, None -> ''."""
    number = _num(value)
    if number is None:
        return ""
    text = f"{number:.{digits}f}".rstrip("0").rstrip(".")
    return text if "." in text else f"{text}.0"


def _ket_qua(diem_tk):
    number = _num(diem_tk)
    if number is None:
        return "Chưa có điểm"
    return "Đạt" if number >= PASS_SCORE else "Không đạt"


def _weights_text(info):
    """Trọng số dạng 10/30/60 (API có thể trả 0.1 hoặc 10)."""
    raw = [_num(info.get(k)) for k in ("trong_so_cc", "trong_so_gk", "trong_so_ck")]
    if any(v is None for v in raw):
        return "10/30/60"
    total = sum(raw)
    if total <= 1.01:
        raw = [v * 100 for v in raw]
    return "/".join(str(int(round(v))) for v in raw)


def _lecturers_text(info):
    lecturers = info.get("giang_vien") or info.get("giang_vien_phu_trach") or []
    if isinstance(lecturers, str):
        return lecturers
    return ", ".join(str(x) for x in lecturers)


def _today_text():
    now = datetime.now()
    return f"{CITY}, ngày {now.day:02d} tháng {now.month:02d} năm {now.year}"


def compute_section_stats(rows):
    """Tính nhanh thống kê của một bảng điểm lớp (dùng khi in bảng điểm, không cần gọi thêm API)."""
    scores = [_num(r.get("diem_tk")) for r in rows]
    scores = [s for s in scores if s is not None]
    letters = {k: 0 for k in chart_utils.LETTER_ORDER}
    for r in rows:
        letter = (r.get("diem_chu") or "").upper()
        if letter in letters and _num(r.get("diem_tk")) is not None:
            letters[letter] += 1
    passed = sum(1 for s in scores if s >= PASS_SCORE)
    graded = len(scores)
    return {
        "tong_sinh_vien": len(rows),
        "so_da_co_diem": graded,
        "so_chua_co_diem": len(rows) - graded,
        "diem_trung_binh": round(sum(scores) / graded, 2) if graded else 0.0,
        "diem_cao_nhat": max(scores) if graded else 0.0,
        "diem_thap_nhat": min(scores) if graded else 0.0,
        "so_qua_mon": passed,
        "so_truot_mon": graded - passed,
        "ty_le_qua_mon": round(passed * 100.0 / graded, 2) if graded else 0.0,
        "pho_diem_chu": letters,
    }


def compute_student_summary(rows):
    """Tổng kết GPA (trọng số theo tín chỉ) cho một nhóm học phần, vd. khi phiếu điểm chỉ in một học kỳ."""
    he4 = {"A": 4.0, "B": 3.0, "C": 2.0, "D": 1.0, "F": 0.0}
    credits_graded = credits_passed = graded = 0
    sum10 = sum4 = 0.0
    for r in rows:
        score = _num(r.get("diem_tk"))
        if score is None:
            continue
        tc = int(r.get("so_tin_chi") or 0)
        graded += 1
        credits_graded += tc
        sum10 += score * tc
        sum4 += he4.get((r.get("diem_chu") or "").upper(), 0.0) * tc
        if score >= PASS_SCORE:
            credits_passed += tc
    return {
        "so_mon_dang_ky": len(rows),
        "so_mon_da_co_diem": graded,
        "tong_tin_chi_da_hoc": credits_graded,
        "tong_tin_chi_tich_luy": credits_passed,
        "diem_tb_he_10": round(sum10 / credits_graded, 2) if credits_graded else 0.0,
        "diem_tb_he_4": round(sum4 / credits_graded, 2) if credits_graded else 0.0,
    }


def open_file(path):
    """Mở file bằng phần mềm mặc định (Excel, trình đọc PDF...)."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa: S606 - chỉ có trên Windows
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
        return True
    except OSError:
        return False


# ======================================================================
# EXCEL
# ======================================================================

XL_FONT = "Times New Roman"
XL_HEADER_FILL = PatternFill("solid", fgColor="1769AA")
XL_ZEBRA_FILL = PatternFill("solid", fgColor="F3F6FC")
XL_THIN = Side(style="thin", color="9AA8BA")
XL_BORDER = Border(left=XL_THIN, right=XL_THIN, top=XL_THIN, bottom=XL_THIN)
XL_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
XL_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)


def _xl_title(ws, row, text, last_col, size=14):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = Font(name=XL_FONT, size=size, bold=True, color="1769AA")
    cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[row].height = 24


def _xl_line(ws, row, text, last_col, bold=False, italic=False, align="left"):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=last_col)
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = Font(name=XL_FONT, size=11, bold=bold, italic=italic)
    cell.alignment = Alignment(horizontal=align, vertical="center")


def _xl_header_row(ws, row, headers):
    for col, text in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col, value=text)
        cell.font = Font(name=XL_FONT, size=11, bold=True, color="FFFFFF")
        cell.fill = XL_HEADER_FILL
        cell.alignment = XL_CENTER
        cell.border = XL_BORDER
    ws.row_dimensions[row].height = 30


def _xl_body_cell(ws, row, col, value, align=XL_CENTER, number_format=None, zebra=False):
    cell = ws.cell(row=row, column=col, value=value)
    cell.font = Font(name=XL_FONT, size=11)
    cell.alignment = align
    cell.border = XL_BORDER
    if number_format:
        cell.number_format = number_format
    if zebra:
        cell.fill = XL_ZEBRA_FILL
    return cell


def _xl_set_widths(ws, widths):
    for col, width in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col)].width = width


def _xl_print_setup(ws, landscape_mode=False):
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = "landscape" if landscape_mode else "portrait"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_margins.left = ws.page_margins.right = 0.4
    ws.print_options.horizontalCentered = True


def _xl_add_bar_chart(ws, title, cats_ref, data_ref, anchor, y_title="Số sinh viên", x_title=None):
    chart = BarChart()
    chart.type = "col"
    chart.title = title
    chart.y_axis.title = y_title
    if x_title:
        chart.x_axis.title = x_title
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    chart.legend = None
    chart.height = 7.5
    chart.width = 15
    chart.gapWidth = 80
    series = chart.series[0]
    series.graphicalProperties.solidFill = "257DE0"
    series.graphicalProperties.line.solidFill = "257DE0"
    series.dLbls = DataLabelList()
    series.dLbls.showVal = True
    series.dLbls.showCatName = False
    series.dLbls.showSerName = False
    series.dLbls.showLegendKey = False
    series.dLbls.showPercent = False
    # Hiện trục (openpyxl mới mặc định ẩn trục)
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.y_axis.majorGridlines = None
    ws.add_chart(chart, anchor)


def export_bang_diem_excel(file_path, section_info, rows):
    """
    Xuất bảng điểm một lớp học phần ra Excel.

    section_info: dict "lop_hoc_phan" trả về từ GET /api/lophocphan/<ma_hp>/diem/
    rows:         list "bang_diem" trả về từ cùng API
    Sheet 1 "Bảng điểm": thông tin lớp, bảng điểm, dòng tổng hợp dùng công thức Excel.
    Sheet 2 "Thống kê": phổ điểm chữ (công thức COUNTIF) và biểu đồ cột.
    """
    info = section_info or {}
    wb = Workbook()
    ws = wb.active
    ws.title = "Bảng điểm"

    headers = ["STT", "Mã SV", "Họ và tên", "Ngày sinh", "Lớp",
               "Điểm CC", "Điểm GK", "Điểm CK", "Tổng kết", "Điểm chữ", "Kết quả", "Ghi chú"]
    last_col = len(headers)

    _xl_line(ws, 1, SCHOOL_NAME, 5, bold=True)
    _xl_line(ws, 2, SCHOOL_UNIT, 5)
    _xl_title(ws, 4, "BẢNG ĐIỂM LỚP HỌC PHẦN", last_col, size=15)
    _xl_line(ws, 5, f"Học phần: {info.get('ten_mon_hoc', '')} ({info.get('ma_mon_hoc', '')})"
                    f"   -   Số tín chỉ: {info.get('so_tin_chi', '')}", last_col)
    _xl_line(ws, 6, f"Mã lớp học phần: {info.get('ma_hp', '')}   -   Lớp: {info.get('ma_lop') or ''}"
                    f"   -   {info.get('ten_hoc_ky', '')}", last_col)
    _xl_line(ws, 7, f"Giảng viên: {_lecturers_text(info)}   -   Trọng số CC/GK/CK: {_weights_text(info)}"
                    f"   -   Trạng thái: {'Đã khóa điểm' if info.get('khoa_diem') else info.get('trang_thai_diem', '')}",
             last_col)

    header_row = 9
    _xl_header_row(ws, header_row, headers)

    first_data = header_row + 1
    for i, r in enumerate(rows, start=1):
        row = header_row + i
        zebra = i % 2 == 0
        ngay_sinh = r.get("ngay_sinh") or ""
        if ngay_sinh and len(ngay_sinh) == 10 and ngay_sinh[4] == "-":
            ngay_sinh = f"{ngay_sinh[8:10]}/{ngay_sinh[5:7]}/{ngay_sinh[0:4]}"
        values = [
            (i, XL_CENTER, None),
            (r.get("ma_sv", ""), XL_CENTER, None),
            (r.get("ho_ten", ""), XL_LEFT, None),
            (ngay_sinh, XL_CENTER, None),
            (r.get("ma_lop", ""), XL_CENTER, None),
            (_num(r.get("diem_cc")), XL_CENTER, "0.0#"),
            (_num(r.get("diem_gk")), XL_CENTER, "0.0#"),
            (_num(r.get("diem_ck")), XL_CENTER, "0.0#"),
            (_num(r.get("diem_tk")), XL_CENTER, "0.00"),
            (r.get("diem_chu", "") or "", XL_CENTER, None),
            (_ket_qua(r.get("diem_tk")), XL_CENTER, None),
            (r.get("ghi_chu", "") or "", XL_LEFT, None),
        ]
        for col, (value, align, fmt) in enumerate(values, start=1):
            _xl_body_cell(ws, row, col, value, align, fmt, zebra)
        ws.cell(row=row, column=9).font = Font(name=XL_FONT, size=11, bold=True)

    last_data = header_row + max(len(rows), 1)
    if not rows:
        _xl_body_cell(ws, first_data, 1, "Lớp học phần chưa có sinh viên.", XL_LEFT)
        ws.merge_cells(start_row=first_data, start_column=1, end_row=first_data, end_column=last_col)

    # Tô đỏ dòng Không đạt / điểm F
    tk_range = f"I{first_data}:I{last_data}"
    red_font = Font(name=XL_FONT, color="B91C1C", bold=True)
    ws.conditional_formatting.add(tk_range, CellIsRule(operator="lessThan", formula=["4"], font=red_font))
    ws.conditional_formatting.add(f"J{first_data}:K{last_data}",
                                  CellIsRule(operator="equal", formula=['"F"'], font=red_font))
    ws.conditional_formatting.add(f"K{first_data}:K{last_data}",
                                  CellIsRule(operator="equal", formula=['"Không đạt"'], font=red_font))

    # Tổng hợp bằng công thức (Excel tự tính lại nếu sửa điểm trong file)
    s = last_data + 2
    tk = f"I{first_data}:I{last_data}"
    summary = [
        ("Sĩ số", f"=COUNTA(B{first_data}:B{last_data})", "0"),
        ("Số SV đã có điểm tổng kết", f"=COUNT({tk})", "0"),
        ("Điểm trung bình", f'=IFERROR(ROUND(AVERAGE({tk}),2),"")', "0.00"),
        ("Điểm cao nhất", f'=IFERROR(MAX({tk}),"")', "0.00"),
        ("Điểm thấp nhất", f'=IFERROR(MIN({tk}),"")', "0.00"),
        ("Số SV đạt (TK >= 4.0)", f'=COUNTIF({tk},">=4")', "0"),
        ("Tỷ lệ đạt", f'=IFERROR(COUNTIF({tk},">=4")/COUNT({tk}),"")', "0.0%"),
    ]
    ws.cell(row=s, column=2, value="TỔNG HỢP").font = Font(name=XL_FONT, size=11, bold=True, color="1769AA")
    for k, (label, formula, fmt) in enumerate(summary, start=1):
        label_cell = ws.cell(row=s + k, column=2, value=label)
        ws.merge_cells(start_row=s + k, start_column=2, end_row=s + k, end_column=4)
        label_cell.font = Font(name=XL_FONT, size=11)
        value_cell = ws.cell(row=s + k, column=5, value=formula)
        value_cell.font = Font(name=XL_FONT, size=11, bold=True)
        value_cell.number_format = fmt
        value_cell.alignment = XL_CENTER

    sign_row = s + len(summary) + 2
    ws.merge_cells(start_row=sign_row, start_column=8, end_row=sign_row, end_column=last_col)
    c = ws.cell(row=sign_row, column=8, value=_today_text())
    c.font = Font(name=XL_FONT, size=11, italic=True)
    c.alignment = Alignment(horizontal="center")
    ws.merge_cells(start_row=sign_row + 1, start_column=8, end_row=sign_row + 1, end_column=last_col)
    c = ws.cell(row=sign_row + 1, column=8, value="GIẢNG VIÊN")
    c.font = Font(name=XL_FONT, size=11, bold=True)
    c.alignment = Alignment(horizontal="center")

    _xl_set_widths(ws, [6, 11, 26, 12, 10, 9, 9, 9, 10, 9, 13, 22])
    ws.freeze_panes = ws.cell(row=first_data, column=4)
    if rows:
        ws.auto_filter.ref = f"A{header_row}:{get_column_letter(last_col)}{last_data}"
    _xl_print_setup(ws, landscape_mode=True)
    ws.print_title_rows = f"{header_row}:{header_row}"

    # ---- Sheet 2: Thống kê ----
    ws2 = wb.create_sheet("Thống kê")
    _xl_title(ws2, 1, f"THỐNG KÊ PHỔ ĐIỂM - {info.get('ma_hp', '')}", 4)
    _xl_header_row(ws2, 3, ["Điểm chữ", "Số SV", "Tỷ lệ", "Khoảng điểm"])
    ranges = {"A": "8.5 - 10", "B": "7.0 - 8.4", "C": "5.5 - 6.9", "D": "4.0 - 5.4", "F": "Dưới 4.0"}
    chu_range = f"'Bảng điểm'!$J${first_data}:$J${last_data}"
    for k, letter in enumerate(chart_utils.LETTER_ORDER, start=4):
        _xl_body_cell(ws2, k, 1, letter)
        _xl_body_cell(ws2, k, 2, f'=COUNTIF({chu_range},"{letter}")', number_format="0")
        _xl_body_cell(ws2, k, 3, f"=IFERROR(B{k}/SUM($B$4:$B$8),0)", number_format="0.0%")
        _xl_body_cell(ws2, k, 4, ranges[letter])
    _xl_body_cell(ws2, 9, 1, "Tổng").font = Font(name=XL_FONT, size=11, bold=True)
    _xl_body_cell(ws2, 9, 2, "=SUM(B4:B8)", number_format="0").font = Font(name=XL_FONT, size=11, bold=True)
    _xl_body_cell(ws2, 9, 3, "=IFERROR(B9/B9,0)", number_format="0.0%")
    _xl_body_cell(ws2, 9, 4, "")
    _xl_set_widths(ws2, [12, 10, 10, 14])
    _xl_add_bar_chart(
        ws2,
        "Phổ điểm chữ",
        Reference(ws2, min_col=1, min_row=4, max_row=8),
        Reference(ws2, min_col=2, min_row=3, max_row=8),
        "A11",
        x_title="Điểm chữ",
    )
    _xl_print_setup(ws2)

    # Excel tự tính toàn bộ công thức khi mở file
    wb.calculation.fullCalcOnLoad = True
    wb.save(file_path)
    return file_path


def export_thong_ke_excel(file_path, stats, filter_text=""):
    """
    Xuất kết quả GET /api/thongke/ ra Excel.
    Sheet "Tổng quan": các chỉ số chung + phổ điểm + biểu đồ.
    Sheet "Theo lớp học phần": chỉ số của từng lớp học phần.
    """
    stats = stats or {}
    overall = stats.get("tong_quan") or stats
    wb = Workbook()
    ws = wb.active
    ws.title = "Tổng quan"

    _xl_line(ws, 1, SCHOOL_NAME, 4, bold=True)
    _xl_title(ws, 3, "BÁO CÁO THỐNG KÊ ĐIỂM THI", 8, size=15)
    _xl_line(ws, 4, f"Phạm vi: {filter_text or 'Tất cả lớp học phần được phép xem'}", 8, italic=True, align="center")
    _xl_line(ws, 5, f"Ngày lập: {datetime.now():%d/%m/%Y %H:%M}", 8, italic=True, align="center")

    _xl_header_row(ws, 7, ["Chỉ số", "Giá trị"])
    metrics = [
        ("Số lớp học phần", overall.get("so_lop_hoc_phan", stats.get("so_lop_hoc_phan", 0)), "0"),
        ("Tổng lượt sinh viên", overall.get("tong_sinh_vien", 0), "0"),
        ("Đã có điểm tổng kết", overall.get("so_da_co_diem", 0), "0"),
        ("Chưa có điểm", overall.get("so_chua_co_diem", 0), "0"),
        ("Điểm trung bình", _num(overall.get("diem_trung_binh")), "0.00"),
        ("Điểm cao nhất", _num(overall.get("diem_cao_nhat")), "0.00"),
        ("Điểm thấp nhất", _num(overall.get("diem_thap_nhat")), "0.00"),
        ("Số SV đạt", overall.get("so_qua_mon", 0), "0"),
        ("Số SV không đạt", overall.get("so_truot_mon", 0), "0"),
        ("Tỷ lệ đạt", (_num(overall.get("ty_le_qua_mon")) or 0) / 100.0, "0.00%"),
    ]
    for k, (label, value, fmt) in enumerate(metrics, start=8):
        _xl_body_cell(ws, k, 1, label, XL_LEFT, zebra=k % 2 == 1)
        _xl_body_cell(ws, k, 2, value, XL_CENTER, fmt, zebra=k % 2 == 1)

    # Phổ điểm chữ và hệ 10
    start = 8 + len(metrics) + 1
    _xl_header_row(ws, start, ["Điểm chữ", "Số SV"])
    pho_chu = overall.get("pho_diem_chu") or stats.get("pho_diem") or {}
    for k, letter in enumerate(chart_utils.LETTER_ORDER, start=start + 1):
        _xl_body_cell(ws, k, 1, letter)
        _xl_body_cell(ws, k, 2, int(pho_chu.get(letter, 0) or 0), number_format="0")

    start10 = start + 7
    _xl_header_row(ws, start10, ["Khoảng điểm (hệ 10)", "Số SV"])
    pho_10 = overall.get("pho_diem_he_10") or {}
    for k, label in enumerate(chart_utils.RANGE_ORDER, start=start10 + 1):
        _xl_body_cell(ws, k, 1, label)
        _xl_body_cell(ws, k, 2, int(pho_10.get(label, 0) or 0), number_format="0")

    _xl_set_widths(ws, [26, 14])
    _xl_add_bar_chart(
        ws, "Phổ điểm chữ",
        Reference(ws, min_col=1, min_row=start + 1, max_row=start + 5),
        Reference(ws, min_col=2, min_row=start, max_row=start + 5),
        "D7", x_title="Điểm chữ",
    )
    _xl_add_bar_chart(
        ws, "Phổ điểm hệ 10",
        Reference(ws, min_col=1, min_row=start10 + 1, max_row=start10 + 5),
        Reference(ws, min_col=2, min_row=start10, max_row=start10 + 5),
        "D23", x_title="Khoảng điểm",
    )
    _xl_print_setup(ws)

    # ---- Sheet theo lớp học phần ----
    ws2 = wb.create_sheet("Theo lớp học phần")
    headers = ["STT", "Mã lớp HP", "Môn học", "Lớp", "Học kỳ", "Sĩ số", "Có điểm",
               "Điểm TB", "Cao nhất", "Thấp nhất", "Số đạt", "Tỷ lệ đạt", "Trạng thái"]
    _xl_title(ws2, 1, "THỐNG KÊ THEO LỚP HỌC PHẦN", len(headers))
    _xl_header_row(ws2, 3, headers)
    sections = stats.get("theo_lop_hoc_phan") or []
    for i, sec in enumerate(sections, start=1):
        row = 3 + i
        zebra = i % 2 == 0
        has_score = int(sec.get("so_da_co_diem", 0) or 0) > 0
        values = [
            (i, XL_CENTER, None),
            (sec.get("ma_hp", ""), XL_CENTER, None),
            (sec.get("ten_mon_hoc", ""), XL_LEFT, None),
            (sec.get("ma_lop") or "", XL_CENTER, None),
            (sec.get("ten_hoc_ky") or sec.get("ma_hoc_ky", ""), XL_LEFT, None),
            (sec.get("tong_sinh_vien", 0), XL_CENTER, "0"),
            (sec.get("so_da_co_diem", 0), XL_CENTER, "0"),
            (_num(sec.get("diem_trung_binh")) if has_score else None, XL_CENTER, "0.00"),
            (_num(sec.get("diem_cao_nhat")) if has_score else None, XL_CENTER, "0.00"),
            (_num(sec.get("diem_thap_nhat")) if has_score else None, XL_CENTER, "0.00"),
            (sec.get("so_qua_mon", 0), XL_CENTER, "0"),
            ((_num(sec.get("ty_le_qua_mon")) or 0) / 100.0 if has_score else None, XL_CENTER, "0.0%"),
            ("Đã khóa điểm" if sec.get("khoa_diem") else (sec.get("trang_thai_diem") or ""), XL_CENTER, None),
        ]
        for col, (value, align, fmt) in enumerate(values, start=1):
            _xl_body_cell(ws2, row, col, value, align, fmt, zebra)
    _xl_set_widths(ws2, [6, 13, 30, 10, 26, 8, 9, 9, 9, 9, 8, 10, 14])
    ws2.freeze_panes = "C4"
    if sections:
        ws2.auto_filter.ref = f"A3:{get_column_letter(len(headers))}{3 + len(sections)}"
    _xl_print_setup(ws2, landscape_mode=True)

    wb.save(file_path)
    return file_path


# ======================================================================
# PDF
# ======================================================================

_FONT_READY = None


def _resource_dir():
    """Thư mục chứa file của app; khi chạy từ bản .exe đóng gói bằng PyInstaller thì là sys._MEIPASS."""
    return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))


def _font_candidates():
    """Danh sách bộ font (thường, đậm, nghiêng, đậm nghiêng) có đủ dấu tiếng Việt, ưu tiên từ trên xuống."""
    fonts_dir = os.path.join(_resource_dir(), "fonts")
    win_dir = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
    candidates = [
        # 1. Font đặt kèm app trong desktop/fonts/ (nếu nhóm muốn cố định font)
        [os.path.join(fonts_dir, n) for n in ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf")],
        [os.path.join(fonts_dir, n) for n in
         ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf")],
        # 2. Windows: Times New Roman, Arial
        [os.path.join(win_dir, n) for n in ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf")],
        [os.path.join(win_dir, n) for n in ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf")],
        # 3. macOS
        ["/System/Library/Fonts/Supplemental/" + n for n in
         ("Times New Roman.ttf", "Times New Roman Bold.ttf", "Times New Roman Italic.ttf",
          "Times New Roman Bold Italic.ttf")],
        # 4. Linux: Liberation Serif (giống Times New Roman)
        ["/usr/share/fonts/truetype/liberation/" + n for n in
         ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf", "LiberationSerif-Italic.ttf",
          "LiberationSerif-BoldItalic.ttf")],
    ]
    # 5. Cuối cùng: DejaVu Sans luôn có sẵn trong thư viện matplotlib
    try:
        import matplotlib

        mpl_dir = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
        candidates.append([os.path.join(mpl_dir, n) for n in
                           ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf",
                            "DejaVuSans-BoldOblique.ttf")])
    except Exception:  # noqa: BLE001
        pass
    return candidates


def register_vietnamese_font():
    """
    Đăng ký font TrueType có dấu tiếng Việt cho reportlab với tên "VNFont".
    Font mặc định Helvetica của reportlab KHÔNG có chữ tiếng Việt (hiện ô vuông),
    nên bắt buộc phải nhúng font .ttf.
    """
    global _FONT_READY
    if _FONT_READY:
        return _FONT_READY

    for regular, bold, italic, bold_italic in _font_candidates():
        if not (os.path.isfile(regular) and os.path.isfile(bold)):
            continue
        italic = italic if os.path.isfile(italic) else regular
        bold_italic = bold_italic if os.path.isfile(bold_italic) else bold
        try:
            pdfmetrics.registerFont(TTFont("VNFont", regular))
            pdfmetrics.registerFont(TTFont("VNFont-Bold", bold))
            pdfmetrics.registerFont(TTFont("VNFont-Italic", italic))
            pdfmetrics.registerFont(TTFont("VNFont-BoldItalic", bold_italic))
            pdfmetrics.registerFontFamily(
                "VNFont", normal="VNFont", bold="VNFont-Bold",
                italic="VNFont-Italic", boldItalic="VNFont-BoldItalic",
            )
            _FONT_READY = regular
            return _FONT_READY
        except Exception:  # noqa: BLE001 - file font hỏng thì thử bộ tiếp theo
            continue
    raise RuntimeError("Không tìm thấy font tiếng Việt (.ttf) để xuất PDF. Hãy chép times.ttf vào thư mục desktop/fonts/.")


def _styles():
    register_vietnamese_font()
    base = dict(fontName="VNFont", fontSize=11, leading=14)
    return {
        "normal": ParagraphStyle("normal", **base),
        "small": ParagraphStyle("small", fontName="VNFont", fontSize=9, leading=11),
        "cell": ParagraphStyle("cell", fontName="VNFont", fontSize=9.5, leading=11.5),
        "cell_c": ParagraphStyle("cell_c", fontName="VNFont", fontSize=9.5, leading=11.5, alignment=TA_CENTER),
        "head": ParagraphStyle("head", fontName="VNFont-Bold", fontSize=9.5, leading=11.5,
                               alignment=TA_CENTER, textColor=colors.white),
        "center": ParagraphStyle("center", alignment=TA_CENTER, **base),
        "center_b": ParagraphStyle("center_b", fontName="VNFont-Bold", fontSize=11, leading=14, alignment=TA_CENTER),
        "center_i": ParagraphStyle("center_i", fontName="VNFont-Italic", fontSize=11, leading=14,
                                   alignment=TA_CENTER),
        "right": ParagraphStyle("right", alignment=TA_RIGHT, **base),
        "title": ParagraphStyle("title", fontName="VNFont-Bold", fontSize=16, leading=20,
                                alignment=TA_CENTER, textColor=colors.HexColor("#1769AA"), spaceAfter=4),
        "subtitle": ParagraphStyle("subtitle", fontName="VNFont-Italic", fontSize=10.5, leading=13,
                                   alignment=TA_CENTER, textColor=colors.HexColor("#444444")),
        "h2": ParagraphStyle("h2", fontName="VNFont-Bold", fontSize=12, leading=15,
                             textColor=colors.HexColor("#1769AA"), spaceBefore=8, spaceAfter=4, alignment=TA_LEFT),
    }


def _pdf_header(st, width):
    """Quốc hiệu, tiêu ngữ và tên trường ở đầu trang."""
    left = [Paragraph(f"<b>{SCHOOL_NAME}</b>", st["center"]), Paragraph(SCHOOL_UNIT, st["center"])]
    right = [
        Paragraph("<b>CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM</b>", st["center"]),
        Paragraph("<b>Độc lập - Tự do - Hạnh phúc</b>", st["center"]),
    ]
    table = Table([[left, right]], colWidths=[width * 0.42, width * 0.58])
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
    ]))
    return table


def _grid_style(header_rows=1, zebra_from=1, n_rows=0):
    commands = [
        ("FONTNAME", (0, 0), (-1, -1), "VNFont"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("BACKGROUND", (0, 0), (-1, header_rows - 1), colors.HexColor("#1769AA")),
        ("TEXTCOLOR", (0, 0), (-1, header_rows - 1), colors.white),
        ("FONTNAME", (0, 0), (-1, header_rows - 1), "VNFont-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9AA8BA")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
    ]
    for r in range(zebra_from, n_rows):
        if (r - zebra_from) % 2 == 1:
            commands.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#F3F6FC")))
    return commands


def _signature_block(st, width, left_title=None, right_title="NGƯỜI LẬP"):
    right = [
        Paragraph(_today_text(), st["center_i"]),
        Paragraph(f"<b>{right_title}</b>", st["center"]),
        Paragraph("(Ký, ghi rõ họ tên)", st["center_i"]),
    ]
    left = [Paragraph(f"<b>{left_title}</b>", st["center"]),
            Paragraph("(Ký, ghi rõ họ tên)", st["center_i"])] if left_title else ""
    table = Table([[left, right]], colWidths=[width * 0.5, width * 0.5])
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (0, 0), 14 if left_title else 0),
    ]))
    return KeepTogether([Spacer(1, 12), table, Spacer(1, 50)])


def _page_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("VNFont-Italic", 8)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(doc.leftMargin, 1.0 * cm, f"Xuất từ Ứng dụng quản lý điểm thi sinh viên - {datetime.now():%d/%m/%Y %H:%M}")
    canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, 1.0 * cm, f"Trang {doc.page}")
    canvas.restoreState()


def _build(file_path, story, pagesize=A4, title=""):
    doc = SimpleDocTemplate(
        file_path,
        pagesize=pagesize,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.7 * cm,
        title=title,
        author="Ứng dụng quản lý điểm thi sinh viên",
    )
    doc.build(story, onFirstPage=_page_footer, onLaterPages=_page_footer)
    return file_path


def _info_table(st, pairs, width, cols=2):
    """Bảng thông tin dạng 'Nhãn: giá trị', không kẻ khung."""
    data = []
    row = []
    for label, value in pairs:
        row.append(Paragraph(f"{label}: <b>{value}</b>", st["normal"]))
        if len(row) == cols:
            data.append(row)
            row = []
    if row:
        row += [""] * (cols - len(row))
        data.append(row)
    table = Table(data, colWidths=[width / cols] * cols)
    table.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ]))
    return table


def export_phieu_diem_pdf(file_path, student_info, summary, rows, scope_text=""):
    """
    Phiếu điểm cá nhân của một sinh viên.

    student_info, summary, rows: lần lượt là "sinh_vien", "tong_ket", "bang_diem"
    trả về từ GET /api/toi/diem/ (sinh viên tự xem, hoặc admin/GV truyền ?ma_sv=).
    scope_text: ghi chú phạm vi (vd. lọc theo một học kỳ).
    """
    st = _styles()
    width = A4[0] - 3.2 * cm - 12  # trừ lề trong 6pt mỗi bên của khung trang
    sv = student_info or {}
    tk = summary or {}

    story = [_pdf_header(st, width), Spacer(1, 16),
             Paragraph("PHIẾU ĐIỂM SINH VIÊN", st["title"])]
    if scope_text:
        story.append(Paragraph(scope_text, st["subtitle"]))
    story.append(Spacer(1, 10))

    ngay_sinh = sv.get("ngay_sinh") or ""
    if len(ngay_sinh) == 10 and ngay_sinh[4] == "-":
        ngay_sinh = f"{ngay_sinh[8:10]}/{ngay_sinh[5:7]}/{ngay_sinh[0:4]}"
    story.append(_info_table(st, [
        ("Họ và tên", sv.get("ho_ten", "")),
        ("Mã sinh viên", sv.get("ma_sv", "")),
        ("Ngày sinh", ngay_sinh),
        ("Giới tính", sv.get("gioi_tinh", "") or ""),
        ("Lớp", f"{sv.get('ma_lop', '')}" + (f" - {sv.get('ten_lop')}" if sv.get("ten_lop") else "")),
        ("Khoa", sv.get("ten_khoa", "") or ""),
    ], width))
    story.append(Spacer(1, 10))

    head = ["STT", "Mã HP", "Tên môn học", "TC", "Học kỳ", "CC", "GK", "CK", "TK", "Chữ", "Kết quả"]
    data = [[Paragraph(h, st["head"]) for h in head]]
    fail_rows = []
    for i, r in enumerate(rows, start=1):
        result = _ket_qua(r.get("diem_tk"))
        if result == "Không đạt":
            fail_rows.append(i)
        data.append([
            str(i),
            Paragraph(r.get("ma_hp", ""), st["cell_c"]),
            Paragraph(r.get("ten_mon_hoc", ""), st["cell"]),
            str(r.get("so_tin_chi", "")),
            Paragraph(r.get("ten_hoc_ky") or r.get("ma_hoc_ky", ""), st["cell"]),
            _fmt(r.get("diem_cc")), _fmt(r.get("diem_gk")), _fmt(r.get("diem_ck")),
            _fmt(r.get("diem_tk")), r.get("diem_chu", "") or "", result,
        ])
    if not rows:
        data.append(["", "", Paragraph("Chưa có học phần nào.", st["cell"])] + [""] * 8)

    col_w = [1.0, 2.1, 4.4, 0.9, 3.0, 0.95, 0.95, 0.95, 1.05, 1.0, 1.7]
    scale = width / (sum(col_w) * cm)
    table = Table(data, colWidths=[w * cm * scale for w in col_w], repeatRows=1)
    style = _grid_style(n_rows=len(data))
    style.append(("FONTNAME", (8, 1), (8, -1), "VNFont-Bold"))
    for r in fail_rows:
        style.append(("TEXTCOLOR", (8, r), (-1, r), colors.HexColor("#B91C1C")))
    table.setStyle(TableStyle(style))
    story.append(table)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Tổng kết", st["h2"]))
    story.append(_info_table(st, [
        ("Số học phần đã có điểm", f"{tk.get('so_mon_da_co_diem', 0)}/{tk.get('so_mon_dang_ky', len(rows))}"),
        ("Tín chỉ tích lũy", f"{tk.get('tong_tin_chi_tich_luy', 0)}/{tk.get('tong_tin_chi_da_hoc', 0)}"),
        ("Điểm trung bình hệ 10", f"{float(tk.get('diem_tb_he_10', 0) or 0):.2f}"),
        ("Điểm trung bình hệ 4", f"{float(tk.get('diem_tb_he_4', 0) or 0):.2f}"),
    ], width))
    story.append(Spacer(1, 4))
    story.append(Paragraph(
        "Ghi chú: Điểm tổng kết = CC × trọng số + GK × trọng số + CK × trọng số (theo từng môn). "
        "Điểm chữ: A từ 8.5; B từ 7.0; C từ 5.5; D từ 4.0; F dưới 4.0. Đạt khi điểm tổng kết từ 4.0.",
        st["small"]))
    story.append(_signature_block(st, width, right_title="PHÒNG ĐÀO TẠO"))
    return _build(file_path, story, title=f"Phiếu điểm {sv.get('ma_sv', '')}")


def export_bang_diem_pdf(file_path, section_info, rows):
    """Bảng điểm một lớp học phần (dữ liệu từ GET /api/lophocphan/<ma_hp>/diem/)."""
    st = _styles()
    pagesize = landscape(A4)
    width = pagesize[0] - 3.2 * cm - 12
    info = section_info or {}
    stats = compute_section_stats(rows)

    story = [_pdf_header(st, width), Spacer(1, 12),
             Paragraph("BẢNG ĐIỂM LỚP HỌC PHẦN", st["title"]), Spacer(1, 6)]
    story.append(_info_table(st, [
        ("Học phần", f"{info.get('ten_mon_hoc', '')} ({info.get('ma_mon_hoc', '')})"),
        ("Mã lớp học phần", info.get("ma_hp", "")),
        ("Số tín chỉ", info.get("so_tin_chi", "")),
        ("Lớp", info.get("ma_lop") or ""),
        ("Học kỳ", info.get("ten_hoc_ky", "")),
        ("Trọng số CC/GK/CK", _weights_text(info)),
        ("Giảng viên", _lecturers_text(info)),
        ("Trạng thái", "Đã khóa điểm" if info.get("khoa_diem") else (info.get("trang_thai_diem") or "")),
    ], width, cols=2))
    story.append(Spacer(1, 8))

    head = ["STT", "Mã SV", "Họ và tên", "Ngày sinh", "Lớp", "Điểm CC", "Điểm GK", "Điểm CK",
            "Tổng kết", "Điểm chữ", "Kết quả", "Ghi chú"]
    data = [[Paragraph(h, st["head"]) for h in head]]
    fail_rows = []
    for i, r in enumerate(rows, start=1):
        ngay_sinh = r.get("ngay_sinh") or ""
        if len(ngay_sinh) == 10 and ngay_sinh[4] == "-":
            ngay_sinh = f"{ngay_sinh[8:10]}/{ngay_sinh[5:7]}/{ngay_sinh[0:4]}"
        result = _ket_qua(r.get("diem_tk"))
        if result == "Không đạt":
            fail_rows.append(i)
        data.append([
            str(i), r.get("ma_sv", ""), Paragraph(r.get("ho_ten", ""), st["cell"]), ngay_sinh,
            r.get("ma_lop", ""), _fmt(r.get("diem_cc")), _fmt(r.get("diem_gk")), _fmt(r.get("diem_ck")),
            _fmt(r.get("diem_tk")), r.get("diem_chu", "") or "", result,
            Paragraph(r.get("ghi_chu", "") or "", st["cell"]),
        ])
    if not rows:
        data.append(["", "", Paragraph("Lớp học phần chưa có sinh viên.", st["cell"])] + [""] * 9)

    col_w = [1.0, 2.0, 5.0, 2.2, 1.8, 1.6, 1.6, 1.6, 1.7, 1.6, 2.2, 4.0]
    scale = width / (sum(col_w) * cm)
    table = Table(data, colWidths=[w * cm * scale for w in col_w], repeatRows=1)
    style = _grid_style(n_rows=len(data))
    style.append(("FONTNAME", (8, 1), (8, -1), "VNFont-Bold"))
    for r in fail_rows:
        style.append(("TEXTCOLOR", (8, r), (10, r), colors.HexColor("#B91C1C")))
    table.setStyle(TableStyle(style))
    story.append(table)
    story.append(Spacer(1, 8))

    pho = stats["pho_diem_chu"]
    story.append(Paragraph(
        f"<b>Tổng hợp:</b> Sĩ số {stats['tong_sinh_vien']}; đã có điểm {stats['so_da_co_diem']}; "
        f"điểm TB {stats['diem_trung_binh']:.2f}; cao nhất {_fmt(stats['diem_cao_nhat'])}; "
        f"thấp nhất {_fmt(stats['diem_thap_nhat'])}; đạt {stats['so_qua_mon']} "
        f"({stats['ty_le_qua_mon']:.1f}%). Phổ điểm: "
        + ", ".join(f"{k}: {pho[k]}" for k in chart_utils.LETTER_ORDER) + ".",
        st["normal"]))
    story.append(_signature_block(st, width, left_title="TRƯỞNG BỘ MÔN", right_title="GIẢNG VIÊN"))
    return _build(file_path, story, pagesize=pagesize, title=f"Bảng điểm {info.get('ma_hp', '')}")


def export_bao_cao_thong_ke_pdf(file_path, stats, filter_text=""):
    """
    Báo cáo thống kê điểm có biểu đồ (dữ liệu từ GET /api/thongke/).
    Biểu đồ được vẽ bằng chart_utils (cùng hàm với màn hình Thống kê) rồi chèn dạng ảnh PNG.
    """
    st = _styles()
    width = A4[0] - 3.2 * cm - 12  # trừ lề trong 6pt mỗi bên của khung trang
    stats = stats or {}
    overall = stats.get("tong_quan") or stats

    story = [_pdf_header(st, width), Spacer(1, 16),
             Paragraph("BÁO CÁO THỐNG KÊ ĐIỂM THI", st["title"]),
             Paragraph(f"Phạm vi: {filter_text or 'Tất cả lớp học phần được phép xem'}", st["subtitle"]),
             Spacer(1, 10)]

    # 1. Chỉ số tổng quan
    story.append(Paragraph("1. Tổng quan", st["h2"]))
    metrics = [
        ["Số lớp học phần", str(overall.get("so_lop_hoc_phan", stats.get("so_lop_hoc_phan", 0))),
         "Điểm trung bình", f"{float(overall.get('diem_trung_binh', 0) or 0):.2f}"],
        ["Tổng lượt sinh viên", str(overall.get("tong_sinh_vien", 0)),
         "Điểm cao nhất", _fmt(overall.get("diem_cao_nhat")) or "-"],
        ["Đã có điểm / chưa có", f"{overall.get('so_da_co_diem', 0)} / {overall.get('so_chua_co_diem', 0)}",
         "Điểm thấp nhất", _fmt(overall.get("diem_thap_nhat")) or "-"],
        ["Đạt / không đạt", f"{overall.get('so_qua_mon', 0)} / {overall.get('so_truot_mon', 0)}",
         "Tỷ lệ đạt", f"{float(overall.get('ty_le_qua_mon', 0) or 0):.2f}%"],
    ]
    t = Table(metrics, colWidths=[width * 0.3, width * 0.2, width * 0.3, width * 0.2])
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), "VNFont"),
        ("FONTNAME", (1, 0), (1, -1), "VNFont-Bold"),
        ("FONTNAME", (3, 0), (3, -1), "VNFont-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10.5),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#9AA8BA")),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F3F6FC")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#F3F6FC")),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("ALIGN", (3, 0), (3, -1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t)

    # 2. Biểu đồ
    story.append(Paragraph("2. Biểu đồ", st["h2"]))
    img_w = width
    img_h = width * 3.2 / 7.0
    for draw_func, kwargs in (
        (chart_utils.draw_grade_distribution, {"mode": "chu"}),
        (chart_utils.draw_grade_distribution, {"mode": "he10"}),
        (chart_utils.draw_result_by_section, {}),
    ):
        png = chart_utils.render_chart_png(draw_func, stats, width_inch=7.0, height_inch=3.2, **kwargs)
        story.append(KeepTogether([Image(BytesIO(png), width=img_w, height=img_h), Spacer(1, 6)]))

    # 3. Bảng theo lớp học phần
    sections = stats.get("theo_lop_hoc_phan") or []
    story.append(Paragraph("3. Chi tiết theo lớp học phần", st["h2"]))
    head = ["STT", "Mã lớp HP", "Môn học", "Sĩ số", "Có điểm", "Điểm TB", "Cao", "Thấp", "Tỷ lệ đạt"]
    data = [[Paragraph(h, st["head"]) for h in head]]
    for i, sec in enumerate(sections, start=1):
        has_score = int(sec.get("so_da_co_diem", 0) or 0) > 0
        data.append([
            str(i), sec.get("ma_hp", ""), Paragraph(sec.get("ten_mon_hoc", ""), st["cell"]),
            str(sec.get("tong_sinh_vien", 0)), str(sec.get("so_da_co_diem", 0)),
            f"{float(sec.get('diem_trung_binh', 0) or 0):.2f}" if has_score else "-",
            _fmt(sec.get("diem_cao_nhat")) if has_score else "-",
            _fmt(sec.get("diem_thap_nhat")) if has_score else "-",
            f"{float(sec.get('ty_le_qua_mon', 0) or 0):.1f}%" if has_score else "-",
        ])
    if not sections:
        data.append(["", "", Paragraph("Không có lớp học phần nào.", st["cell"])] + [""] * 6)
    col_w = [1.0, 2.6, 5.6, 1.4, 1.6, 1.6, 1.3, 1.3, 1.8]
    scale = width / (sum(col_w) * cm)
    table = Table(data, colWidths=[w * cm * scale for w in col_w], repeatRows=1)
    table.setStyle(TableStyle(_grid_style(n_rows=len(data))))
    story.append(table)

    story.append(_signature_block(st, width, right_title="NGƯỜI LẬP BÁO CÁO"))
    return _build(file_path, story, title="Báo cáo thống kê điểm thi")
