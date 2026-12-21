from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("sinhvien", views.SinhVienViewSet, basename="sinhvien")
router.register("khoa", views.KhoaViewSet, basename="khoa")
router.register("lop", views.LopViewSet, basename="lop")
router.register("giangvien", views.GiangVienViewSet, basename="giangvien")
router.register("monhoc", views.MonHocViewSet, basename="monhoc")
router.register("hocky", views.HocKyViewSet, basename="hocky")
router.register("lophocphan", views.LopHocPhanViewSet, basename="lophocphan")
router.register("dangky", views.DangKyViewSet, basename="dangky")
router.register("taikhoan", views.TaiKhoanViewSet, basename="taikhoan")
router.register(
    "phan-cong-giang-vien",
    views.PhanCongGiangVienViewSet,
    basename="phan-cong-giang-vien",
)

urlpatterns = [
    path("ping/", views.PingView.as_view(), name="api-ping"),
    path("login/", views.LoginView.as_view(), name="api-login"),
    path("logout/", views.LogoutView.as_view(), name="api-logout"),
    path("doi-mat-khau/", views.DoiMatKhauView.as_view(), name="api-doi-mat-khau"),
    path("change-password/", views.DoiMatKhauView.as_view(), name="api-change-password"),
    path(
        "lophocphan/<str:ma_hp>/diem/",
        views.BangDiemLopHocPhanView.as_view(),
        name="api-lophocphan-diem",
    ),
    path(
        "lophocphan/<str:ma_hp>/khoa-diem/",
        views.KhoaDiemLopHocPhanView.as_view(),
        name="api-lophocphan-khoa-diem",
    ),
    path(
        "lophocphan/<str:ma_hp>/lich-su-diem/",
        views.LichSuDiemLopHocPhanView.as_view(),
        name="api-lophocphan-lich-su-diem",
    ),
    path(
        "lophocphan/<str:ma_hp>/gui-email/",
        views.GuiEmailBaoDiemView.as_view(),
        name="api-lophocphan-gui-email",
    ),
    path(
        "lich-su-sua-diem/",
        views.LichSuSuaDiemListView.as_view(),
        name="api-lich-su-sua-diem",
    ),
    path("thongke/", views.ThongKeDiemView.as_view(), name="api-thongke"),
    path("toi/diem/", views.DiemCaNhanView.as_view(), name="api-toi-diem"),
    path("", include(router.urls)),
]
