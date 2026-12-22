import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from api_client import ApiError, api
from grade_utils import (
    calculate_final_grade,
    export_grade_template_excel,
    format_score,
    normalize_weights,
    parse_grades_from_excel,
    parse_score,
)
from views.email_helper import prompt_and_send_grade_emails
from views.grade_history_view import GradeHistoryDialog


EDITABLE_COLUMNS = ("diem_cc", "diem_gk", "diem_ck", "ghi_chu")
SCORE_LABELS = {
    "diem_cc": "Điểm chuyên cần",
    "diem_gk": "Điểm giữa kỳ",
    "diem_ck": "Điểm cuối kỳ",
}


class GradeEntryView(tk.Frame):
    """Màn hình chọn lớp học phần, nhập điểm trực tiếp trên Treeview, nhập từ Excel và khóa điểm."""

    BG = "#F2F2F2"

    def __init__(self, master, role=None, initial_ma_hp=None):
        super().__init__(master, bg=self.BG)
        self.role = (role or api.role or "").strip().lower()
        self.initial_ma_hp = initial_ma_hp or ""

        self.semesters = []
        self.all_sections = []
        self.filtered_sections = []
        self.current_section = None
        self.rows = []
        self.dirty_ids = set()

        self._editor_entry = None
        self._editor_meta = None
        self._committing_editor = False

        self.build_ui()
        self.load_filters_and_sections()

    def build_ui(self):
        # 1. Tiêu đề + thanh thao tác chính
        top = tk.Frame(self, bg=self.BG)
        top.pack(fill="x", padx=14, pady=(10, 6))

        tk.Label(
            top,
            text="NHẬP VÀ QUẢN LÝ ĐIỂM THI",
            font=("Segoe UI", 14, "bold"),
            fg="#26364A",
            bg=self.BG,
        ).pack(side="left")

        self.lock_badge = tk.Label(
            top,
            text="Chưa chọn lớp",
            font=("Segoe UI", 9, "bold"),
            bg="#E6E6E6",
            fg="#333333",
            padx=10,
            pady=3,
        )
        self.lock_badge.pack(side="right")

        # 2. Khung chọn lớp học phần
        select_card = tk.LabelFrame(
            self,
            text="Chọn lớp học phần",
            bg=self.BG,
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8,
        )
        select_card.pack(fill="x", padx=14, pady=(0, 8))

        row1 = tk.Frame(select_card, bg=self.BG)
        row1.pack(fill="x", pady=(0, 6))

        tk.Label(row1, text="Học kỳ:", bg=self.BG, font=("Segoe UI", 9)).pack(side="left", padx=(0, 6))
        self.semester_var = tk.StringVar(value="Tất cả học kỳ")
        self.semester_combo = ttk.Combobox(
            row1, textvariable=self.semester_var, state="readonly", width=26, font=("Segoe UI", 9)
        )
        self.semester_combo.pack(side="left", padx=(0, 12))
        self.semester_combo.bind("<<ComboboxSelected>>", lambda _e: self.apply_section_filter())

        tk.Label(row1, text="Tìm lớp HP:", bg=self.BG, font=("Segoe UI", 9)).pack(side="left", padx=(0, 6))
        self.section_search_var = tk.StringVar()
        section_search_entry = tk.Entry(
            row1,
            textvariable=self.section_search_var,
            width=22,
            font=("Segoe UI", 9),
            bg="white",
            relief="solid",
            bd=1,
        )
        section_search_entry.pack(side="left", padx=(0, 8), ipady=2)
        section_search_entry.bind("<Return>", lambda _e: self.apply_section_filter())
        ttk.Button(row1, text="Lọc lớp", command=self.apply_section_filter).pack(side="left", padx=(0, 6))
        ttk.Button(row1, text="Làm mới DS", command=self.load_filters_and_sections).pack(side="left")

        row2 = tk.Frame(select_card, bg=self.BG)
        row2.pack(fill="x")

        tk.Label(row2, text="Lớp học phần:", bg=self.BG, font=("Segoe UI", 9, "bold")).pack(
            side="left", padx=(0, 6)
        )
        self.section_var = tk.StringVar()
        self.section_combo = ttk.Combobox(
            row2, textvariable=self.section_var, state="readonly", width=55, font=("Segoe UI", 10)
        )
        self.section_combo.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.section_combo.bind("<<ComboboxSelected>>", self.on_section_selected)

        ttk.Button(row2, text="Tải bảng điểm", command=self.reload_current_grades).pack(
            side="left", ipadx=8, ipady=2
        )

        # 3. Thông tin chi tiết lớp học phần
        info_card = tk.Frame(
            self,
            bg="white",
            highlightbackground="#D7E2F2",
            highlightthickness=1,
            padx=12,
            pady=8,
        )
        info_card.pack(fill="x", padx=14, pady=(0, 8))

        self.info_label_1 = tk.Label(
            info_card,
            text="Hãy chọn một lớp học phần để bắt đầu nhập điểm.",
            bg="white",
            fg="#26364A",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        )
        self.info_label_1.pack(fill="x")

        self.info_label_2 = tk.Label(
            info_card,
            text="Mẹo: Nhấp đúp chuột vào ô Điểm CC, Điểm GK, Điểm CK hoặc Ghi chú trên bảng để sửa trực tiếp (hỗ trợ phím Tab chuyển ô).",
            bg="white",
            fg="#5B6B7F",
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.info_label_2.pack(fill="x", pady=(2, 0))

        # 4. Thanh công cụ nghiệp vụ nhập điểm + tìm sinh viên trong lớp
        action_bar = tk.Frame(self, bg=self.BG)
        action_bar.pack(fill="x", padx=14, pady=(0, 8))

        self.btn_save = ttk.Button(action_bar, text="Lưu bảng điểm", command=self.save_grades)
        self.btn_save.pack(side="left", padx=(0, 6), ipadx=10, ipady=3)

        self.btn_template = ttk.Button(action_bar, text="Tải mẫu Excel", command=self.download_excel_template)
        self.btn_template.pack(side="left", padx=(0, 6), ipadx=8, ipady=3)

        self.btn_import = ttk.Button(action_bar, text="Nhập từ Excel", command=self.import_from_excel)
        self.btn_import.pack(side="left", padx=(0, 6), ipadx=8, ipady=3)

        self.btn_history = ttk.Button(action_bar, text="Lịch sử sửa điểm", command=self.open_history_dialog)
        self.btn_history.pack(side="left", padx=(0, 6), ipadx=8, ipady=3)

        self.btn_email = ttk.Button(action_bar, text="Gửi email báo điểm", command=self.send_grade_emails)
        self.btn_email.pack(side="left", padx=(0, 6), ipadx=8, ipady=3)

        self.btn_lock = ttk.Button(action_bar, text="Khóa điểm", command=self.toggle_lock_grades)
        if self.role == "admin":
            self.btn_lock.pack(side="left", padx=(0, 10), ipadx=8, ipady=3)

        tk.Label(action_bar, text="Lý do sửa:", bg=self.BG, font=("Segoe UI", 9)).pack(
            side="left", padx=(6, 4)
        )
        self.reason_var = tk.StringVar()
        self.reason_entry = tk.Entry(
            action_bar,
            textvariable=self.reason_var,
            width=20,
            font=("Segoe UI", 9),
            bg="white",
            relief="solid",
            bd=1,
        )
        self.reason_entry.pack(side="left", padx=(0, 10), ipady=3)

        tk.Label(action_bar, text="Tìm SV:", bg=self.BG, font=("Segoe UI", 9)).pack(
            side="left", padx=(4, 4)
        )
        self.student_search_var = tk.StringVar()
        self.student_search_var.trace_add("write", lambda *_args: self.render_table())
        tk.Entry(
            action_bar,
            textvariable=self.student_search_var,
            width=18,
            font=("Segoe UI", 9),
            bg="white",
            relief="solid",
            bd=1,
        ).pack(side="left", ipady=3)

        # 5. Bảng điểm Treeview (sửa trực tiếp trên ô)
        table_card = tk.LabelFrame(
            self,
            text="Bảng điểm sinh viên (nhấp đúp ô CC / GK / CK / Ghi chú để sửa)",
            bg="white",
            font=("Segoe UI", 10, "bold"),
            padx=7,
            pady=7,
        )
        table_card.pack(fill="both", expand=True, padx=14, pady=(0, 8))

        columns = (
            "stt",
            "ma_sv",
            "ho_ten",
            "ma_lop",
            "diem_cc",
            "diem_gk",
            "diem_ck",
            "diem_tk",
            "diem_chu",
            "ket_qua",
            "ghi_chu",
        )
        self.tree = ttk.Treeview(
            table_card, columns=columns, show="headings", selectmode="browse", height=15
        )

        col_specs = [
            ("stt", "STT", 48, "center"),
            ("ma_sv", "Mã SV", 90, "center"),
            ("ho_ten", "Họ và tên", 190, "w"),
            ("ma_lop", "Lớp", 85, "center"),
            ("diem_cc", "Điểm CC", 82, "center"),
            ("diem_gk", "Điểm GK", 82, "center"),
            ("diem_ck", "Điểm CK", 82, "center"),
            ("diem_tk", "Tổng kết", 85, "center"),
            ("diem_chu", "Điểm chữ", 75, "center"),
            ("ket_qua", "Kết quả", 95, "center"),
            ("ghi_chu", "Ghi chú", 200, "w"),
        ]
        for key, label, width, anchor in col_specs:
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=50, anchor=anchor, stretch=(key in ("ho_ten", "ghi_chu")))

        self.tree.tag_configure("dirty", background="#FFF7D6")
        self.tree.tag_configure("fail", foreground="#B91C1C")
        self.tree.tag_configure("locked_row", background="#F6F7F9")

        sy = ttk.Scrollbar(table_card, orient="vertical", command=self.tree.yview)
        sx = ttk.Scrollbar(table_card, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        table_card.grid_rowconfigure(0, weight=1)
        table_card.grid_columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self.on_tree_double_click)
        self.tree.bind("<F2>", self.on_tree_edit_key)
        self.tree.bind("<Button-1>", lambda _e: self._destroy_editor(commit=True))

        # 6. Thanh trạng thái cuối trang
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

    def _confirm_discard_dirty(self):
        if not self.dirty_ids:
            return True
        return messagebox.askyesno(
            "Chưa lưu thay đổi",
            f"Bạn đang có {len(self.dirty_ids)} sinh viên chưa lưu điểm. "
            "Nếu chuyển lớp hoặc tải lại, các thay đổi chưa lưu sẽ bị mất.\n\nTiếp tục?",
            parent=self,
        )

    def load_filters_and_sections(self):
        if not self._confirm_discard_dirty():
            return
        self._destroy_editor(commit=False)

        try:
            self.semesters = api.get_all("/hocky/")
        except ApiError:
            self.semesters = []

        hk_options = ["Tất cả học kỳ"]
        for hk in self.semesters:
            if isinstance(hk, dict) and hk.get("ma_hoc_ky"):
                hk_options.append(f"{hk['ma_hoc_ky']} - {hk.get('ten_hoc_ky', '')}")
        self.semester_combo.configure(values=hk_options)
        if self.semester_var.get() not in hk_options:
            self.semester_var.set(hk_options[0])

        try:
            self.all_sections = api.get_all("/lophocphan/")
            self.apply_section_filter(auto_load=True)
        except ApiError as error:
            self.all_sections = []
            self.filtered_sections = []
            self.section_combo.configure(values=[])
            self.status.config(text=str(error))
            messagebox.showerror("Lỗi tải lớp học phần", str(error), parent=self)

    def _section_label(self, sec):
        ma_hp = sec.get("ma_hp", "")
        ten_mon = sec.get("ten_mon_hoc") or sec.get("ma_mon_hoc", "")
        ma_lop = sec.get("ma_lop") or ""
        trang_thai = sec.get("trang_thai_diem") or ""
        lop_txt = f" - {ma_lop}" if ma_lop else ""
        status_txt = f" [{trang_thai}]" if trang_thai else ""
        return f"{ma_hp} - {ten_mon}{lop_txt}{status_txt}"

    def apply_section_filter(self, auto_load=True):
        hk_sel = self.semester_var.get().strip()
        ma_hk_filter = ""
        if hk_sel and hk_sel != "Tất cả học kỳ":
            ma_hk_filter = hk_sel.split(" - ", 1)[0].strip()

        kw = self.section_search_var.get().strip().lower()
        self.filtered_sections = []
        labels = []

        for sec in self.all_sections:
            if not isinstance(sec, dict):
                continue
            if ma_hk_filter and str(sec.get("ma_hoc_ky", "")).upper() != ma_hk_filter.upper():
                continue
            searchable = " ".join(
                str(sec.get(k, "") or "")
                for k in ("ma_hp", "ma_mon_hoc", "ten_mon_hoc", "ma_lop", "ma_hoc_ky")
            ).lower()
            if kw and kw not in searchable:
                continue
            self.filtered_sections.append(sec)
            labels.append(self._section_label(sec))

        self.section_combo.configure(values=labels)

        if not labels:
            self.section_var.set("")
            self.current_section = None
            self.rows = []
            self.dirty_ids.clear()
            self._update_section_header()
            self.render_table()
            self.status.config(text="Không tìm thấy lớp học phần phù hợp.")
            return

        target_index = 0
        if self.initial_ma_hp:
            for idx, sec in enumerate(self.filtered_sections):
                if str(sec.get("ma_hp", "")).upper() == self.initial_ma_hp.upper():
                    target_index = idx
                    break
            self.initial_ma_hp = ""
        elif self.current_section:
            cur_hp = str(self.current_section.get("ma_hp", "")).upper()
            for idx, sec in enumerate(self.filtered_sections):
                if str(sec.get("ma_hp", "")).upper() == cur_hp:
                    target_index = idx
                    break

        self.section_var.set(labels[target_index])
        if auto_load:
            self.load_grades_for_selected_section(confirm_dirty=False)

    def on_section_selected(self, _event=None):
        if not self._confirm_discard_dirty():
            if self.current_section:
                self.section_var.set(self._section_label(self.current_section))
            return
        self.load_grades_for_selected_section(confirm_dirty=False)

    def reload_current_grades(self):
        self.load_grades_for_selected_section(confirm_dirty=True)

    def load_grades_for_selected_section(self, confirm_dirty=True):
        if confirm_dirty and not self._confirm_discard_dirty():
            return
        self._destroy_editor(commit=False)

        idx = self.section_combo.current()
        if idx < 0 or idx >= len(self.filtered_sections):
            return

        ma_hp = self.filtered_sections[idx].get("ma_hp", "")
        if not ma_hp:
            return

        try:
            resp = api.get(f"/lophocphan/{ma_hp}/diem/")
            if not isinstance(resp, dict):
                raise ApiError("Dữ liệu bảng điểm từ server không hợp lệ.")
            self.current_section = resp.get("lop_hoc_phan") or self.filtered_sections[idx]
            raw_rows = resp.get("bang_diem", [])
            self.rows = [dict(r) for r in raw_rows if isinstance(r, dict)]
            self.dirty_ids.clear()
            self._sync_section_in_lists(self.current_section)
            self._update_section_header()
            self.render_table()
        except ApiError as error:
            self.status.config(text=str(error))
            messagebox.showerror("Không tải được bảng điểm", str(error), parent=self)

    def _sync_section_in_lists(self, section_summary):
        if not isinstance(section_summary, dict):
            return
        ma_hp = section_summary.get("ma_hp")
        for collection in (self.all_sections, self.filtered_sections):
            for item in collection:
                if item.get("ma_hp") == ma_hp:
                    item["trang_thai_diem"] = section_summary.get("trang_thai_diem", item.get("trang_thai_diem"))
                    item["khoa_diem"] = section_summary.get("khoa_diem", item.get("khoa_diem"))

        labels = [self._section_label(sec) for sec in self.filtered_sections]
        self.section_combo.configure(values=labels)
        for idx, sec in enumerate(self.filtered_sections):
            if sec.get("ma_hp") == ma_hp:
                self.section_var.set(labels[idx])
                break

    def _is_locked(self):
        return bool(self.current_section and self.current_section.get("khoa_diem"))

    def _weights_tuple(self):
        if not self.current_section:
            return (0.1, 0.3, 0.6)
        return (
            self.current_section.get("trong_so_cc", 0.1),
            self.current_section.get("trong_so_gk", 0.3),
            self.current_section.get("trong_so_ck", 0.6),
        )

    def _update_section_header(self):
        sec = self.current_section
        if not sec:
            self.info_label_1.config(text="Chưa có lớp học phần nào được chọn.")
            self.info_label_2.config(text="")
            self.lock_badge.config(text="Chưa chọn lớp", bg="#E6E6E6", fg="#333333")
            for btn in (self.btn_save, self.btn_template, self.btn_import, self.btn_history, self.btn_email, self.btn_lock):
                btn.configure(state="disabled")
            return

        w_cc, w_gk, w_ck = normalize_weights(*self._weights_tuple())
        pct_cc = int(round(float(w_cc) * 100))
        pct_gk = int(round(float(w_gk) * 100))
        pct_ck = int(round(float(w_ck) * 100))

        gv_list = sec.get("giang_vien") or sec.get("giang_vien_phu_trach") or []
        gv_text = ", ".join(gv_list) if gv_list else "Chưa phân công"

        self.info_label_1.config(
            text=(
                f"{sec.get('ma_hp', '')}  |  {sec.get('ten_mon_hoc', '')} "
                f"({sec.get('so_tin_chi', '')} tín chỉ)  |  "
                f"Học kỳ: {sec.get('ten_hoc_ky') or sec.get('ma_hoc_ky', '')}  |  "
                f"Lớp: {sec.get('ma_lop') or 'Tự do'}"
            )
        )
        self.info_label_2.config(
            text=(
                f"Giảng viên: {gv_text}   |   "
                f"Trọng số: Chuyên cần {pct_cc}% - Giữa kỳ {pct_gk}% - Cuối kỳ {pct_ck}%   |   "
                f"Trạng thái: {sec.get('trang_thai_diem', '')}"
            )
        )

        locked = self._is_locked()
        if locked:
            self.lock_badge.config(text="ĐÃ KHÓA ĐIỂM", bg="#FCE8E8", fg="#C0392B")
            self.btn_save.configure(state="disabled")
            self.btn_import.configure(state="disabled")
            self.btn_template.configure(state="normal")
            self.btn_history.configure(state="normal")
            self.btn_email.configure(state="normal")
            if self.role == "admin":
                self.btn_lock.configure(state="normal", text="Mở khóa điểm")
        else:
            self.lock_badge.config(text="ĐANG MỞ NHẬP ĐIỂM", bg="#E6F4EA", fg="#137333")
            self.btn_save.configure(state="normal")
            self.btn_import.configure(state="normal")
            self.btn_template.configure(state="normal")
            self.btn_history.configure(state="normal")
            self.btn_email.configure(state="normal")
            if self.role == "admin":
                self.btn_lock.configure(state="normal", text="Khóa điểm")

    def render_table(self):
        self.tree.delete(*self.tree.get_children())
        kw = self.student_search_var.get().strip().lower()
        locked = self._is_locked()

        graded = 0
        passed = 0
        shown = 0

        for idx, row in enumerate(self.rows, start=1):
            diem_tk = row.get("diem_tk")
            if diem_tk is not None:
                graded += 1
                if float(diem_tk) >= 4.0:
                    passed += 1

            searchable = f"{row.get('ma_sv', '')} {row.get('ho_ten', '')} {row.get('ma_lop', '')}".lower()
            if kw and kw not in searchable:
                continue

            shown += 1
            ma_sv = row.get("ma_sv", "")
            ket_qua = ""
            if diem_tk is not None:
                ket_qua = "Đạt" if float(diem_tk) >= 4.0 else "Không đạt"

            tags = []
            if ma_sv in self.dirty_ids:
                tags.append("dirty")
            elif locked:
                tags.append("locked_row")
            if row.get("diem_chu") == "F":
                tags.append("fail")

            self.tree.insert(
                "",
                "end",
                iid=ma_sv,
                values=(
                    idx,
                    ma_sv,
                    row.get("ho_ten", ""),
                    row.get("ma_lop", ""),
                    format_score(row.get("diem_cc")),
                    format_score(row.get("diem_gk")),
                    format_score(row.get("diem_ck")),
                    format_score(diem_tk),
                    row.get("diem_chu", "") or "",
                    ket_qua,
                    row.get("ghi_chu", "") or "",
                ),
                tags=tuple(tags),
            )

        total = len(self.rows)
        dirty_txt = f"  |  Chưa lưu: {len(self.dirty_ids)} SV" if self.dirty_ids else ""
        if self.current_section:
            self.status.config(
                text=(
                    f"Lớp {self.current_section.get('ma_hp', '')}: hiển thị {shown}/{total} sinh viên  |  "
                    f"Đã đủ điểm: {graded}/{total}  |  Qua môn: {passed}/{graded}{dirty_txt}"
                )
            )

    def _find_row_by_ma_sv(self, ma_sv):
        for row in self.rows:
            if row.get("ma_sv") == ma_sv:
                return row
        return None

    def _recalculate_row(self, row):
        w_cc, w_gk, w_ck = self._weights_tuple()
        diem_tk, diem_chu = calculate_final_grade(
            row.get("diem_cc"),
            row.get("diem_gk"),
            row.get("diem_ck"),
            w_cc=w_cc,
            w_gk=w_gk,
            w_ck=w_ck,
        )
        row["diem_tk"] = diem_tk
        row["diem_chu"] = diem_chu
        row["qua_mon"] = (diem_tk >= 4.0) if diem_tk is not None else None

    def on_tree_edit_key(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        self._start_cell_edit(sel[0], "diem_cc")

    def on_tree_double_click(self, event):
        region = self.tree.identify("region", event.x, event.y)
        if region != "cell":
            return
        item_id = self.tree.identify_row(event.y)
        col_ref = self.tree.identify_column(event.x)
        if not item_id or not col_ref:
            return
        col_index = int(col_ref.lstrip("#")) - 1
        col_key = self.tree["columns"][col_index]
        if col_key not in EDITABLE_COLUMNS:
            return
        self._start_cell_edit(item_id, col_key)

    def _start_cell_edit(self, item_id, col_key):
        if not self.current_section:
            return
        if self._is_locked():
            messagebox.showwarning(
                "Lớp học phần đã khóa điểm",
                "Bảng điểm của lớp này đã bị khóa. Chỉ quản trị viên mới có thể mở khóa để chỉnh sửa.",
                parent=self,
            )
            return

        self._destroy_editor(commit=True)

        bbox = self.tree.bbox(item_id, col_key)
        if not bbox:
            return
        x, y, width, height = bbox

        row = self._find_row_by_ma_sv(item_id)
        if row is None:
            return

        if col_key == "ghi_chu":
            initial_text = str(row.get("ghi_chu") or "")
        else:
            initial_text = format_score(row.get(col_key))

        entry = tk.Entry(
            self.tree,
            font=("Segoe UI", 10),
            bg="#FFFDF0",
            fg="#111111",
            relief="solid",
            bd=1,
            justify="left" if col_key == "ghi_chu" else "center",
        )
        entry.place(x=x, y=y, width=width, height=height)
        entry.insert(0, initial_text)
        entry.select_range(0, "end")
        entry.focus_set()

        self._editor_entry = entry
        self._editor_meta = (item_id, col_key)

        entry.bind("<Return>", lambda _e: self._on_editor_commit(move_next_row=True))
        entry.bind("<Tab>", lambda _e: self._on_editor_tab())
        entry.bind("<Escape>", lambda _e: self._destroy_editor(commit=False))
        entry.bind("<FocusOut>", lambda _e: self._destroy_editor(commit=True))

    def _on_editor_tab(self):
        meta = self._editor_meta
        if not self._destroy_editor(commit=True) or not meta:
            return "break"
        item_id, col_key = meta
        col_idx = EDITABLE_COLUMNS.index(col_key)
        if col_idx + 1 < len(EDITABLE_COLUMNS):
            next_col = EDITABLE_COLUMNS[col_idx + 1]
            self.after(10, lambda: self._start_cell_edit(item_id, next_col))
        else:
            children = self.tree.get_children()
            if item_id in children:
                pos = children.index(item_id)
                if pos + 1 < len(children):
                    next_item = children[pos + 1]
                    self.tree.selection_set(next_item)
                    self.tree.see(next_item)
                    self.after(10, lambda: self._start_cell_edit(next_item, EDITABLE_COLUMNS[0]))
        return "break"

    def _on_editor_commit(self, move_next_row=False):
        meta = self._editor_meta
        if not self._destroy_editor(commit=True) or not meta:
            return
        if move_next_row:
            item_id, col_key = meta
            children = self.tree.get_children()
            if item_id in children:
                pos = children.index(item_id)
                if pos + 1 < len(children):
                    next_item = children[pos + 1]
                    self.tree.selection_set(next_item)
                    self.tree.see(next_item)
                    self.after(10, lambda: self._start_cell_edit(next_item, col_key))

    def _destroy_editor(self, commit=True):
        if self._committing_editor:
            return False
        if self._editor_entry is None or self._editor_meta is None:
            return True

        self._committing_editor = True
        entry = self._editor_entry
        item_id, col_key = self._editor_meta
        raw_val = entry.get()
        self._editor_entry = None
        self._editor_meta = None

        try:
            entry.destroy()
        except tk.TclError:
            pass

        ok = True
        if commit:
            row = self._find_row_by_ma_sv(item_id)
            if row is not None:
                if col_key == "ghi_chu":
                    new_note = raw_val.strip()
                    if new_note != (row.get("ghi_chu") or ""):
                        row["ghi_chu"] = new_note
                        self.dirty_ids.add(item_id)
                        self.render_table()
                else:
                    try:
                        parsed = parse_score(raw_val, SCORE_LABELS.get(col_key, "Điểm"))
                        old_val = row.get(col_key)
                        if parsed != old_val:
                            row[col_key] = parsed
                            self._recalculate_row(row)
                            self.dirty_ids.add(item_id)
                            self.render_table()
                    except ValueError as err:
                        ok = False
                        messagebox.showwarning("Điểm không hợp lệ", str(err), parent=self)

        self._committing_editor = False
        return ok

    def save_grades(self):
        if not self._destroy_editor(commit=True):
            return
        if not self.current_section:
            return
        if self._is_locked():
            messagebox.showwarning("Đã khóa điểm", "Lớp học phần đã khóa điểm, không thể lưu.", parent=self)
            return
        if not self.dirty_ids:
            messagebox.showinfo("Thông báo", "Chưa có thay đổi điểm nào cần lưu.", parent=self)
            return

        payload_rows = []
        for row in self.rows:
            if row.get("ma_sv") in self.dirty_ids:
                payload_rows.append(
                    {
                        "ma_sv": row["ma_sv"],
                        "diem_cc": row.get("diem_cc"),
                        "diem_gk": row.get("diem_gk"),
                        "diem_ck": row.get("diem_ck"),
                        "ghi_chu": row.get("ghi_chu", "") or "",
                    }
                )

        ma_hp = self.current_section["ma_hp"]
        body = {
            "ly_do": self.reason_var.get().strip(),
            "bang_diem": payload_rows,
        }

        try:
            resp = api.put(f"/lophocphan/{ma_hp}/diem/", body)
            if isinstance(resp, dict):
                self.current_section = resp.get("lop_hoc_phan") or self.current_section
                if isinstance(resp.get("bang_diem"), list):
                    self.rows = [dict(r) for r in resp["bang_diem"] if isinstance(r, dict)]
            self.dirty_ids.clear()
            self.reason_var.set("")
            self._sync_section_in_lists(self.current_section)
            self._update_section_header()
            self.render_table()
            detail = resp.get("detail") if isinstance(resp, dict) else "Đã lưu bảng điểm thành công."
            messagebox.showinfo("Thành công", detail, parent=self)
        except ApiError as error:
            messagebox.showerror("Không thể lưu bảng điểm", str(error), parent=self)

    def download_excel_template(self):
        if not self.current_section:
            return
        ma_hp = self.current_section.get("ma_hp", "lop_hoc_phan")
        file_path = filedialog.asksaveasfilename(
            parent=self,
            title="Lưu file mẫu Excel nhập điểm",
            defaultextension=".xlsx",
            initialfile=f"Mau_nhap_diem_{ma_hp}.xlsx",
            filetypes=[("Excel Workbook", "*.xlsx")],
        )
        if not file_path:
            return
        try:
            export_grade_template_excel(file_path, self.current_section, self.rows)
            messagebox.showinfo(
                "Đã tạo file mẫu",
                f"Đã xuất file mẫu nhập điểm cho lớp {ma_hp}:\n{file_path}",
                parent=self,
            )
        except Exception as error:
            messagebox.showerror("Lỗi xuất mẫu Excel", str(error), parent=self)

    def import_from_excel(self):
        if not self._destroy_editor(commit=True):
            return
        if not self.current_section:
            return
        if self._is_locked():
            messagebox.showwarning("Đã khóa điểm", "Lớp học phần đã khóa điểm, không thể nhập Excel.", parent=self)
            return

        file_path = filedialog.askopenfilename(
            parent=self,
            title="Chọn file Excel bảng điểm (.xlsx)",
            filetypes=[("Excel Workbook", "*.xlsx")],
        )
        if not file_path:
            return

        valid_ids = [r.get("ma_sv") for r in self.rows if r.get("ma_sv")]
        try:
            updates, errors = parse_grades_from_excel(file_path, valid_student_ids=valid_ids)
        except Exception as error:
            messagebox.showerror("Không đọc được file Excel", str(error), parent=self)
            return

        if errors:
            preview = "\n".join(errors[:12])
            if len(errors) > 12:
                preview += f"\n... và {len(errors) - 12} lỗi khác."
            messagebox.showerror(
                "Dữ liệu Excel chưa hợp lệ",
                f"Phát hiện {len(errors)} lỗi trong file Excel. Vui lòng kiểm tra lại:\n\n{preview}",
                parent=self,
            )
            return

        changed_count = 0
        for item in updates:
            row = self._find_row_by_ma_sv(item["ma_sv"])
            if row is None:
                continue
            row_changed = False
            for field in ("diem_cc", "diem_gk", "diem_ck", "ghi_chu"):
                if field in item and item[field] != row.get(field):
                    row[field] = item[field]
                    row_changed = True
            if row_changed:
                self._recalculate_row(row)
                self.dirty_ids.add(row["ma_sv"])
                changed_count += 1

        self.render_table()
        if changed_count == 0:
            messagebox.showinfo(
                "Thông báo",
                "File Excel hợp lệ nhưng không có điểm nào khác với dữ liệu hiện tại.",
                parent=self,
            )
            return

        if not self.reason_var.get().strip():
            self.reason_var.set("Nhập điểm hàng loạt từ Excel")

        if messagebox.askyesno(
            "Đã nạp dữ liệu từ Excel",
            f"Đã đọc và tính điểm tạm thời cho {changed_count} sinh viên từ file Excel.\n"
            "Bạn có muốn lưu ngay bảng điểm này lên máy chủ không?\n\n"
            "(Chọn 'No' để xem lại trên bảng trước khi bấm 'Lưu bảng điểm')",
            parent=self,
        ):
            self.save_grades()

    def toggle_lock_grades(self):
        if not self._destroy_editor(commit=True):
            return
        if not self.current_section:
            return
        if self.role != "admin":
            messagebox.showwarning(
                "Không có quyền",
                "Chỉ quản trị viên (Admin) mới có quyền khóa hoặc mở khóa điểm.",
                parent=self,
            )
            return

        ma_hp = self.current_section["ma_hp"]
        will_lock = not self._is_locked()

        if will_lock and self.dirty_ids:
            messagebox.showwarning(
                "Cần lưu điểm trước",
                "Bạn đang có điểm sửa chưa lưu. Hãy lưu hoặc tải lại bảng điểm trước khi khóa.",
                parent=self,
            )
            return

        action_txt = "khóa điểm" if will_lock else "mở khóa điểm"
        if not messagebox.askyesno(
            "Xác nhận",
            f"Bạn có chắc muốn {action_txt} cho lớp học phần {ma_hp} không?",
            parent=self,
        ):
            return

        try:
            resp = api.post(f"/lophocphan/{ma_hp}/khoa-diem/", {"khoa_diem": will_lock})
            if isinstance(resp, dict):
                self.current_section["khoa_diem"] = resp.get("khoa_diem", will_lock)
                self.current_section["trang_thai_diem"] = resp.get(
                    "trang_thai_diem", self.current_section.get("trang_thai_diem")
                )
            self._sync_section_in_lists(self.current_section)
            self._update_section_header()
            self.render_table()
            detail = resp.get("detail") if isinstance(resp, dict) else f"Đã {action_txt} lớp {ma_hp}."
            messagebox.showinfo("Thành công", detail, parent=self)
        except ApiError as error:
            messagebox.showerror("Không thể thực hiện", str(error), parent=self)

    def send_grade_emails(self):
        if not self._destroy_editor(commit=True):
            return
        if not self.current_section:
            return
        if self.dirty_ids:
            messagebox.showwarning(
                "Cần lưu điểm trước",
                "Bạn đang có điểm sửa chưa lưu. Hãy bấm 'Lưu bảng điểm' trước khi gửi email báo điểm.",
                parent=self,
            )
            return
        ma_hp = self.current_section.get("ma_hp", "")
        ten_mon = self.current_section.get("ten_mon_hoc", "")
        sel = self.tree.selection()
        selected_sv = self._find_row_by_ma_sv(sel[0]) if sel else None
        prompt_and_send_grade_emails(
            self,
            ma_hp=ma_hp,
            section_name=ten_mon,
            selected_student=selected_sv,
        )

    def open_history_dialog(self):
        if not self.current_section:
            return
        sel = self.tree.selection()
        selected_sv = sel[0] if sel else None
        GradeHistoryDialog(self, self.current_section["ma_hp"], ma_sv=selected_sv)
