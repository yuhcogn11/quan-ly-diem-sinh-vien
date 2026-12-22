"""Kiểm thử đơn vị và kiểm thử khởi tạo giao diện cho phần TV3 (Nhập điểm)."""

import os
from pathlib import Path
import sys
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from openpyxl import Workbook

DESKTOP_DIR = Path(__file__).resolve().parent
if str(DESKTOP_DIR) not in sys.path:
    sys.path.insert(0, str(DESKTOP_DIR))

from api_client import api  # noqa: E402
from grade_utils import (  # noqa: E402
    calculate_final_grade,
    export_grade_template_excel,
    parse_grades_from_excel,
    parse_score,
    to_letter_grade,
)
from views.email_helper import prompt_and_send_grade_emails  # noqa: E402
from views.grade_entry_view import GradeEntryView  # noqa: E402
from views.grade_history_view import GradeHistoryDialog, GradeHistoryView  # noqa: E402
from views.home_view import HomeView  # noqa: E402
from views.student_grades_view import StudentGradesView  # noqa: E402


class GradeUtilsTests(unittest.TestCase):
    def test_parse_score_valid_and_invalid(self):
        self.assertIsNone(parse_score(None))
        self.assertIsNone(parse_score("   "))
        self.assertEqual(parse_score(0), 0.0)
        self.assertEqual(parse_score(10), 10.0)
        self.assertEqual(parse_score("8,555"), 8.56)
        self.assertEqual(parse_score("7.25"), 7.25)

        for bad in (-0.01, 10.01, "11", "-1", "abc", True):
            with self.assertRaises(ValueError):
                parse_score(bad, "Điểm GK")

    def test_calculate_final_grade_and_letter(self):
        self.assertEqual(calculate_final_grade(8.0, 7.0, None), (None, ""))
        tk_score, letter = calculate_final_grade(8.0, 7.0, 8.5)
        self.assertEqual(tk_score, 8.0)
        self.assertEqual(letter, "B")

        # Hỗ trợ trọng số dạng phần trăm (20/30/50)
        tk_custom, letter_custom = calculate_final_grade(9.0, 8.0, 9.0, w_cc=20, w_gk=30, w_ck=50)
        self.assertEqual(tk_custom, 8.7)
        self.assertEqual(letter_custom, "A")

        self.assertEqual(to_letter_grade(8.5), "A")
        self.assertEqual(to_letter_grade(7.0), "B")
        self.assertEqual(to_letter_grade(5.5), "C")
        self.assertEqual(to_letter_grade(4.0), "D")
        self.assertEqual(to_letter_grade(3.99), "F")

    def test_excel_template_round_trip(self):
        section = {
            "ma_hp": "LHP_DB01",
            "ten_mon_hoc": "Hệ quản trị cơ sở dữ liệu MySQL",
            "ten_hoc_ky": "Học kỳ 1 năm học 2026-2027",
        }
        rows = [
            {
                "ma_sv": "SV001",
                "ho_ten": "Phạm Gia Huy",
                "ma_lop": "TT35A",
                "diem_cc": 9.0,
                "diem_gk": 8.5,
                "diem_ck": 8.5,
                "ghi_chu": "",
            },
            {
                "ma_sv": "SV002",
                "ho_ten": "Nguyễn Thị Mai Anh",
                "ma_lop": "TT35A",
                "diem_cc": 8.0,
                "diem_gk": 7.0,
                "diem_ck": 8.5,
                "ghi_chu": "Bổ sung cuối kỳ",
            },
        ]

        with tempfile.TemporaryDirectory() as tmpdir:
            xlsx_path = os.path.join(tmpdir, "mau.xlsx")
            export_grade_template_excel(xlsx_path, section, rows)
            records, errors = parse_grades_from_excel(xlsx_path, valid_student_ids=["SV001", "SV002"])

        self.assertEqual(errors, [])
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["ma_sv"], "SV001")
        self.assertEqual(records[1]["diem_ck"], 8.5)
        self.assertEqual(records[1]["ghi_chu"], "Bổ sung cuối kỳ")

    def test_excel_validation_errors(self):
        wb = Workbook()
        ws = wb.active
        ws.append(["MSSV", "Chuyên cần", "Giữa kỳ", "Cuối kỳ", "Ghi chú"])
        ws.append(["SV001", 11.5, 8.0, 8.0, "Sai điểm > 10"])
        ws.append(["SV999", 8.0, 8.0, 8.0, "Không thuộc lớp"])
        ws.append(["SV001", 8.0, 8.0, 8.0, "Trùng mã SV"])

        with tempfile.TemporaryDirectory() as tmpdir:
            xlsx_path = os.path.join(tmpdir, "bad.xlsx")
            wb.save(xlsx_path)
            wb.close()
            records, errors = parse_grades_from_excel(xlsx_path, valid_student_ids=["SV001"])

        self.assertEqual(len(errors), 3)
        self.assertEqual(records, [])


class TV3TkinterSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def _mock_api_get_all(self, path, **_params):
        if path == "/hocky/":
            return [{"ma_hoc_ky": "HK1_2627", "ten_hoc_ky": "Học kỳ 1 năm học 2026-2027"}]
        if path == "/lophocphan/":
            return [
                {
                    "ma_hp": "LHP_DB01",
                    "ma_mon_hoc": "IT102",
                    "ten_mon_hoc": "Hệ quản trị CSDL MySQL",
                    "so_tin_chi": 3,
                    "trong_so_cc": 0.1,
                    "trong_so_gk": 0.3,
                    "trong_so_ck": 0.6,
                    "ma_hoc_ky": "HK1_2627",
                    "ten_hoc_ky": "Học kỳ 1 năm học 2026-2027",
                    "ma_lop": "TT35A",
                    "trang_thai_diem": "Đang nhập",
                    "khoa_diem": False,
                }
            ]
        if path == "/sinhvien/":
            return [{"ma_sv": "SV001", "ho_ten": "Phạm Gia Huy", "ma_lop": "TT35A"}]
        return []

    def _mock_api_get(self, path, **_params):
        if path == "/lophocphan/LHP_DB01/diem/":
            return {
                "lop_hoc_phan": self._mock_api_get_all("/lophocphan/")[0],
                "bang_diem": [
                    {
                        "ma_sv": "SV001",
                        "ho_ten": "Phạm Gia Huy",
                        "ma_lop": "TT35A",
                        "diem_cc": 9.0,
                        "diem_gk": 8.5,
                        "diem_ck": 8.5,
                        "diem_tk": 8.6,
                        "diem_chu": "A",
                        "qua_mon": True,
                        "ghi_chu": "",
                    },
                    {
                        "ma_sv": "SV002",
                        "ho_ten": "Nguyễn Thị Mai Anh",
                        "ma_lop": "TT35A",
                        "diem_cc": 8.0,
                        "diem_gk": 7.0,
                        "diem_ck": None,
                        "diem_tk": None,
                        "diem_chu": "",
                        "qua_mon": None,
                        "ghi_chu": "",
                    },
                ],
            }
        if path in ("/lophocphan/LHP_DB01/lich-su-diem/", "/lich-su-sua-diem/"):
            return {
                "lich_su": [
                    {
                        "ma_hp": "LHP_DB01",
                        "ma_sv": "SV001",
                        "ho_ten_sv": "Phạm Gia Huy",
                        "nguoi_sua_username": "gv01",
                        "thoi_gian": "2026-12-20T10:00:00+07:00",
                        "diem_cc_cu": None,
                        "diem_gk_cu": None,
                        "diem_ck_cu": None,
                        "diem_tk_cu": None,
                        "diem_chu_cu": "",
                        "diem_cc_moi": 9.0,
                        "diem_gk_moi": 8.5,
                        "diem_ck_moi": 8.5,
                        "diem_tk_moi": 8.6,
                        "diem_chu_moi": "A",
                        "ly_do": "Khởi tạo",
                    }
                ]
            }
        if path == "/toi/diem/":
            return {
                "sinh_vien": {
                    "ma_sv": "SV001",
                    "ho_ten": "Phạm Gia Huy",
                    "ngay_sinh": "2005-03-15",
                    "gioi_tinh": "Nam",
                    "ma_lop": "TT35A",
                    "ten_khoa": "Công nghệ thông tin",
                    "email": "sv001@st.thanglong.edu.vn",
                },
                "tong_ket": {
                    "so_mon_dang_ky": 1,
                    "so_mon_da_co_diem": 1,
                    "tong_tin_chi_da_hoc": 3,
                    "tong_tin_chi_tich_luy": 3,
                    "diem_tb_he_10": 8.6,
                    "diem_tb_he_4": 4.0,
                },
                "bang_diem": [
                    {
                        "ma_hp": "LHP_DB01",
                        "ma_mon_hoc": "IT102",
                        "ten_mon_hoc": "Hệ quản trị CSDL MySQL",
                        "so_tin_chi": 3,
                        "ma_hoc_ky": "HK1_2627",
                        "ten_hoc_ky": "Học kỳ 1 năm học 2026-2027",
                        "trong_so_cc": 0.1,
                        "trong_so_gk": 0.3,
                        "trong_so_ck": 0.6,
                        "diem_cc": 9.0,
                        "diem_gk": 8.5,
                        "diem_ck": 8.5,
                        "diem_tk": 8.6,
                        "diem_chu": "A",
                        "qua_mon": True,
                        "ghi_chu": "",
                    }
                ],
            }
        return {}

    def test_views_instantiate_and_recalculate(self):
        with patch.object(api, "get_all", side_effect=self._mock_api_get_all), patch.object(
            api, "get", side_effect=self._mock_api_get
        ):
            # 1. HomeView theo 3 vai trò
            for role in ("admin", "giang_vien", "sinh_vien"):
                home = HomeView(self.root, {"role": role, "ho_ten": "Tester"}, on_logout=lambda: None)
                home.destroy()

            # 2. GradeEntryView & tự tính điểm khi cập nhật dòng SV002
            ge = GradeEntryView(self.root, role="admin", initial_ma_hp="LHP_DB01")
            self.assertEqual(len(ge.rows), 2)
            sv002 = ge._find_row_by_ma_sv("SV002")
            sv002["diem_ck"] = 8.5
            ge._recalculate_row(sv002)
            self.assertEqual(sv002["diem_tk"], 8.0)
            self.assertEqual(sv002["diem_chu"], "B")
            ge.destroy()

            # 3. GradeHistoryView & Dialog
            gh = GradeHistoryView(self.root, initial_ma_hp="LHP_DB01")
            self.assertEqual(len(gh.tree.get_children()), 1)
            dlg = GradeHistoryDialog(self.root, ma_hp="LHP_DB01")
            dlg.destroy()
            gh.destroy()

            # 4. StudentGradesView cho sinh viên
            sg = StudentGradesView(self.root, role="sinh_vien")
            self.assertEqual(len(sg.tree.get_children()), 1)
            sg.destroy()

            # 5. Gửi email báo điểm qua email_helper + api.send_grade_emails
            with patch("views.email_helper.messagebox.askyesno", return_value=True), patch(
                "views.email_helper.messagebox.showinfo"
            ) as mock_info, patch.object(
                api,
                "post",
                return_value={
                    "ma_hp": "LHP_DB01",
                    "so_email_da_gui": 2,
                    "so_bo_qua_chua_co_diem": 0,
                    "so_bo_qua_thieu_email": 0,
                    "loi_gui": [],
                    "detail": "Đã gửi thành công 2 email báo điểm.",
                },
            ) as mock_post:
                res = prompt_and_send_grade_emails(self.root, "LHP_DB01", section_name="MySQL")
                self.assertEqual(res["so_email_da_gui"], 2)
                mock_post.assert_called_once_with("/lophocphan/LHP_DB01/gui-email/", {}, timeout=60)
                mock_info.assert_called_once()


if __name__ == "__main__":
    unittest.main()
