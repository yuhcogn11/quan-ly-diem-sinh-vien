from django.contrib import admin

from .models import (
    SinhVien, Khoa, Lop, GiangVien, MonHoc, HocKy,
    LopHocPhan, PhanCongGiangVien,
)


@admin.register(PhanCongGiangVien)
class PhanCongGiangVienAdmin(admin.ModelAdmin):
    list_display = (
        "ma_phan_cong", "ma_giang_vien", "ma_hoc_phan", "vai_tro"
    )
    list_filter = ("vai_tro", "ma_hoc_phan__ma_hoc_ky")
    search_fields = (
        "ma_giang_vien__ma_gv",
        "ma_giang_vien__ho_ten",
        "ma_hoc_phan__ma_hp",
    )


@admin.register(GiangVien)
class GiangVienAdmin(admin.ModelAdmin):
    list_display = ("ma_gv", "ho_ten", "email", "ma_khoa", "trang_thai", "user")
    search_fields = ("ma_gv", "ho_ten", "email")
    list_filter = ("trang_thai", "ma_khoa")


@admin.register(SinhVien)
class SinhVienAdmin(admin.ModelAdmin):
    list_display = ("ma_sv", "ho_ten", "email", "ma_lop", "user")
    search_fields = ("ma_sv", "ho_ten", "email", "ma_lop")


# Các model danh mục còn lại vẫn được quản lý trong giao diện Tkinter/API.
admin.site.register(Khoa)
admin.site.register(Lop)
admin.site.register(MonHoc)
admin.site.register(HocKy)
admin.site.register(LopHocPhan)
