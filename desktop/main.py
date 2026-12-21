
import tkinter as tk
from tkinter import messagebox

import config
from api_client import api
from views.login_view import LoginView
from views.home_view import HomeView


def main():

    root = tk.Tk()

    root.title(config.APP_TITLE)
    root.geometry("1200x750")
    root.minsize(1000, 650)
    root.configure(bg="#F3F6FC")

    # Xóa màn hình hiện tại.
    def clear_window():

        for widget in root.winfo_children():
            widget.destroy()

    # Quay lại màn hình đăng nhập.
    def show_login():

        api.logout()
        clear_window()

        LoginView(
            root,
            on_login=on_login
        )

    # Xử lý khi đăng nhập thành công.
    def on_login(result):

        if not isinstance(result, dict):
            messagebox.showerror(
                "Lỗi đăng nhập",
                "Dữ liệu đăng nhập không hợp lệ."
            )
            return

        token = result.get("token")
        role = result.get("role")

        if not token or not role:
            api.logout()

            messagebox.showerror(
                "Lỗi đăng nhập",
                "Không nhận được token hoặc vai trò tài khoản."
            )
            return

        clear_window()

        # Truyền dictionary kết quả đăng nhập vào HomeView.
        HomeView(
            root,
            result,
            on_logout=show_login
        )

    # Xử lý khi đóng cửa sổ.
    def on_close():

        api.logout()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    # Khởi động ứng dụng.
    show_login()

    root.mainloop()


if __name__ == "__main__":
    main()
