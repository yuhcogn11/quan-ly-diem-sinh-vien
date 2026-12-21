import tkinter as tk
from tkinter import ttk, messagebox
from api_client import api, ApiError


class AccountManagementView(tk.Frame):
    """Giao diện quản lý tài khoản, đồng bộ bố cục với CrudView."""

    BG = "#F2F2F2"
    BLUE = "#1769AA"

    def __init__(self, master):
        super().__init__(master, bg=self.BG)
        self.rows = []
        self.selected_id = None
        self.mode = None
        self.canvas = tk.Canvas(self, bg=self.BG, highlightthickness=0)
        self.page_scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.page_scroll.set)
        self.page_scroll.pack(side="right", fill="y")
        self.canvas.pack(side="top", fill="both", expand=True)
        self.page = tk.Frame(self.canvas, bg=self.BG)
        self.page_window = self.canvas.create_window((0, 0), window=self.page, anchor="nw")
        self.page.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.page_window, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.build_ui()
        self.load_data()

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def build_ui(self):
        # Thanh chức năng giống các màn hình CRUD khác
        toolbar = tk.Frame(self.page, bg=self.BG)
        toolbar.pack(fill="x", padx=14, pady=(0, 10))
        for text, command in (
            ("Thêm mới", self.add_account),
            ("Sửa", self.edit_account),
            ("Khóa tài khoản", self.lock_account),
            ("Mở khóa tài khoản", self.unlock_account),
            ("Xóa", self.delete_account),
            ("Làm mới", self.load_data),
        ):
            ttk.Button(toolbar, text=text, command=command).pack(
                side="left", padx=(0, 7), ipadx=10, ipady=3
            )

        # Khung tìm kiếm theo phong cách CrudView
        search = tk.LabelFrame(
            self.page, text="Tìm kiếm - Lọc", bg=self.BG,
            font=("Segoe UI", 10, "bold"), padx=10, pady=8
        )
        search.pack(fill="x", padx=14, pady=(0, 10))
        tk.Label(search, text="Từ khóa:", bg=self.BG,
                 font=("Segoe UI", 9)).pack(side="left", padx=(0, 7))
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(
            search, textvariable=self.search_var, width=27,
            font=("Segoe UI", 10), bg="white", fg="black",
            relief="solid", bd=1
        )
        self.search_entry.pack(side="left", padx=(0, 12), ipady=3)
        self.search_entry.bind("<Return>", lambda _event: self.filter_rows())
        ttk.Button(search, text="Tìm kiếm", command=self.filter_rows).pack(side="left", padx=4)
        ttk.Button(search, text="Bỏ lọc", command=self.reset_search).pack(side="left", padx=4)

        # Bảng dữ liệu nằm trong card trắng như các màn hình danh mục
        self.table_card = tk.LabelFrame(
            self.page, text="Danh sách tài khoản", bg="white",
            font=("Segoe UI", 10, "bold"), padx=7, pady=7
        )
        self.table_card.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        table_frame = tk.Frame(self.table_card, bg="white")
        table_frame.pack(fill="both", expand=True)
        columns = ("id", "username", "email", "role", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns,
                                 show="headings", selectmode="browse", height=13)
        headings = {"id": "ID", "username": "Tên đăng nhập", "email": "Email",
                    "role": "Vai trò", "status": "Trạng thái"}
        widths = {"id": 65, "username": 190, "email": 260, "role": 160, "status": 130}
        for col in columns:
            self.tree.heading(col, text=headings[col])
            self.tree.column(col, width=widths[col], minwidth=70,
                             anchor="center", stretch=True)
        sy = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        sx = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        # Form thêm/sửa ẩn cho đến khi người dùng chọn thao tác
        self.form = tk.LabelFrame(
            self.page, text="Thông tin tài khoản", bg=self.BG,
            fg="#344B70", font=("Segoe UI", 10, "bold"), padx=10, pady=8
        )
        fields = tk.Frame(self.form, bg=self.BG)
        fields.pack(fill="x")
        self.vars = {key: tk.StringVar() for key in ("username", "email", "password")}
        labels = (("username", "Tên đăng nhập"), ("email", "Email"), ("password", "Mật khẩu"))
        for index, (key, label) in enumerate(labels):
            row, col = index // 2, (index % 2) * 2
            tk.Label(fields, text=label + ":", bg=self.BG,
                     font=("Segoe UI", 9), width=15, anchor="w").grid(
                row=row, column=col, padx=8, pady=7, sticky="w")
            entry = tk.Entry(fields, textvariable=self.vars[key],
                             font=("Segoe UI", 10), bg="white", fg="black",
                             relief="solid", bd=1, width=28,
                             show="*" if key == "password" else "")
            entry.grid(row=row, column=col + 1, padx=8, pady=7,
                       sticky="ew", ipady=3)
        tk.Label(fields, text="Vai trò:", bg=self.BG, font=("Segoe UI", 9),
                 width=15, anchor="w").grid(row=1, column=2, padx=8, pady=7, sticky="w")
        self.role_var = tk.StringVar(value="sinh_vien")
        self.role_combo = ttk.Combobox(
            fields, textvariable=self.role_var,
            values=("admin", "giang_vien", "sinh_vien"), state="readonly", width=26
        )
        self.role_combo.grid(row=1, column=3, padx=8, pady=7, sticky="ew", ipady=2)
        fields.grid_columnconfigure(1, weight=1)
        fields.grid_columnconfigure(3, weight=1)
        buttons = tk.Frame(self.form, bg=self.BG)
        buttons.pack(anchor="e", pady=(5, 0))
        ttk.Button(buttons, text="Lưu", command=self.save_account).pack(side="left", padx=5)
        ttk.Button(buttons, text="Hủy", command=self.hide_form).pack(side="left", padx=5)

        self.status = tk.Label(self.page, text="", bg="#E6E6E6", fg="#333333",
                               font=("Segoe UI", 9), anchor="w", padx=8, pady=4)
        self.status.pack(side="bottom", fill="x", padx=14, pady=(0, 8))

    def unwrap(self, data):
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("results", data.get("data", []))
        return []

    def load_data(self):
        try:
            self.rows = api.get_all("/taikhoan/")
            self.filter_rows()
            self.status.config(text=f"Danh mục: Tài khoản    |    Tổng {len(self.rows)} tài khoản    |    API: Đã kết nối")
        except ApiError as error:
            self.status.config(text="API: Chưa kết nối")
            messagebox.showerror("Lỗi tải tài khoản", str(error), parent=self)

    def filter_rows(self):
        keyword = self.search_var.get().strip().lower()
        self.tree.delete(*self.tree.get_children())
        count = 0
        for row in self.rows:
            text = " ".join(str(row.get(k, "")) for k in ("id", "username", "email", "role")).lower()
            if keyword and keyword not in text:
                continue
            status = "Hoạt động" if row.get("is_active") else "Đã khóa"
            self.tree.insert("", "end", iid=str(row["id"]),
                             values=(row["id"], row.get("username", ""),
                                     row.get("email", ""), row.get("role", "Chưa gán vai trò"), status))
            count += 1
        self.status.config(text=f"Đang hiển thị {count}/{len(self.rows)} tài khoản.")

    def reset_search(self):
        self.search_var.set("")
        self.filter_rows()

    def on_select(self, _event=None):
        selection = self.tree.selection()
        self.selected_id = selection[0] if selection else None

    def selected(self):
        selection = self.tree.selection()
        if not selection:
            messagebox.showwarning("Thông báo", "Vui lòng chọn một tài khoản trong danh sách.", parent=self)
            return None
        return next((r for r in self.rows if str(r.get("id")) == selection[0]), None)

    def show_form(self, mode, row=None):
        self.mode = mode
        self.form.pack(fill="x", padx=14, pady=(0, 10), after=self.table_card)
        row = row or {}
        self.vars["username"].set(row.get("username", ""))
        self.vars["email"].set(row.get("email", ""))
        self.vars["password"].set("")
        role = row.get("role", "sinh_vien")
        self.role_var.set(role if role in ("admin", "giang_vien", "sinh_vien") else "sinh_vien")
        self.update_idletasks()

    def hide_form(self):
        self.form.pack_forget()
        self.mode = None

    def add_account(self):
        self.selected_id = None
        self.show_form("add")

    def edit_account(self):
        row = self.selected()
        if row:
            self.selected_id = str(row["id"])
            self.show_form("edit", row)

    def save_account(self):
        username = self.vars["username"].get().strip()
        password = self.vars["password"].get()
        data = {"username": username, "email": self.vars["email"].get().strip(),
                "role": self.role_var.get()}
        if not username:
            messagebox.showwarning("Thiếu dữ liệu", "Vui lòng nhập tên đăng nhập.", parent=self)
            return
        if self.mode == "add" and len(password) < 8:
            messagebox.showwarning("Mật khẩu", "Mật khẩu ban đầu phải có ít nhất 8 ký tự.", parent=self)
            return
        if password:
            data["password"] = password
        try:
            if self.mode == "add":
                api.post("/taikhoan/", data)
            elif self.mode == "edit" and self.selected_id:
                api.patch(f"/taikhoan/{self.selected_id}/", data)
            else:
                return
            self.hide_form()
            self.load_data()
            messagebox.showinfo("Thành công", "Đã lưu tài khoản.", parent=self)
        except ApiError as error:
            messagebox.showerror("Không thể lưu", str(error), parent=self)

    def lock_account(self):
        self.change_account_status(active=False)

    def unlock_account(self):
        self.change_account_status(active=True)

    def change_account_status(self, active):
        row = self.selected()
        if not row:
            return
        if str(row.get("id")) == str(getattr(api, "user_id", "")) and not active:
            messagebox.showwarning("Không thể thực hiện", "Không thể tự khóa tài khoản đang đăng nhập.", parent=self)
            return
        current_active = bool(row.get("is_active"))
        if current_active == active:
            messagebox.showinfo("Thông báo", "Tài khoản đã ở trạng thái này.", parent=self)
            return
        action = "mở khóa" if active else "khóa"
        if messagebox.askyesno("Xác nhận", f"Bạn có chắc muốn {action} tài khoản {row.get('username', '')}?", parent=self):
            try:
                api.post(f"/taikhoan/{row['id']}/toggle-active/", {})
                self.load_data()
            except ApiError as error:
                messagebox.showerror("Lỗi", str(error), parent=self)

    def delete_account(self):
        row = self.selected()
        if not row:
            return
        if str(row.get("id")) == str(getattr(api, "user_id", "")):
            messagebox.showwarning("Không thể thực hiện", "Không thể tự xóa tài khoản đang đăng nhập.", parent=self)
            return
        if messagebox.askyesno("Xác nhận", "Bạn có chắc muốn xóa tài khoản này?", parent=self):
            try:
                api.delete(f"/taikhoan/{row['id']}/")
                self.load_data()
            except ApiError as error:
                messagebox.showerror("Lỗi", str(error), parent=self)
