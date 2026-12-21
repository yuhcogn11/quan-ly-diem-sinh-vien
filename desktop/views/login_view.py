
import tkinter as tk
from tkinter import ttk, messagebox

from api_client import api, ApiError
import config


class LoginView(tk.Frame):

    def __init__(self, master, on_login):
        super().__init__(master, bg="#F3F6FC")

        self.on_login = on_login
        self.show_password = False

        self.pack(fill="both", expand=True)
        self.show_login_page()

    def create_card(self, height):
        for widget in self.winfo_children():
            widget.destroy()

        container = tk.Frame(self, bg="#F3F6FC")
        container.place(relx=0.5, rely=0.5, anchor="center")

        card = tk.Frame(
            container,
            bg="white",
            width=430,
            height=height,
            highlightbackground="#D7E2F2",
            highlightthickness=1
        )

        card.pack()
        card.pack_propagate(False)

        header = tk.Frame(card, bg="#1769AA", height=115)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="QUẢN LÝ ĐIỂM THI SINH VIÊN",
            font=("Segoe UI", 16, "bold"),
            fg="white",
            bg="#1769AA"
        ).pack(pady=(25, 5))

        tk.Label(
            header,
            text="QUẢN LÝ TÀI KHOẢN",
            font=("Segoe UI", 10),
            fg="#EAF4FF",
            bg="#1769AA"
        ).pack()

        return card

    def show_login_page(self):
        self.show_password = False
        card = self.create_card(440)

        form = tk.Frame(card, bg="white", padx=38, pady=30)
        form.pack(fill="both", expand=True)

        tk.Label(
            form,
            text="Tên đăng nhập",
            font=config.FONT,
            bg="white",
            fg="#26364A"
        ).pack(anchor="w")

        self.username_entry = ttk.Entry(form, font=config.FONT)
        self.username_entry.pack(
            fill="x", ipady=7, pady=(6, 18)
        )

        tk.Label(
            form,
            text="Mật khẩu",
            font=config.FONT,
            bg="white",
            fg="#26364A"
        ).pack(anchor="w")

        password_frame = tk.Frame(form, bg="white")
        password_frame.pack(fill="x", pady=(6, 18))

        self.password_entry = ttk.Entry(
            password_frame,
            font=config.FONT,
            show="*"
        )

        self.password_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=7
        )

        self.show_button = tk.Button(
            password_frame,
            text="Hiện",
            font=("Segoe UI", 9),
            bg="#EAF2FA",
            fg="#1769AA",
            relief="flat",
            command=self.toggle_password
        )

        self.show_button.pack(
            side="right", padx=(6, 0), ipady=5
        )

        self.login_button = tk.Button(
            form,
            text="ĐĂNG NHẬP",
            font=("Segoe UI", 11, "bold"),
            bg="#1769AA",
            fg="white",
            activebackground="#12558C",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            command=self.login
        )

        self.login_button.pack(fill="x", ipady=9)

        tk.Button(
            form,
            text="Đổi mật khẩu",
            font=("Segoe UI", 10),
            fg="#1769AA",
            bg="white",
            activebackground="white",
            relief="flat",
            cursor="hand2",
            command=self.show_change_password_page
        ).pack(pady=(15, 0))

        self.username_entry.focus_set()
        self.password_entry.bind(
            "<Return>",
            lambda event: self.login()
        )

    def show_change_password_page(self):
        card = self.create_card(560)

        form = tk.Frame(card, bg="white", padx=38, pady=22)
        form.pack(fill="both", expand=True)

        fields = [
            ("Tên đăng nhập", "change_username", False),
            ("Mật khẩu hiện tại", "old_password", True),
            ("Mật khẩu mới", "new_password", True),
            ("Xác nhận mật khẩu mới", "confirm_password", True)
        ]

        for label_text, attribute, is_password in fields:
            tk.Label(
                form,
                text=label_text,
                font=config.FONT,
                bg="white",
                fg="#26364A"
            ).pack(anchor="w")

            entry = ttk.Entry(
                form,
                font=config.FONT,
                show="*" if is_password else ""
            )

            entry.pack(
                fill="x",
                ipady=6,
                pady=(5, 12)
            )

            setattr(self, attribute, entry)

        tk.Button(
            form,
            text="XÁC NHẬN ĐỔI MẬT KHẨU",
            font=("Segoe UI", 10, "bold"),
            bg="#1769AA",
            fg="white",
            activebackground="#12558C",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            command=self.change_password
        ).pack(fill="x", ipady=9)

        tk.Button(
            form,
            text="QUAY LẠI ĐĂNG NHẬP",
            font=("Segoe UI", 10),
            fg="#1769AA",
            bg="white",
            activebackground="white",
            relief="flat",
            cursor="hand2",
            command=self.show_login_page
        ).pack(pady=(15, 0))

        self.change_username.focus_set()

    def toggle_password(self):
        self.show_password = not self.show_password

        if self.show_password:
            self.password_entry.config(show="")
            self.show_button.config(text="Ẩn")
        else:
            self.password_entry.config(show="*")
            self.show_button.config(text="Hiện")

    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            messagebox.showwarning(
                "Thông báo",
                "Vui lòng nhập tên đăng nhập và mật khẩu."
            )
            return

        self.login_button.config(
            state="disabled",
            text="ĐANG ĐĂNG NHẬP"
        )

        try:
            result = api.login(username, password)

            # Chỉ chuyển sang màn hình chính khi có kết quả hợp lệ.
            if not isinstance(result, dict):
                raise ApiError("Dữ liệu đăng nhập không hợp lệ.")

            if not result.get("role"):
                raise ApiError("Không nhận được vai trò tài khoản.")

            self.on_login(result)

        except ApiError as error:
            messagebox.showerror(
                "Đăng nhập thất bại",
                str(error)
            )

        except Exception as error:
            messagebox.showerror("Lỗi", str(error))

        finally:
            if self.winfo_exists():
                self.login_button.config(
                    state="normal",
                    text="ĐĂNG NHẬP"
                )

    def change_password(self):
        username = self.change_username.get().strip()
        old_password = self.old_password.get()
        new_password = self.new_password.get()
        confirm_password = self.confirm_password.get()

        if not all([
            username,
            old_password,
            new_password,
            confirm_password
        ]):
            messagebox.showwarning(
                "Thông báo",
                "Vui lòng nhập đầy đủ thông tin."
            )
            return

        if new_password != confirm_password:
            messagebox.showwarning(
                "Thông báo",
                "Mật khẩu xác nhận không khớp."
            )
            return

        if len(new_password) < 8:
            messagebox.showwarning(
                "Thông báo",
                "Mật khẩu mới phải có ít nhất 8 ký tự."
            )
            return

        if old_password == new_password:
            messagebox.showwarning(
                "Thông báo",
                "Mật khẩu mới phải khác mật khẩu hiện tại."
            )
            return

        try:
            result = api.change_password(
                username=username,
                old_password=old_password,
                new_password=new_password,
                confirm_password=confirm_password,
            )
            detail = (
                result.get("detail")
                if isinstance(result, dict) and result.get("detail")
                else "Đổi mật khẩu thành công. Vui lòng đăng nhập lại."
            )
            messagebox.showinfo("Thành công", detail)
            self.show_login_page()
        except ApiError as error:
            messagebox.showerror("Đổi mật khẩu thất bại", str(error))
        except Exception as error:
            messagebox.showerror("Lỗi", str(error))
