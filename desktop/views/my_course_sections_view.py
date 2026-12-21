import tkinter as tk
from tkinter import ttk, messagebox

from api_client import api, ApiError


class MyCourseSectionsView(tk.Frame):
    """Màn hình chỉ đọc các lớp học phần được phân công cho giảng viên đang đăng nhập."""

    def __init__(self, master, on_open_grade_entry=None):
        super().__init__(master, bg="#F3F6FC")
        self.on_open_grade_entry = on_open_grade_entry
        self.create_widgets()
        self.load_data()

    def create_widgets(self):
        header = tk.Frame(self, bg="#F3F6FC")
        header.pack(fill="x", padx=25, pady=(22, 12))

        tk.Label(
            header,
            text="LỚP HỌC PHẦN ĐƯỢC PHÂN CÔNG",
            font=("Segoe UI", 19, "bold"),
            fg="#26364A",
            bg="#F3F6FC",
        ).pack(side="left")

        tk.Button(
            header,
            text="Làm mới",
            font=("Segoe UI", 9, "bold"),
            bg="#1769AA",
            fg="white",
            relief="flat",
            cursor="hand2",
            command=self.load_data,
        ).pack(side="right", ipadx=12, ipady=5)

        if self.on_open_grade_entry is not None:
            tk.Button(
                header,
                text="Nhập điểm lớp đã chọn",
                font=("Segoe UI", 9, "bold"),
                bg="#137333",
                fg="white",
                relief="flat",
                cursor="hand2",
                command=self.open_selected_section_grades,
            ).pack(side="right", padx=(0, 8), ipadx=12, ipady=5)

        tk.Label(
            self,
            text="Danh sách chỉ hiển thị lớp học phần được gán cho tài khoản giảng viên hiện tại.",
            font=("Segoe UI", 10),
            fg="#68778B",
            bg="#F3F6FC",
        ).pack(anchor="w", padx=27, pady=(0, 12))

        table_frame = tk.Frame(self, bg="white")
        table_frame.pack(fill="both", expand=True, padx=25, pady=(0, 25))

        columns = ("ma_hp", "ma_mon_hoc", "ma_hoc_ky", "ma_lop", "trang_thai_diem", "khoa_diem")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)

        headings = {
            "ma_hp": ("Mã lớp học phần", 150),
            "ma_mon_hoc": ("Mã môn học", 130),
            "ma_hoc_ky": ("Mã học kỳ", 130),
            "ma_lop": ("Mã lớp", 120),
            "trang_thai_diem": ("Trạng thái điểm", 150),
            "khoa_diem": ("Khóa điểm", 100),
        }
        for key, (label, width) in headings.items():
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=90, anchor="center")

        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        x_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        if self.on_open_grade_entry is not None:
            self.tree.bind("<Double-1>", lambda _e: self.open_selected_section_grades())

    def open_selected_section_grades(self):
        if self.on_open_grade_entry is None:
            return
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Thông báo", "Vui lòng chọn một lớp học phần trong danh sách.")
            return
        values = self.tree.item(selected[0], "values")
        if values:
            self.on_open_grade_entry(values[0])

    def load_data(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        try:
            data = api.get_all("/lophocphan/")
            if isinstance(data, dict):
                data = data.get("results", [])
            if not isinstance(data, list):
                raise ApiError("Dữ liệu lớp học phần từ server không đúng định dạng.")

            for row in data:
                if not isinstance(row, dict):
                    continue
                locked = row.get("khoa_diem", False)
                values = (
                    row.get("ma_hp", ""),
                    row.get("ma_mon_hoc", ""),
                    row.get("ma_hoc_ky", ""),
                    row.get("ma_lop") or "",
                    row.get("trang_thai_diem", ""),
                    "Đã khóa" if locked else "Chưa khóa",
                )
                self.tree.insert("", "end", values=values)

            if not data:
                messagebox.showinfo(
                    "Thông báo",
                    "Tài khoản này hiện chưa được phân công lớp học phần nào."
                )
        except ApiError as error:
            messagebox.showerror("Không tải được dữ liệu", str(error))
