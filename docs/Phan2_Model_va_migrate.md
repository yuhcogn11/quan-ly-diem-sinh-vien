# Phần 2: Xây dựng Model, Migrate sang MySQL và Trang quản trị Admin

Tài liệu hướng dẫn thiết kế các lớp Model trong Django ORM ánh xạ sang các bảng MySQL, chạy lệnh `makemigrations` / `migrate`, cấu hình trang quản trị Django Admin và nạp dữ liệu mẫu.

---

## Bước 1: Thiết kế các bảng danh mục và liên kết tài khoản (`models.py`)

Trong file `backend/diem/models.py`, xây dựng các model danh mục cốt lõi gồm `Khoa` (`khoa`), `Lop` (`lop`), `SinhVien` (`sinh_vien`), `GiangVien` (`giang_vien`), `MonHoc` (`mon_hoc`), `HocKy` (`hoc_ky`), `LopHocPhan` (`lop_hoc_phan`) và `PhanCongGiangVien` (`phan_cong_giang_vien`). Bảng `MonHoc` lưu riêng 3 trọng số điểm (`trong_so_cc`, `trong_so_gk`, `trong_so_ck`, mặc định `0.100 / 0.300 / 0.600`), còn `SinhVien` và `GiangVien` có khóa ngoại 1–1 (`OneToOneField`) tới bảng `auth_user` của Django để phân quyền theo tài khoản đăng nhập.

```python
class MonHoc(models.Model):
    ma_mon = models.CharField(max_length=20, primary_key=True)
    ten_mon = models.CharField(max_length=150)
    so_tin_chi = models.PositiveSmallIntegerField()
    ma_khoa = models.ForeignKey(Khoa, on_delete=models.PROTECT, db_column="ma_khoa", related_name="ds_mon_hoc")
    trong_so_cc = models.DecimalField(max_digits=5, decimal_places=3, default=0.100)
    trong_so_gk = models.DecimalField(max_digits=5, decimal_places=3, default=0.300)
    trong_so_ck = models.DecimalField(max_digits=5, decimal_places=3, default=0.600)
    trang_thai = models.BooleanField(default=True)

    class Meta:
        db_table = "mon_hoc"
```

> **Ảnh minh họa cần chụp:** `docs/anh/P2_B01_model_danh_muc.png` *(chụp code các lớp danh mục và `MonHoc`, `LopHocPhan` trong `backend/diem/models.py`)*.

---

## Bước 2: Thiết kế các bảng Đăng ký, Điểm và Lịch sử sửa điểm

Tiếp tục khai báo 3 bảng nghiệp vụ chấm điểm trong `backend/diem/models.py`: `DangKy` (`dang_ky` – gắn sinh viên vào lớp học phần với ràng buộc duy nhất `uq_dang_ky_hp_sv`), `Diem` (`diem` – lưu điểm chuyên cần, giữa kỳ, cuối kỳ từ `0..10`) và `LichSuSuaDiem` (`lich_su_sua_diem` – lưu người sửa, thời điểm, điểm cũ, điểm mới và lý do). Phương thức `save()` của `Diem` tự động gọi hàm `tinh_diem_tong_ket_va_chu()` ở phía Server theo trọng số từng môn và quy đổi điểm chữ (`A >= 8.5`, `B >= 7.0`, `C >= 5.5`, `D >= 4.0`, `< 4.0` là `F`).

```python
def tinh_diem_tong_ket_va_chu(diem_cc, diem_gk, diem_ck, mon_hoc=None):
    if diem_cc is None or diem_gk is None or diem_ck is None:
        return None, ""
    w_cc, w_gk, w_ck = normalize_weights(
        mon_hoc.trong_so_cc, mon_hoc.trong_so_gk, mon_hoc.trong_so_ck
    )
    raw = Decimal(str(diem_cc)) * w_cc + Decimal(str(diem_gk)) * w_gk + Decimal(str(diem_ck)) * w_ck
    diem_tk = raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    diem_chu = quy_doi_diem_chu(diem_tk)
    return diem_tk, diem_chu
```

> **Ảnh minh họa cần chụp:** `docs/anh/P2_B02_model_diem_lich_su.png` *(chụp code `DangKy`, `Diem`, `LichSuSuaDiem` và hàm tính điểm tổng kết trong `backend/diem/models.py`)*.

---

## Bước 3: Sinh file Migration và ánh xạ bảng sang MySQL

Mở cửa sổ lệnh tại thư mục `backend/` (đã kích hoạt `.venv`), chạy `makemigrations` để Django ghi nhận thay đổi cấu trúc model thành các file trong `backend/diem/migrations/`, sau đó chạy `migrate` để tạo toàn bộ bảng vật lý kèm khóa chính, khóa ngoại trên MySQL. Mở MySQL Workbench kiểm tra lại danh sách 10 bảng nghiệp vụ cùng các bảng xác thực của Django đã xuất hiện đầy đủ trong schema `qldiem`.

```bat
cd backend
python manage.py makemigrations
python manage.py migrate
```

> **Ảnh minh họa cần chụp:** `docs/anh/P2_B03_chay_migrate_mysql.png` *(chụp kết quả `Applying diem.0006_dangky_diem_lichsu... OK` và danh sách bảng trong MySQL Workbench)*.

---

## Bước 4: Cấu hình trang quản trị Django Admin (`admin.py`)

Đăng ký toàn bộ 10 model vào `backend/diem/admin.py` kèm cấu hình `list_display`, `search_fields`, `list_filter` và khóa chỉ đọc (`readonly_fields`) cho các cột tự tính như `diem_tk`, `diem_chu` cũng như bảng vết `LichSuSuaDiem`. Nhờ vậy, khi bảo vệ đồ án, nhóm có thể mở trực tiếp `http://127.0.0.1:8000/admin/` để đối chiếu dữ liệu thật trong MySQL, kiểm tra mật khẩu đã được băm (`pbkdf2_sha256$...`) và theo dõi nhật ký sửa điểm.

> **Ảnh minh họa cần chụp:** `docs/anh/P2_B04_trang_django_admin.png` *(chụp giao diện `http://127.0.0.1:8000/admin/` hiển thị đầy đủ các bảng của ứng dụng Quản lý điểm)*.

---

## Bước 5: Khởi tạo và đồng bộ dữ liệu mẫu bằng lệnh `seed_data`

Xây dựng custom management command tại `backend/diem/management/commands/seed_data.py` giúp tạo sẵn 3 nhóm quyền (`admin`, `giang_vien`, `sinh_vien`), các tài khoản mẫu, danh mục khoa – lớp – môn – học kỳ – sinh viên – lớp học phần và điểm mẫu đủ các mức `A, B, C, D, F`. Lệnh này dùng `get_or_create` nên hoàn toàn an toàn với dữ liệu có sẵn: tự động nối tài khoản với hồ sơ giảng viên/sinh viên trùng mã hoặc email, đồng thời tự động đồng bộ sinh viên cùng `ma_lop` vào bảng `dang_ky`.

```bat
cd backend
python manage.py seed_data
```

> **Ảnh minh họa cần chụp:** `docs/anh/P2_B05_seed_data_thanh_cong.png` *(chụp thông báo chạy `python manage.py seed_data` thành công và bảng điểm mẫu trong Admin/MySQL)*.
