from views.crud_view import CrudView


class LecturerAssignmentView(CrudView):
    """Admin CRUD giao giảng viên phụ trách lớp học phần."""

    endpoint = "/phan-cong-giang-vien/"
    title = "Phân công giảng viên"
    id_field = "ma_phan_cong"

    fields = (
        ("ma_giang_vien", "Giảng viên", 220),
        ("ma_hoc_phan", "Lớp học phần", 180),
        ("vai_tro", "Vai trò", 180),
    )

    # Chọn giảng viên và lớp học phần từ dữ liệu đã có trên Backend.
    combo_api_fields = {
        "ma_giang_vien": {
            "endpoint": "/giangvien/",
            "value_field": "ma_gv",
            "display_field": "ho_ten",
        },
        "ma_hoc_phan": {
            "endpoint": "/lophocphan/",
            "value_field": "ma_hp",
            "display_field": "ma_hp",
        },
    }

    combo_fields = {
        "vai_tro": [
            ("Giảng viên phụ trách", "Giảng viên phụ trách"),
            ("Giảng viên hỗ trợ", "Giảng viên hỗ trợ"),
        ]
    }
