# Phần 6: Chức năng Nhập điểm thi, Nhập từ Excel, Khóa điểm và Xem điểm Sinh viên

Tài liệu hướng dẫn từng bước xây dựng phân hệ nhập và quản lý điểm thi trên ứng dụng Desktop Tkinter (phần việc của Thành viên 3): chọn lớp học phần, sửa điểm trực tiếp trên bảng `Treeview`, kiểm tra điểm `0–10` và tự tính điểm tổng kết, nhập hàng loạt từ Excel, khóa điểm, xem lịch sử sửa điểm và màn hình xem điểm cá nhân của sinh viên.

---

## Bước 1: Thiết kế màn hình chọn lớp học phần và bảng điểm (`GradeEntryView`)

Tạo file `desktop/views/grade_entry_view.py` và tích hợp vào menu chính trong `desktop/views/home_view.py` cho cả vai trò `admin` và `giang_vien`. Khi mở màn hình, ứng dụng gọi `GET /api/hocky/` và `GET /api/lophocphan/` để nạp danh sách lớp học phần (với giảng viên, Server tự lọc chỉ trả về các lớp được phân công) rồi gọi `GET /api/lophocphan/<ma_hp>/diem/` để hiển thị bảng sinh viên, trọng số môn học và trạng thái khóa điểm. Ngoài ra, trên màn hình `MyCourseSectionsView`, giảng viên có thể nhấp đúp một lớp học phần để chuyển thẳng sang bảng nhập điểm của lớp đó.

```python
resp = api.get(f"/lophocphan/{ma_hp}/diem/")
self.current_section = resp.get("lop_hoc_phan") or self.filtered_sections[idx]
raw_rows = resp.get("bang_diem", [])
self.rows = [dict(r) for r in raw_rows if isinstance(r, dict)]
```

> **Ảnh minh họa cần chụp:** `docs/anh/P6_B01_chon_lop_va_bang_diem.png` *(chụp code `load_grades_for_selected_section` và giao diện màn hình Nhập điểm hiển thị danh sách sinh viên của lớp `LHP_DB01`)*.

---

## Bước 2: Sửa điểm trực tiếp trên `Treeview`, kiểm tra `0–10` và tự tính điểm tổng kết

Trong `desktop/grade_utils.py`, xây dựng các hàm `parse_score()`, `calculate_final_grade()` và `to_letter_grade()` đồng bộ công thức với Backend để kiểm tra điểm nằm trong đoạn `[0, 10]` và tự tính tạm điểm tổng kết, điểm chữ ngay khi nhập. Trên `GradeEntryView`, bắt sự kiện nhấp đúp (`<Double-1>`) hoặc phím `F2` vào các cột `Điểm CC`, `Điểm GK`, `Điểm CK`, `Ghi chú` để đặt một ô `tk.Entry` khớp tọa độ `self.tree.bbox(item_id, col_key)`, hỗ trợ phím `Tab` chuyển nhanh sang ô kế tiếp. Khi bấm **Lưu bảng điểm**, ứng dụng gửi các dòng thay đổi kèm lý do qua `PUT /api/lophocphan/<ma_hp>/diem/` để Server xác thực lại, lưu MySQL và ghi lịch sử sửa điểm.

```python
def calculate_final_grade(diem_cc, diem_gk, diem_ck, w_cc=0.1, w_gk=0.3, w_ck=0.6):
    if diem_cc is None or diem_gk is None or diem_ck is None:
        return None, ""
    n_cc, n_gk, n_ck = normalize_weights(w_cc, w_gk, w_ck)
    raw = (
        Decimal(str(diem_cc)) * n_cc
        + Decimal(str(diem_gk)) * n_gk
        + Decimal(str(diem_ck)) * n_ck
    )
    diem_tk = raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return float(diem_tk), to_letter_grade(diem_tk)
```

> **Ảnh minh họa cần chụp:** `docs/anh/P6_B02_sua_truc_tiep_treeview.png` *(chụp trạng thái đang gõ điểm trực tiếp vào ô trên `Treeview` kèm kết quả tự tính cột Tổng kết, Điểm chữ và cảnh báo khi nhập điểm ngoài khoảng `0–10`)*.

---

## Bước 3: Xuất file mẫu và nhập điểm hàng loạt từ Excel (`openpyxl`)

Xây dựng hai hàm `export_grade_template_excel()` và `parse_grades_from_excel()` trong `desktop/grade_utils.py` bằng thư viện `openpyxl` (kèm file mẫu sẵn `docs/mau_nhap_diem_LHP_DB01.xlsx` để kiểm thử nhanh). Giảng viên có thể bấm **Tải mẫu Excel** để xuất sẵn danh sách sinh viên của lớp ra file `.xlsx`, điền điểm hàng loạt rồi bấm **Nhập từ Excel** để nạp ngược lại vào bảng. Hàm đọc tự động đối chiếu cột `Mã SV`, kiểm tra từng ô điểm hợp lệ trong `[0, 10]`, phát hiện sinh viên không thuộc lớp hoặc trùng mã, sau đó tính lại điểm tổng kết để người dùng rà soát và lưu lên Server.

```python
updates, errors = parse_grades_from_excel(file_path, valid_student_ids=valid_ids)
if errors:
    messagebox.showerror("Dữ liệu Excel chưa hợp lệ", "\n".join(errors[:12]))
    return
```

> **Ảnh minh họa cần chụp:** `docs/anh/P6_B03_nhap_diem.png` *(chụp file Excel mẫu `mau_nhap_diem_LHP_DB01.xlsx` song song với kết quả bảng điểm trên Tkinter sau khi bấm **Nhập từ Excel** và lưu thành công)*.

---

## Bước 4: Khóa điểm lớp học phần và kiểm tra phân quyền giảng viên

Nút **Khóa điểm** / **Mở khóa điểm** chỉ hiển thị khi đăng nhập bằng tài khoản vai trò `admin`, gọi `POST /api/lophocphan/<ma_hp>/khoa-diem/` với dữ liệu `{"khoa_diem": true/false}`. Khi lớp đã ở trạng thái `ĐÃ KHÓA ĐIỂM`, giao diện vô hiệu hóa nút **Lưu bảng điểm**, **Nhập từ Excel** và chặn thao tác mở ô nhập trực tiếp trên `Treeview`. Ở phía Server, mọi yêu cầu nhập điểm của giảng viên không phụ trách hoặc gửi lên lớp đã khóa đều bị từ chối với mã `403 Forbidden` hoặc `400 Bad Request`.

```python
resp = api.post(f"/lophocphan/{ma_hp}/khoa-diem/", {"khoa_diem": will_lock})
self.current_section["khoa_diem"] = resp.get("khoa_diem", will_lock)
self._update_section_header()
self.render_table()
```

> **Ảnh minh họa cần chụp:** `docs/anh/P6_B04_khoa_diem_va_phan_quyen.png` *(chụp màn hình Admin bấm **Khóa điểm** thành công hiện nhãn `ĐÃ KHÓA ĐIỂM`, và màn hình Postman dùng token `gv02` gọi vào lớp của `gv01` bị chặn `403`)*.

---

## Bước 5: Xem lịch sử chỉnh sửa điểm (`GradeHistoryView`, `GradeHistoryDialog`)

Tạo file `desktop/views/grade_history_view.py` gồm màn hình `GradeHistoryView` (gắn vào menu **Lịch sử điểm** của Admin/Giảng viên) và hộp thoại `GradeHistoryDialog` (mở trực tiếp từ nút **Lịch sử sửa điểm** trong bảng nhập điểm). Giao diện gọi `GET /api/lophocphan/<ma_hp>/lich-su-diem/` hoặc `GET /api/lich-su-sua-diem/`, hiển thị rõ thời gian, người sửa, điểm thành phần/tổng kết/điểm chữ theo dạng `cũ → mới` và lý do chỉnh sửa. Người dùng có thể lọc nhanh theo lớp học phần, mã sinh viên hoặc tên người sửa.

```python
if ma_hp:
    resp = api.get(f"/lophocphan/{ma_hp}/lich-su-diem/")
else:
    resp = api.get("/lich-su-sua-diem/")
self.all_records = resp.get("lich_su", []) if isinstance(resp, dict) else []
```

> **Ảnh minh họa cần chụp:** `docs/anh/P6_B05_lich_su_sua_diem.png` *(chụp bảng Lịch sử sửa điểm hiển thị các dòng thay đổi `cũ → mới`, tên tài khoản `gv01`/`admin` và lý do chỉnh sửa)*.

---

## Bước 6: Xây dựng màn hình xem điểm cá nhân của sinh viên (`StudentGradesView`)

Tạo file `desktop/views/student_grades_view.py` và gắn vào menu **Xem điểm cá nhân** cho vai trò `sinh_vien` (cũng như **Tra cứu điểm SV** cho `admin` và `giang_vien`). Khi sinh viên đăng nhập (ví dụ `sv01`), màn hình tự động gọi `GET /api/toi/diem/` để hiển thị thông tin cá nhân, các chỉ số tổng kết (`GPA hệ 10`, `GPA hệ 4`, số tín chỉ tích lũy) và bảng điểm từng học phần kèm bộ lọc học kỳ, từ khóa môn học.

```python
params = {}
if self.role != "sinh_vien":
    params["ma_sv"] = self._selected_ma_sv()
resp = api.get("/toi/diem/", **params)
self.student_info = resp.get("sinh_vien") or {}
self.summary_info = resp.get("tong_ket") or {}
self.all_rows = resp.get("bang_diem") or []
```

> **Ảnh minh họa cần chụp:** `docs/anh/P6_B06_sinh_vien_xem_diem.png` *(chụp màn hình đăng nhập bằng tài khoản `sv01` hiển thị thẻ thông tin sinh viên, GPA hệ 10 / hệ 4 và bảng điểm các môn học)*.
