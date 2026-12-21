from views.crud_view import CrudView


class SubjectView(CrudView):
    endpoint = "/monhoc/"
    title = "Môn học"
    id_field = "ma_mon"

    fields = (
        ("ma_mon", "Mã môn", 130),
        ("ten_mon", "Tên môn học", 220),
        ("so_tin_chi", "Số tín chỉ", 100),
        ("ma_khoa", "Mã khoa", 130),
        ("trong_so_cc", "Trọng số CC", 110),
        ("trong_so_gk", "Trọng số GK", 110),
        ("trong_so_ck", "Trọng số CK", 110),
        ("trang_thai", "Trạng thái", 110),
    )

    # Model MonHoc.trang_thai là BooleanField.
    combo_fields = {
        "trang_thai": [
            ("Hoạt động", True),
            ("Ngừng hoạt động", False),
        ]
    }

    # Chọn khoa từ dữ liệu thật trên API /khoa/.
    combo_api_fields = {
        "ma_khoa": {
            "endpoint": "/khoa/",
            "value_field": "ma_khoa",
            "display_field": "ten_khoa",
        }
    }
