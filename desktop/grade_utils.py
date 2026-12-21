"""Các hàm tiện ích kiểm tra, tính toán điểm và nhập/xuất Excel cho màn hình TV3."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import unicodedata

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side


def normalize_weights(trong_so_cc, trong_so_gk, trong_so_ck):
    """Chuẩn hóa bộ 3 trọng số về hệ số tổng bằng 1 (hỗ trợ cả 0.1/0.3/0.6 và 10/30/60)."""
    w_cc = Decimal(str(trong_so_cc if trong_so_cc is not None else "0.1"))
    w_gk = Decimal(str(trong_so_gk if trong_so_gk is not None else "0.3"))
    w_ck = Decimal(str(trong_so_ck if trong_so_ck is not None else "0.6"))
    total = w_cc + w_gk + w_ck
    if abs(total - Decimal("100")) <= Decimal("0.01"):
        return w_cc / Decimal("100"), w_gk / Decimal("100"), w_ck / Decimal("100")
    if total > 0 and abs(total - Decimal("1")) <= Decimal("0.01"):
        return w_cc, w_gk, w_ck
    if total > 0:
        return w_cc / total, w_gk / total, w_ck / total
    return Decimal("0.1"), Decimal("0.3"), Decimal("0.6")


def parse_score(raw_value, field_label="Điểm"):
    """
    Kiểm tra và chuẩn hóa một đầu điểm trong khoảng [0, 10].
    Trả về float (làm tròn 2 chữ số thập phân) hoặc None nếu ô trống.
    Ném ValueError nếu không phải số hoặc nằm ngoài [0, 10].
    """
    if raw_value is None:
        return None
    if isinstance(raw_value, bool):
        raise ValueError(f"{field_label} không hợp lệ ({raw_value}).")

    text = str(raw_value).strip()
    if text == "":
        return None

    normalized = text.replace(",", ".")
    try:
        dec = Decimal(normalized)
    except (InvalidOperation, ValueError):
        raise ValueError(f"{field_label} '{text}' không phải là số hợp lệ.")

    if not dec.is_finite():
        raise ValueError(f"{field_label} '{text}' không hợp lệ.")

    if dec < Decimal("0") or dec > Decimal("10"):
        raise ValueError(f"{field_label} phải nằm trong khoảng từ 0 đến 10 (nhận được {text}).")

    rounded = dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(rounded)


def to_letter_grade(diem_tk):
    """Quy đổi điểm tổng kết hệ 10 sang điểm chữ: A >= 8.5, B >= 7.0, C >= 5.5, D >= 4.0, < 4.0 là F."""
    if diem_tk is None:
        return ""
    score = Decimal(str(diem_tk))
    if score >= Decimal("8.5"):
        return "A"
    if score >= Decimal("7.0"):
        return "B"
    if score >= Decimal("5.5"):
        return "C"
    if score >= Decimal("4.0"):
        return "D"
    return "F"


def calculate_final_grade(diem_cc, diem_gk, diem_ck, w_cc=0.1, w_gk=0.3, w_ck=0.6):
    """
    Tính điểm tổng kết (làm tròn 2 chữ số thập phân) và điểm chữ.
    Chỉ tính khi có đủ cả 3 điểm thành phần; nếu thiếu trả về (None, "").
    """
    if diem_cc is None or diem_gk is None or diem_ck is None:
        return None, ""

    n_cc, n_gk, n_ck = normalize_weights(w_cc, w_gk, w_ck)
    raw = (
        Decimal(str(diem_cc)) * n_cc
        + Decimal(str(diem_gk)) * n_gk
        + Decimal(str(diem_ck)) * n_ck
    )
    diem_tk = raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(diem_tk), to_letter_grade(diem_tk)


def format_score(value):
    """Hiển thị số điểm gọn gàng trên Treeview (ví dụ 8.50 -> 8.5, None -> '')."""
    if value is None or value == "":
        return ""
    try:
        dec = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        text = format(dec, "f").rstrip("0").rstrip(".")
        return text if "." in text else f"{text}.0"
    except (InvalidOperation, ValueError):
        return str(value)


def _strip_accents(text):
    text = str(text or "").strip().lower()
    text = text.replace("đ", "d")
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def _normalize_header(text):
    cleaned = _strip_accents(text)
    for ch in ("_", "-", ".", ":", "(", ")", "/"):
        cleaned = cleaned.replace(ch, " ")
    return " ".join(cleaned.split())


HEADER_ALIASES = {
    "ma_sv": {"ma sv", "mssv", "masv", "ma sinh vien", "student id", "student code"},
    "diem_cc": {"diem cc", "cc", "chuyen can", "diem chuyen can"},
    "diem_gk": {"diem gk", "gk", "giua ky", "diem giua ky"},
    "diem_ck": {"diem ck", "ck", "cuoi ky", "diem cuoi ky"},
    "ghi_chu": {"ghi chu", "note", "notes"},
}


def _match_column_key(header_text):
    norm = _normalize_header(header_text)
    if not norm:
        return None
    for key, aliases in HEADER_ALIASES.items():
        if norm in aliases:
            return key
    return None


def export_grade_template_excel(file_path, section_info, rows):
    """
    Xuất file Excel mẫu nhập điểm cho một lớp học phần.
    Bao gồm thông tin lớp ở phần đầu và bảng danh sách sinh viên để nhập điểm hàng loạt.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "NhapDiem"

    ma_hp = section_info.get("ma_hp", "")
    ten_mon = section_info.get("ten_mon_hoc", "")
    ten_hk = section_info.get("ten_hoc_ky", "")

    ws.merge_cells("A1:H1")
    ws["A1"] = f"BẢNG MẪU NHẬP ĐIỂM LỚP HỌC PHẦN: {ma_hp}"
    ws["A1"].font = Font(name="Segoe UI", size=13, bold=True, color="1769AA")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 26

    ws.merge_cells("A2:H2")
    ws["A2"] = f"Môn học: {ten_mon}   |   Học kỳ: {ten_hk}   |   Điểm hợp lệ từ 0 đến 10"
    ws["A2"].font = Font(name="Segoe UI", size=10, italic=True, color="444444")
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[2].height = 20

    headers = ["STT", "Mã SV", "Họ tên", "Lớp", "Điểm CC", "Điểm GK", "Điểm CK", "Ghi chú"]
    header_row_idx = 4
    header_fill = PatternFill(start_color="1769AA", end_color="1769AA", fill_type="solid")
    header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")
    thin_side = Side(style="thin", color="CCCCCC")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    for col_idx, title in enumerate(headers, start=1):
        cell = ws.cell(row=header_row_idx, column=col_idx, value=title)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = cell_border
    ws.row_dimensions[header_row_idx].height = 24

    for idx, row in enumerate(rows, start=1):
        r_idx = header_row_idx + idx
        vals = [
            idx,
            row.get("ma_sv", ""),
            row.get("ho_ten", ""),
            row.get("ma_lop", ""),
            row.get("diem_cc"),
            row.get("diem_gk"),
            row.get("diem_ck"),
            row.get("ghi_chu", ""),
        ]
        for col_idx, val in enumerate(vals, start=1):
            cell = ws.cell(row=r_idx, column=col_idx, value=val)
            cell.font = Font(name="Segoe UI", size=10)
            cell.border = cell_border
            if col_idx in (1, 2, 4, 5, 6, 7):
                cell.alignment = Alignment(horizontal="center", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

    widths = {
        "A": 7,
        "B": 14,
        "C": 26,
        "D": 12,
        "E": 12,
        "F": 12,
        "G": 12,
        "H": 28,
    }
    for col_letter, width in widths.items():
        ws.column_dimensions[col_letter].width = width

    try:
        wb.save(file_path)
    finally:
        wb.close()


def parse_grades_from_excel(file_path, valid_student_ids=None):
    """
    Đọc danh sách điểm từ file Excel (.xlsx).
    Trả về (records, errors):
      - records: list dict {"row_num", "ma_sv", "diem_cc", "diem_gk", "diem_ck", "ghi_chu", ...}
        (chỉ gồm các trường thực sự có cột trong file Excel)
      - errors: list thông báo lỗi chi tiết theo từng dòng.
    """
    with open(file_path, "rb") as f:
        wb = load_workbook(f, data_only=True)
        try:
            return _parse_workbook_sheet(wb.active, valid_student_ids=valid_student_ids)
        finally:
            wb.close()


def _parse_workbook_sheet(ws, valid_student_ids=None):

    header_row_idx = None
    col_map = {}

    for row_idx in range(1, min(ws.max_row, 15) + 1):
        row_vals = [ws.cell(row=row_idx, column=c).value for c in range(1, ws.max_column + 1)]
        candidate_map = {}
        for col_idx, raw_header in enumerate(row_vals, start=1):
            key = _match_column_key(raw_header)
            if key and key not in candidate_map:
                candidate_map[key] = col_idx
        if "ma_sv" in candidate_map and any(
            k in candidate_map for k in ("diem_cc", "diem_gk", "diem_ck")
        ):
            header_row_idx = row_idx
            col_map = candidate_map
            break

    if header_row_idx is None:
        return [], [
            "Không tìm thấy dòng tiêu đề hợp lệ trong file Excel. "
            "File cần có cột 'Mã SV' và ít nhất một cột điểm ('Điểm CC', 'Điểm GK', 'Điểm CK')."
        ]

    valid_lookup = None
    if valid_student_ids is not None:
        valid_lookup = {str(s).strip().upper(): str(s).strip() for s in valid_student_ids}

    records = []
    errors = []
    seen_students = {}

    for row_idx in range(header_row_idx + 1, ws.max_row + 1):
        raw_ma_sv = ws.cell(row=row_idx, column=col_map["ma_sv"]).value
        row_has_any_value = any(
            ws.cell(row=row_idx, column=c).value not in (None, "")
            for c in col_map.values()
        )
        if not row_has_any_value:
            continue

        ma_sv = str(raw_ma_sv or "").strip()
        if not ma_sv:
            errors.append(f"Dòng {row_idx}: Thiếu Mã SV.")
            continue

        upper_id = ma_sv.upper()
        if valid_lookup is not None:
            if upper_id not in valid_lookup:
                errors.append(f"Dòng {row_idx}: Sinh viên '{ma_sv}' không thuộc lớp học phần này.")
                continue
            ma_sv = valid_lookup[upper_id]

        if upper_id in seen_students:
            errors.append(
                f"Dòng {row_idx}: Mã SV '{ma_sv}' bị lặp lại (đã xuất hiện ở dòng {seen_students[upper_id]})."
            )
            continue
        seen_students[upper_id] = row_idx

        item = {"row_num": row_idx, "ma_sv": ma_sv}
        row_valid = True

        for key, label in (
            ("diem_cc", "Điểm chuyên cần"),
            ("diem_gk", "Điểm giữa kỳ"),
            ("diem_ck", "Điểm cuối kỳ"),
        ):
            if key in col_map:
                raw_score = ws.cell(row=row_idx, column=col_map[key]).value
                try:
                    item[key] = parse_score(raw_score, label)
                except ValueError as err:
                    errors.append(f"Dòng {row_idx} ({ma_sv}): {err}")
                    row_valid = False

        if "ghi_chu" in col_map:
            raw_note = ws.cell(row=row_idx, column=col_map["ghi_chu"]).value
            item["ghi_chu"] = str(raw_note).strip() if raw_note is not None else ""

        if row_valid:
            records.append(item)

    if not records and not errors:
        errors.append("File Excel không có dòng dữ liệu sinh viên nào.")

    return records, errors
