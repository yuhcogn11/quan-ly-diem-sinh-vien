import tkinter as tk
from tkinter import messagebox, ttk

from api_client import ApiError, api
from grade_utils import format_score, normalize_weights
import report_utils
from views.export_helper import save_and_open


class StudentGradesView(tk.Frame):
    """
    Màn hình xem điểm cá nhân:
    - Sinh viên: tự động tải bảng điểm và GPA tích lũy của chính mình (GET /api/toi/diem/).
    - Admin / Giảng viên: chọn hoặc nhập mã sinh viên để tra cứu phiếu điểm (GET /api/toi/diem/?ma_sv=...).
    """

    BG = "#F2F2F2"

    def __init__(self, master, role=None):
        super().__init__(master, bg=self.BG)
        self.role = (role or api.role or "").strip().lower()
        self.students = []
        self.all_rows = []
        self.student_info = {}
        self.summary_info = {}

        self.build_ui()
        if self.role == "sinh_vien":
            self.load_my_grades()
        else:
            self.load_student_list()

    def build_ui(self):
        header = tk.Frame(self, bg=self.BG)
        header.pack(fill="x", padx=14, pady=(10, 6))

        title_text = (
            "BẢNG ĐIỂM CÁ NHÂN" if self.role == "sinh_vien" else "TRA CỨU BẢNG ĐIỂM SINH VIÊN"
        )
        tk.Label(
            header,
            text=title_text,
            font=("Segoe UI", 14, "bold"),
            fg="#26364A",
            bg=self.BG,
        ).pack(side="left")

        ttk.Button(header, text="Làm mới", command=self.load_my_grades).pack(
            side="right", ipadx=10, ipady=3
        )
        ttk.Button(header, text="Xuất phiếu điểm PDF", command=self.export_transcript_pdf).pack(
            side="right", padx=(0, 6), ipadx=10, ipady=3
        )

        # Thanh chọn sinh viên (chỉ hiển thị cho Admin / Giảng viên) + lọc học kỳ
        filter_card = tk.LabelFrame(
            self,
            text="Bộ lọc bảng điểm",
            bg=self.BG,
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8,
        )
        filter_card.pack(fill="x", padx=14, pady=(0, 8))

        if self.role in ("admin", "giang_vien"):
            tk.Label(filter_card, text="Sinh viên:", bg=self.BG, font=("Segoe UI", 9, "bold")).pack(
                side="left", padx=(0, 6)
            )
            self.student_var = tk.StringVar()
            self.student_combo = ttk.Combobox(
                filter_card,
                textvariable=self.student_var,
                width=34,
                font=("Segoe UI", 9),
            )
            self.student_combo.pack(side="left", padx=(0, 8))
            self.student_combo.bind("<<ComboboxSelected>>", lambda _e: self.load_my_grades())
            self.student_combo.bind("<Return>", lambda _e: self.load_my_grades())

            ttk.Button(filter_card, text="Xem điểm", command=self.load_my_grades).pack(
                side="left", padx=(0, 14)
            )

        tk.Label(filter_card, text="Học kỳ:", bg=self.BG, font=("Segoe UI", 9)).pack(
            side="left", padx=(0, 6)
        )
        self.semester_var = tk.StringVar(value="Tất cả học kỳ")
        self.semester_combo = ttk.Combobox(
            filter_card,
            textvariable=self.semester_var,
            values=["Tất cả học kỳ"],
            state="readonly",
            width=28,
            font=("Segoe UI", 9),
        )
        self.semester_combo.pack(side="left", padx=(0, 12))
        self.semester_combo.bind("<<ComboboxSelected>>", lambda _e: self.render_table())

        tk.Label(filter_card, text="Tìm môn:", bg=self.BG, font=("Segoe UI", 9)).pack(
            side="left", padx=(0, 6)
        )
        self.subject_kw_var = tk.StringVar()
        self.subject_kw_var.trace_add("write", lambda *_args: self.render_table())
        tk.Entry(
            filter_card,
            textvariable=self.subject_kw_var,
            width=20,
            font=("Segoe UI", 9),
            bg="white",
            relief="solid",
            bd=1,
        ).pack(side="left", ipady=2)

        # Thẻ thông tin sinh viên + tổng kết GPA
        top_cards = tk.Frame(self, bg=self.BG)
        top_cards.pack(fill="x", padx=14, pady=(0, 8))

        info_card = tk.LabelFrame(
            top_cards,
            text="Thông tin sinh viên",
            bg="white",
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=8,
        )
        info_card.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self.sv_line_1 = tk.Label(
            info_card,
            text="Đang chờ dữ liệu sinh viên...",
            bg="white",
            fg="#26364A",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        self.sv_line_1.pack(fill="x")
        self.sv_line_2 = tk.Label(
            info_card,
            text="",
            bg="white",
            fg="#5B6B7F",
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.sv_line_2.pack(fill="x", pady=(3, 0))

        summary_card = tk.LabelFrame(
            top_cards,
            text="Tổng kết tích lũy",
            bg="white",
            font=("Segoe UI", 10, "bold"),
            padx=12,
            pady=8,
        )
        summary_card.pack(side="right", fill="y")

        self.gpa_label = tk.Label(
            summary_card,
            text="GPA hệ 10: --   |   GPA hệ 4: --",
            bg="white",
            fg="#1769AA",
            font=("Segoe UI", 11, "bold"),
            anchor="w",
        )
        self.gpa_label.pack(fill="x")
        self.credit_label = tk.Label(
            summary_card,
            text="Số môn có điểm: 0/0   |   Tín chỉ tích lũy: 0",
            bg="white",
            fg="#5B6B7F",
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.credit_label.pack(fill="x", pady=(3, 0))

        # Bảng điểm các môn học
        table_card = tk.LabelFrame(
            self,
            text="Chi tiết điểm các học phần",
            bg="white",
            font=("Segoe UI", 10, "bold"),
            padx=7,
            pady=7,
        )
        table_card.pack(fill="both", expand=True, padx=14, pady=(0, 8))

        columns = (
            "stt",
            "ma_hp",
            "ma_mon_hoc",
            "ten_mon_hoc",
            "so_tin_chi",
            "ten_hoc_ky",
            "trong_so",
            "diem_cc",
            "diem_gk",
            "diem_ck",
            "diem_tk",
            "diem_chu",
            "ket_qua",
            "ghi_chu",
        )
        self.tree = ttk.Treeview(
            table_card, columns=columns, show="headings", selectmode="browse", height=14
        )

        col_specs = [
            ("stt", "STT", 45, "center"),
            ("ma_hp", "Mã HP", 95, "center"),
            ("ma_mon_hoc", "Mã môn", 80, "center"),
            ("ten_mon_hoc", "Tên môn học", 220, "w"),
            ("so_tin_chi", "TC", 45, "center"),
            ("ten_hoc_ky", "Học kỳ", 160, "w"),
            ("trong_so", "Trọng số", 90, "center"),
            ("diem_cc", "CC", 60, "center"),
            ("diem_gk", "GK", 60, "center"),
            ("diem_ck", "CK", 60, "center"),
            ("diem_tk", "Tổng kết", 78, "center"),
            ("diem_chu", "Chữ", 55, "center"),
            ("ket_qua", "Kết quả", 90, "center"),
            ("ghi_chu", "Ghi chú", 160, "w"),
        ]
        for key, label, width, anchor in col_specs:
            self.tree.heading(key, text=label)
            self.tree.column(
                key,
                width=width,
                minwidth=45,
                anchor=anchor,
                stretch=(key in ("ten_mon_hoc", "ghi_chu")),
            )

        self.tree.tag_configure("fail", foreground="#B91C1C")
        self.tree.tag_configure("pass", foreground="#137333")

        sy = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview)
        sx = ttk.Scrollbar(table_card, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        table_card.grid_rowconfigure(0, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        self.status = tk.Label(
            self,
            text="",
            bg="#E6E6E6",
            fg="#333333",
            font=("Segoe UI", 9),
            anchor="w",
            padx=10,
            pady=4,
        )
        self.status.pack(side="bottom", fill="x")

    def load_student_list(self):
        try:
            self.students = api.get_all("/sinhvien/")
        except ApiError as error:
            self.students = []
            self.status.config(text=str(error))
            return

        options = []
        for sv in self.students:
            if isinstance(sv, dict) and sv.get("ma_sv"):
                options.append(f"{sv['ma_sv']} - {sv.get('ho_ten', '')} ({sv.get('ma_lop', '')})")
        self.student_combo.configure(values=options)
        if options:
            self.student_var.set(options[0])
            self.load_my_grades()

    def _selected_ma_sv(self):
        if self.role == "sinh_vien":
            return ""
        raw = self.student_var.get().strip()
        if not raw:
            return ""
        return raw.split(" - ", 1)[0].strip()

    def load_my_grades(self):
        params = {}
        if self.role != "sinh_vien":
            ma_sv = self._selected_ma_sv()
            if not ma_sv:
                messagebox.showwarning("Thiếu mã sinh viên", "Vui lòng chọn hoặc nhập mã sinh viên.", parent=self)
                return
            params["ma_sv"] = ma_sv

        try:
            resp = api.get("/toi/diem/", **params)
            if not isinstance(resp, dict):
                raise ApiError("Dữ liệu bảng điểm cá nhân từ server không hợp lệ.")

            self.student_info = resp.get("sinh_vien") or {}
            self.summary_info = resp.get("tong_ket") or {}
            self.all_rows = resp.get("bang_diem") or []

            self._update_semester_options()
            self._update_header_cards()
            self.render_table()
        except ApiError as error:
            self.status.config(text=str(error))
            messagebox.showerror("Không tải được bảng điểm", str(error), parent=self)

    def _update_semester_options(self):
        seen = {}
        for row in self.all_rows:
            ma_hk = row.get("ma_hoc_ky")
            ten_hk = row.get("ten_hoc_ky") or ma_hk
            if ma_hk and ma_hk not in seen:
                seen[ma_hk] = f"{ma_hk} - {ten_hk}"
        options = ["Tất cả học kỳ"] + list(seen.values())
        self.semester_combo.configure(values=options)
        if self.semester_var.get() not in options:
            self.semester_var.set("Tất cả học kỳ")

    def _update_header_cards(self):
        sv = self.student_info
        tk_sum = self.summary_info

        ma_sv = sv.get("ma_sv", "")
        ho_ten = sv.get("ho_ten", "")
        ma_lop = sv.get("ma_lop", "")
        ten_khoa = sv.get("ten_khoa", "")
        ngay_sinh = sv.get("ngay_sinh", "")
        email = sv.get("email", "")

        self.sv_line_1.config(text=f"{ma_sv} - {ho_ten}   |   Lớp: {ma_lop}")
        self.sv_line_2.config(
            text=f"Khoa: {ten_khoa or 'Chưa cập nhật'}   |   Ngày sinh: {ngay_sinh}   |   Email: {email}"
        )

        gpa10 = tk_sum.get("diem_tb_he_10", 0.0)
        gpa4 = tk_sum.get("diem_tb_he_4", 0.0)
        co_diem = tk_sum.get("so_mon_da_co_diem", 0)
        tong_mon = tk_sum.get("so_mon_dang_ky", 0)
        tc_tich_luy = tk_sum.get("tong_tin_chi_tich_luy", 0)
        tc_da_hoc = tk_sum.get("tong_tin_chi_da_hoc", 0)

        self.gpa_label.config(text=f"GPA hệ 10: {gpa10:.2f}   |   GPA hệ 4: {gpa4:.2f}")
        self.credit_label.config(
            text=f"Môn có điểm: {co_diem}/{tong_mon}   |   TC tích lũy: {tc_tich_luy}/{tc_da_hoc}"
        )

    def render_table(self):
        self.tree.delete(*self.tree.get_children())

        hk_sel = self.semester_var.get().strip()
        ma_hk_filter = ""
        if hk_sel and hk_sel != "Tất cả học kỳ":
            ma_hk_filter = hk_sel.split(" - ", 1)[0].strip()

        kw = self.subject_kw_var.get().strip().lower()
        shown = 0

        for row in self.all_rows:
            if not isinstance(row, dict):
                continue
            if ma_hk_filter and str(row.get("ma_hoc_ky", "")).upper() != ma_hk_filter.upper():
                continue

            searchable = " ".join(
                str(row.get(k, "") or "") for k in ("ma_hp", "ma_mon_hoc", "ten_mon_hoc", "ten_hoc_ky")
            ).lower()
            if kw and kw not in searchable:
                continue

            shown += 1
            w_cc, w_gk, w_ck = normalize_weights(
                row.get("trong_so_cc"), row.get("trong_so_gk"), row.get("trong_so_ck")
            )
            weight_txt = f"{int(round(float(w_cc)*100))}/{int(round(float(w_gk)*100))}/{int(round(float(w_ck)*100))}"

            diem_tk = row.get("diem_tk")
            diem_chu = row.get("diem_chu", "") or ""
            if diem_tk is None:
                ket_qua = "Chưa có điểm"
                tag = ()
            elif float(diem_tk) >= 4.0:
                ket_qua = "Đạt"
                tag = ("pass",)
            else:
                ket_qua = "Không đạt"
                tag = ("fail",)

            self.tree.insert(
                "",
                "end",
                values=(
                    shown,
                    row.get("ma_hp", ""),
                    row.get("ma_mon_hoc", ""),
                    row.get("ten_mon_hoc", ""),
                    row.get("so_tin_chi", ""),
                    row.get("ten_hoc_ky") or row.get("ma_hoc_ky", ""),
                    weight_txt,
                    format_score(row.get("diem_cc")),
                    format_score(row.get("diem_gk")),
                    format_score(row.get("diem_ck")),
                    format_score(diem_tk),
                    diem_chu,
                    ket_qua,
                    row.get("ghi_chu", "") or "",
                ),
                tags=tag,
            )

        self.status.config(
            text=f"Đang hiển thị {shown}/{len(self.all_rows)} học phần của sinh viên {self.student_info.get('ma_sv', '')}."
        )

    def _rows_for_semester(self):
        """Các học phần thuộc học kỳ đang lọc (phiếu điểm in theo học kỳ, không theo ô tìm môn)."""
        hk_sel = self.semester_var.get().strip()
        if not hk_sel or hk_sel == "Tất cả học kỳ":
            return list(self.all_rows), ""
        ma_hk = hk_sel.split(" - ", 1)[0].strip().upper()
        rows = [r for r in self.all_rows if str(r.get("ma_hoc_ky", "")).upper() == ma_hk]
        return rows, hk_sel.split(" - ", 1)[-1]

    def export_transcript_pdf(self):
        """Xuất phiếu điểm cá nhân ra PDF (TV4). Sinh viên chỉ xuất được phiếu của chính mình vì API chỉ trả điểm của mình."""
        if not self.student_info:
            messagebox.showinfo("Chưa có dữ liệu", "Hãy tải bảng điểm sinh viên trước khi xuất phiếu điểm.", parent=self)
            return
        rows, semester_name = self._rows_for_semester()
        if semester_name:
            summary = report_utils.compute_student_summary(rows)
            scope = f"{semester_name}"
        else:
            summary = self.summary_info
            scope = "Toàn khóa học"
        sv = dict(self.student_info)
        ma_sv = sv.get("ma_sv", "")
        name = f"PhieuDiem_{ma_sv}" + (f"_{self.semester_var.get().split(' - ', 1)[0]}" if semester_name else "")
        save_and_open(
            self,
            "pdf",
            name,
            lambda path: report_utils.export_phieu_diem_pdf(path, sv, summary, rows, scope_text=scope),
            title="Lưu phiếu điểm PDF",
        )
