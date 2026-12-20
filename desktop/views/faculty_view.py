
import tkinter as tk
from tkinter import ttk, messagebox

from api_client import api, ApiError


class FacultyView(tk.Frame):

    def __init__(self, master):
        super().__init__(master, bg="#F2F2F2")

        self.faculties = []
        self.selected_id = None
        self.mode = None

        # Vùng cuộn cho toàn bộ nội dung trang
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
        self.canvas.configure(
            yscrollcommand=self.page_scrollbar.set
        )

        self.page_scrollbar.pack(side="right", fill="y")
        self.canvas.pack(side="top", fill="both", expand=True)

        self.page = tk.Frame(self.canvas, bg="#F2F2F2")
        self.page_window = self.canvas.create_window(
            (0, 0),
            window=self.page,
            anchor="nw"
        )

        self.page.bind("<Configure>", self.update_scroll_region)
        self.canvas.bind("<Configure>", self.resize_page)
        self.canvas.bind("<Enter>", self.bind_mousewheel)
        self.canvas.bind("<Leave>", self.unbind_mousewheel)

        # Thanh trạng thái nằm cố định bên dưới, không cuộn theo trang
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

    def update_scroll_region(self, event=None):
        self.canvas.configure(
            scrollregion=self.canvas.bbox("all")
        )

    def resize_page(self, event):
        self.canvas.itemconfigure(
            self.page_window,
            width=event.width
        )

    def bind_mousewheel(self, event=None):
        self.bind_all("<MouseWheel>", self.on_mousewheel)

    def unbind_mousewheel(self, event=None):
        self.unbind_all("<MouseWheel>")

    def on_mousewheel(self, event):
        if self.canvas.winfo_exists():
            self.canvas.yview_scroll(
                int(-1 * (event.delta / 120)),
                "units"
            )

    def create_widgets(self):

        # Thanh chức năng
        self.toolbar = tk.Frame(self.page, bg="#F2F2F2")
        self.toolbar.pack(fill="x", padx=14, pady=10)

        for text, command in [
            ("Thêm mới", self.add_faculty),
            ("Sửa", self.edit_faculty),
            ("Xóa", self.delete_faculty),
            ("Xem", self.view_faculty)
        ]:
            ttk.Button(
                self.toolbar,
                text=text,
                command=command
            ).pack(side="left", padx=(0, 7), ipadx=12, ipady=3)

        # Khung tìm kiếm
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
            self.search_card,
            text="Từ khóa:",
            bg="#F2F2F2"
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
            "<Return>",
            lambda event: self.search_faculties()
        )

        ttk.Button(
            self.search_card,
            text="Tìm kiếm",
            command=self.search_faculties
        ).pack(side="left", padx=4)

        ttk.Button(
            self.search_card,
            text="Bỏ lọc",
            command=self.reset_search
        ).pack(side="left", padx=4)

        # Bảng danh sách khoa
        self.table_card = tk.LabelFrame(
            self.page,
            text="Danh sách khoa",
            bg="white",
            font=("Segoe UI", 10, "bold"),
            padx=7,
            pady=7
        )
        self.table_card.pack(
            fill="both",
            expand=True,
            padx=14,
            pady=(0, 10)
        )

        table_frame = tk.Frame(self.table_card, bg="white")
        table_frame.pack(fill="both", expand=True)

        columns = (
            "stt",
            "ma_khoa",
            "ten_khoa"
        )

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
            height=13
        )

        headings = {
            "stt": "STT",
            "ma_khoa": "Mã khoa",
            "ten_khoa": "Tên khoa"
        }

        widths = {
            "stt": 55,
            "ma_khoa": 180,
            "ten_khoa": 350
        }

        for column in columns:
            self.tree.heading(
                column,
                text=headings[column]
            )

            self.tree.column(
                column,
                width=widths[column],
                minwidth=60,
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

        self.tree.bind(
            "<<TreeviewSelect>>",
            self.on_select
        )

        # Khung thông tin khoa
        self.form = tk.LabelFrame(
            self.page,
            text="Thông tin khoa",
            bg="#F2F2F2",
            fg="#344B70",
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=8
        )

        fields = tk.Frame(self.form, bg="#F2F2F2")
        fields.pack(fill="x")

        self.entries = {}

        for row, (key, label) in enumerate([
            ("ma_khoa", "Mã khoa"),
            ("ten_khoa", "Tên khoa")
        ]):

            field = tk.Frame(fields, bg="#F2F2F2")
            field.grid(
                row=row,
                column=0,
                sticky="ew",
                padx=8,
                pady=8
            )

            field.grid_columnconfigure(1, weight=1)

            tk.Label(
                field,
                text=label + ":",
                bg="#F2F2F2",
                font=("Segoe UI", 9),
                width=12,
                anchor="w"
            ).grid(row=0, column=0, padx=(0, 8))

            entry = tk.Entry(
                field,
                font=("Segoe UI", 10),
                bg="white",
                fg="black",
                relief="solid",
                bd=1,
                width=45
            )

            entry.grid(
                row=0,
                column=1,
                sticky="ew",
                ipady=3
            )

            self.entries[key] = entry

        fields.grid_columnconfigure(0, weight=1)

        # Nút lưu và hủy
        self.form_buttons = tk.Frame(
            self.form,
            bg="#F2F2F2"
        )
        self.form_buttons.pack(fill="x", pady=(8, 0))

        self.save_button = ttk.Button(
            self.form_buttons,
            text="Lưu",
            command=self.save_faculty
        )
        self.save_button.pack(side="right", padx=5, ipadx=15)

        self.close_button = ttk.Button(
            self.form_buttons,
            text="Hủy",
            command=self.hide_form
        )
        self.close_button.pack(side="right", padx=5, ipadx=15)

        self.form.pack_forget()


    # Tải dữ liệu từ API
    def load_faculties(self):

        try:
            response = api.get_all("/khoa/")

            if isinstance(response, dict):
                response = response.get(
                    "results",
                    response.get("data", [])
                )

            self.faculties = (
                response if isinstance(response, list) else []
            )

            self.display_faculties(self.faculties)

            self.status.config(
                text=f"Danh mục: Khoa    |    Tổng {len(self.faculties)} khoa    |    API: Đã kết nối"
            )

        except ApiError as error:

            self.status.config(text="API: Chưa kết nối")

            messagebox.showerror(
                "Lỗi tải dữ liệu",
                str(error)
            )

    # Hiển thị danh sách
    def display_faculties(self, records):

        self.tree.delete(*self.tree.get_children())

        for index, item in enumerate(records, start=1):

            code = str(
                item.get("ma_khoa", "")
            ).strip()

            if not code:
                continue

            self.tree.insert(
                "",
                "end",
                iid=code,
                values=(
                    index,
                    code,
                    item.get("ten_khoa", "")
                )
            )

    # Tìm kiếm
    def search_faculties(self):

        keyword = self.search_entry.get().strip().lower()

        filtered = [
            item for item in self.faculties
            if keyword in str(
                item.get("ma_khoa", "")
            ).lower()
            or keyword in str(
                item.get("ten_khoa", "")
            ).lower()
        ]

        self.display_faculties(filtered)

    # Bỏ lọc
    def reset_search(self):

        self.search_entry.delete(0, "end")

        self.display_faculties(
            self.faculties
        )

    # Lấy khoa đang chọn
    def on_select(self, event=None):

        selected = self.tree.selection()

        self.selected_id = (
            selected[0] if selected else None
        )

    def get_selected_faculty(self):

        selected = self.tree.selection()

        if not selected:

            messagebox.showwarning(
                "Thông báo",
                "Vui lòng chọn một khoa trong danh sách."
            )

            return None

        code = selected[0]

        for item in self.faculties:

            if str(item.get("ma_khoa", "")) == code:
                return item

        return None

    # Mở form
    def show_form(self, mode, item=None):

        self.mode = mode

        self.form.pack(
            fill="x",
            padx=14,
            pady=(0, 10),
            after=self.table_card
        )
        self.page.update_idletasks()
        self.update_scroll_region()

        if item is None:

            item = {
                "ma_khoa": "",
                "ten_khoa": ""
            }

        for key, entry in self.entries.items():

            entry.configure(state="normal")

            entry.delete(0, "end")

            entry.insert(
                0,
                str(item.get(key, ""))
            )

            if mode in ("edit", "view"):
                if key == "ma_khoa":
                    entry.configure(state="disabled")

            if mode == "view":
                entry.configure(state="disabled")

        if mode == "view":

            self.save_button.pack_forget()

            self.close_button.configure(
                text="Đóng"
            )

        else:

            self.save_button.pack(
                side="right",
                padx=5,
                ipadx=15
            )

            self.save_button.configure(
                text="Lưu",
                state="normal"
            )

            self.close_button.configure(
                text="Hủy"
            )

    # Thêm khoa
    def add_faculty(self):

        self.selected_id = None

        self.tree.selection_remove(
            self.tree.selection()
        )

        self.show_form("add")

    # Sửa khoa
    def edit_faculty(self):

        item = self.get_selected_faculty()

        if item is None:
            return

        self.selected_id = str(
            item["ma_khoa"]
        )

        self.show_form("edit", item)

    # Xem khoa
    def view_faculty(self):

        item = self.get_selected_faculty()

        if item is None:
            return

        self.selected_id = str(
            item["ma_khoa"]
        )

        self.show_form("view", item)

    # Lưu khoa
    def save_faculty(self):

        data = {
            key: entry.get().strip()
            for key, entry in self.entries.items()
        }

        if not data["ma_khoa"] or not data["ten_khoa"]:

            messagebox.showwarning(
                "Thông báo",
                "Vui lòng nhập đầy đủ mã khoa và tên khoa."
            )

            return

        try:

            if self.mode == "add":

                api.post(
                    "/khoa/",
                    data
                )

                messagebox.showinfo(
                    "Thông báo",
                    "Thêm khoa thành công."
                )

            elif self.mode == "edit" and self.selected_id:

                api.put(
                    f"/khoa/{self.selected_id}/",
                    data
                )

                messagebox.showinfo(
                    "Thông báo",
                    "Cập nhật khoa thành công."
                )

            self.hide_form()
            self.load_faculties()

        except ApiError as error:

            messagebox.showerror(
                "Lỗi lưu khoa",
                str(error)
            )

    # Xóa khoa
    def delete_faculty(self):

        item = self.get_selected_faculty()

        if item is None:
            return

        confirm = messagebox.askyesno(
            "Xác nhận xóa",
            f"Bạn có chắc chắn muốn xóa khoa {item['ma_khoa']} không?"
        )

        if not confirm:
            return

        try:

            api.delete(
                f"/khoa/{item['ma_khoa']}/"
            )

            messagebox.showinfo(
                "Thông báo",
                "Xóa khoa thành công."
            )

            self.hide_form()
            self.load_faculties()

        except ApiError as error:

            messagebox.showerror(
                "Lỗi xóa khoa",
                str(error)
            )

    # Đóng form
    def hide_form(self):

        self.form.pack_forget()
        self.page.update_idletasks()
        self.update_scroll_region()

        self.mode = None
        self.selected_id = None

        self.save_button.pack(
            side="right",
            padx=5,
            ipadx=15
        )

        self.close_button.configure(
            text="Hủy"
        )

        for entry in self.entries.values():

            entry.configure(state="normal")
            entry.delete(0, "end")

        self.tree.selection_remove(
            self.tree.selection()
        )
