import tkinter as tk
from datetime import datetime
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import chart_utils
import report_utils
from api_client import ApiError, api
from grade_utils import format_score
from views.email_helper import prompt_and_send_grade_emails
from views.export_helper import save_and_open

ALL_SEMESTERS = "Tất cả học kỳ"
ALL_FACULTIES = "Tất cả khoa"
ALL_SECTIONS = "Tất cả lớp học phần"


class StatisticsView(tk.Frame):
    """
    Màn hình Thống kê và Báo cáo (TV4).
    - Gọi GET /api/thongke/ (lọc theo học kỳ, khoa, lớp học phần) rồi hiển thị chỉ số và biểu đồ matplotlib.
    - Admin thống kê toàn trường; giảng viên chỉ thấy lớp mình phụ trách (server tự lọc, gọi lớp khác bị 403).
    - Xuất bảng điểm lớp học phần ra Excel/PDF, báo cáo thống kê ra PDF/Excel, lưu biểu đồ ra PNG.
    """

    BG = "#F2F2F2"

    def __init__(self, master, role=None):
        super().__init__(master, bg=self.BG)
        self.role = (role or api.role or "").strip().lower()
        self.semesters = []
        self.faculties = []
        self.all_sections = []
        self.section_options = []
        self.stats = {}

        self.build_ui()
        self.load_filters()
        self.load_statistics()

    # ------------------------------------------------------------------ giao diện
    def build_ui(self):
        top = tk.Frame(self, bg=self.BG)
        top.pack(fill="x", padx=14, pady=(10, 6))
        tk.Label(
            top,
            text="THỐNG KÊ VÀ BÁO CÁO ĐIỂM",
            font=("Segoe UI", 14, "bold"),
            fg="#26364A",
            bg=self.BG,
        ).pack(side="left")
        scope = "Toàn trường" if self.role == "admin" else "Các lớp học phần bạn phụ trách"
        tk.Label(top, text=scope, font=("Segoe UI", 9, "bold"), bg="#E6E6E6", fg="#333333",
                 padx=10, pady=3).pack(side="right")

        # Bộ lọc
        filter_card = tk.LabelFrame(self, text="Bộ lọc thống kê", bg=self.BG,
                                    font=("Segoe UI", 10, "bold"), padx=10, pady=6)
        filter_card.pack(fill="x", padx=14, pady=(0, 6))

        tk.Label(filter_card, text="Học kỳ:", bg=self.BG, font=("Segoe UI", 9)).pack(side="left", padx=(0, 6))
        self.semester_var = tk.StringVar(value=ALL_SEMESTERS)
        self.semester_combo = ttk.Combobox(filter_card, textvariable=self.semester_var, state="readonly",
                                           width=24, font=("Segoe UI", 9))
        self.semester_combo.pack(side="left", padx=(0, 12))
        self.semester_combo.bind("<<ComboboxSelected>>", lambda _e: self.on_semester_changed())

        self.faculty_var = tk.StringVar(value=ALL_FACULTIES)
        if self.role == "admin":
            tk.Label(filter_card, text="Khoa:", bg=self.BG, font=("Segoe UI", 9)).pack(side="left", padx=(0, 6))
            self.faculty_combo = ttk.Combobox(filter_card, textvariable=self.faculty_var, state="readonly",
                                              width=18, font=("Segoe UI", 9))
            self.faculty_combo.pack(side="left", padx=(0, 12))
            self.faculty_combo.bind("<<ComboboxSelected>>", lambda _e: self.load_statistics())

        tk.Label(filter_card, text="Lớp học phần:", bg=self.BG, font=("Segoe UI", 9, "bold")).pack(
            side="left", padx=(0, 6))
        self.section_var = tk.StringVar(value=ALL_SECTIONS)
        self.section_combo = ttk.Combobox(filter_card, textvariable=self.section_var, state="readonly",
                                          width=32, font=("Segoe UI", 9))
        self.section_combo.pack(side="left", padx=(0, 10))
        self.section_combo.bind("<<ComboboxSelected>>", lambda _e: self.load_statistics())

        ttk.Button(filter_card, text="Thống kê", command=self.load_statistics).pack(side="left", ipadx=6)
        ttk.Button(filter_card, text="Làm mới", command=self.refresh_all).pack(side="left", padx=(6, 0))

        # Thanh nút xuất
        action_bar = tk.Frame(self, bg=self.BG)
        action_bar.pack(fill="x", padx=14, pady=(0, 6))
        for text, command in (
            ("Xuất bảng điểm Excel", self.export_grade_sheet_excel),
            ("Xuất bảng điểm PDF", self.export_grade_sheet_pdf),
            ("Xuất báo cáo PDF", self.export_report_pdf),
            ("Xuất thống kê Excel", self.export_stats_excel),
            ("Lưu biểu đồ PNG", self.save_chart_png),
            ("Gửi email báo điểm", self.send_section_emails),
        ):
            ttk.Button(action_bar, text=text, command=command).pack(side="left", padx=(0, 6), ipadx=6, ipady=2)

        self.chart_mode = tk.StringVar(value="chu")
        ttk.Radiobutton(action_bar, text="Hệ 10", value="he10", variable=self.chart_mode,
                        command=self.draw_charts).pack(side="right")
        ttk.Radiobutton(action_bar, text="Điểm chữ", value="chu", variable=self.chart_mode,
                        command=self.draw_charts).pack(side="right", padx=(0, 8))
        tk.Label(action_bar, text="Phổ điểm theo:", bg=self.BG, font=("Segoe UI", 9)).pack(side="right", padx=(0, 6))

        # Thẻ chỉ số
        cards = tk.Frame(self, bg=self.BG)
        cards.pack(fill="x", padx=14, pady=(0, 6))
        self.card_values = {}
        for key, title in (
            ("lop", "Lớp học phần"),
            ("sv", "Sinh viên có điểm"),
            ("tb", "Điểm trung bình"),
            ("max_min", "Cao nhất / Thấp nhất"),
            ("dat", "Tỷ lệ đạt"),
        ):
            card = tk.Frame(cards, bg="white", highlightbackground="#D7E2F2", highlightthickness=1,
                            padx=12, pady=6)
            card.pack(side="left", fill="x", expand=True, padx=(0, 6) if key != "dat" else 0)
            tk.Label(card, text=title, bg="white", fg="#5B6B7F", font=("Segoe UI", 9)).pack(anchor="w")
            value = tk.Label(card, text="--", bg="white", fg="#1769AA", font=("Segoe UI", 15, "bold"))
            value.pack(anchor="w")
            self.card_values[key] = value

        # Thanh trạng thái (pack trước để luôn nằm dưới cùng)
        self.status = tk.Label(self, text="", bg="#E6E6E6", fg="#333333", font=("Segoe UI", 9),
                               anchor="w", padx=10, pady=4)
        self.status.pack(side="bottom", fill="x")

        # Biểu đồ + bảng chia đôi theo chiều dọc (kéo vạch ngăn để đổi tỷ lệ)
        body = tk.PanedWindow(self, orient="vertical", bg=self.BG, sashwidth=6, bd=0)
        body.pack(fill="both", expand=True, padx=14, pady=(0, 6))

        chart_card = tk.Frame(body, bg="white")
        self.figure = Figure(figsize=(10, 3), dpi=100, facecolor="white", layout="constrained")
        self.ax_dist = self.figure.add_subplot(1, 2, 1)
        self.ax_result = self.figure.add_subplot(1, 2, 2)
        self.canvas = FigureCanvasTkAgg(self.figure, master=chart_card)
        self.canvas.get_tk_widget().configure(highlightthickness=0)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        body.add(chart_card, minsize=200, height=260, stretch="always")

        table_card = tk.LabelFrame(body, text="Chi tiết theo lớp học phần (nhấp đúp một dòng để xem riêng lớp đó)",
                                   bg="white", font=("Segoe UI", 10, "bold"), padx=6, pady=4)
        columns = ("ma_hp", "ten_mon", "ma_lop", "hoc_ky", "si_so", "co_diem", "tb",
                   "cao", "thap", "dat", "ty_le", "trang_thai")
        self.tree = ttk.Treeview(table_card, columns=columns, show="headings", selectmode="browse", height=4)
        for key, label, width, anchor in (
            ("ma_hp", "Mã lớp HP", 100, "center"),
            ("ten_mon", "Môn học", 220, "w"),
            ("ma_lop", "Lớp", 70, "center"),
            ("hoc_ky", "Học kỳ", 170, "w"),
            ("si_so", "Sĩ số", 55, "center"),
            ("co_diem", "Có điểm", 65, "center"),
            ("tb", "Điểm TB", 70, "center"),
            ("cao", "Cao nhất", 70, "center"),
            ("thap", "Thấp nhất", 70, "center"),
            ("dat", "Số đạt", 60, "center"),
            ("ty_le", "Tỷ lệ đạt", 75, "center"),
            ("trang_thai", "Trạng thái", 100, "center"),
        ):
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=45, anchor=anchor, stretch=key in ("ten_mon", "hoc_ky"))
        self.tree.tag_configure("low", foreground="#B91C1C")
        sy = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sy.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sy.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", self.on_row_double_click)
        body.add(table_card, minsize=110, stretch="always")


    # ------------------------------------------------------------------ dữ liệu
    def load_filters(self):
        try:
            self.semesters = api.get_all("/hocky/")
        except ApiError:
            self.semesters = []
        options = [ALL_SEMESTERS] + [
            f"{hk['ma_hoc_ky']} - {hk.get('ten_hoc_ky', '')}"
            for hk in self.semesters if isinstance(hk, dict) and hk.get("ma_hoc_ky")
        ]
        self.semester_combo.configure(values=options)
        if self.semester_var.get() not in options:
            self.semester_var.set(ALL_SEMESTERS)

        if self.role == "admin":
            try:
                self.faculties = api.get_all("/khoa/")
            except ApiError:
                self.faculties = []
            fac_options = [ALL_FACULTIES] + [
                f"{k['ma_khoa']} - {k.get('ten_khoa', '')}"
                for k in self.faculties if isinstance(k, dict) and k.get("ma_khoa")
            ]
            self.faculty_combo.configure(values=fac_options)
            if self.faculty_var.get() not in fac_options:
                self.faculty_var.set(ALL_FACULTIES)

        try:
            # Giảng viên: server chỉ trả về các lớp được phân công
            self.all_sections = [s for s in api.get_all("/lophocphan/") if isinstance(s, dict)]
        except ApiError as error:
            self.all_sections = []
            self.status.config(text=str(error))
        self._update_section_options()

    def _update_section_options(self):
        ma_hk = self._code(self.semester_var.get(), ALL_SEMESTERS)
        sections = [s for s in self.all_sections if not ma_hk or s.get("ma_hoc_ky") == ma_hk]
        self.section_options = sections
        labels = [ALL_SECTIONS] + [
            f"{s.get('ma_hp', '')} - {s.get('ten_mon_hoc', '')}" + (f" - {s['ma_lop']}" if s.get("ma_lop") else "")
            for s in sections
        ]
        self.section_combo.configure(values=labels)
        if self.section_var.get() not in labels:
            self.section_var.set(ALL_SECTIONS)

    @staticmethod
    def _code(label, all_label):
        """Lấy mã ở đầu nhãn 'MA - Tên'; trả về '' nếu đang chọn 'Tất cả'."""
        if not label or label == all_label:
            return ""
        return label.split(" - ", 1)[0].strip()

    def on_semester_changed(self):
        self._update_section_options()
        self.load_statistics()

    def refresh_all(self):
        self.load_filters()
        self.load_statistics()

    def _query_params(self):
        params = {}
        ma_hk = self._code(self.semester_var.get(), ALL_SEMESTERS)
        ma_khoa = self._code(self.faculty_var.get(), ALL_FACULTIES)
        ma_hp = self._code(self.section_var.get(), ALL_SECTIONS)
        if ma_hk:
            params["hocky"] = ma_hk
        if ma_khoa:
            params["khoa"] = ma_khoa
        if ma_hp:
            params["lophocphan"] = ma_hp
        return params

    def filter_text(self):
        """Mô tả phạm vi thống kê, in lên đầu báo cáo."""
        parts = []
        if self.section_var.get() != ALL_SECTIONS:
            parts.append(f"Lớp học phần {self.section_var.get()}")
        if self.semester_var.get() != ALL_SEMESTERS:
            parts.append(self.semester_var.get().split(" - ", 1)[-1])
        if self.faculty_var.get() != ALL_FACULTIES:
            parts.append("Khoa " + self.faculty_var.get().split(" - ", 1)[-1])
        if not parts:
            parts.append("Toàn trường" if self.role == "admin" else "Tất cả lớp học phần được phân công")
        return "; ".join(parts)

    def load_statistics(self):
        try:
            resp = api.get("/thongke/", **self._query_params())
            if not isinstance(resp, dict):
                raise ApiError("Dữ liệu thống kê từ server không hợp lệ.")
        except ApiError as error:
            self.stats = {}
            self.render_cards()
            self.render_table()
            self.draw_charts()
            self.status.config(text=str(error))
            messagebox.showerror("Không tải được thống kê", str(error), parent=self)
            return

        self.stats = resp
        self.render_cards()
        self.render_table()
        self.draw_charts()
        self.status.config(
            text=f"Phạm vi: {self.filter_text()}   |   Cập nhật lúc {datetime.now():%H:%M:%S}"
        )

    # ------------------------------------------------------------------ hiển thị
    def render_cards(self):
        overall = self.stats.get("tong_quan") or self.stats
        graded = int(overall.get("so_da_co_diem", 0) or 0)
        total = int(overall.get("tong_sinh_vien", 0) or 0)
        self.card_values["lop"].config(text=str(overall.get("so_lop_hoc_phan", self.stats.get("so_lop_hoc_phan", 0))))
        self.card_values["sv"].config(text=f"{graded} / {total}")
        if graded:
            self.card_values["tb"].config(text=f"{float(overall.get('diem_trung_binh', 0)):.2f}")
            self.card_values["max_min"].config(
                text=f"{format_score(overall.get('diem_cao_nhat'))} / {format_score(overall.get('diem_thap_nhat'))}"
            )
            self.card_values["dat"].config(
                text=f"{float(overall.get('ty_le_qua_mon', 0)):.1f}%  ({overall.get('so_qua_mon', 0)} SV)"
            )
        else:
            for key in ("tb", "max_min", "dat"):
                self.card_values[key].config(text="--")

    def render_table(self):
        self.tree.delete(*self.tree.get_children())
        for sec in self.stats.get("theo_lop_hoc_phan") or []:
            has_score = int(sec.get("so_da_co_diem", 0) or 0) > 0
            avg = float(sec.get("diem_trung_binh", 0) or 0)
            tags = ("low",) if has_score and avg < report_utils.PASS_SCORE else ()
            self.tree.insert("", "end", iid=sec.get("ma_hp"), tags=tags, values=(
                sec.get("ma_hp", ""),
                sec.get("ten_mon_hoc", ""),
                sec.get("ma_lop") or "",
                sec.get("ten_hoc_ky") or sec.get("ma_hoc_ky", ""),
                sec.get("tong_sinh_vien", 0),
                sec.get("so_da_co_diem", 0),
                f"{avg:.2f}" if has_score else "-",
                format_score(sec.get("diem_cao_nhat")) if has_score else "-",
                format_score(sec.get("diem_thap_nhat")) if has_score else "-",
                sec.get("so_qua_mon", 0),
                f"{float(sec.get('ty_le_qua_mon', 0) or 0):.1f}%" if has_score else "-",
                "Đã khóa điểm" if sec.get("khoa_diem") else (sec.get("trang_thai_diem") or ""),
            ))

    def draw_charts(self):
        for ax in (self.ax_dist, self.ax_result):
            ax.clear()
        chart_utils.draw_grade_distribution(self.ax_dist, self.stats or {}, mode=self.chart_mode.get())
        chart_utils.draw_result_by_section(self.ax_result, self.stats or {})
        self.canvas.draw_idle()

    def on_row_double_click(self, _event=None):
        ma_hp = self.tree.focus()
        if not ma_hp:
            return
        for label in self.section_combo.cget("values"):
            if label.split(" - ", 1)[0] == ma_hp:
                self.section_var.set(label)
                self.load_statistics()
                return

    # ------------------------------------------------------------------ xuất file
    def _selected_section_code(self):
        """Lớp học phần để xuất bảng điểm: ưu tiên ô lọc, sau đó dòng đang chọn trong bảng."""
        ma_hp = self._code(self.section_var.get(), ALL_SECTIONS)
        if not ma_hp:
            ma_hp = self.tree.focus()
        if not ma_hp:
            rows = self.tree.get_children()
            if len(rows) == 1:
                ma_hp = rows[0]
        if not ma_hp:
            messagebox.showinfo(
                "Chọn lớp học phần",
                "Hãy chọn một lớp học phần ở ô \"Lớp học phần\" hoặc bấm chọn một dòng trong bảng bên dưới.",
                parent=self,
            )
        return ma_hp

    def _fetch_grade_sheet(self, ma_hp):
        resp = api.get(f"/lophocphan/{ma_hp}/diem/")
        if not isinstance(resp, dict):
            raise ApiError("Dữ liệu bảng điểm từ server không hợp lệ.")
        rows = [r for r in (resp.get("bang_diem") or resp.get("results") or []) if isinstance(r, dict)]
        return resp.get("lop_hoc_phan") or {"ma_hp": ma_hp}, rows

    def _export_grade_sheet(self, ext):
        ma_hp = self._selected_section_code()
        if not ma_hp:
            return
        try:
            info, rows = self._fetch_grade_sheet(ma_hp)
        except ApiError as error:
            messagebox.showerror("Không tải được bảng điểm", str(error), parent=self)
            return
        writer = report_utils.export_bang_diem_excel if ext == "xlsx" else report_utils.export_bang_diem_pdf
        save_and_open(self, ext, f"BangDiem_{ma_hp}", lambda path: writer(path, info, rows),
                      title=f"Lưu bảng điểm lớp {ma_hp}")

    def export_grade_sheet_excel(self):
        self._export_grade_sheet("xlsx")

    def export_grade_sheet_pdf(self):
        self._export_grade_sheet("pdf")

    def _has_stats(self):
        if not self.stats:
            messagebox.showinfo("Chưa có dữ liệu", "Hãy bấm Thống kê trước khi xuất báo cáo.", parent=self)
            return False
        return True

    def export_report_pdf(self):
        if not self._has_stats():
            return
        stats, scope = self.stats, self.filter_text()
        save_and_open(self, "pdf", f"BaoCaoThongKe_{datetime.now():%Y%m%d_%H%M}",
                      lambda path: report_utils.export_bao_cao_thong_ke_pdf(path, stats, scope),
                      title="Lưu báo cáo thống kê PDF")

    def export_stats_excel(self):
        if not self._has_stats():
            return
        stats, scope = self.stats, self.filter_text()
        save_and_open(self, "xlsx", f"ThongKe_{datetime.now():%Y%m%d_%H%M}",
                      lambda path: report_utils.export_thong_ke_excel(path, stats, scope),
                      title="Lưu thống kê Excel")

    def save_chart_png(self):
        if not self._has_stats():
            return
        save_and_open(self, "png", f"BieuDo_{datetime.now():%Y%m%d_%H%M}",
                      lambda path: self.figure.savefig(path, dpi=200, facecolor="white"),
                      title="Lưu biểu đồ")

    def send_section_emails(self):
        ma_hp = self._selected_section_code()
        if not ma_hp:
            return
        sec_name = ""
        for sec in self.all_sections:
            if sec.get("ma_hp") == ma_hp:
                sec_name = sec.get("ten_mon_hoc", "")
                break
        prompt_and_send_grade_emails(self, ma_hp=ma_hp, section_name=sec_name)
