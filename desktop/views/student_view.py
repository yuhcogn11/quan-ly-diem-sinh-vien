import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from api_client import api, ApiError


class StudentView(tk.Frame):

    def __init__(self, master):
        super().__init__(master, bg="#F2F2F2")
        self.students = []
        self.selected_id = None
        self.form_mode = None
        self.create_widgets()
        self.load_students()

    def create_widgets(self):
        self.configure(bg="#F2F2F2")

        self.page_container = tk.Frame(self, bg="#F2F2F2")
        self.page_container.pack(fill="both", expand=True)

        self.page_canvas = tk.Canvas(
            self.page_container,
            bg="#F2F2F2",
            highlightthickness=0
        )
        self.page_scrollbar = ttk.Scrollbar(
            self.page_container,
            orient="vertical",
            command=self.page_canvas.yview
        )
        self.page_canvas.configure(yscrollcommand=self.page_scrollbar.set)

        self.page_scrollbar.pack(side="right", fill="y")
        self.page_canvas.pack(side="left", fill="both", expand=True)

        self.content_frame = tk.Frame(self.page_canvas, bg="#F2F2F2")
        self.canvas_window = self.page_canvas.create_window(
            (0, 0),
            window=self.content_frame,
            anchor="nw"
        )

        self.content_frame.bind(
            "<Configure>",
            lambda event: self.page_canvas.configure(
                scrollregion=self.page_canvas.bbox("all")
            )
        )
        self.page_canvas.bind(
            "<Configure>",
            lambda event: self.page_canvas.itemconfigure(
                self.canvas_window,
                width=event.width
            )
        )
        self.page_canvas.bind_all("<MouseWheel>", self.on_mousewheel)

        self.toolbar = tk.Frame(self.content_frame, bg="#F2F2F2")
        self.toolbar.pack(fill="x", padx=14, pady=(10, 8))

        for text, command in [
            ("Thêm mới", self.start_add),
            ("Sửa", self.start_edit),
            ("Xóa", self.start_delete),
            ("Xem", self.start_view)
        ]:
            ttk.Button(
                self.toolbar,
                text=text,
                command=command
            ).pack(side="left", padx=(0, 7), ipadx=12, ipady=3)

        self.search_card = tk.LabelFrame(
            self.content_frame,
            text="Tìm kiếm - Lọc",
            bg="#F2F2F2",
            fg="#333333",
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8
        )
        self.search_card.pack(fill="x", padx=14, pady=(0, 10))

        tk.Label(
            self.search_card,
            text="Từ khóa:",
            bg="#F2F2F2",
            font=("Segoe UI", 9)
        ).pack(side="left", padx=(0, 7))

        self.search_entry = tk.Entry(
            self.search_card,
            font=("Segoe UI", 10),
            width=27,
            bg="white",
            fg="black",
            insertbackground="black",
            relief="solid",
            bd=1,
            highlightthickness=0
        )
        self.search_entry.pack(side="left", padx=(0, 14), ipady=3)
        self.search_entry.insert(0, "Mã, tên hoặc email")
        self.search_entry.bind("<FocusIn>", self.clear_search_placeholder)
        self.search_entry.bind("<Return>", lambda event: self.search_students())

        tk.Label(
            self.search_card,
            text="Lớp:",
            bg="#F2F2F2",
            font=("Segoe UI", 9)
        ).pack(side="left", padx=(0, 7))

        self.class_filter = ttk.Combobox(
            self.search_card,
            state="readonly",
            width=16,
            values=["Tất cả"]
        )
        self.class_filter.pack(side="left", padx=(0, 14), ipady=2)
        self.class_filter.set("Tất cả")
        self.class_filter.bind(
            "<<ComboboxSelected>>",
            lambda event: self.search_students()
        )

        ttk.Button(
            self.search_card,
            text="Tìm kiếm",
            command=self.search_students
        ).pack(side="left", padx=(0, 7), ipadx=12, ipady=2)

        ttk.Button(
            self.search_card,
            text="Bỏ lọc",
            command=self.reset_search
        ).pack(side="left", ipadx=12, ipady=2)

        self.table_card = tk.LabelFrame(
            self.content_frame,
            text="Danh sách sinh viên",
            bg="white",
            fg="#333333",
            font=("Segoe UI", 10, "bold"),
            padx=7,
            pady=7
        )
        self.table_card.pack(fill="x", padx=14, pady=(0, 10))

        table_frame = tk.Frame(self.table_card, bg="white")
        table_frame.pack(fill="both", expand=True)

        columns = (
            "stt",
            "ma_sv",
            "ho_ten",
            "ngay_sinh",
            "gioi_tinh",
            "ma_lop",
            "email"
        )

        style = ttk.Style(self)
        style.configure(
            "Student.Treeview",
            borderwidth=0,
            relief="flat",
            rowheight=25
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
            height=12,
            style="Student.Treeview"
        )

        headings = {
            "stt": "STT",
            "ma_sv": "Mã SV",
            "ho_ten": "Họ và tên",
            "ngay_sinh": "Ngày sinh",
            "gioi_tinh": "Giới tính",
            "ma_lop": "Lớp",
            "email": "Email"
        }

        widths = {
            "stt": 45,
            "ma_sv": 90,
            "ho_ten": 175,
            "ngay_sinh": 105,
            "gioi_tinh": 85,
            "ma_lop": 100,
            "email": 190
        }

        for column in columns:
            self.tree.heading(column, text=headings[column])
            self.tree.column(
                column,
                width=widths[column],
                minwidth=55,
                anchor="center",
                stretch=True
            )

        scrollbar_y = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )
        scrollbar_x = ttk.Scrollbar(
            table_frame,
            orient="horizontal",
            command=self.tree.xview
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
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        self.form_card = tk.LabelFrame(
            self.content_frame,
            text="Thông tin sinh viên",
            bg="#F2F2F2",
            fg="#344B70",
            font=("Segoe UI", 10, "bold"),
            padx=8,
            pady=7
        )

        fields = tk.Frame(self.form_card, bg="#F2F2F2")
        fields.pack(fill="x", expand=True)

        fields.grid_columnconfigure(0, weight=4, uniform="form_columns")
        fields.grid_columnconfigure(1, weight=4, uniform="form_columns")
        fields.grid_columnconfigure(2, weight=3, uniform="form_columns")

        self.entries = {}
        self.gender_var = tk.StringVar(value="Nam")

        def add_inline_entry(parent, key, label, row, column, width=18):
            field = tk.Frame(parent, bg="#F2F2F2")
            field.grid(
                row=row,
                column=column,
                sticky="ew",
                padx=7,
                pady=8
            )
            field.grid_columnconfigure(1, weight=1)

            tk.Label(
                field,
                text=label + ":",
                bg="#F2F2F2",
                font=("Segoe UI", 9),
                width=10,
                anchor="w"
            ).grid(row=0, column=0, sticky="w", padx=(0, 5))

            entry = tk.Entry(
                field,
                font=("Segoe UI", 9),
                width=width,
                bg="white",
                fg="black",
                disabledforeground="black",
                disabledbackground="white",
                insertbackground="black",
                relief="solid",
                bd=1,
                highlightthickness=0
            )
            entry.grid(row=0, column=1, sticky="ew", ipady=3)
            self.entries[key] = entry
            return entry

        left_column = tk.Frame(fields, bg="#F2F2F2")
        middle_column = tk.Frame(fields, bg="#F2F2F2")
        right_column = tk.Frame(fields, bg="#F2F2F2")

        left_column.grid(row=0, column=0, sticky="nsew")
        middle_column.grid(row=0, column=1, sticky="nsew")
        right_column.grid(row=0, column=2, sticky="nsew")

        add_inline_entry(left_column, "ma_sv", "Mã SV", 0, 0)
        add_inline_entry(left_column, "ho_ten", "Họ và tên", 1, 0)
        add_inline_entry(left_column, "ngay_sinh", "Ngày sinh", 2, 0)

        gender_row = tk.Frame(left_column, bg="#F2F2F2")
        gender_row.grid(row=3, column=0, sticky="w", padx=7, pady=8)

        tk.Label(
            gender_row,
            text="Giới tính:",
            bg="#F2F2F2",
            font=("Segoe UI", 9),
            width=10,
            anchor="w"
        ).pack(side="left", padx=(0, 5))

        for value in ("Nam", "Nữ", "Khác"):
            ttk.Radiobutton(
                gender_row,
                text=value,
                value=value,
                variable=self.gender_var
            ).pack(side="left", padx=(0, 7))

        add_inline_entry(middle_column, "ma_lop", "Lớp", 0, 0)
        add_inline_entry(middle_column, "email", "Email", 1, 0)

        validation_panel = tk.LabelFrame(
            right_column,
            text="Kiểm tra thông tin",
            bg="#FFF4F2",
            fg="#B33A32",
            font=("Segoe UI", 9, "bold"),
            padx=8,
            pady=6,
            highlightbackground="#E5A39D",
            highlightthickness=1
        )
        validation_panel.pack(fill="both", expand=True, padx=7, pady=7)
        validation_panel.configure(height=145)
        validation_panel.pack_propagate(False)

        self.validation_label = tk.Label(
            validation_panel,
            text=(
                "• Mã sinh viên không được trùng.\n\n"
                "• Ngày sinh nhập theo định dạng YYYY-MM-DD.\n\n"
                "• Email phải đúng định dạng."
            ),
            bg="#FFF4F2",
            fg="#9B3933",
            font=("Segoe UI", 8),
            justify="left",
            anchor="nw",
            wraplength=185
        )
        self.validation_label.pack(fill="both", expand=True)

        self.form_buttons = tk.Frame(self.form_card, bg="#F2F2F2")
        self.form_buttons.pack(fill="x", pady=(10, 0))

        self.form_action_button = ttk.Button(
            self.form_buttons,
            text="Lưu",
            command=self.save_student
        )
        self.form_action_button.pack(side="right", padx=5, ipadx=18)

        ttk.Button(
            self.form_buttons,
            text="Hủy",
            command=self.hide_form
        ).pack(side="right", padx=5, ipadx=18)

        self.form_card.pack_forget()

        self.status_bar = tk.Frame(self, bg="#E6E6E6")
        self.status_bar.pack(fill="x", side="bottom")

        self.status_label = tk.Label(
            self.status_bar,
            text="Đang tải dữ liệu...",
            bg="#E6E6E6",
            fg="#333333",
            font=("Segoe UI", 9),
            anchor="w"
        )
        self.status_label.pack(fill="x", padx=10, pady=4)

    def on_mousewheel(self, event):
        if self.winfo_exists():
            self.page_canvas.yview_scroll(
                int(-1 * (event.delta / 120)),
                "units"
            )

    def clear_search_placeholder(self, event=None):
        if self.search_entry.get() == "Mã, tên hoặc email":
            self.search_entry.delete(0, "end")

    def normalize_records(self, response):
        if isinstance(response, list):
            return response
        if isinstance(response, dict):
            if isinstance(response.get("results"), list):
                return response["results"]
            if isinstance(response.get("data"), list):
                return response["data"]
        return []

    def load_students(self):
        try:
            response = api.get_all("/sinhvien/")
            self.students = self.normalize_records(response)
            self.update_class_filter()
            self.display_students(self.students)
            self.status_label.config(
                text=(
                    f"Danh mục: Sinh viên    |    Tổng {len(self.students)} sinh viên"
                    "    |    API: Đã kết nối"
                )
            )
        except ApiError as error:
            self.status_label.config(text="API: Chưa kết nối")
            messagebox.showerror("Lỗi tải dữ liệu", str(error))

    def update_class_filter(self):
        classes = sorted({
            str(student.get("ma_lop", "")).strip()
            for student in self.students
            if str(student.get("ma_lop", "")).strip()
        })
        self.class_filter["values"] = ["Tất cả"] + classes
        if self.class_filter.get() not in self.class_filter["values"]:
            self.class_filter.set("Tất cả")

    def display_students(self, students):
        self.tree.delete(*self.tree.get_children())
        for index, student in enumerate(students, start=1):
            student_id = str(student.get("ma_sv", "")).strip()
            if not student_id:
                continue
            values = (
                index,
                student.get("ma_sv", ""),
                student.get("ho_ten", ""),
                student.get("ngay_sinh", ""),
                student.get("gioi_tinh", ""),
                student.get("ma_lop", ""),
                student.get("email", "")
            )
            self.tree.insert("", "end", iid=student_id, values=values)

    def search_students(self):
        keyword = self.search_entry.get().strip().lower()
        selected_class = self.class_filter.get()
        if keyword == "mã, tên hoặc email":
            keyword = ""

        filtered = [
            student for student in self.students
            if (
                keyword in str(student.get("ma_sv", "")).lower()
                or keyword in str(student.get("ho_ten", "")).lower()
                or keyword in str(student.get("email", "")).lower()
            )
            and (
                selected_class == "Tất cả"
                or str(student.get("ma_lop", "")) == selected_class
            )
        ]
        self.display_students(filtered)

    def reset_search(self):
        self.search_entry.delete(0, "end")
        self.class_filter.set("Tất cả")
        self.display_students(self.students)

    def get_form_data(self):
        data = {
            key: entry.get().strip()
            for key, entry in self.entries.items()
        }
        data["gioi_tinh"] = self.gender_var.get().strip()
        return data

    def fill_form(self, student):
        for key, entry in self.entries.items():
            entry.configure(state="normal")
            entry.delete(0, "end")
            entry.insert(0, str(student.get(key, "")))
        self.gender_var.set(str(student.get("gioi_tinh", "Nam")) or "Nam")

    def show_form(self, mode, student=None):
        self.form_mode = mode
        self.form_card.pack(
            fill="x",
            padx=14,
            pady=(0, 10),
            after=self.table_card
        )

        if student is None:
            student = {
                "ma_sv": "",
                "ho_ten": "",
                "ngay_sinh": "",
                "gioi_tinh": "Nam",
                "email": "",
                "ma_lop": ""
            }

        self.fill_form(student)

        for key, entry in self.entries.items():
            if mode in ("view", "delete"):
                entry.configure(state="disabled")
            elif mode == "edit" and key == "ma_sv":
                entry.configure(state="disabled")
            else:
                entry.configure(state="normal")

        if mode in ("view", "delete"):
            for child in self.form_card.winfo_children():
                if child is not self.form_buttons:
                    self.set_children_state(child, "disabled")
        else:
            for child in self.form_card.winfo_children():
                if child is not self.form_buttons:
                    self.set_children_state(child, "normal")
            if mode == "edit":
                self.entries["ma_sv"].configure(state="disabled")

        if mode == "add":
            self.form_card.configure(text="Thông tin sinh viên")
            self.form_action_button.configure(text="Lưu", command=self.save_student)
        elif mode == "edit":
            self.form_card.configure(text="Thông tin sinh viên")
            self.form_action_button.configure(text="Lưu", command=self.save_student)
        elif mode == "view":
            self.form_card.configure(text="Thông tin sinh viên")
            self.form_action_button.configure(text="Đóng", command=self.hide_form)
        elif mode == "delete":
            self.form_card.configure(text="Thông tin sinh viên")
            self.form_action_button.configure(
                text="Xác nhận xóa",
                command=self.confirm_delete_student
            )

        self.page_canvas.update_idletasks()
        self.page_canvas.configure(scrollregion=self.page_canvas.bbox("all"))
        self.page_canvas.yview_moveto(1.0)

    def set_children_state(self, widget, state):
        for child in widget.winfo_children():
            try:
                if isinstance(child, ttk.Radiobutton):
                    child.configure(state=state)
                elif isinstance(child, (tk.Entry, ttk.Entry, ttk.Combobox, ttk.Button)):
                    child.configure(state=state)
            except tk.TclError:
                pass
            self.set_children_state(child, state)

    def start_add(self):
        self.selected_id = None
        self.tree.selection_remove(self.tree.selection())
        self.show_form("add")

    def start_edit(self):
        student = self.get_selected_student()
        if student is None:
            return
        self.selected_id = str(student["ma_sv"])
        self.show_form("edit", student)

    def start_view(self):
        student = self.get_selected_student()
        if student is None:
            return
        self.selected_id = str(student["ma_sv"])
        self.show_form("view", student)

    def start_delete(self):
        student = self.get_selected_student()
        if student is None:
            return
        self.selected_id = str(student["ma_sv"])
        self.show_form("delete", student)

    def get_selected_student(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning(
                "Thông báo",
                "Vui lòng chọn một sinh viên trong danh sách."
            )
            return None
        student_id = selected[0]
        for student in self.students:
            if str(student.get("ma_sv", "")) == student_id:
                return student
        return None

    def on_tree_select(self, event=None):
        selected = self.tree.selection()
        if selected:
            self.selected_id = selected[0]

    def validate_data(self, data):
        if not all(data.values()):
            messagebox.showwarning(
                "Thông báo",
                "Vui lòng nhập đầy đủ thông tin."
            )
            return False

        if "@" not in data["email"] or "." not in data["email"].split("@")[-1]:
            messagebox.showwarning(
                "Thông báo",
                "Email không hợp lệ."
            )
            return False

        try:
            date.fromisoformat(data["ngay_sinh"])
        except ValueError:
            messagebox.showwarning(
                "Thông báo",
                "Ngày sinh phải có định dạng YYYY-MM-DD."
            )
            return False

        return True

    def save_student(self):
        data = self.get_form_data()
        if not self.validate_data(data):
            return

        if self.form_mode == "add":
            if any(
                str(student.get("ma_sv", "")) == data["ma_sv"]
                for student in self.students
            ):
                messagebox.showwarning(
                    "Thông báo",
                    "Mã sinh viên đã tồn tại."
                )
                return
            try:
                api.post("/sinhvien/", data)
                messagebox.showinfo("Thông báo", "Thêm sinh viên thành công.")
                self.hide_form()
                self.load_students()
            except ApiError as error:
                messagebox.showerror("Lỗi thêm sinh viên", str(error))

        elif self.form_mode == "edit":
            if not self.selected_id:
                return
            try:
                api.put(f"/sinhvien/{self.selected_id}/", data)
                messagebox.showinfo("Thông báo", "Cập nhật sinh viên thành công.")
                self.hide_form()
                self.load_students()
            except ApiError as error:
                messagebox.showerror("Lỗi cập nhật sinh viên", str(error))

    def confirm_delete_student(self):
        if not self.selected_id:
            return

        dialog = tk.Toplevel(self)
        dialog.title("Xác nhận xóa")
        dialog_width = 370
        dialog_height = 145
        dialog.resizable(False, False)

        parent_window = self.winfo_toplevel()
        dialog.transient(parent_window)
        parent_window.update_idletasks()

        parent_x = parent_window.winfo_rootx()
        parent_y = parent_window.winfo_rooty()
        parent_width = parent_window.winfo_width()
        parent_height = parent_window.winfo_height()

        dialog_x = parent_x + (parent_width - dialog_width) // 2
        dialog_y = parent_y + (parent_height - dialog_height) // 2

        dialog.geometry(
            f"{dialog_width}x{dialog_height}+{max(0, dialog_x)}+{max(0, dialog_y)}"
        )
        dialog.grab_set()

        result = {"confirmed": False}

        tk.Label(
            dialog,
            text=f"Bạn có chắc chắn muốn xóa sinh viên {self.selected_id} không?",
            font=("Segoe UI", 10),
            wraplength=330
        ).pack(pady=(24, 18))

        buttons = tk.Frame(dialog)
        buttons.pack()

        def confirm():
            result["confirmed"] = True
            dialog.destroy()

        def cancel():
            dialog.destroy()

        tk.Button(
            buttons,
            text="Có",
            width=10,
            command=confirm
        ).pack(side="left", padx=8)

        tk.Button(
            buttons,
            text="Không",
            width=10,
            command=cancel
        ).pack(side="left", padx=8)

        dialog.protocol("WM_DELETE_WINDOW", cancel)
        self.wait_window(dialog)

        if not result["confirmed"]:
            return

        try:
            api.delete(f"/sinhvien/{self.selected_id}/")
            messagebox.showinfo("Thông báo", "Xóa sinh viên thành công.")
            self.hide_form()
            self.load_students()
        except ApiError as error:
            messagebox.showerror("Lỗi xóa sinh viên", str(error))

    def hide_form(self):
        self.form_card.pack_forget()
        self.form_mode = None
        self.selected_id = None
        for entry in self.entries.values():
            entry.configure(state="normal")
            entry.delete(0, "end")
        self.gender_var.set("Nam")
        self.tree.selection_remove(self.tree.selection())

    def clear_form(self):
        self.hide_form()
