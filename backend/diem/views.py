from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny
from rest_framework.authentication import TokenAuthentication, SessionAuthentication
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework import status

from .models import (
    SinhVien,
    Khoa,
    Lop,
    GiangVien,
    MonHoc,
    HocKy,
    LopHocPhan,
    PhanCongGiangVien,
)
from .serializers import (
    SinhVienSerializer,
    KhoaSerializer,
    LopSerializer,
    GiangVienSerializer,
    MonHocSerializer,
    HocKySerializer,
    LopHocPhanSerializer,
    PhanCongGiangVienSerializer,
)
from .permissions import RoleBasedPermission, get_user_role


class PingView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"status": "ok"})


class LoginView(APIView):
    """Đăng nhập, trả token và vai trò lấy từ tài khoản Django."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        username = str(request.data.get("username", "")).strip()
        password = request.data.get("password", "")

        if not username or not password:
            return Response(
                {"detail": "Vui lòng nhập tên đăng nhập và mật khẩu."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(
            request=request,
            username=username,
            password=password,
        )

        if user is None:
            return Response(
                {"detail": "Sai tên đăng nhập hoặc mật khẩu."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not user.is_active:
            return Response(
                {"detail": "Tài khoản đã bị khóa."},
                status=status.HTTP_403_FORBIDDEN,
            )

        role = get_user_role(user)
        if not role:
            return Response(
                {
                    "detail": (
                        "Tài khoản chưa được gán vai trò. "
                        "Hãy gán Django Group admin, giang_vien hoặc sinh_vien."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "token": token.key,
                "username": user.get_username(),
                "role": role,
            }
        )


class BaseAuthenticatedViewSet(ModelViewSet):
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    # RoleBasedPermission tự kiểm tra đăng nhập và vai trò.
    permission_classes = [RoleBasedPermission]


class SinhVienViewSet(BaseAuthenticatedViewSet):
    serializer_class = SinhVienSerializer
    lookup_field = "ma_sv"

    def get_queryset(self):
        queryset = SinhVien.objects.all()

        if get_user_role(self.request.user) == "giang_vien":
            assigned_class_ids = (
                PhanCongGiangVien.objects.filter(
                    ma_giang_vien__user=self.request.user,
                    ma_hoc_phan__ma_lop__isnull=False,
                )
                .values_list("ma_hoc_phan__ma_lop_id", flat=True)
                .distinct()
            )
            queryset = queryset.filter(ma_lop__in=assigned_class_ids)

        return queryset


class KhoaViewSet(BaseAuthenticatedViewSet):
    queryset = Khoa.objects.all()
    serializer_class = KhoaSerializer
    lookup_field = "ma_khoa"


class LopViewSet(BaseAuthenticatedViewSet):
    serializer_class = LopSerializer
    lookup_field = "ma_lop"

    def get_queryset(self):
        queryset = Lop.objects.select_related("ma_khoa").all()

        if get_user_role(self.request.user) == "giang_vien":
            assigned_class_ids = (
                PhanCongGiangVien.objects.filter(
                    ma_giang_vien__user=self.request.user,
                    ma_hoc_phan__ma_lop__isnull=False,
                )
                .values_list("ma_hoc_phan__ma_lop_id", flat=True)
                .distinct()
            )
            queryset = queryset.filter(pk__in=assigned_class_ids)

        return queryset


class GiangVienViewSet(BaseAuthenticatedViewSet):
    queryset = GiangVien.objects.select_related("ma_khoa", "user").all()
    serializer_class = GiangVienSerializer
    lookup_field = "ma_gv"


class MonHocViewSet(BaseAuthenticatedViewSet):
    serializer_class = MonHocSerializer
    lookup_field = "ma_mon"

    def get_queryset(self):
        queryset = MonHoc.objects.select_related("ma_khoa").all()

        if get_user_role(self.request.user) == "giang_vien":
            assigned_subject_ids = (
                PhanCongGiangVien.objects.filter(
                    ma_giang_vien__user=self.request.user
                )
                .values_list("ma_hoc_phan__ma_mon_hoc_id", flat=True)
                .distinct()
            )
            queryset = queryset.filter(pk__in=assigned_subject_ids)

        return queryset


class HocKyViewSet(BaseAuthenticatedViewSet):
    queryset = HocKy.objects.all()
    serializer_class = HocKySerializer
    lookup_field = "ma_hoc_ky"


class LopHocPhanViewSet(BaseAuthenticatedViewSet):
    serializer_class = LopHocPhanSerializer
    lookup_field = "ma_hp"

    def get_queryset(self):
        queryset = LopHocPhan.objects.select_related(
            "ma_mon_hoc",
            "ma_hoc_ky",
            "ma_lop",
        ).all()

        if get_user_role(self.request.user) == "giang_vien":
            queryset = queryset.filter(
                ds_giang_vien__ma_giang_vien__user=self.request.user
            )

        return queryset.distinct()


class PhanCongGiangVienViewSet(BaseAuthenticatedViewSet):
    serializer_class = PhanCongGiangVienSerializer
    lookup_field = "ma_phan_cong"

    def get_queryset(self):
        queryset = PhanCongGiangVien.objects.select_related(
            "ma_giang_vien",
            "ma_hoc_phan",
        ).all()

        if get_user_role(self.request.user) == "giang_vien":
            queryset = queryset.filter(
                ma_giang_vien__user=self.request.user
            )

        return queryset


from rest_framework.decorators import action
from django.contrib.auth.models import User
from .serializers import TaiKhoanSerializer


class TaiKhoanViewSet(BaseAuthenticatedViewSet):
    """Admin-only account management endpoint."""
    serializer_class = TaiKhoanSerializer
    queryset = User.objects.prefetch_related("groups").all().order_by("id")

    def get_queryset(self):
        # Do not expose the currently authenticated administrator for destructive actions in UI.
        return User.objects.prefetch_related("groups").all().order_by("id")

    def get_permissions(self):
        from rest_framework.permissions import IsAuthenticated
        from rest_framework.permissions import BasePermission
        class AdminOnly(BasePermission):
            def has_permission(inner_self, request, view):
                return request.user.is_authenticated and get_user_role(request.user) == "admin"
        return [AdminOnly()]

    @action(detail=True, methods=["post"], url_path="toggle-active")
    def toggle_active(self, request, pk=None):
        user = self.get_object()
        if user.pk == request.user.pk:
            return Response({"detail": "Không thể tự khóa tài khoản đang đăng nhập."}, status=status.HTTP_400_BAD_REQUEST)
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        return Response({"id": user.pk, "is_active": user.is_active, "detail": "Đã cập nhật trạng thái tài khoản."})

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user.pk == request.user.pk:
            return Response({"detail": "Không thể tự xóa tài khoản đang đăng nhập."}, status=status.HTTP_400_BAD_REQUEST)
        return super().destroy(request, *args, **kwargs)
