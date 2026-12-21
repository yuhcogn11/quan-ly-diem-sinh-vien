# Phần 3: Xây dựng API với Django REST Framework, Phân quyền Token và Kiểm tra bằng Postman

Tài liệu hướng dẫn chi tiết cơ chế xác thực bằng Token (phần tự tìm hiểu mở rộng), kiểm tra phân quyền 3 vai trò ở phía Server, xây dựng đầy đủ các API nghiệp vụ và kiểm thử trực tiếp bằng Postman.

---

## Bước 1: Cấu hình xác thực bằng Token (TokenAuthentication)

*(Phần tự tìm hiểu mở rộng ngoài bài lab trên lớp)*

Khác với ứng dụng web dùng Cookie/Session trên trình duyệt, ứng dụng Desktop Tkinter giao tiếp với Server qua HTTP độc lập nên nhóm sử dụng cơ chế **Token Authentication** của gói `rest_framework.authtoken`. Trong `backend/config/settings.py`, khai báo `"rest_framework.authtoken"` vào `INSTALLED_APPS` và đặt `DEFAULT_AUTHENTICATION_CLASSES` là `TokenAuthentication`, `DEFAULT_PERMISSION_CLASSES` là `IsAuthenticated` để mặc định chặn mọi truy cập chưa đăng nhập (trả mã `401 Unauthorized`).

```python
INSTALLED_APPS = [
    ...,
    "rest_framework",
    "rest_framework.authtoken",
    "diem",
]

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}
```

Khi người dùng gửi `POST /api/login/` với `username` và `password` đúng, `LoginView` dùng `authenticate()` của Django để đối chiếu mật khẩu băm, xác định vai trò từ Django `Group` (`admin`, `giang_vien`, `sinh_vien`), sinh chuỗi khóa ngẫu nhiên 40 ký tự lưu trong bảng `authtoken_token` (`Token.objects.get_or_create(user=user)`) và trả về JSON chứa `token` cùng `role`. Từ các yêu cầu tiếp theo, ứng dụng Tkinter hoặc Postman đính kèm header `Authorization: Token <chuỗi_token>` để Server nhận diện đúng người dùng; khi đăng xuất (`POST /api/logout/`) hoặc đổi mật khẩu (`POST /api/doi-mat-khau/`), Server xóa token khỏi CSDL để thu hồi phiên ngay lập tức.

> **Ảnh minh họa cần chụp:** `docs/anh/P3_B01_login_token_postman.png` *(chụp Postman gửi `POST http://127.0.0.1:8000/api/login/` với tài khoản `gv01` / `Giangvien@123` và kết quả JSON trả về `token`, `role`, `ma_gv`)*.

---

## Bước 2: Kiểm tra phân quyền 3 vai trò tại Server (`permissions.py`)

Toàn bộ quy tắc phân quyền được kiểm tra tập trung ở `backend/diem/permissions.py` thay vì chỉ ẩn nút trên giao diện Tkinter:
1. **`RoleBasedPermission`**: Cho phép `admin` toàn quyền CRUD các danh mục; `giang_vien` chỉ được gọi phương thức đọc (`GET`) và chỉ nhìn thấy các lớp học phần được phân công cho mình; `sinh_vien` gọi vào API danh mục sẽ nhận lỗi `403 Forbidden`.
2. **`user_can_manage_section(user, lop_hoc_phan)`**: Kiểm tra trong bảng `phan_cong_giang_vien` xem giảng viên đang đăng nhập có phụ trách lớp học phần đó hay không trước khi cho phép xem điểm, nhập điểm, thống kê hoặc gửi email.

```python
def user_can_manage_section(user, lop_hoc_phan):
    role = get_user_role(user)
    if role == "admin":
        return True
    if role == "giang_vien":
        gv = resolve_giang_vien(user)
        if gv is None:
            return False
        return PhanCongGiangVien.objects.filter(
            ma_giang_vien=gv, ma_hoc_phan=lop_hoc_phan
        ).exists()
    return False
```

> **Ảnh minh họa cần chụp:** `docs/anh/P3_B02_chan_403_postman.png` *(chụp Postman dùng Token của giảng viên B `gv02` gọi `PUT http://127.0.0.1:8000/api/lophocphan/LHP_PY01/diem/` vào lớp của `gv01` và bị Server chặn với mã `403 Forbidden`)*.

---

## Bước 3: Xây dựng API CRUD và Tìm kiếm/Lọc 7 danh mục

Sử dụng `ModelViewSet` kết hợp `DefaultRouter` trong `backend/diem/views.py` và `urls.py` để cung cấp chuẩn REST (`GET`, `POST`, `PUT`, `PATCH`, `DELETE`) cho các đường dẫn `/api/khoa/`, `/api/lop/`, `/api/sinhvien/`, `/api/giangvien/`, `/api/monhoc/`, `/api/hocky/`, `/api/lophocphan/`, `/api/phan-cong-giang-vien/`, `/api/dangky/` và `/api/taikhoan/`. Các API danh sách hỗ trợ truyền query params tìm kiếm và lọc trực tiếp trên URL như `/api/sinhvien/?search=Huy&ma_lop=TT35A&ma_khoa=CNTT` hoặc `/api/lophocphan/?hocky=HK1_2627`.

> **Ảnh minh họa cần chụp:** `docs/anh/P3_B03_crud_loc_sinhvien_postman.png` *(chụp Postman gọi `GET http://127.0.0.1:8000/api/sinhvien/?ma_lop=TT35A` kèm header `Authorization: Token ...` trả về danh sách JSON)*.

---

## Bước 4: Xây dựng API Bảng điểm, Tự tính điểm, Lịch sử sửa điểm và Khóa điểm

Trong `BangDiemLopHocPhanView` (`/api/lophocphan/<ma_hp>/diem/`), lệnh `GET` tự động đồng bộ danh sách sinh viên thuộc lớp vào bảng `dang_ky` và trả về thông tin trọng số môn học kèm bảng điểm cả lớp. Lệnh `PUT` kiểm tra lớp chưa bị khóa điểm (`khoa_diem == False`), kiểm tra từng đầu điểm nằm trong đoạn `[0, 10]`, tự động tính `diem_tk` và `diem_chu` theo trọng số môn học, ghi vết thay đổi vào `lich_su_sua_diem` (xem lại qua `GET /api/lophocphan/<ma_hp>/lich-su-diem/`) và cập nhật `trang_thai_diem`. Riêng API `POST /api/lophocphan/<ma_hp>/khoa-diem/` chỉ cho phép `admin` chốt khóa bảng điểm.

Ví dụ Body JSON gửi `PUT http://127.0.0.1:8000/api/lophocphan/LHP_DB01/diem/` trên Postman:

```json
{
  "ly_do": "Nhập điểm thi cuối kỳ",
  "bang_diem": [
    {
      "ma_sv": "SV002",
      "diem_cc": 8.5,
      "diem_gk": 7.5,
      "diem_ck": 8.0,
      "ghi_chu": ""
    }
  ]
}
```

> **Ảnh minh họa cần chụp:** `docs/anh/P3_B04_nhap_diem_va_khoa_diem_postman.png` *(chụp Postman gửi `PUT /api/lophocphan/LHP_DB01/diem/` nhận về `diem_tk`, `diem_chu` tự tính, và ảnh `GET /api/lophocphan/LHP_DB01/lich-su-diem/`)*.

---

## Bước 5: Xây dựng API Thống kê, Gửi Email báo điểm và Xem điểm cá nhân

Hoàn thiện 3 nhóm API cuối cho TV3 và TV4 tích hợp:
- **`GET /api/thongke/?lophocphan=LHP_PY01`**: Trả về điểm trung bình, điểm cao nhất, thấp nhất, số lượng/tỷ lệ qua môn (`>= 4.0`) và phổ điểm theo cả điểm chữ (`A, B, C, D, F`) lẫn khoảng điểm hệ 10 để vẽ biểu đồ `matplotlib`.
- **`POST /api/lophocphan/<ma_hp>/gui-email/`**: Kết nối `smtp.gmail.com:587` (TLS) bằng mật khẩu ứng dụng Gmail (`EMAIL_HOST_PASSWORD` trong `.env`) để gửi phiếu báo điểm chi tiết tới email từng sinh viên đã có điểm tổng kết.
- **`GET /api/toi/diem/`**: Dành cho vai trò `sinh_vien` tra cứu bảng điểm các môn của chính mình cùng điểm trung bình tích lũy hệ 10, hệ 4 và tổng tín chỉ tích lũy (chặn `403` nếu cố tình truyền mã sinh viên của người khác).

> **Ảnh minh họa cần chụp:** `docs/anh/P3_B05_thongke_va_diem_ca_nhan_postman.png` *(chụp Postman gọi `GET http://127.0.0.1:8000/api/thongke/?lophocphan=LHP_PY01` và `GET http://127.0.0.1:8000/api/toi/diem/` với token của `sv01`)*.
