# Phần 4: Xây dựng Module gọi API, Màn hình Đăng nhập, Đổi mật khẩu và Màn hình chính

Tài liệu hướng dẫn từng bước xây dựng khung giao diện Desktop Tkinter và tầng kết nối HTTP Client (phần việc của Thành viên 2): module `api_client.py` giữ Token phiên đăng nhập, màn hình Đăng nhập & Đổi mật khẩu, cùng màn hình chính `HomeView` phân quyền thanh menu theo 3 vai trò.

---

## Bước 1: Tổ chức cấu hình và Module gọi API dùng chung (`config.py`, `api_client.py`)

Tạo file `desktop/config.py` lưu địa chỉ `API_BASE_URL` (mặc định `http://127.0.0.1:8000/api`, hỗ trợ đọc từ `server_config.ini` khi đóng gói `.exe`) và `desktop/api_client.py` đóng vai trò cầu nối duy nhất giữa giao diện Tkinter với Server Django REST. Lớp `ApiClient` sử dụng thư viện `requests` để gửi các phương thức `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, tự động đính kèm header `Authorization: Token <token>` sau khi đăng nhập và chuyển đổi các mã lỗi HTTP (`401`, `403`, `400`) thành thông báo tiếng Việt thân thiện qua ngoại lệ `ApiError`.

```python
class ApiClient:
    def _headers(self):
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Token {self.token}"
        return headers

    def login(self, username, password):
        data = self.post("/login/", {"username": username.strip(), "password": password})
        self.token = data.get("token")
        self.role = self._get_role(data)
        self.user_id = data.get("user_id")
        return {"token": self.token, "username": self.username, "role": self.role}
```

> **Ảnh minh họa cần chụp:** `docs/anh/P4_B01_api_client.png` *(chụp code lớp `ApiClient` trong `desktop/api_client.py` hiển thị hàm `_headers`, `_request` và `login`)*.

---

## Bước 2: Thiết kế màn hình Đăng nhập (`LoginView`)

Tạo file `desktop/views/login_view.py` thiết kế khung thẻ đăng nhập căn giữa cửa sổ (`relx=0.5, rely=0.5, anchor="center"`) với tiêu đề màu xanh `#1769AA`, ô nhập Tên đăng nhập, ô Mật khẩu kèm nút **Hiện / Ẩn** ký tự và sự kiện nhấn phím `<Return>` để đăng nhập nhanh. Khi người dùng bấm **ĐĂNG NHẬP**, giao diện khóa tạm nút bấm tránh gửi trùng, gọi `api.login(username, password)` và chỉ chuyển vào màn hình chính khi nhận đủ cả `token` lẫn `role` hợp lệ.

```python
result = api.login(username, password)
if not result.get("role"):
    raise ApiError("Không nhận được vai trò tài khoản.")
self.on_login(result)
```

> **Ảnh minh họa cần chụp:** `docs/anh/P4_B02_man_dang_nhap.png` *(chụp giao diện màn hình Đăng nhập ứng dụng Tkinter và thông báo lỗi khi nhập sai mật khẩu hoặc tài khoản bị khóa)*.

---

## Bước 3: Xây dựng chức năng Đổi mật khẩu ngay trên giao diện Đăng nhập

Trong `LoginView`, bổ sung trang `show_change_password_page()` cho phép cả 3 vai trò (`admin`, `giang_vien`, `sinh_vien`) chủ động đổi mật khẩu của mình. Giao diện kiểm tra đầy đủ các điều kiện trước khi gửi lên Server: không để trống, mật khẩu mới tối thiểu `8` ký tự, mật khẩu mới phải khác mật khẩu hiện tại và khớp với ô xác nhận, sau đó gọi `api.change_password()` (`POST /api/doi-mat-khau/`) để cập nhật mật khẩu băm trong MySQL và thu hồi token cũ.

```python
if new_password != confirm_password:
    messagebox.showwarning("Thông báo", "Mật khẩu xác nhận không khớp.")
    return
result = api.change_password(
    username=username,
    old_password=old_password,
    new_password=new_password,
    confirm_password=confirm_password,
)
```

> **Ảnh minh họa cần chụp:** `docs/anh/P4_B03_doi_mat_khau.png` *(chụp form Đổi mật khẩu trên Tkinter và hộp thoại thông báo "Đổi mật khẩu thành công")*.

---

## Bước 4: Khởi tạo cửa sổ gốc và luồng điều hướng (`main.py`)

Tạo file `desktop/main.py` khởi tạo cửa sổ `tk.Tk()` kích thước chuẩn `1200x750` (tối thiểu `1000x650`), màu nền `#F3F6FC` thống nhất cho toàn nhóm. Hàm `show_login()` và callback `on_login(result)` đảm nhiệm việc dọn sạch widget cũ (`clear_window()`), chuyển từ `LoginView` sang `HomeView` sau khi xác thực thành công, đồng thời tự động gọi `api.logout()` để hủy phiên trên Server khi người dùng bấm đăng xuất hoặc đóng cửa sổ (`WM_DELETE_WINDOW`).

> **Ảnh minh họa cần chụp:** `docs/anh/P4_B04_main_dieu_huong.png` *(chụp code hàm `main()`, `on_login()` và `show_login()` trong `desktop/main.py`)*.

---

## Bước 5: Xây dựng màn hình chính `HomeView` với Menu phân quyền 3 vai trò

Tạo file `desktop/views/home_view.py` hiển thị thanh tiêu đề phía trên (kèm họ tên và tên vai trò hiện tại ở góc phải), thanh điều hướng chức năng và vùng nội dung động `self.content`. Danh sách nút menu được sinh tự động đúng theo vai trò tài khoản đăng nhập (Admin thấy đầy đủ danh mục, tài khoản, điểm, thống kê; Giảng viên thấy lớp được phân công, nhập điểm, lịch sử, thống kê; Sinh viên chỉ thấy Trang chủ và Xem điểm cá nhân), kèm hàm `_reflow_menu()` tự xếp nút xuống dòng gọn gàng khi cửa sổ thu hẹp.

```python
if self.role == "admin":
    items = [("Trang chủ", self.show_home), ("Khoa", self.show_faculty), ...]
elif self.role == "giang_vien":
    items = [("Trang chủ", self.show_home), ("Lớp học phần được phân công", self.show_my_course_sections), ...]
else:
    items = [("Trang chủ", self.show_home), ("Xem điểm cá nhân", self.show_student_grades)]
```

> **Ảnh minh họa cần chụp:** `docs/anh/P4_B05_menu_3_vai_tro.png` *(chụp so sánh thanh menu của màn hình chính khi đăng nhập lần lượt bằng `admin`, `gv01` và `sv01`)*.
