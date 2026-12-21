from views.crud_view import CrudView


class SemesterView(CrudView):
    endpoint = "/hocky/"
    title = "Học kỳ"
    id_field = "ma_hoc_ky"

    fields = (
        ("ma_hoc_ky", "Mã học kỳ", 130),
        ("ten_hoc_ky", "Tên học kỳ", 180),
        ("nam_hoc", "Năm học", 120),
        ("hoc_ky", "Học kỳ", 100),
        ("ngay_bat_dau", "Ngày bắt đầu", 130),
        ("ngay_ket_thuc", "Ngày kết thúc", 130),
        ("trang_thai", "Trạng thái", 110),
    )

    # Model HocKy.trang_thai là BooleanField.
    combo_fields = {
        "trang_thai": [
            ("Hoạt động", True),
            ("Ngừng hoạt động", False),
        ]
    }
