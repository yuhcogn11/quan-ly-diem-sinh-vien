import tkinter as tk
from tkinter import ttk, messagebox
from api_client import api, ApiError


class CrudView(tk.Frame):
    """CRUD dùng chung cho các màn hình danh mục."""

    endpoint = ""
    title = ""
    fields = ()
    id_field = ""
    combo_fields = {}
    combo_api_fields = {}

    def __init__(self, master):
        super().__init__(master, bg="#F2F2F2")
        self.records = []
        self.selected_id = None
        self.mode = None
        self.entries = {}
        self.combo_widgets = {}
        self.combo_values = {}
        self.combo_labels = {}

        self.canvas = tk.Canvas(self, bg="#F2F2F2", highlightthickness=0)
        self.scroll = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.scroll.pack(side="right", fill="y")
        self.canvas.pack(fill="both", expand=True)

        self.page = tk.Frame(self.canvas, bg="#F2F2F2")
        self.window = self.canvas.create_window((0, 0), window=self.page, anchor="nw")
        self.page.bind("<Configure>", self._update_scroll_region)
        self.canvas.bind("<Configure>", self._resize_page)
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)

        self.status = tk.Label(self, text="", bg="#E6E6E6", fg="#333333",
                               font=("Segoe UI", 9), anchor="w")
        self.status.pack(side="bottom", fill="x")

        self.build_ui()
        self.load_data()

    def _update_scroll_region(self, event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _resize_page(self, event):
        self.canvas.itemconfigure(self.window, width=event.width)

    def _bind_mousewheel(self, event=None):
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, event=None):
        self.canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-event.delta / 120), "units")

    def build_ui(self):
        bar = tk.Frame(self.page, bg="#F2F2F2")
        bar.pack(fill="x", padx=14, pady=10)
        for label, command in (("Thêm mới", self.add_record), ("Sửa", self.edit_record),
                               ("Xóa", self.delete_record), ("Xem", self.view_record)):
            ttk.Button(bar, text=label, command=command).pack(
                side="left", padx=(0, 7), ipadx=12, ipady=3)

        search = tk.LabelFrame(self.page, text="Tìm kiếm - Lọc", bg="#F2F2F2",
                               font=("Segoe UI", 10, "bold"), padx=10, pady=8)
        search.pack(fill="x", padx=14, pady=(0, 10))
        tk.Label(search, text="Từ khóa:", bg="#F2F2F2").pack(side="left", padx=(0, 7))
        self.search_entry = tk.Entry(search, width=27, font=("Segoe UI", 10),
                                     bg="white", fg="black", relief="solid", bd=1)
        self.search_entry.pack(side="left", padx=(0, 12), ipady=3)
        self.search_entry.bind("<Return>", lambda event: self.search_data())
        ttk.Button(search, text="Tìm kiếm", command=self.search_data).pack(side="left", padx=4)
        ttk.Button(search, text="Bỏ lọc", command=self.reset_search).pack(side="left", padx=4)

        card = tk.LabelFrame(self.page, text="Danh sách " + self.title.lower(),
                             bg="white", font=("Segoe UI", 10, "bold"), padx=7, pady=7)
        card.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        frame = tk.Frame(card, bg="white")
        frame.pack(fill="both", expand=True)

        columns = ("stt",) + tuple(item[0] for item in self.fields)
        self.tree = ttk.Treeview(frame, columns=columns, show="headings",
                                 selectmode="browse", height=13)
        self.tree.heading("stt", text="STT")
        self.tree.column("stt", width=55, anchor="center", stretch=False)
        for key, label, width in self.fields:
            self.tree.heading(key, text=label)
            self.tree.column(key, width=width, minwidth=70, anchor="center", stretch=True)

        sy = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        sx = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        frame.grid_rowconfigure(0, weight=1)
        frame.grid_columnconfigure(0, weight=1)
        self.tree.bind("<<TreeviewSelect>>", self.on_select)

        self.form = tk.LabelFrame(self.page, text="Thông tin " + self.title.lower(),
                                  bg="#F2F2F2", fg="#344B70",
                                  font=("Segoe UI", 10, "bold"), padx=10, pady=8)
        area = tk.Frame(self.form, bg="#F2F2F2")
        area.pack(fill="x")

        for index, (key, label, width) in enumerate(self.fields):
            row, col = index // 2, (index % 2) * 2
            tk.Label(area, text=label + ":", bg="#F2F2F2",
                     font=("Segoe UI", 9), width=15, anchor="w").grid(
                         row=row, column=col, padx=8, pady=7, sticky="w")
            widget = self._create_field_widget(area, key)
            widget.grid(row=row, column=col + 1, padx=8, pady=7, sticky="ew",
                        ipady=3 if isinstance(widget, tk.Entry) else 2)
            self.entries[key] = widget

        area.grid_columnconfigure(1, weight=1)
        area.grid_columnconfigure(3, weight=1)
        buttons = tk.Frame(self.form, bg="#F2F2F2")
        buttons.pack(anchor="e", pady=(5, 0))
        ttk.Button(buttons, text="Lưu", command=self.save_record).pack(side="left", padx=5)
        ttk.Button(buttons, text="Hủy", command=self.hide_form).pack(side="left", padx=5)

    def _create_field_widget(self, parent, key):
        if key in self.combo_fields or key in self.combo_api_fields:
            widget = ttk.Combobox(parent, font=("Segoe UI", 10), state="readonly")
            self.combo_widgets[key] = widget
            self.combo_values[key] = {}
            self.combo_labels[key] = {}
            if key in self.combo_fields:
                self._set_static_combo_values(key)
            return widget

        return tk.Entry(parent, font=("Segoe UI", 10), bg="white", fg="black",
                        relief="solid", bd=1, width=28)

    def _set_static_combo_values(self, key):
        labels, value_map, reverse_map = [], {}, {}
        for option in self.combo_fields.get(key, []):
            if isinstance(option, (tuple, list)) and len(option) == 2:
                label, value = option
            else:
                label, value = str(option), option
            label = str(label)
            labels.append(label)
            value_map[label] = value
            reverse_map[str(value)] = label

        self.combo_widgets[key].configure(values=labels)
        self.combo_values[key] = value_map
        self.combo_labels[key] = reverse_map

    @staticmethod
    def unwrap(data):
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            if isinstance(data.get("results"), list):
                return data["results"]
            if isinstance(data.get("data"), list):
                return data["data"]
            if data:
                return [data]
        return []

    def load_data(self):
        try:
            self.records = api.get_all(self.endpoint)
            self.render(self.records)
            self.status.config(text=f"Đã tải {len(self.records)} bản ghi.")
        except ApiError as error:
            self.status.config(text=str(error))
            messagebox.showerror("Lỗi tải dữ liệu", str(error))

    def _load_api_combos(self):
        for key, settings in self.combo_api_fields.items():
            try:
                rows = self.unwrap(api.get(settings["endpoint"]))
                value_field = settings["value_field"]
                display_field = settings.get("display_field", value_field)
                labels, value_map, reverse_map = [], {}, {}

                for obj in rows:
                    if not isinstance(obj, dict):
                        continue
                    value = obj.get(value_field)
                    display = obj.get(display_field)
                    if value is None:
                        continue
                    label = f"{value} - {display}" if display else str(value)
                    labels.append(label)
                    value_map[label] = value
                    reverse_map[str(value)] = label

                self.combo_widgets[key].configure(values=labels)
                self.combo_values[key] = value_map
                self.combo_labels[key] = reverse_map

                if not labels:
                    self.status.config(text=f"API {settings['endpoint']} không có dữ liệu.")
            except (ApiError, KeyError) as error:
                self.combo_widgets[key].configure(values=[])
                self.combo_values[key] = {}
                self.combo_labels[key] = {}
                messagebox.showerror("Lỗi tải danh sách", f"Không tải được {key}:\n{error}")

    def render(self, records):
        self.tree.delete(*self.tree.get_children())
        for index, obj in enumerate(records, 1):
            values = []
            for key, _label, _width in self.fields:
                value = obj.get(key, "")
                if value is None:
                    value = ""
                value = self.combo_labels.get(key, {}).get(str(value), value)
                values.append(value)
            self.tree.insert("", "end", values=(index,) + tuple(values),
                             tags=(str(obj.get(self.id_field, "")),))

    def on_select(self, event=None):
        selected = self.tree.selection()
        self.selected_id = self.tree.item(selected[0], "tags")[0] if selected else None

    def selected_record(self):
        if not self.selected_id:
            messagebox.showwarning("Thông báo", "Vui lòng chọn một bản ghi.")
            return None
        return next((item for item in self.records
                     if str(item.get(self.id_field)) == str(self.selected_id)), None)

    def show_form(self, mode, record=None):
        self.mode = mode
        # Nạp danh sách Khoa trước khi gán giá trị đang có vào Combobox.
        self._load_api_combos()

        for key, widget in self.entries.items():
            value = record.get(key, "") if record else ""
            if isinstance(widget, ttk.Combobox):
                widget.set("")
                if value not in (None, ""):
                    label = self.combo_labels.get(key, {}).get(str(value))
                    if label is not None:
                        widget.set(label)
                    elif key in self.combo_fields:
                        widget.set(self.combo_labels.get(key, {}).get(str(value), str(value)))
                widget.configure(state="disabled" if mode == "view" else "readonly")
            else:
                widget.configure(state="normal")
                widget.delete(0, "end")
                if value is not None:
                    widget.insert(0, str(value))
                if mode == "view" or (mode == "edit" and key == self.id_field):
                    widget.configure(state="readonly")

        self.form.pack(fill="x", padx=14, pady=(0, 12))
        self.page.update_idletasks()
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self.canvas.yview_moveto(1.0)

    def hide_form(self):
        self.form.pack_forget()
        self.mode = None

    def add_record(self):
        self.selected_id = None
        self.show_form("add")

    def edit_record(self):
        record = self.selected_record()
        if record:
            self.show_form("edit", record)

    def view_record(self):
        record = self.selected_record()
        if record:
            self.show_form("view", record)

    def save_record(self):
        data = {}
        for key, widget in self.entries.items():
            if isinstance(widget, ttk.Combobox):
                label = widget.get().strip()
                data[key] = self.combo_values.get(key, {}).get(label, "")
            else:
                data[key] = widget.get().strip()

        missing = [label for key, label, _width in self.fields
                   if data.get(key) in ("", None)]
        if missing:
            messagebox.showwarning("Thiếu thông tin",
                                   "Vui lòng nhập: " + ", ".join(missing))
            return

        try:
            if self.mode == "add":
                api.post(self.endpoint, data)
                messagebox.showinfo("Thành công", "Đã thêm bản ghi.")
            elif self.mode == "edit":
                api.put(f"{self.endpoint}{self.selected_id}/", data)
                messagebox.showinfo("Thành công", "Đã cập nhật bản ghi.")
            else:
                return
            self.hide_form()
            self.load_data()
        except ApiError as error:
            messagebox.showerror("Không thể lưu", str(error))

    def delete_record(self):
        record = self.selected_record()
        if not record:
            return
        if not messagebox.askyesno(
            "Xác nhận", f"Bạn có chắc muốn xóa {self.title.lower()} này không?"
        ):
            return
        try:
            api.delete(f"{self.endpoint}{self.selected_id}/")
            self.selected_id = None
            self.load_data()
            messagebox.showinfo("Thành công", "Đã xóa bản ghi.")
        except ApiError as error:
            messagebox.showerror("Không thể xóa", str(error))

    def reset_search(self):
        self.search_entry.delete(0, "end")
        self.render(self.records)
        self.status.config(text=f"Đang hiển thị {len(self.records)} bản ghi.")

    def search_data(self):
        keyword = self.search_entry.get().strip().lower()
        filtered = []
        for obj in self.records:
            content = " ".join(str(obj.get(key, "") or "")
                               for key, _label, _width in self.fields).lower()
            if keyword in content:
                filtered.append(obj)
        self.render(filtered)
