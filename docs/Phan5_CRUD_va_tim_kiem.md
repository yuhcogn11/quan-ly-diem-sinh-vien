# Phần 5: Quản lý Danh mục (CRUD), Tìm kiếm trên Treeview và Quản lý Tài khoản

Tài liệu hướng dẫn từng bước xây dựng các màn hình quản lý danh mục dữ liệu trên ứng dụng Desktop Tkinter (phần việc của Thành viên 2): khung CRUD dùng chung với `ttk.Treeview`, kiểm tra dữ liệu nhập, tìm kiếm/lọc theo từ khóa và lớp, phân công giảng viên và quản lý tài khoản người dùng.

---

## Bước 1: Xây dựng lớp khung `CrudView` dùng chung với `Treeview` và Combobox API

Tạo file `desktop/views/crud_view.py` định nghĩa lớp cơ sở `CrudView` để chuẩn hóa bố cục giao diện cho toàn nhóm: thanh nút chức năng (`Thêm mới`, `Sửa`, `Xóa`, `Xem`), khung **Tìm kiếm - Lọc**, bảng dữ liệu `ttk.Treeview` có thanh cuộn ngang/dọc, form nhập liệu ẩn/hiện bên dưới và thanh trạng thái cuối trang. Lớp hỗ trợ khai báo `combo_api_fields` để tự động gọi API nạp danh sách khóa ngoại (như chọn Khoa từ `/api/khoa/`, chọn Môn học từ `/api/monhoc/`) vào `ttk.Combobox`, giúp người dùng không phải gõ mã khóa ngoại thủ công.

```python
def load_data(self):
    self.records = api.get_all(self.endpoint)
    self.render(self.records)
    self.status.config(text=f"Đã tải {len(self.records)} bản ghi.")
```

> **Ảnh minh họa cần chụp:** `docs/anh/P5_B01_khung_crud_view.png` *(chụp code cấu trúc lớp `CrudView` trong `desktop/views/crud_view.py`)*.

---

## Bước 2: Xây dựng màn hình chuẩn Quản lý Sinh viên (`StudentView`)

Tạo file `desktop/views/student_view.py` làm màn hình mẫu chuẩn của nhóm: hiển thị danh sách sinh viên trên `Treeview`, tìm kiếm tức thời theo Mã SV / Họ tên / Email kết hợp `Combobox` lọc theo Lớp hành chính. Trước khi gọi `POST /api/sinhvien/` hoặc `PUT /api/sinhvien/<ma_sv>/`, hàm `validate_data()` kiểm tra đầy đủ các ràng buộc: không bỏ trống trường nào, mã sinh viên không trùng, ngày sinh đúng chuẩn ISO `YYYY-MM-DD` (`date.fromisoformat`) và địa chỉ email hợp lệ.

```python
def validate_data(self, data):
    if not all(data.values()):
        messagebox.showwarning("Thông báo", "Vui lòng nhập đầy đủ thông tin.")
        return False
    if "@" not in data["email"] or "." not in data["email"].split("@")[-1]:
        messagebox.showwarning("Thông báo", "Email không hợp lệ.")
        return False
    date.fromisoformat(data["ngay_sinh"])
    return True
```

> **Ảnh minh họa cần chụp:** `docs/anh/P5_B02_crud_sinh_vien.png` *(chụp màn hình Quản lý Sinh viên đang lọc theo lớp `TT35A` và mở form Thêm/Sửa kèm khung "Kiểm tra thông tin")*.

---

## Bước 3: Xây dựng màn hình Quản lý Khoa và Lớp hành chính (`FacultyView`, `ClassView`)

Tạo hai file `desktop/views/faculty_view.py` (kết nối `/api/khoa/`) và `desktop/views/lop_view.py` (kết nối `/api/lop/`). Khi thêm hoặc sửa một Lớp hành chính, `ClassView` tự động tải danh sách Khoa hiện có vào `Combobox` dưới dạng `CNTT - Công nghệ thông tin`; khi sửa bản ghi, ô khóa chính (`Mã khoa`, `Mã lớp`) được khóa `disabled` để đảm bảo toàn vẹn khóa ngoại. Nếu Admin bấm xóa một Khoa đang có Lớp hoặc Môn học trực thuộc, Backend trả lỗi ràng buộc `PROTECT` và giao diện hiển thị hộp thoại cảnh báo rõ ràng.

> **Ảnh minh họa cần chụp:** `docs/anh/P5_B03_crud_khoa_va_lop.png` *(chụp giao diện màn hình Quản lý Khoa và màn hình Quản lý Lớp với Combobox chọn Khoa)*.

---

## Bước 4: Xây dựng các màn hình Giảng viên, Môn học, Học kỳ, Lớp học phần và Phân công

Kế thừa trực tiếp từ `CrudView` để xây dựng đồng bộ 5 màn hình danh mục còn lại:
- **Giảng viên (`giang_vien_view.py` – `/api/giangvien/`):** Quản lý mã GV, họ tên, email, chọn Khoa và trạng thái hoạt động.
- **Môn học (`mon_hoc_view.py` – `/api/monhoc/`):** Quản lý số tín chỉ và 3 trọng số điểm (`trong_so_cc`, `trong_so_gk`, `trong_so_ck`); Server kiểm tra tổng 3 trọng số luôn bằng `1.0` (hoặc `100%`).
- **Học kỳ (`hoc_ky_view.py` – `/api/hocky/`):** Quản lý mã học kỳ, năm học, ngày bắt đầu và ngày kết thúc.
- **Lớp học phần (`lop_hoc_phan_view.py` – `/api/lophocphan/`) & Phân công giảng viên (`phan_cong_giang_vien_view.py` – `/api/phan-cong-giang-vien/`):** Mở lớp học phần từ 3 Combobox (Môn học, Học kỳ, Lớp) và gán giảng viên phụ trách cho từng lớp.

```python
class CourseSectionView(CrudView):
    endpoint = "/lophocphan/"
    title = "Lớp học phần"
    id_field = "ma_hp"
    combo_api_fields = {
        "ma_mon_hoc": {"endpoint": "/monhoc/", "value_field": "ma_mon", "display_field": "ten_mon"},
        "ma_hoc_ky": {"endpoint": "/hocky/", "value_field": "ma_hoc_ky", "display_field": "ten_hoc_ky"},
        "ma_lop": {"endpoint": "/lop/", "value_field": "ma_lop", "display_field": "ten_lop"},
    }
```

> **Ảnh minh họa cần chụp:** `docs/anh/P5_B04_mon_hoc_va_lop_hoc_phan.png` *(chụp màn hình Môn học hiển thị 3 cột trọng số điểm và màn hình Phân công giảng viên)*.

---

## Bước 5: Quản lý Tài khoản người dùng và Màn hình Lớp được phân công của Giảng viên

Xây dựng `desktop/views/account_management_view.py` (`/api/taikhoan/`) dành riêng cho Admin để tạo tài khoản mới với 3 vai trò (`admin`, `giang_vien`, `sinh_vien`), đặt lại mật khẩu, **Khóa / Mở khóa tài khoản** (`POST /api/taikhoan/<id>/toggle-active/`) và chặn tự khóa/tự xóa tài khoản đang đăng nhập. Đồng thời xây dựng `desktop/views/my_course_sections_view.py` cho vai trò Giảng viên chỉ xem danh sách lớp học phần mình phụ trách và nhấp đúp chuột để chuyển sang màn hình Nhập điểm của lớp đó.

> **Ảnh minh họa cần chụp:** `docs/anh/P5_B05_quan_ly_tai_khoan.png` *(chụp màn hình Quản lý tài khoản của Admin và màn hình Lớp học phần được phân công khi đăng nhập bằng `gv01`)*.
