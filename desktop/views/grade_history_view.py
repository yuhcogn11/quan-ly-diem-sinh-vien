from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

from api_client import api, ApiError
from grade_utils import format_score


def _format_timestamp(raw_iso):
    if not raw_iso:
        return ""
    try:
        dt = datetime.fromisoformat(str(raw_iso).replace("Z", "+00:00"))
        return dt.astimezone().strftime("%d/%m/%Y %H:%M:%S")
    except ValueError:
        return str(raw_iso)[:19].replace("T", " ")


def _format_change(old_val, new_val, is_letter=False):
    if is_letter:
        old_txt = (old_val or "").strip() or "-"
        new_txt = (new_val or "").strip() or "-"
    else:
        old_txt = format_score(old_val) or "-"
        new_txt = format_score(new_val) or "-"
    if old_txt == new_txt:
        return new_txt
    return f"{old_txt} → {new_txt}"


class GradeHistoryView(tk.Frame):
    """Màn hình xem lịch sử nhập và chỉnh sửa điểm của các lớp học phần."""

    BG = "#F2F2F2"

    def __init__(self, master, initial_ma_hp=None, initial_ma_sv=None, lock_section=False):
        super().__init__(master, bg=self.BG)
        self.initial_ma_hp = initial_ma_hp or ""
        self.initial_ma_sv = initial_ma_sv or ""
        self.lock_section = lock_section
        self.sections = []
        self.all_records = []

        self.build_ui()
        self.load_sections()
        self.load_history()

    def build_ui(self):
        header = tk.Frame(self, bg=self.BG)
        header.pack(fill="x", padx=14, pady=(10, 6))

        tk.Label(
            header,
            text="LỊCH SỬ NHẬP VÀ CHỈNH SỬA ĐIỂM",
            font=("Segoe UI", 14, "bold"),
            fg="#26364A",
            bg=self.BG,
        ).pack(side="left")

        ttk.Button(header, text="Làm mới", command=self.load_history).pack(
            side="right", ipadx=10, ipady=3
        )

        filter_card = tk.LabelFrame(
            self,
            text="Bộ lọc lịch sử sửa điểm",
            bg=self.BG,
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8,
        )
        filter_card.pack(fill="x", padx=14, pady=(0, 10))

        tk.Label(filter_card, text="Lớp học phần:", bg=self.BG, font=("Segoe UI", 9)).pack(
            side="left", padx=(0, 6)
        )
        self.section_var = tk.StringVar(value="Tất cả lớp học phần")
        self.section_combo = ttk.Combobox(
            filter_card,
            textvariable=self.section_var,
            state="disabled" if self.lock_section else "readonly",
            width=36,
            font=("Segoe UI", 9),
        )
        self.section_combo.pack(side="left", padx=(0, 12))
        self.section_combo.bind("<<ComboboxSelected>>", lambda _e: self.load_history())

        tk.Label(filter_card, text="Mã SV / Từ khóa:", bg=self.BG, font=("Segoe UI", 9)).pack(
            side="left", padx=(0, 6)
        )
        self.keyword_var = tk.StringVar(value=self.initial_ma_sv)
        self.keyword_entry = tk.Entry(
            filter_card,
            textvariable=self.keyword_var,
            width=24,
            font=("Segoe UI", 10),
            bg="white",
            fg="black",
            relief="solid",
            bd=1,
        )
        self.keyword_entry.pack(side="left", padx=(0, 10), ipady=3)
        self.keyword_entry.bind("<Return>", lambda _e: self.apply_filter())

        ttk.Button(filter_card, text="Lọc", command=self.apply_filter).pack(side="left", padx=4)
        ttk.Button(filter_card, text="Bỏ lọc", command=self.reset_filter).pack(side="left", padx=4)

        table_card = tk.LabelFrame(
            self,
            text="Nhật ký thay đổi điểm",
            bg="white",
            font=("Segoe UI", 10, "bold"),
            padx=7,
            pady=7,
        )
        table_card.pack(fill="both", expand=True, padx=14, pady=(0, 8))

        columns = (
            "stt",
            "thoi_gian",
            "ma_hp",
            "ma_sv",
            "ho_ten_sv",
            "nguoi_sua",
            "diem_cc",
            "diem_gk",
            "diem_ck",
            "diem_tk",
            "diem_chu",
            "ly_do",
        )
        self.tree = ttk.Treeview(
            table_card, columns=columns, show="headings", selectmode="browse", height=16
        )

        col_specs = [
            ("stt", "STT", 48, "center"),
            ("thoi_gian", "Thời gian", 138, "center"),
            ("ma_hp", "Mã HP", 95, "center"),
            ("ma_sv", "Mã SV", 82, "center"),
            ("ho_ten_sv", "Họ tên sinh viên", 160, "w"),
            ("nguoi_sua", "Người sửa", 95, "center"),
            ("diem_cc", "CC (cũ → mới)", 100, "center"),
            ("diem_gk", "GK (cũ → mới)", 100, "center"),
            ("diem_ck", "CK (cũ → mới)", 100, "center"),
            ("diem_tk", "TK (cũ → mới)", 105, "center"),
            ("diem_chu", "Chữ", 75, "center"),
            ("ly_do", "Lý do chỉnh sửa", 210, "w"),
        ]
        for key, title, width, anchor in col_specs:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, minwidth=45, anchor=anchor, stretch=(key == "ly_do"))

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

    def _selected_ma_hp(self):
        if self.lock_section and self.initial_ma_hp:
            return self.initial_ma_hp
        val = self.section_var.get().strip()
        if not val or val == "Tất cả lớp học phần":
            return ""
        return val.split(" - ", 1)[0].strip()

    def load_sections(self):
        if self.lock_section and self.initial_ma_hp:
            self.section_combo.configure(values=[self.initial_ma_hp])
            self.section_var.set(self.initial_ma_hp)
            return

        try:
            self.sections = api.get_all("/lophocphan/")
        except ApiError:
            self.sections = []

        options = ["Tất cả lớp học phần"]
        selected_label = options[0]
        for sec in self.sections:
            if not isinstance(sec, dict):
                continue
            ma_hp = sec.get("ma_hp", "")
            ten_mon = sec.get("ten_mon_hoc") or sec.get("ma_mon_hoc", "")
            label = f"{ma_hp} - {ten_mon}" if ten_mon else ma_hp
            options.append(label)
            if self.initial_ma_hp and ma_hp.upper() == self.initial_ma_hp.upper():
                selected_label = label

        self.section_combo.configure(values=options)
        self.section_var.set(selected_label)

    def load_history(self):
        ma_hp = self._selected_ma_hp()
        try:
            if ma_hp:
                resp = api.get(f"/lophocphan/{ma_hp}/lich-su-diem/")
                rows = resp.get("lich_su", []) if isinstance(resp, dict) else []
            else:
                resp = api.get("/lich-su-sua-diem/")
                rows = resp.get("lich_su", []) if isinstance(resp, dict) else []
            self.all_records = rows if isinstance(rows, list) else []
            self.apply_filter()
        except ApiError as error:
            self.status.config(text=str(error))
            messagebox.showerror("Không tải được lịch sử sửa điểm", str(error), parent=self)

    def apply_filter(self):
        kw = self.keyword_var.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        shown = 0
        for row in self.all_records:
            if not isinstance(row, dict):
                continue
            searchable = " ".join(
                str(row.get(k, "") or "")
                for k in ("ma_hp", "ten_mon_hoc", "ma_sv", "ho_ten_sv", "nguoi_sua_username", "ly_do")
            ).lower()
            if kw and kw not in searchable:
                continue
            shown += 1
            self.tree.insert(
                "",
                "end",
                values=(
                    shown,
                    _format_timestamp(row.get("thoi_gian")),
                    row.get("ma_hp", ""),
                    row.get("ma_sv", ""),
                    row.get("ho_ten_sv", ""),
                    row.get("nguoi_sua_username", ""),
                    _format_change(row.get("diem_cc_cu"), row.get("diem_cc_moi")),
                    _format_change(row.get("diem_gk_cu"), row.get("diem_gk_moi")),
                    _format_change(row.get("diem_ck_cu"), row.get("diem_ck_moi")),
                    _format_change(row.get("diem_tk_cu"), row.get("diem_tk_moi")),
                    _format_change(row.get("diem_chu_cu"), row.get("diem_chu_moi"), is_letter=True),
                    row.get("ly_do", ""),
                ),
            )
        self.status.config(
            text=f"Đang hiển thị {shown}/{len(self.all_records)} lượt cập nhật điểm."
        )

    def reset_filter(self):
        if not self.lock_section:
            self.section_var.set("Tất cả lớp học phần")
        self.keyword_var.set("")
        self.load_history()


class GradeHistoryDialog(tk.Toplevel):
    """Cửa sổ bật lên xem nhanh lịch sử sửa điểm ngay từ màn hình Nhập điểm."""

    def __init__(self, master, ma_hp, ma_sv=None):
        super().__init__(master)
        self.title(f"Lịch sử sửa điểm - {ma_hp}")
        self.geometry("1080x560")
        self.minsize(860, 440)
        self.configure(bg="#F2F2F2")
        self.transient(master.winfo_toplevel())

        view = GradeHistoryView(
            self,
            initial_ma_hp=ma_hp,
            initial_ma_sv=ma_sv or "",
            lock_section=True,
        )
        view.pack(fill="both", expand=True)
