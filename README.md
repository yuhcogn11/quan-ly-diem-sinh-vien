# Quản lý điểm thi sinh viên

Bài tập lớn môn Lập trình phát triển ứng dụng Python (Đề tài 6), lớp Python.2 K1-2627, Trường Đại học Thăng Long. Giảng viên: ThS. Nguyễn Hùng Cường.

Ứng dụng desktop Python quản lý và nhập điểm thi sinh viên: CRUD, tìm kiếm, nhập điểm, đăng nhập, thống kê điểm, xuất báo cáo, phân quyền và bộ cài đặt.

**Mục lục**

1. [Kiến trúc](#1-kiến-trúc)
2. [Phân công và tiến độ](#2-phân-công-và-tiến-độ)
3. [Cài đặt lần đầu (làm 1 lần trên mỗi máy)](#3-cài-đặt-lần-đầu-làm-1-lần-trên-mỗi-máy)
4. [Chạy ứng dụng hằng ngày](#4-chạy-ứng-dụng-hằng-ngày)
5. [Làm việc nhóm với Git](#5-làm-việc-nhóm-với-git)
6. [Lỗi thường gặp và cách sửa](#6-lỗi-thường-gặp-và-cách-sửa)
7. [Cấu trúc thư mục](#7-cấu-trúc-thư-mục)
8. [Danh sách API](#8-danh-sách-api)

---

## 1. Kiến trúc

```
Ứng dụng Tkinter (desktop/)  --HTTP, JSON, token-->  API Django REST (backend/)  --Django ORM-->  MySQL
                                                              |
                                                              +--> Gmail (gửi email báo điểm)
```

- App Tkinter **không** kết nối thẳng MySQL. Mọi thao tác đi qua API, nên app không giữ mật khẩu CSDL và quyền được kiểm tra một chỗ duy nhất ở server.
- Vì vậy luôn phải **chạy server trước, rồi mới mở app**.

Phân quyền:

| Vai trò | Được làm |
| --- | --- |
| Admin | Toàn quyền: tài khoản, danh mục, lớp học phần, nhập và khóa điểm, thống kê, báo cáo |
| Giảng viên | Nhập điểm, thống kê, xuất báo cáo cho **lớp học phần mình phụ trách** |
| Sinh viên | Xem và xuất phiếu điểm của chính mình |

---

## 2. Phân công và tiến độ

Mỗi người làm trọn một mảng, từ code đến phần tài liệu hướng dẫn của mảng đó.

| Thành viên | Mảng phụ trách | Việc chính | Tài liệu hướng dẫn | Báo cáo, slide |
| --- | --- | --- | --- | --- |
| TV1 – Phạm Gia Huy (trưởng nhóm) | Backend + MySQL, tích hợp | Model, migrate, đăng nhập token, phân quyền, API CRUD/điểm/thống kê/email, duyệt Pull Request | Phần 1–3 | Chương 1–2 |
| TV2 | Giao diện khung, danh mục | `api_client.py`, đăng nhập, màn chính theo vai trò, CRUD 6 danh mục, tìm kiếm | Phần 4–5 | Chương 3 (CRUD) |
| TV3 | Nhập điểm | Bảng nhập điểm trên Treeview, kiểm tra 0–10, tính điểm, nhập từ Excel, khóa điểm, lịch sử sửa | Phần 6 | Chương 3 (nhập điểm) |
| TV4 | Thống kê, báo cáo, đóng gói | Biểu đồ matplotlib, xuất Excel và PDF, PyInstaller + Inno Setup | Phần 7–8 | Chương 4, ghép báo cáo và slide |

Các mốc kiểm tra (bảo vệ dự kiến 30/12/2026):

| Mốc | Hạn | Điều kiện đạt |
| --- | --- | --- |
| M1 Chốt API và CSDL | 18/12 | Repo chạy được trên máy cả 4 người; MySQL đã có bảng; danh sách API được cả nhóm đồng ý |
| M2 CRUD chạy với API thật | 22/12 | Đăng nhập 3 vai trò; CRUD và tìm kiếm 6 danh mục lưu được vào MySQL |
| M3 Đủ chức năng | 26/12 | Nhập điểm, khóa điểm, thống kê, xuất Excel/PDF, gửi email đều chạy; từ đây chỉ sửa lỗi |
| M4 Nộp bản mềm | 29/12 | `setup.exe` cài được trên máy sạch; báo cáo, tài liệu và slide hoàn chỉnh |

Kế hoạch chi tiết theo ngày nằm trong tài liệu kế hoạch nhóm (link gửi trong nhóm Zalo).

---

## 3. Cài đặt lần đầu (làm 1 lần trên mỗi máy)

### 3.1. Cài phần mềm cần có

| Phần mềm | Phiên bản | Tải ở đâu | Lưu ý khi cài |
| --- | --- | --- | --- |
| Python | 3.12 (3.11–3.13 đều được) | https://www.python.org/downloads/ | **Windows: tick ô "Add python.exe to PATH"** ở màn hình đầu tiên |
| MySQL Server | 8.0 | https://dev.mysql.com/downloads/installer/ | Chọn "Server only" hoặc "Developer Default"; **ghi nhớ mật khẩu root** đặt lúc cài |
| Git | bản mới nhất | https://git-scm.com/downloads | Để mặc định, bấm Next đến hết |
| PyCharm hoặc VS Code | tùy chọn | | Dùng để sửa code |

Đã có XAMPP thì có thể dùng MySQL/MariaDB của XAMPP thay cho MySQL Server (bật MySQL trong XAMPP Control Panel; mật khẩu root mặc định để trống).

Kiểm tra đã cài đúng: mở **Command Prompt** (Windows) hoặc **Terminal** (macOS/Linux) và gõ:

```bash
python --version      # macOS/Linux có thể phải gõ python3
git --version
mysql --version       # nếu báo không tìm thấy lệnh: xem mục 6, lỗi số 2
```

### 3.2. Tải code về máy

```bash
git clone https://github.com/yuhcogn11/quan-ly-diem-sinh-vien.git
cd quan-ly-diem-sinh-vien
```

### 3.3. Tạo môi trường ảo và cài thư viện

Windows (Command Prompt):

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Windows (PowerShell): giống trên nhưng dòng kích hoạt là `.venv\Scripts\Activate.ps1`. Nếu báo lỗi "running scripts is disabled", xem mục 6, lỗi số 3.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Kích hoạt thành công thì đầu dòng lệnh có chữ `(.venv)`. **Mỗi lần mở cửa sổ lệnh mới đều phải chạy lại dòng kích hoạt.**

Dùng PyCharm: File → Settings → Project → Python Interpreter → Add Interpreter → Existing → chọn `.venv\Scripts\python.exe`.

### 3.4. Tạo cơ sở dữ liệu

Cách 1, dòng lệnh (gõ trong thư mục `quan-ly-diem-sinh-vien`):

```bash
mysql -u root -p < database.sql
```

Cách 2, MySQL Workbench hoặc phpMyAdmin: mở file `database.sql`, bấm chạy (Execute). Hoặc chạy đúng một câu lệnh:

```sql
CREATE DATABASE IF NOT EXISTS qldiem CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 3.5. Khai báo mật khẩu MySQL của máy mình

Copy file `.env.example` thành `.env` (cùng thư mục):

```bash
copy .env.example .env      # Windows
cp .env.example .env        # macOS/Linux
```

Mở `.env`, điền mật khẩu root MySQL vào dòng `DB_PASSWORD=` (XAMPP thì để trống). Ví dụ:

```
DB_NAME=qldiem
DB_USER=root
DB_PASSWORD=matkhaucuaban
DB_HOST=127.0.0.1
DB_PORT=3306
```

File `.env` là riêng của từng máy và **không bao giờ đưa lên GitHub** (đã chặn sẵn trong `.gitignore`).

### 3.6. Tạo bảng và tài khoản admin

```bash
cd backend
python manage.py migrate
python manage.py createsuperuser
```

`migrate` in ra một loạt dòng `Applying ... OK` là thành công. `createsuperuser` hỏi tên đăng nhập, email (có thể bỏ trống) và mật khẩu; khi gõ mật khẩu màn hình không hiện ký tự, đó là bình thường.

---

## 4. Chạy ứng dụng hằng ngày

Luôn theo thứ tự: **MySQL đang chạy → server Django → app Tkinter.**

**Bước 1. Chạy server**

- Windows: nhấp đúp file `start_server.bat` ở thư mục gốc. File này tự kích hoạt `.venv` nếu có.
- Hoặc gõ lệnh (đã kích hoạt `.venv`):

  ```bash
  cd backend
  python manage.py runserver
  ```

Thấy dòng `Starting development server at http://127.0.0.1:8000/` là được. **Để nguyên cửa sổ này**, đóng là server tắt.

Kiểm tra nhanh trên trình duyệt:

- http://127.0.0.1:8000/api/ping/ → hiện `{"status": "ok"}`
- http://127.0.0.1:8000/admin/ → đăng nhập bằng tài khoản admin vừa tạo

**Bước 2. Chạy app**

Mở cửa sổ lệnh thứ hai, kích hoạt `.venv`, rồi:

```bash
cd desktop
python main.py
```

Bấm "Kiểm tra kết nối server": thông báo "Kết nối server thành công!" là cả hệ thống đã chạy.

**Kiểm tra API bằng Postman** (như lab RestFramework của thầy): gửi `POST http://127.0.0.1:8000/api/login/`, Body chọn `form-data` hoặc `raw JSON` với `username` và `password` → nhận về `token`. Các API khác thêm header `Authorization: Token <token>`.

**Làm giao diện khi API chưa xong**: đặt `USE_FAKE_DATA = True` trong `desktop/config.py`; khi đó đăng nhập bằng tên bất kỳ là vào được với quyền admin.

---

## 5. Làm việc nhóm với Git

Lần đầu trên mỗi máy, khai báo tên và email (dùng đúng email tài khoản GitHub):

```bash
git config --global user.name "Ho Ten"
git config --global user.email "email-github-cua-ban@gmail.com"
```

Mỗi người làm trên **nhánh riêng**, không sửa thẳng trên `main`:

| Thành viên | Nhánh |
| --- | --- |
| TV1 | `tv1-backend` |
| TV2 | `tv2-crud` |
| TV3 | `tv3-nhapdiem` |
| TV4 | `tv4-baocao` |

Bắt đầu nhánh (làm 1 lần):

```bash
git checkout -b tv2-crud
```

Mỗi ngày:

```bash
git checkout main
git pull                      # lấy code mới nhất của cả nhóm
git checkout tv2-crud
git merge main                # đưa code mới vào nhánh mình
# ... sửa code ...
git add .
git commit -m "Them man CRUD sinh vien"
git push -u origin tv2-crud   # lần sau chỉ cần: git push
```

Xong một phần việc: lên GitHub, bấm **Compare & pull request** để gộp vào `main`; TV1 xem và bấm Merge.

Quy tắc:

- Đẩy code ít nhất mỗi ngày một lần, không dồn đến cuối.
- Không đưa lên GitHub: `.env`, `.venv/`, `build/`, `dist/` (đã chặn trong `.gitignore`).
- Thêm thư viện mới thì ghi vào `requirements.txt` và báo nhóm; người khác chạy lại `pip install -r requirements.txt`.
- Ai sửa model thì chạy `python manage.py makemigrations` và đẩy cả thư mục `backend/diem/migrations/`; người khác pull về chạy `python manage.py migrate`.

---

## 6. Lỗi thường gặp và cách sửa

| # | Lỗi hiện ra | Nguyên nhân | Cách sửa |
| --- | --- | --- | --- |
| 1 | `'python' is not recognized...` | Cài Python chưa tick "Add to PATH" | Cài lại Python và tick ô đó; hoặc dùng lệnh `py` thay cho `python` |
| 2 | `'mysql' is not recognized...` | Thư mục MySQL chưa có trong PATH | Dùng MySQL Workbench hoặc phpMyAdmin để chạy `database.sql` (mục 3.4 cách 2); hoặc gõ đường dẫn đầy đủ `"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p < database.sql` |
| 3 | PowerShell: `running scripts is disabled on this system` | PowerShell chặn script | Chạy `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` rồi gõ `Y`; hoặc dùng Command Prompt với `.venv\Scripts\activate` |
| 4 | `No module named 'django'` (hoặc `rest_framework`, `requests`, `pymysql`) | Chưa kích hoạt `.venv`, hoặc chưa cài thư viện | Kích hoạt `.venv` (mục 3.3), rồi `pip install -r requirements.txt` |
| 5 | `(1045, "Access denied for user 'root'@'localhost'")` | Sai mật khẩu MySQL trong `.env` | Sửa `DB_PASSWORD` trong `.env` cho đúng mật khẩu root lúc cài MySQL |
| 6 | `(1049, "Unknown database 'qldiem'")` | Chưa tạo CSDL | Làm lại mục 3.4 |
| 7 | `(2003, "Can't connect to MySQL server on '127.0.0.1'")` | MySQL chưa chạy | Windows: mở Services (`services.msc`), Start dịch vụ MySQL80; XAMPP: bấm Start ở dòng MySQL |
| 8 | `cryptography package is required for sha256_password or caching_sha2_password` | Thiếu thư viện mã hóa cho MySQL 8 | `pip install cryptography` (đã có trong `requirements.txt`) |
| 9 | `Error: That port is already in use.` | Đang có một server khác chạy cổng 8000 | Đóng cửa sổ server cũ; hoặc chạy `python manage.py runserver 8001` và sửa `API_BASE_URL` trong `desktop/config.py` thành cổng 8001 |
| 10 | App báo "Không kết nối được server" | Chưa chạy server, hoặc đã đóng cửa sổ server | Làm Bước 1 ở mục 4, để nguyên cửa sổ server |
| 11 | App báo "Sai tên đăng nhập hoặc mật khẩu" | Gõ sai, hoặc máy này chưa tạo tài khoản | Mỗi máy có CSDL riêng: chạy `python manage.py createsuperuser` trên máy mình |
| 12 | `You have N unapplied migration(s)` | Có người sửa model, máy mình chưa cập nhật bảng | `cd backend` rồi `python manage.py migrate` |
| 13 | `No module named '_tkinter'` (macOS/Linux) | Python cài thiếu Tkinter | macOS: cài Python từ python.org; Ubuntu: `sudo apt install python3-tk` |
| 14 | `git push` báo `rejected ... fetch first` | Trên GitHub có code mới hơn máy mình | `git pull` rồi `git push` lại |
| 15 | `git push` báo `Permission denied` hoặc `403` | Chưa được mời vào repo | Nhờ TV1 mời qua Settings → Collaborators, rồi bấm Accept trong email mời |
| 16 | Chữ tiếng Việt bị lỗi trong cửa sổ `start_server.bat` | Bảng mã của cửa sổ lệnh | Không ảnh hưởng chương trình; file đã đặt sẵn `chcp 65001` |

Gặp lỗi khác: chụp màn hình toàn bộ thông báo lỗi gửi vào nhóm Zalo.

---

## 7. Cấu trúc thư mục

```
quan-ly-diem-sinh-vien/
├── backend/                 server Django REST (TV1)
│   ├── config/              cài đặt: settings.py (MySQL, REST, email), urls.py
│   ├── diem/                app chính: models, serializers, views, urls
│   └── manage.py
├── desktop/                 app Tkinter (TV2, TV3, TV4)
│   ├── main.py              chạy app
│   ├── api_client.py        mọi màn hình gọi API qua file này
│   ├── config.py            địa chỉ server, chế độ dữ liệu giả
│   └── views/               mỗi màn hình một file
├── docs/                    tài liệu hướng dẫn từng phần, ảnh chụp trong docs/anh/
├── database.sql             tạo CSDL qldiem
├── .env.example             mẫu file cấu hình riêng của từng máy
├── requirements.txt         thư viện Python
└── start_server.bat         chạy server trên Windows
```

---

## 8. Danh sách API

| Phương thức | Đường dẫn | Vai trò | Việc làm | Trạng thái |
| --- | --- | --- | --- | --- |
| GET | `/api/ping/` | Không cần đăng nhập | Kiểm tra server | Đã có |
| POST | `/api/login/` | Tất cả | Trả về token (sau thêm vai trò) | Đã có |
| GET, POST | `/api/sinhvien/` | Admin (Giảng viên chỉ GET) | Danh sách có lọc, tìm kiếm; thêm mới | Chưa |
| GET, PUT, DELETE | `/api/sinhvien/<id>/` | Admin | Xem, sửa, xóa | Chưa |
| Giống sinh viên | `/api/khoa/`, `/api/lop/`, `/api/giangvien/`, `/api/monhoc/`, `/api/hocky/`, `/api/lophocphan/` | Như trên | CRUD danh mục | Chưa |
| GET, PUT | `/api/lophocphan/<id>/diem/` | Admin, GV phụ trách | Lấy và lưu bảng điểm | Chưa |
| POST | `/api/lophocphan/<id>/khoa-diem/` | Admin | Khóa điểm | Chưa |
| GET | `/api/thongke/?lophocphan=<id>` | Admin, GV phụ trách | Số liệu thống kê | Chưa |
| POST | `/api/lophocphan/<id>/gui-email/` | Admin, GV phụ trách | Gửi email báo điểm | Chưa |
| GET | `/api/toi/diem/` | Sinh viên | Điểm của chính mình | Chưa |

Đổi đường dẫn hoặc dữ liệu trả về của API sau ngày 18/12 phải báo cả nhóm.

Cách tính điểm: tổng kết = 10% chuyên cần + 30% giữa kỳ + 60% cuối kỳ (trọng số lưu theo từng môn). Điểm chữ: A từ 8.5, B từ 7.0, C từ 5.5, D từ 4.0, dưới 4.0 là F.
