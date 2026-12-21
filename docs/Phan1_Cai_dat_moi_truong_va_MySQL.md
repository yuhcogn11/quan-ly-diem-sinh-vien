# Phần 1: Cài đặt môi trường và kết nối MySQL

Tài liệu hướng dẫn từng bước thiết lập môi trường phát triển Python, môi trường ảo `.venv`, cấu hình MySQL Server 8.0 và khởi tạo project Django REST Framework theo mô hình Client–Server.

---

## Bước 1: Kiểm tra cài đặt Python và MySQL Server

Mở cửa sổ **Command Prompt** (hoặc **PowerShell**) trên Windows để kiểm tra phiên bản Python (khuyến nghị Python 3.11–3.14) và dịch vụ MySQL Server 8.0 đang hoạt động ở cổng `3306`. Khi cài đặt Python trên Windows, cần tích chọn ô **"Add python.exe to PATH"** để gọi được lệnh `python` ở mọi thư mục. Ghi nhớ mật khẩu tài khoản `root` của MySQL đã đặt trong lúc cài đặt để khai báo cho Backend ở bước sau.

```bat
python --version
sc query MySQL80
```

> **Ảnh minh họa cần chụp:** `docs/anh/P1_B01_kiem_tra_python_mysql.png` *(chụp cửa sổ dòng lệnh hiển thị phiên bản Python và trạng thái `RUNNING` của dịch vụ `MySQL80`)*.

---

## Bước 2: Tạo môi trường ảo `.venv` và cài đặt thư viện

Tại thư mục gốc của dự án `quan-ly-diem-sinh-vien`, tạo môi trường ảo `.venv` để cô lập bộ thư viện của nhóm và cài đặt đầy đủ các gói trong `requirements.txt`. Dự án sử dụng `Django`, `djangorestframework`, `PyMySQL` và `cryptography` cho phía Server API, cùng `requests`, `openpyxl`, `reportlab`, `matplotlib`, `pyinstaller` cho phía ứng dụng Desktop Tkinter.

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

> **Ảnh minh họa cần chụp:** `docs/anh/P1_B02_cai_thu_vien_venv.png` *(chụp dòng lệnh có tiền tố `(.venv)` và thông báo `Successfully installed ...`)*.

---

## Bước 3: Khởi tạo cơ sở dữ liệu `qldiem` trên MySQL

Tạo cơ sở dữ liệu `qldiem` sử dụng bảng mã tiếng Việt `utf8mb4_unicode_ci` bằng cách chạy file `database.sql` trên MySQL Workbench hoặc bằng dòng lệnh `mysql`. File `database.sql` được thiết kế với cú pháp an toàn (`CREATE DATABASE IF NOT EXISTS`, `CREATE TABLE IF NOT EXISTS`, `INSERT IGNORE`) nên vừa dùng để dựng mới hoàn toàn kèm dữ liệu mẫu, vừa không làm mất dữ liệu có sẵn trên máy.

```bat
"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database.sql
```

Hoặc mở MySQL Workbench và chạy câu lệnh tạo CSDL trống trước khi migrate:

```sql
CREATE DATABASE IF NOT EXISTS qldiem CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

> **Ảnh minh họa cần chụp:** `docs/anh/P1_B03_tao_csdl_qldiem.png` *(chụp MySQL Workbench hiển thị schema `qldiem` với bảng mã `utf8mb4`)*.

---

## Bước 4: Cấu hình biến môi trường `.env` và PyMySQL

Sao chép file `.env.example` thành `.env` ở thư mục gốc dự án rồi điền mật khẩu MySQL của máy cá nhân vào dòng `DB_PASSWORD=` (file `.env` đã được chặn trong `.gitignore` nên mật khẩu riêng của từng máy không bị đẩy lên GitHub). Trong `backend/config/__init__.py`, dự án nạp `PyMySQL` thay cho `mysqlclient` để mọi máy Windows trong nhóm đều cài đặt và kết nối MySQL 8.0 mà không cần trình biên dịch C++.

```ini
DB_NAME=qldiem
DB_USER=root
DB_PASSWORD=mat_khau_mysql_cua_ban
DB_HOST=127.0.0.1
DB_PORT=3306
DJANGO_SECRET_KEY=khoa-bi-mat-nhom-btl-python
EMAIL_HOST_USER=email_nhom@gmail.com
EMAIL_HOST_PASSWORD=mat_khau_ung_dung_16_ky_tu
```

Đoạn cầu nối `PyMySQL` trong `backend/config/__init__.py`:

```python
try:
    import MySQLdb  # noqa: F401
except ImportError:
    import pymysql
    pymysql.version_info = (2, 2, 1, "final", 0)
    pymysql.install_as_MySQLdb()
```

> **Ảnh minh họa cần chụp:** `docs/anh/P1_B04_cau_hinh_env_settings.png` *(chụp cấu hình `DATABASES` trong `backend/config/settings.py` và `backend/config/__init__.py`)*.

---

## Bước 5: Chạy thử Server bằng `start_server.bat`

Nhấp đúp file `start_server.bat` ở thư mục gốc (hoặc chạy `python manage.py runserver` trong thư mục `backend/`). Script tự động kích hoạt `.venv`, kiểm tra cập nhật bảng bằng `migrate`, đồng bộ dữ liệu hiện có và mở API Server tại địa chỉ `http://127.0.0.1:8000`. Mở trình duyệt truy cập `http://127.0.0.1:8000/api/ping/` thấy kết quả `{"status": "ok"}` nghĩa là kết nối Django – MySQL đã sẵn sàng.

> **Ảnh minh họa cần chụp:** `docs/anh/P1_B05_chay_server_ping.png` *(chụp cửa sổ `start_server.bat` đang chạy song song với trình duyệt hiện `{"status": "ok"}`)*.
