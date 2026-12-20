from views.crud_view import CrudView


class CourseSectionView(CrudView):
    endpoint = "/lophocphan/"
    title = "Lớp học phần"
    id_field = "ma_hp"

    fields = (
        ("ma_hp", "Mã lớp học phần", 150),
        ("ma_mon_hoc", "Mã môn học", 150),
        ("ma_hoc_ky", "Mã học kỳ", 130),
        ("ma_lop", "Mã lớp", 130),
        ("trang_thai_diem", "Trạng thái điểm", 130),
        ("khoa_diem", "Khóa điểm", 100),
    )

    # Ba trường khóa ngoại được chọn từ dữ liệu đã có trên Backend.
    combo_api_fields = {
        "ma_mon_hoc": {
            "endpoint": "/monhoc/",
            "value_field": "ma_mon",
            "display_field": "ten_mon",
        },
        "ma_hoc_ky": {
            "endpoint": "/hocky/",
            "value_field": "ma_hoc_ky",
            "display_field": "ten_hoc_ky",
        },
        "ma_lop": {
            "endpoint": "/lop/",
            "value_field": "ma_lop",
            "display_field": "ten_lop",
        },
    }

    # LopHocPhan.khoa_diem là BooleanField.
    combo_fields = {
        "khoa_diem": [
            ("Chưa khóa", False),
            ("Đã khóa", True),
        ]
    }
