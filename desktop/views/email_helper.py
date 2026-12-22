"""Hộp thoại xác nhận và gọi API gửi email báo điểm cho sinh viên lớp học phần."""

import tkinter as tk
from tkinter import messagebox, ttk

from api_client import ApiError, api


def _choose_email_scope_dialog(parent, ma_hp, selected_student):
    """
    Khi người dùng đang chọn một sinh viên trên bảng, cho phép chọn gửi cả lớp hoặc chỉ SV đó.
    Trả về:
      - ("all", None) nếu chọn gửi cả lớp
      - ("single", [ma_sv]) nếu chọn gửi riêng SV đang chọn
      - (None, None) nếu bấm Hủy
    """
    dialog = tk.Toplevel(parent)
    dialog.title(f"Gửi email báo điểm - {ma_hp}")
    dialog.resizable(False, False)
    dialog.configure(bg="#F2F2F2")
    top_win = parent.winfo_toplevel()
    dialog.transient(top_win)

    w, h = 460, 210
    top_win.update_idletasks()
    x = top_win.winfo_rootx() + max(0, (top_win.winfo_width() - w) // 2)
    y = top_win.winfo_rooty() + max(0, (top_win.winfo_height() - h) // 2)
    dialog.geometry(f"{w}x{h}+{x}+{y}")
    dialog.grab_set()

    choice_var = tk.StringVar(value="all")
    result = {"scope": None}

    body = tk.Frame(dialog, bg="#F2F2F2", padx=18, pady=14)
    body.pack(fill="both", expand=True)

    tk.Label(
        body,
        text=f"Chọn đối tượng nhận email báo điểm (lớp {ma_hp}):",
        font=("Segoe UI", 10, "bold"),
        fg="#26364A",
        bg="#F2F2F2",
        anchor="w",
    ).pack(fill="x", pady=(0, 10))

    ttk.Radiobutton(
        body,
        text=f"Gửi cho tất cả sinh viên đã đủ điểm tổng kết của lớp {ma_hp}",
        value="all",
        variable=choice_var,
    ).pack(anchor="w", pady=4)

    sv_code = selected_student.get("ma_sv", "")
    sv_name = selected_student.get("ho_ten", "")
    sv_email = selected_student.get("email", "")
    sv_desc = f"{sv_code} - {sv_name}" + (f" ({sv_email})" if sv_email else "")
    ttk.Radiobutton(
        body,
        text=f"Chỉ gửi cho SV đang chọn: {sv_desc}",
        value="single",
        variable=choice_var,
    ).pack(anchor="w", pady=4)

    btns = tk.Frame(body, bg="#F2F2F2")
    btns.pack(fill="x", pady=(16, 0))

    def on_send():
        result["scope"] = choice_var.get()
        dialog.destroy()

    def on_cancel():
        dialog.destroy()

    ttk.Button(btns, text="Hủy", command=on_cancel).pack(side="right", padx=(6, 0), ipadx=10)
    ttk.Button(btns, text="Gửi email", command=on_send).pack(side="right", ipadx=12)

    dialog.protocol("WM_DELETE_WINDOW", on_cancel)
    parent.wait_window(dialog)

    if result["scope"] == "all":
        return "all", None
    if result["scope"] == "single" and sv_code:
        return "single", [sv_code]
    return None, None


def prompt_and_send_grade_emails(parent, ma_hp, section_name="", selected_student=None):
    """
    Xác nhận với người dùng và gọi POST /api/lophocphan/<ma_hp>/gui-email/.
    Hiển thị kết quả chi tiết số email đã gửi, số bỏ qua và lỗi (nếu có).
    """
    if not ma_hp:
        return None

    title_desc = f"{ma_hp} ({section_name})" if section_name else ma_hp

    if selected_student and selected_student.get("ma_sv"):
        scope, ma_sv_list = _choose_email_scope_dialog(parent, ma_hp, selected_student)
        if scope is None:
            return None
    else:
        ma_sv_list = None
        ok = messagebox.askyesno(
            "Xác nhận gửi email báo điểm",
            f"Gửi email thông báo kết quả điểm cho tất cả sinh viên đã có điểm tổng kết của lớp {title_desc}?\n\n"
            "(Hệ thống gửi qua Gmail SMTP đã cấu hình trong file .env của Server)",
            parent=parent,
        )
        if not ok:
            return None

    parent.config(cursor="watch")
    parent.update_idletasks()
    try:
        resp = api.send_grade_emails(ma_hp, ma_sv_list=ma_sv_list)
    except ApiError as error:
        messagebox.showerror("Không thể gửi email báo điểm", str(error), parent=parent)
        return None
    finally:
        if parent.winfo_exists():
            parent.config(cursor="")

    if not isinstance(resp, dict):
        messagebox.showinfo("Hoàn tất", "Đã gửi yêu cầu báo điểm tới máy chủ.", parent=parent)
        return resp

    da_gui = int(resp.get("so_email_da_gui", 0) or 0)
    chua_diem = int(resp.get("so_bo_qua_chua_co_diem", 0) or 0)
    thieu_email = int(resp.get("so_bo_qua_thieu_email", 0) or 0)
    loi_gui = resp.get("loi_gui") or []
    detail = resp.get("detail") or f"Đã gửi {da_gui} email."

    lines = [
        detail,
        "",
        f"• Đã gửi thành công: {da_gui} sinh viên",
        f"• Bỏ qua (chưa đủ điểm tổng kết): {chua_diem} sinh viên",
        f"• Bỏ qua (thiếu địa chỉ email): {thieu_email} sinh viên",
    ]
    if loi_gui:
        lines.append(f"• Gửi lỗi: {len(loi_gui)} sinh viên")
        for err_item in loi_gui[:5]:
            if isinstance(err_item, dict):
                lines.append(f"   - {err_item.get('ma_sv', '')}: {err_item.get('loi', '')}")

    if loi_gui:
        messagebox.showwarning("Kết quả gửi email báo điểm", "\n".join(lines), parent=parent)
    else:
        messagebox.showinfo("Kết quả gửi email báo điểm", "\n".join(lines), parent=parent)
    return resp
