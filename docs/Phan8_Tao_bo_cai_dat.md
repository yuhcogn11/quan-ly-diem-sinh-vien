# Phần 8: Tích hợp Gửi Email báo điểm trên Giao diện và Tạo bộ cài đặt `setup.exe`

Tài liệu hướng dẫn từng bước tích hợp chức năng gửi email báo điểm trên giao diện Desktop Tkinter, đóng gói ứng dụng thành file thực thi độc lập bằng **PyInstaller** (kèm font tiếng Việt cho PDF) và biên dịch thành bộ cài đặt **`setup.exe`** bằng **Inno Setup 6** để cài đặt trên máy sạch chưa cài Python.

---

## Bước 1: Tích hợp nút Gửi email báo điểm trên giao diện Tkinter (`email_helper.py`)

Tạo file `desktop/views/email_helper.py` và gắn nút **Gửi email báo điểm** vào cả hai màn hình **Nhập điểm** (`grade_entry_view.py`) và **Thống kê & Báo cáo** (`statistics_view.py`). Khi người dùng chọn một sinh viên cụ thể trên bảng điểm, hộp thoại cho phép chọn gửi cho **cả lớp học phần** hoặc **chỉ gửi cho sinh viên đang chọn**, sau đó gọi `api.send_grade_emails(ma_hp)` (`POST /api/lophocphan/<ma_hp>/gui-email/`, `timeout=60` giây) để Server gửi bảng điểm qua Gmail SMTP (sử dụng App Password 16 ký tự trong `.env`) và thống kê chi tiết số lượng gửi thành công, số lượng bỏ qua.

```python
def send_grade_emails(self, ma_hp, ma_sv_list=None):
    payload = {"ma_sv_list": list(ma_sv_list)} if ma_sv_list else {}
    return self.post(f"/lophocphan/{ma_hp}/gui-email/", payload, timeout=60)
```

> **Ảnh minh họa cần chụp:** `docs/anh/P8_B01_gui_email_bao_diem.png` *(chụp hộp thoại Gửi email báo điểm trên Tkinter, thông báo gửi thành công và ảnh email báo điểm nhận được trong hộp thư Gmail)*.

---

## Bước 2: Cấu hình đường dẫn động cho bản `.exe` và file cấu hình Server ngoài (`config.py`)

Khi ứng dụng được đóng gói thành `.exe`, thư mục giải nén tài nguyên nội bộ của PyInstaller nằm tại `sys._MEIPASS`, còn thư mục chứa file `QuanLyDiemSinhVien.exe` nằm tại `Path(sys.executable).parent`. Trong `desktop/report_utils.py`, hàm `_resource_dir()` tự động đọc font tiếng Việt từ `sys._MEIPASS/fonts/`, còn `desktop/config.py` đọc địa chỉ `api_base_url` từ file `server_config.ini` đặt cạnh file `.exe`. Nhờ vậy, khi cài `setup.exe` sang một máy tính khác trong mạng LAN hôm bảo vệ, chỉ cần mở `server_config.ini` đổi IP về máy đang chạy `start_server.bat` mà không phải đóng gói lại.

```python
def _app_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent
```

> **Ảnh minh họa cần chụp:** `docs/anh/P8_B02_cau_hinh_exe_va_font.png` *(chụp code `desktop/config.py` đọc `server_config.ini` và hàm `_resource_dir()` trong `desktop/report_utils.py`)*.

---

## Bước 3: Đóng gói ứng dụng Tkinter thành `.exe` bằng PyInstaller (`QuanLyDiemSinhVien.spec`)

Tạo file cấu hình `QuanLyDiemSinhVien.spec` ở thư mục gốc dự án để PyInstaller gom toàn bộ mã nguồn trong `desktop/`, các thư viện giao diện – biểu đồ – báo cáo (`tkinter`, `requests`, `openpyxl`, `reportlab`, `matplotlib`), file `server_config.ini` và bộ font TrueType tiếng Việt (`times.ttf`, `timesbd.ttf`, `timesi.ttf`, `timesbi.ttf`) vào thư mục `fonts/`. Chế độ `console=False` giúp tắt cửa sổ dòng lệnh đen phía sau ứng dụng Desktop, đồng thời loại bỏ (`excludes`) các gói chỉ dùng ở phía Server như `django`, `rest_framework`, `pymysql` để giảm dung lượng bộ cài.

```bat
.venv\Scripts\python.exe -m PyInstaller QuanLyDiemSinhVien.spec --noconfirm --clean
```

Sau khi lệnh chạy xong, kiểm tra chạy thử trực tiếp file `dist\QuanLyDiemSinhVien\QuanLyDiemSinhVien.exe` để xác nhận các màn hình, biểu đồ `matplotlib` và xuất PDF tiếng Việt hoạt động đầy đủ.

> **Ảnh minh họa cần chụp:** `docs/anh/P8_B03_pyinstaller_build.png` *(chụp nội dung `QuanLyDiemSinhVien.spec` và cửa sổ lệnh chạy PyInstaller báo `Building COLLECT COLLECT-00.toc completed successfully`)*.

---

## Bước 4: Đóng gói thành bộ cài đặt `setup.exe` bằng Inno Setup 6 (`installer/setup.iss`)

Cài đặt phần mềm miễn phí **Inno Setup 6** (tải tại https://jrsoftware.org/isdl.php), sau đó sử dụng kịch bản `installer/setup.iss` (hoặc nhấp đúp chạy thẳng file `build_installer.bat` ở thư mục gốc). Kịch bản Inno Setup nén toàn bộ thư mục `dist\QuanLyDiemSinhVien\*` bằng thuật toán `lzma2`, thiết lập quyền cài đặt linh hoạt (`PrivilegesRequired=lowest` để cài được cả trên máy phòng thực hành không có quyền Admin), tự tạo shortcut ngoài màn hình Desktop, trong Start Menu và trình gỡ cài đặt (Uninstall).

```iss
[Setup]
AppName=Quản lý điểm thi sinh viên
AppVersion=1.0.0
DefaultDirName={autopf}\QuanLyDiemSinhVien
OutputDir=Output
OutputBaseFilename=setup
Compression=lzma2/fast

[Files]
Source: "..\dist\QuanLyDiemSinhVien\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
```

Kết quả biên dịch tạo ra file cài đặt duy nhất tại đường dẫn **`installer\Output\setup.exe`**.

> **Ảnh minh họa cần chụp:** `docs/anh/P8_B04_inno_setup_compile.png` *(chụp cửa sổ Inno Setup Compiler biên dịch `installer/setup.iss` thành công ra file `installer/Output/setup.exe`)*.

---

## Bước 5: Cài đặt và kiểm thử `setup.exe` trên máy sạch (chưa cài Python)

Chép file `installer\Output\setup.exe` sang một máy tính Windows chưa cài đặt Python ( trong khi máy chủ đang chạy `start_server.bat`). Nhấp đúp `setup.exe` → bấm **Next** → tích chọn **"Tạo biểu tượng ngoài màn hình Desktop"** → bấm **Install** → **Finish** để mở ứng dụng. Nếu máy sạch kết nối với máy chạy Server qua mạng LAN, mở file `server_config.ini` trong thư mục cài đặt để điền IP LAN của máy Server (cần thêm IP đó vào `ALLOWED_HOSTS` và chạy `runserver 0.0.0.0:8000` ở máy Server), sau đó đăng nhập và kiểm tra xuất thử phiếu điểm PDF tiếng Việt.

> **Ảnh minh họa cần chụp:** `docs/anh/P8_B05_cai_thu_setup_exe.png` *(chụp trình cài đặt Wizard của `setup.exe`, biểu tượng ứng dụng ngoài Desktop và ứng dụng mở lên chạy bình thường trên máy thử nghiệm)*.
