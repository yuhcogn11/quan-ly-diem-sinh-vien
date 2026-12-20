from views.crud_view import CrudView


class LecturerView(CrudView):
    endpoint = "/giangvien/"
    title = "Giảng viên"
    id_field = "ma_gv"

    fields = (
        ("ma_gv", "Mã giảng viên", 150),
        ("ho_ten", "Họ tên", 230),
        ("email", "Email", 230),
        ("ma_khoa", "Mã khoa", 130),
        ("trang_thai", "Trạng thái", 110),
    )

    # GiangVien.trang_thai trong Django là BooleanField.
    # Vì vậy phải gửi True/False, không gửi chuỗi hoặc số 1/0.
    combo_fields = {
        "trang_thai": [
            ("Hoạt động", True),
            ("Ngừng hoạt động", False),
        ]
    }

    # Lấy danh sách khoa từ API.
    combo_api_fields = {
        "ma_khoa": {
            "endpoint": "/khoa/",
            "value_field": "ma_khoa",
            "display_field": "ten_khoa",
        }
    }
