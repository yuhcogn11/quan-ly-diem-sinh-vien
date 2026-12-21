"""Hộp thoại lưu file + gọi hàm xuất + hỏi mở file (dùng chung cho các màn hình có nút Xuất)."""

import re
from tkinter import filedialog, messagebox

from report_utils import open_file

FILE_TYPES = {
    "xlsx": [("Excel", "*.xlsx")],
    "pdf": [("PDF", "*.pdf")],
    "png": [("Ảnh PNG", "*.png")],
}


def safe_name(text):
    """Bỏ ký tự không hợp lệ trong tên file Windows."""
    text = re.sub(r'[\\/:*?"<>|]+', "_", str(text or "").strip())
    return re.sub(r"\s+", "_", text) or "bao_cao"


def save_and_open(parent, ext, default_name, writer, title="Lưu file"):
    """
    Hỏi nơi lưu file, gọi writer(file_path) để ghi file, rồi hỏi người dùng có muốn mở ngay không.
    Trả về đường dẫn file đã lưu, hoặc None nếu người dùng bấm Hủy hoặc có lỗi.
    """
    file_path = filedialog.asksaveasfilename(
        parent=parent,
        title=title,
        defaultextension=f".{ext}",
        filetypes=FILE_TYPES.get(ext, [("Tất cả", "*.*")]),
        initialfile=f"{safe_name(default_name)}.{ext}",
    )
    if not file_path:
        return None

    parent.config(cursor="watch")
    parent.update_idletasks()
    try:
        writer(file_path)
    except PermissionError:
        messagebox.showerror(
            "Không ghi được file",
            "File đang được mở trong chương trình khác (Excel hoặc trình đọc PDF).\n"
            "Hãy đóng file đó rồi xuất lại.",
            parent=parent,
        )
        return None
    except Exception as error:  # noqa: BLE001 - báo mọi lỗi cho người dùng thay vì làm treo app
        messagebox.showerror("Xuất file thất bại", str(error), parent=parent)
        return None
    finally:
        parent.config(cursor="")

    if messagebox.askyesno("Xuất file thành công", f"Đã lưu:\n{file_path}\n\nMở file ngay?", parent=parent):
        if not open_file(file_path):
            messagebox.showwarning("Không mở được file", "Hãy mở file thủ công trong thư mục đã lưu.", parent=parent)
    return file_path
