# Phần 7: Thống kê điểm, biểu đồ và xuất báo cáo Excel, PDF

Tài liệu hướng dẫn từng bước xây dựng phân hệ thống kê và báo cáo trên ứng dụng Desktop Tkinter (phần việc của Thành viên 4): màn hình thống kê có biểu đồ `matplotlib` nhúng trong Tkinter, xuất bảng điểm ra Excel bằng `openpyxl`, xuất phiếu điểm, bảng điểm và báo cáo thống kê ra PDF bằng `reportlab` có font tiếng Việt.

Các file của phần này:

| File | Nội dung |
| --- | --- |
| `desktop/chart_utils.py` | Các hàm vẽ biểu đồ (dùng chung cho màn hình và file PDF) |
| `desktop/report_utils.py` | Các hàm xuất Excel và PDF, đăng ký font tiếng Việt |
| `desktop/views/statistics_view.py` | Màn hình **Thống kê & Báo cáo** (Admin, Giảng viên) |
| `desktop/views/export_helper.py` | Hộp thoại chọn nơi lưu file, báo lỗi, hỏi mở file sau khi xuất |
| `desktop/views/student_grades_view.py` | Thêm nút **Xuất phiếu điểm PDF** vào màn xem điểm (của TV3) |
| `desktop/views/home_view.py` | Thêm mục menu **Thống kê & Báo cáo**; menu tự xuống dòng khi hết chỗ |

Thư viện dùng (đã có trong `requirements.txt`): `matplotlib`, `openpyxl`, `reportlab`.

---

## Bước 1: Kiểm tra API thống kê bằng Postman

Phần này không viết thêm API mà dùng các API TV1 đã làm. Đăng nhập lấy token rồi gọi `GET http://127.0.0.1:8000/api/thongke/` (header `Authorization: Token <token>`). Kết quả trả về các chỉ số tổng quan (`diem_trung_binh`, `diem_cao_nhat`, `ty_le_qua_mon`...), phổ điểm `pho_diem_chu`, `pho_diem_he_10` và danh sách `theo_lop_hoc_phan`. Có thể lọc thêm `?hocky=HK1_2627`, `?khoa=CNTT`, `?lophocphan=LHP_DB01`.

| API | Dùng để |
| --- | --- |
| `GET /api/thongke/` | Số liệu cho màn thống kê, biểu đồ, báo cáo thống kê |
| `GET /api/lophocphan/<ma_hp>/diem/` | Bảng điểm một lớp để xuất Excel/PDF |
| `GET /api/toi/diem/` (Admin, GV thêm `?ma_sv=`) | Phiếu điểm cá nhân |

Phân quyền do server kiểm tra: giảng viên chỉ nhận số liệu các lớp mình phụ trách; gọi `?lophocphan=` của lớp khác bị trả `403`.

> **Ảnh minh họa cần chụp:** `docs/anh/P7_B01_postman_thongke.png` *(Postman gọi `/api/thongke/` bằng token `admin`, thấy `pho_diem_chu` và `theo_lop_hoc_phan`; thêm một ảnh token `gv02` gọi `?lophocphan=LHP_DB01` bị `403`)*.

---

## Bước 2: Viết các hàm vẽ biểu đồ bằng matplotlib (`chart_utils.py`)

Mỗi hàm vẽ nhận vào một `Axes` và dữ liệu thống kê, nên cùng một hàm dùng được cho cả màn hình Tkinter lẫn ảnh chèn vào PDF. Dùng `matplotlib.figure.Figure` thay cho `pyplot` để không mở cửa sổ riêng và không rò bộ nhớ khi vẽ lại nhiều lần. Font chọn `Segoe UI` (Windows) hoặc `DejaVu Sans` để hiện đủ dấu tiếng Việt.

```python
def draw_grade_distribution(ax, stats, mode="chu"):
    data = stats.get("pho_diem_chu") or {}
    labels = ["A", "B", "C", "D", "F"]
    values = [int(data.get(label, 0) or 0) for label in labels]
    bars = ax.bar(labels, values, color="#257DE0", width=0.55)
    for bar, value in zip(bars, values):
        ax.annotate(f"{value}", (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    xytext=(0, 3), textcoords="offset points", ha="center")
```

Hàm `draw_result_by_section()` vẽ thanh ngang Đạt / Không đạt / Chưa có điểm cho từng lớp học phần; `render_chart_png()` vẽ một biểu đồ ra ảnh PNG để chèn vào PDF.

> **Ảnh minh họa cần chụp:** `docs/anh/P7_B02_chart_utils.png` *(code hàm `draw_grade_distribution`)*.

---

## Bước 3: Màn hình Thống kê có biểu đồ nhúng trong Tkinter (`StatisticsView`)

Tạo `desktop/views/statistics_view.py`. Màn hình có bộ lọc (Học kỳ, Khoa, Lớp học phần), 5 thẻ chỉ số, 2 biểu đồ và bảng chi tiết theo lớp. Biểu đồ được nhúng vào Tkinter bằng `FigureCanvasTkAgg`; mỗi lần đổi bộ lọc chỉ cần xóa trục, vẽ lại và gọi `draw_idle()`.

```python
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

self.figure = Figure(figsize=(10, 3), dpi=100, layout="constrained")
self.ax_dist = self.figure.add_subplot(1, 2, 1)
self.ax_result = self.figure.add_subplot(1, 2, 2)
self.canvas = FigureCanvasTkAgg(self.figure, master=chart_card)
self.canvas.get_tk_widget().pack(fill="both", expand=True)

def load_statistics(self):
    self.stats = api.get("/thongke/", **self._query_params())
    self.render_cards()
    self.render_table()
    self.draw_charts()
```

Nút chọn **Điểm chữ / Hệ 10** đổi kiểu phổ điểm; nhấp đúp một dòng trong bảng để xem riêng lớp đó. Trong `home_view.py` thêm mục menu **Thống kê & Báo cáo** cho Admin và Giảng viên (Sinh viên không có mục này, đúng bảng phân quyền).

> **Ảnh minh họa cần chụp:** `docs/anh/P7_B03_man_thong_ke_admin.png` *(đăng nhập `admin`, màn Thống kê toàn trường)* và `docs/anh/P7_B03_man_thong_ke_gv.png` *(đăng nhập `gv01`, chỉ thấy `LHP_DB01`, `LHP_PY01`)*.

---

## Bước 4: Xuất bảng điểm ra Excel bằng openpyxl

Hàm `export_bang_diem_excel(file_path, section_info, rows)` trong `report_utils.py` nhận đúng dữ liệu của `GET /api/lophocphan/<ma_hp>/diem/`. Sheet **Bảng điểm** có tiêu đề, thông tin lớp, bảng điểm có khung, tô đỏ điểm dưới 4.0, cố định dòng tiêu đề, bộ lọc cột và sẵn khổ in A4 ngang. Phần tổng hợp dùng **công thức Excel** (`AVERAGE`, `MAX`, `COUNTIF`...) nên nếu sửa điểm ngay trong file thì kết quả tự tính lại. Sheet **Thống kê** có phổ điểm và biểu đồ cột tạo bằng `openpyxl.chart`.

```python
tk = f"I{first_data}:I{last_data}"
summary = [
    ("Điểm trung bình", f'=IFERROR(ROUND(AVERAGE({tk}),2),"")'),
    ("Số SV đạt (TK >= 4.0)", f'=COUNTIF({tk},">=4")'),
]
chart = BarChart()
chart.add_data(Reference(ws2, min_col=2, min_row=3, max_row=8), titles_from_data=True)
chart.set_categories(Reference(ws2, min_col=1, min_row=4, max_row=8))
ws2.add_chart(chart, "A11")
wb.calculation.fullCalcOnLoad = True   # Excel tự tính công thức khi mở file
```

Trên màn Thống kê: chọn một lớp học phần (ô lọc hoặc bấm một dòng trong bảng) rồi bấm **Xuất bảng điểm Excel**. Hàm `export_thong_ke_excel()` xuất toàn bộ số liệu thống kê (nút **Xuất thống kê Excel**).

> **Ảnh minh họa cần chụp:** `docs/anh/P7_B04_xuat_excel.png` *(file `BangDiem_LHP_DB01.xlsx` mở trong Excel, cả sheet Bảng điểm và sheet Thống kê có biểu đồ)*.

---

## Bước 5: Đăng ký font tiếng Việt cho reportlab

Font mặc định của reportlab (Helvetica) **không có chữ tiếng Việt**, chữ có dấu sẽ thành ô vuông. Vì vậy phải nhúng một font `.ttf`. Hàm `register_vietnamese_font()` tìm lần lượt: thư mục `desktop/fonts/` (nếu nhóm chép font vào), Times New Roman và Arial của Windows, rồi DejaVu Sans đi kèm thư viện matplotlib, và đăng ký thành họ font `VNFont` gồm thường, đậm, nghiêng.

```python
pdfmetrics.registerFont(TTFont("VNFont", r"C:\Windows\Fonts\times.ttf"))
pdfmetrics.registerFont(TTFont("VNFont-Bold", r"C:\Windows\Fonts\timesbd.ttf"))
pdfmetrics.registerFontFamily("VNFont", normal="VNFont", bold="VNFont-Bold",
                              italic="VNFont-Italic", boldItalic="VNFont-BoldItalic")
```

Khi chạy từ bản `.exe` đóng gói bằng PyInstaller, đường dẫn thư mục app lấy bằng `sys._MEIPASS` (hàm `_resource_dir()`), nên font đặt trong `desktop/fonts/` vẫn tìm thấy.

> **Ảnh minh họa cần chụp:** `docs/anh/P7_B05_font_tieng_viet.png` *(code `register_vietnamese_font` và một PDF hiển thị đúng dấu tiếng Việt)*.

---

## Bước 6: Xuất phiếu điểm, bảng điểm và báo cáo thống kê ra PDF

Các file PDF dựng bằng `SimpleDocTemplate` và `Table` của reportlab, có quốc hiệu, tên trường, chữ ký và số trang ở chân trang:

| Hàm | Nút bấm | Ai dùng |
| --- | --- | --- |
| `export_phieu_diem_pdf()` | **Xuất phiếu điểm PDF** (màn Xem điểm cá nhân / Tra cứu điểm SV) | Sinh viên (phiếu của mình), Admin, Giảng viên |
| `export_bang_diem_pdf()` | **Xuất bảng điểm PDF** (màn Thống kê) | Admin, Giảng viên (lớp của mình) |
| `export_bao_cao_thong_ke_pdf()` | **Xuất báo cáo PDF** (màn Thống kê) | Admin, Giảng viên |

Báo cáo thống kê chèn biểu đồ bằng cách vẽ ra PNG trong bộ nhớ rồi đưa vào `Image` của reportlab:

```python
png = chart_utils.render_chart_png(chart_utils.draw_grade_distribution, stats, mode="chu")
story.append(Image(BytesIO(png), width=img_w, height=img_h))
```

Nếu sinh viên đang lọc một học kỳ, phiếu điểm chỉ in học kỳ đó và tự tính GPA của học kỳ (hàm `compute_student_summary()`); để "Tất cả học kỳ" thì in toàn khóa với GPA tích lũy từ server.

> **Ảnh minh họa cần chụp:** `docs/anh/P7_B06_phieu_diem_pdf.png` *(đăng nhập `sv01`, bấm Xuất phiếu điểm PDF và mở file)*, `docs/anh/P7_B06_bao_cao_pdf.png` *(báo cáo thống kê có biểu đồ)*.

---

## Bước 7: Hộp thoại lưu file và xử lý lỗi khi xuất (`export_helper.py`)

Mọi nút xuất đều gọi chung `save_and_open()`: hiện hộp thoại **Save As** với tên gợi ý (ví dụ `BangDiem_LHP_DB01.xlsx`), ghi file, rồi hỏi có mở file ngay không (`os.startfile` trên Windows). Nếu file cùng tên đang mở trong Excel, Windows không cho ghi đè (`PermissionError`) nên app báo người dùng đóng file rồi xuất lại thay vì bị treo.

```python
try:
    writer(file_path)
except PermissionError:
    messagebox.showerror("Không ghi được file",
                         "File đang được mở trong chương trình khác. Hãy đóng file đó rồi xuất lại.")
```

> **Ảnh minh họa cần chụp:** `docs/anh/P7_B07_hop_thoai_luu.png` *(hộp thoại Save As và thông báo "Xuất file thành công")*.
