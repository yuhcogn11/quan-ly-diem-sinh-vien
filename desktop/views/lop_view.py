import tkinter as tk
from tkinter import ttk, messagebox

from api_client import api, ApiError


class ClassView(tk.Frame):

    def __init__(self, master):
        super().__init__(master, bg="#F2F2F2")

        self.classes = []
        self.faculties = []
        self.selected_id = None
        self.mode = None

        self.canvas = tk.Canvas(
            self,
            bg="#F2F2F2",
            highlightthickness=0,
            borderwidth=0
        )
        self.page_scrollbar = ttk.Scrollbar(
            self,
            orient="vertical",
            command=self.canvas.yview
        )
        self.canvas.configure(yscrollcommand=self.page_scrollbar.set)
        self.page_scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="top", fill="both", expand=True)

        self.page = tk.Frame(self.canvas, bg="#F2F2F2")
        self.page_window = self.canvas.create_window(
            (0, 0), window=self.page, anchor="nw"
        )
        self.page.bind("<Configure>", self.update_scroll_region)
        self.canvas.bind("<Configure>", self.resize_page)
        self.canvas.bind("<Enter>", self.bind_mousewheel)
        self.canvas.bind("<Leave>", self.unbind_mousewheel)

        self.status = tk.Label(
            self,
            text="Đang tải dữ liệu...",
            bg="#E6E6E6",
            fg="#333333",
            font=("Segoe UI", 9),
            anchor="w"
        )
        self.status.pack(fill="x", side="bottom")

        self.create_widgets()
        self.load_faculties()
        self.load_classes()

    def update_scroll_region(self, event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def resize_page(self, event):
        self.canvas.itemconfigure(self.page_window, width=event.width)

    def bind_mousewheel(self, event=None):
        self.bind_all("<MouseWheel>", self.on_mousewheel)

    def unbind_mousewheel(self, event=None):
        self.unbind_all("<MouseWheel>")

    def on_mousewheel(self, event):
        if self.canvas.winfo_exists():
            self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def create_widgets(self):
        self.toolbar = tk.Frame(self.page, bg="#F2F2F2")
        self.toolbar.pack(fill="x", padx=14, pady=10)

        for text, command in [
            ("Thêm mới", self.add_class),
            ("Sửa", self.edit_class),
            ("Xóa", self.delete_class),
            ("Xem", self.view_class)
        ]:
            ttk.Button(
                self.toolbar, text=text, command=command
            ).pack(side="left", padx=(0, 7), ipadx=12, ipady=3)

        self.search_card = tk.LabelFrame(
            self.page,
            text="Tìm kiếm - Lọc",
            bg="#F2F2F2",
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8
        )
        self.search_card.pack(fill="x", padx=14, pady=(0, 10))

        tk.Label(
            self.search_card, text="Từ khóa:", bg="#F2F2F2"
        ).pack(side="left", padx=(0, 7))

        self.search_entry = tk.Entry(
            self.search_card,
            width=27,
            font=("Segoe UI", 10),
            bg="white",
            fg="black",
            relief="solid",
            bd=1
        )
        self.search_entry.pack(side="left", padx=(0, 12), ipady=3)
        self.search_entry.bind(
            "<Return>", lambda event: self.search_classes()
        )

        ttk.Button(
            self.search_card,
            text="Tìm kiếm",
            command=self.search_classes
        ).pack(side="left", padx=4)

        ttk.Button(
            self.search_card,
            text="Bỏ lọc",
            command=self.reset_search
        ).pack(side="left", padx=4)

        self.table_card = tk.LabelFrame(
            self.page,
            text="Danh sách lớp",
            bg="white",
            font=("Segoe UI", 10, "bold"),
            padx=7,
            pady=7
        )
        self.table_card.pack(
            fill="both", expand=True, padx=14, pady=(0, 10)
        )

        table_frame = tk.Frame(self.table_card, bg="white")
        table_frame.pack(fill="both", expand=True)

        columns = ("stt", "ma_lop", "ten_lop", "ma_khoa")
        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
            height=13
        )

        headings = {
            "stt": "STT",
            "ma_lop": "Mã lớp",
            "ten_lop": "Tên lớp",
            "ma_khoa": "Mã khoa"
        }
        widths = {
            "stt": 55,
            "ma_lop": 160,
            "ten_lop": 350,
            "ma_khoa": 180
        }

        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(
                column,
                width=widths[column],
                minwidth=60,
                anchor="center",
                stretch=True
            )

        scrollbar_y = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.tree.yview
        )
        scrollbar_x = ttk.Scrollbar(
            table_frame, orient="horizontal", command=self.tree.xview
        )
        self.tree.configure(
            yscrollcommand=scrollbar_y.set,
            xscrollcommand=scrollbar_x.set
        )
        self.tree.grid(row=0, column=0, sticky="nsew")
        scrollbar_y.grid(row=0, column=1, sticky="ns")
        scrollbar_x.grid(row=1, column=0, sticky="ew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        self.form = tk.LabelFrame(
            self.page,
            text="Thông tin lớp",
            bg="#F2F2F2",
            fg="#344B70",
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8
        )

        fields = tk.Frame(self.form, bg="#F2F2F2")
        fields.pack(fill="x")
        fields.grid_columnconfigure(1, weight=1)

        self.entries = {}
        for row, (key, label) in enumerate([
            ("ma_lop", "Mã lớp"),
            ("ten_lop", "Tên lớp")
        ]):
            tk.Label(
                fields,
                text=label + ":",
                bg="#F2F2F2",
                font=("Segoe UI", 9),
                width=12,
                anchor="w"
            ).grid(row=row, column=0, padx=8, pady=8, sticky="w")

            entry = tk.Entry(
                fields,
                font=("Segoe UI", 10),
                bg="white",
                fg="black",
                relief="solid",
                bd=1,
                width=45
            )
            entry.grid(
                row=row, column=1, padx=8, pady=8,
                sticky="ew", ipady=3
            )
            self.entries[key] = entry

        tk.Label(
            fields,
            text="Khoa:",
            bg="#F2F2F2",
            font=("Segoe UI", 9),
            width=12,
            anchor="w"
        ).grid(row=2, column=0, padx=8, pady=8, sticky="w")

        self.faculty_combo = ttk.Combobox(
            fields,
            state="readonly",
            font=("Segoe UI", 10),
            width=42
        )
        self.faculty_combo.grid(
            row=2, column=1, padx=8, pady=8, sticky="w", ipady=2
        )

        self.form_buttons = tk.Frame(self.form, bg="#F2F2F2")
        self.form_buttons.pack(fill="x", pady=(8, 0))

        self.save_button = ttk.Button(
            self.form_buttons, text="Lưu", command=self.save_class
        )
        self.save_button.pack(side="right", padx=5, ipadx=15)

        self.close_button = ttk.Button(
            self.form_buttons, text="Hủy", command=self.hide_form
        )
        self.close_button.pack(side="right", padx=5, ipadx=15)

        self.form.pack_forget()

    def load_faculties(self):
        try:
            response = api.get_all("/khoa/")
            if isinstance(response, dict):
                response = response.get("results", response.get("data", []))
            self.faculties = response if isinstance(response, list) else []

            self.faculty_map = {
                f"{item.get('ma_khoa')} - {item.get('ten_khoa')}":
                item.get("ma_khoa")
                for item in self.faculties
            }
            self.faculty_combo["values"] = list(self.faculty_map.keys())

        except ApiError as error:
            messagebox.showerror(
                "Lỗi tải khoa",
                "Không tải được danh sách khoa.\n" + str(error)
            )

    def load_classes(self):
        try:
            response = api.get_all("/lop/")
            if isinstance(response, dict):
                response = response.get("results", response.get("data", []))
            self.classes = response if isinstance(response, list) else []
            self.display_classes(self.classes)
            self.status.config(
                text=f"Danh mục: Lớp    |    Tổng {len(self.classes)} lớp    |    API: Đã kết nối"
            )
        except ApiError as error:
            self.status.config(text="API: Chưa kết nối")
            messagebox.showerror("Lỗi tải dữ liệu", str(error))

    def display_classes(self, records):
        self.tree.delete(*self.tree.get_children())
        for index, item in enumerate(records, start=1):
            code = str(item.get("ma_lop", "")).strip()
            if not code:
                continue
            self.tree.insert(
                "", "end", iid=code,
                values=(
                    index,
                    code,
                    item.get("ten_lop", ""),
                    item.get("ma_khoa", "")
                )
            )

    def search_classes(self):
        keyword = self.search_entry.get().strip().lower()
        records = [
            item for item in self.classes
            if keyword in str(item.get("ma_lop", "")).lower()
            or keyword in str(item.get("ten_lop", "")).lower()
            or keyword in str(item.get("ma_khoa", "")).lower()
        ]
        self.display_classes(records)

    def reset_search(self):
        self.search_entry.delete(0, "end")
        self.display_classes(self.classes)

    def get_selected_class(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(
                "Thông báo", "Vui lòng chọn một lớp trong danh sách."
            )
            return None

        code = selected[0]
        return next(
            (item for item in self.classes
             if str(item.get("ma_lop", "")) == code),
            None
        )

    def on_select(self, event=None):
        selected = self.tree.selection()
        self.selected_id = selected[0] if selected else None

    def show_form(self, mode, item=None):
        self.mode = mode
        self.form.pack(
            fill="x", padx=14, pady=(0, 10), after=self.table_card
        )

        item = item or {"ma_lop": "", "ten_lop": "", "ma_khoa": ""}

        for key, entry in self.entries.items():
            entry.configure(state="normal")
            entry.delete(0, "end")
            entry.insert(0, str(item.get(key, "")))
            if mode in ("edit", "view") and key == "ma_lop":
                entry.configure(state="disabled")
            if mode == "view":
                entry.configure(state="disabled")

        selected_faculty = ""
        for label, code in self.faculty_map.items():
            if str(code) == str(item.get("ma_khoa", "")):
                selected_faculty = label
                break

        self.faculty_combo.configure(state="readonly")
        self.faculty_combo.set(selected_faculty)

        if mode == "view":
            self.faculty_combo.configure(state="disabled")
            self.save_button.pack_forget()
            self.close_button.configure(text="Đóng")
        else:
            self.faculty_combo.configure(state="readonly")
            self.save_button.pack(side="right", padx=5, ipadx=15)
            self.save_button.configure(text="Lưu", state="normal")
            self.close_button.configure(text="Hủy")

        self.page.update_idletasks()
        self.update_scroll_region()

    def add_class(self):
        self.selected_id = None
        self.tree.selection_remove(self.tree.selection())
        self.show_form("add")

    def edit_class(self):
        item = self.get_selected_class()
        if item:
            self.selected_id = str(item["ma_lop"])
            self.show_form("edit", item)

    def view_class(self):
        item = self.get_selected_class()
        if item:
            self.selected_id = str(item["ma_lop"])
            self.show_form("view", item)

    def save_class(self):
        faculty_label = self.faculty_combo.get()
        if faculty_label not in self.faculty_map:
            messagebox.showwarning("Thông báo", "Vui lòng chọn khoa.")
            return

        data = {
            "ma_lop": self.entries["ma_lop"].get().strip(),
            "ten_lop": self.entries["ten_lop"].get().strip(),
            "ma_khoa": self.faculty_map[faculty_label]
        }

        if not data["ma_lop"] or not data["ten_lop"]:
            messagebox.showwarning(
                "Thông báo", "Vui lòng nhập đầy đủ mã lớp và tên lớp."
            )
            return

        try:
            if self.mode == "add":
                api.post("/lop/", data)
                messagebox.showinfo("Thông báo", "Thêm lớp thành công.")
            elif self.mode == "edit" and self.selected_id:
                api.put(f"/lop/{self.selected_id}/", data)
                messagebox.showinfo("Thông báo", "Cập nhật lớp thành công.")

            self.hide_form()
            self.load_classes()

        except ApiError as error:
            messagebox.showerror("Lỗi lưu lớp", str(error))

    def delete_class(self):
        item = self.get_selected_class()
        if not item:
            return

        if not messagebox.askyesno(
            "Xác nhận xóa",
            f"Bạn có chắc chắn muốn xóa lớp {item.get('ma_lop')} không?"
        ):
            return

        try:
            api.delete(f"/lop/{item['ma_lop']}/")
            messagebox.showinfo("Thông báo", "Xóa lớp thành công.")
            self.hide_form()
            self.load_classes()
        except ApiError as error:
            messagebox.showerror("Lỗi xóa lớp", str(error))

    def hide_form(self):
        self.form.pack_forget()
        self.mode = None
        self.selected_id = None

        self.save_button.pack(side="right", padx=5, ipadx=15)
        self.close_button.configure(text="Hủy")

        for entry in self.entries.values():
            entry.configure(state="normal")
            entry.delete(0, "end")

        self.faculty_combo.configure(state="readonly")
        self.faculty_combo.set("")
        self.tree.selection_remove(self.tree.selection())

        self.page.update_idletasks()
        self.update_scroll_region()
