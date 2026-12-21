from django.contrib import admin

from .models import (
    DangKy,
    Diem,
    GiangVien,
    HocKy,
    Khoa,
    LichSuSuaDiem,
    Lop,
    LopHocPhan,
    MonHoc,
    PhanCongGiangVien,
    SinhVien,
)

admin.site.site_header = "Quản trị Hệ thống Quản lý Điểm thi Sinh viên"
admin.site.site_title = "Quản lý điểm sinh viên"
admin.site.index_title = "Bảng điều khiển quản trị CSDL"


@admin.register(Khoa)
class KhoaAdmin(admin.ModelAdmin):
    list_display = ("ma_khoa", "ten_khoa")
    search_fields = ("ma_khoa", "ten_khoa")


@admin.register(Lop)
class LopAdmin(admin.ModelAdmin):
    list_display = ("ma_lop", "ten_lop", "ma_khoa")
    list_filter = ("ma_khoa",)
    search_fields = ("ma_lop", "ten_lop")


@admin.register(SinhVien)
class SinhVienAdmin(admin.ModelAdmin):
    list_display = ("ma_sv", "ho_ten", "ngay_sinh", "gioi_tinh", "ma_lop", "email", "user")
    list_filter = ("gioi_tinh", "ma_lop")
    search_fields = ("ma_sv", "ho_ten", "email", "ma_lop")


@admin.register(GiangVien)
class GiangVienAdmin(admin.ModelAdmin):
    list_display = ("ma_gv", "ho_ten", "email", "ma_khoa", "trang_thai", "user")
    search_fields = ("ma_gv", "ho_ten", "email")
    list_filter = ("trang_thai", "ma_khoa")


@admin.register(MonHoc)
class MonHocAdmin(admin.ModelAdmin):
    list_display = (
        "ma_mon",
        "ten_mon",
        "so_tin_chi",
        "ma_khoa",
        "trong_so_cc",
        "trong_so_gk",
        "trong_so_ck",
        "trang_thai",
    )
    list_filter = ("ma_khoa", "trang_thai", "so_tin_chi")
    search_fields = ("ma_mon", "ten_mon")


@admin.register(HocKy)
class HocKyAdmin(admin.ModelAdmin):
    list_display = ("ma_hoc_ky", "ten_hoc_ky", "nam_hoc", "hoc_ky", "ngay_bat_dau", "ngay_ket_thuc", "trang_thai")
    list_filter = ("nam_hoc", "trang_thai")
    search_fields = ("ma_hoc_ky", "ten_hoc_ky", "nam_hoc")


@admin.register(LopHocPhan)
class LopHocPhanAdmin(admin.ModelAdmin):
    list_display = ("ma_hp", "ma_mon_hoc", "ma_hoc_ky", "ma_lop", "trang_thai_diem", "khoa_diem")
    list_filter = ("ma_hoc_ky", "ma_mon_hoc__ma_khoa", "khoa_diem", "trang_thai_diem")
    search_fields = ("ma_hp", "ma_mon_hoc__ma_mon", "ma_mon_hoc__ten_mon", "ma_lop__ma_lop")


@admin.register(PhanCongGiangVien)
class PhanCongGiangVienAdmin(admin.ModelAdmin):
    list_display = ("ma_phan_cong", "ma_giang_vien", "ma_hoc_phan", "vai_tro")
    list_filter = ("vai_tro", "ma_hoc_phan__ma_hoc_ky")
    search_fields = (
        "ma_giang_vien__ma_gv",
        "ma_giang_vien__ho_ten",
        "ma_hoc_phan__ma_hp",
    )


@admin.register(DangKy)
class DangKyAdmin(admin.ModelAdmin):
    list_display = ("ma_dang_ky", "ma_hoc_phan", "ma_sv", "ngay_dang_ky", "trang_thai")
    list_filter = ("trang_thai", "ma_hoc_phan__ma_hoc_ky", "ma_hoc_phan")
    search_fields = ("ma_hoc_phan__ma_hp", "ma_sv__ma_sv", "ma_sv__ho_ten")


@admin.register(Diem)
class DiemAdmin(admin.ModelAdmin):
    list_display = (
        "ma_diem",
        "get_ma_hp",
        "get_ma_sv",
        "get_ho_ten",
        "diem_cc",
        "diem_gk",
        "diem_ck",
        "diem_tk",
        "diem_chu",
        "cap_nhat_luc",
    )
    list_filter = ("diem_chu", "dang_ky__ma_hoc_phan__ma_hoc_ky", "dang_ky__ma_hoc_phan")
    search_fields = ("dang_ky__ma_sv__ma_sv", "dang_ky__ma_sv__ho_ten", "dang_ky__ma_hoc_phan__ma_hp")
    readonly_fields = ("diem_tk", "diem_chu", "cap_nhat_luc")

    @admin.display(description="Lớp học phần")
    def get_ma_hp(self, obj):
        return obj.dang_ky.ma_hoc_phan_id

    @admin.display(description="Mã SV")
    def get_ma_sv(self, obj):
        return obj.dang_ky.ma_sv_id

    @admin.display(description="Họ tên")
    def get_ho_ten(self, obj):
        return obj.dang_ky.ma_sv.ho_ten


@admin.register(LichSuSuaDiem)
class LichSuSuaDiemAdmin(admin.ModelAdmin):
    list_display = (
        "ma_lich_su",
        "get_ma_hp",
        "get_ma_sv",
        "nguoi_sua",
        "diem_tk_cu",
        "diem_tk_moi",
        "diem_chu_cu",
        "diem_chu_moi",
        "ly_do",
        "thoi_gian",
    )
    list_filter = ("thoi_gian", "diem__dang_ky__ma_hoc_phan")
    search_fields = (
        "diem__dang_ky__ma_sv__ma_sv",
        "diem__dang_ky__ma_sv__ho_ten",
        "diem__dang_ky__ma_hoc_phan__ma_hp",
        "nguoi_sua__username",
    )
    readonly_fields = (
        "diem",
        "nguoi_sua",
        "thoi_gian",
        "diem_cc_cu",
        "diem_gk_cu",
        "diem_ck_cu",
        "diem_tk_cu",
        "diem_chu_cu",
        "diem_cc_moi",
        "diem_gk_moi",
        "diem_ck_moi",
        "diem_tk_moi",
        "diem_chu_moi",
        "ly_do",
    )

    @admin.display(description="Lớp học phần")
    def get_ma_hp(self, obj):
        return obj.diem.dang_ky.ma_hoc_phan_id

    @admin.display(description="Mã SV")
    def get_ma_sv(self, obj):
        return obj.diem.dang_ky.ma_sv_id
