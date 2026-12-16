import tkinter as tk
from tkinter import messagebox

import config
from api_client import api, ApiError


def main():
    root = tk.Tk()
    root.title(config.APP_TITLE)
    root.geometry("400x200")
    tk.Label(root, text=config.APP_TITLE, font=("Segoe UI", 14, "bold")).pack(pady=20)

    def kiem_tra_server():
        try:
            api.get("/ping/")
            messagebox.showinfo("Thông báo", "Kết nối server thành công!")
        except ApiError as e:
            messagebox.showerror("Lỗi", str(e))

    tk.Button(root, text="Kiểm tra kết nối server", command=kiem_tra_server).pack()
    # TV2 thay phan nay bang man dang nhap (views/login_view.py)
    root.mainloop()


if __name__ == "__main__":
    main()
