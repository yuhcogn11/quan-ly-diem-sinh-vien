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
router.register("taikhoan", views.TaiKhoanViewSet, basename="taikhoan")
router.register(
    "phan-cong-giang-vien",
    views.PhanCongGiangVienViewSet,
    basename="phan-cong-giang-vien",
)

urlpatterns = [
    path("ping/", views.PingView.as_view(), name="api-ping"),
    path("login/", views.LoginView.as_view(), name="api-login"),
    path("", include(router.urls)),
]
