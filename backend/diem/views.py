from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.core.mail import get_connection, EmailMessage
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet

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
    quy_doi_diem_he_4,
    tinh_diem_tong_ket_va_chu,
)
from .permissions import (
    RoleBasedPermission,
    get_user_role,
    resolve_giang_vien,
    resolve_sinh_vien,
    user_can_manage_section,
)
from .serializers import (
    DangKySerializer,
    GiangVienSerializer,
    HocKySerializer,
    KhoaSerializer,
    LichSuSuaDiemSerializer,
    LopHocPhanSerializer,
    LopSerializer,
    MonHocSerializer,
    PhanCongGiangVienSerializer,
    SinhVienSerializer,
    TaiKhoanSerializer,
    sync_course_section_enrollments,
    sync_student_enrollments,
)


def _to_float_or_none(value):
    if value is None:
        return None
    return float(Decimal(str(value)))


def _parse_bool_param(value):
    if value is None or value == "":
        return None
    v = str(value).strip().lower()
    if v in {"1", "true", "yes", "co", "có"}:
        return True
    if v in {"0", "false", "no", "khong", "không"}:
        return False
    return None


def _parse_score_field(raw_value, field_label, ma_sv):
    """Chuyển đổi và kiểm tra điểm thành phần trong khoảng [0, 10]; cho phép None/rỗng."""
    if raw_value is None:
        return None
    if isinstance(raw_value, str) and raw_value.strip() == "":
        return None
    try:
        dec = Decimal(str(raw_value).strip().replace(",", "."))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Sinh viên {ma_sv}: {field_label} '{raw_value}' không phải số hợp lệ.")

    if dec < Decimal("0") or dec > Decimal("10"):
        raise ValueError(f"Sinh viên {ma_sv}: {field_label} phải nằm trong khoảng 0 đến 10.")

    return dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def cap_nhat_trang_thai_diem_lhp(lop_hoc_phan):
    """Cập nhật tự động cột trang_thai_diem của lớp học phần dựa trên dữ liệu điểm hiện có."""
    if lop_hoc_phan.khoa_diem:
        new_status = "Đã khóa"
    else:
        enrollments = list(
            DangKy.objects.filter(ma_hoc_phan=lop_hoc_phan, trang_thai=True).select_related("bang_diem")
        )
        total = len(enrollments)
        if total == 0:
            new_status = "Chưa nhập"
        else:
            any_score = 0
            full_score = 0
            for dk in enrollments:
                diem = getattr(dk, "bang_diem", None)
                if diem is None:
                    continue
                if any(x is not None for x in (diem.diem_cc, diem.diem_gk, diem.diem_ck)):
                    any_score += 1
                if diem.diem_tk is not None:
                    full_score += 1

            if any_score == 0:
                new_status = "Chưa nhập"
            elif full_score == total:
                new_status = "Đã nhập"
            else:
                new_status = "Đang nhập"

    if lop_hoc_phan.trang_thai_diem != new_status:
        lop_hoc_phan.trang_thai_diem = new_status
        lop_hoc_phan.save(update_fields=["trang_thai_diem"])
    return lop_hoc_phan.trang_thai_diem


def serialize_lop_hoc_phan_summary(lhp):
    mon = lhp.ma_mon_hoc
    hk = lhp.ma_hoc_ky
    lop = lhp.ma_lop
    lecturers = [
        f"{pc.ma_giang_vien.ma_gv} - {pc.ma_giang_vien.ho_ten}"
        for pc in lhp.ds_giang_vien.select_related("ma_giang_vien").all()
    ]
    return {
        "ma_hp": lhp.ma_hp,
        "ma_mon_hoc": mon.ma_mon,
        "ten_mon_hoc": mon.ten_mon,
        "so_tin_chi": mon.so_tin_chi,
        "trong_so_cc": float(mon.trong_so_cc),
        "trong_so_gk": float(mon.trong_so_gk),
        "trong_so_ck": float(mon.trong_so_ck),
        "ma_hoc_ky": hk.ma_hoc_ky,
        "ten_hoc_ky": hk.ten_hoc_ky,
        "nam_hoc": hk.nam_hoc,
        "ma_lop": lop.ma_lop if lop else None,
        "ten_lop": lop.ten_lop if lop else "",
        "giang_vien": lecturers,
        "trang_thai_diem": lhp.trang_thai_diem,
        "khoa_diem": lhp.khoa_diem,
    }


def build_grade_rows_for_section(lhp):
    sync_course_section_enrollments(lhp)
    enrollments = (
        DangKy.objects.filter(ma_hoc_phan=lhp, trang_thai=True)
        .select_related("ma_sv", "bang_diem")
        .order_by("ma_sv__ma_sv")
    )
    rows = []
    for dk in enrollments:
        sv = dk.ma_sv
        diem = getattr(dk, "bang_diem", None)
        diem_tk = _to_float_or_none(diem.diem_tk) if diem else None
        rows.append(
            {
                "ma_dang_ky": dk.ma_dang_ky,
                "ma_diem": diem.ma_diem if diem else None,
                "ma_sv": sv.ma_sv,
                "ho_ten": sv.ho_ten,
                "ngay_sinh": sv.ngay_sinh.isoformat() if sv.ngay_sinh else "",
                "gioi_tinh": sv.gioi_tinh,
                "ma_lop": sv.ma_lop,
                "email": sv.email,
                "diem_cc": _to_float_or_none(diem.diem_cc) if diem else None,
                "diem_gk": _to_float_or_none(diem.diem_gk) if diem else None,
                "diem_ck": _to_float_or_none(diem.diem_ck) if diem else None,
                "diem_tk": diem_tk,
                "diem_chu": diem.diem_chu if diem else "",
                "qua_mon": (diem_tk >= 4.0) if diem_tk is not None else None,
                "ghi_chu": diem.ghi_chu if diem else "",
                "cap_nhat_luc": diem.cap_nhat_luc.isoformat() if (diem and diem.cap_nhat_luc) else None,
            }
        )
    return rows


class PingView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"status": "ok"})


class LoginView(APIView):
    """Đăng nhập bằng username/password, trả token, vai trò và thông tin định danh."""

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

        # Kiểm tra tài khoản bị khóa trước để báo đúng 403 thay vì báo sai mật khẩu
        existing_user = User.objects.filter(username=username).first()
        if existing_user and not existing_user.is_active and existing_user.check_password(password):
            return Response(
                {"detail": "Tài khoản đã bị khóa."},
                status=status.HTTP_403_FORBIDDEN,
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

        gv = resolve_giang_vien(user) if role == "giang_vien" else None
        sv = resolve_sinh_vien(user) if role == "sinh_vien" else None
        ho_ten = (
            gv.ho_ten
            if gv
            else (sv.ho_ten if sv else (user.get_full_name() or user.get_username()))
        )

        token, _ = Token.objects.get_or_create(user=user)

        return Response(
            {
                "token": token.key,
                "user_id": user.pk,
                "username": user.get_username(),
                "email": user.email,
                "role": role,
                "ho_ten": ho_ten,
                "ma_gv": gv.ma_gv if gv else None,
                "ma_sv": sv.ma_sv if sv else None,
            }
        )


class LogoutView(APIView):
    """Đăng xuất: thu hồi token hiện tại của tài khoản."""

    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Token.objects.filter(user=request.user).delete()
        return Response({"detail": "Đăng xuất thành công."})


class DoiMatKhauView(APIView):
    """
    Đổi mật khẩu cho cả 3 vai trò.
    Hỗ trợ cả 2 luồng:
    - Đổi mật khẩu ngay tại màn hình Đăng nhập (gửi username, old_password, new_password, confirm_password)
    - Đổi mật khẩu khi đã đăng nhập có Token (không bắt buộc gửi lại username)
    """

    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [AllowAny]

    def post(self, request):
        username = str(request.data.get("username", "")).strip()
        old_password = request.data.get("old_password") or request.data.get("mat_khau_cu") or ""
        new_password = request.data.get("new_password") or request.data.get("mat_khau_moi") or ""
        confirm_password = request.data.get("confirm_password")

        if not username and request.user and request.user.is_authenticated:
            username = request.user.get_username()

        if not username or not old_password or not new_password:
            return Response(
                {"detail": "Vui lòng nhập đầy đủ tên đăng nhập, mật khẩu hiện tại và mật khẩu mới."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if request.user and request.user.is_authenticated:
            if username.lower() != request.user.get_username().lower() and get_user_role(request.user) != "admin":
                return Response(
                    {"detail": "Bạn chỉ có thể đổi mật khẩu của chính mình."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if confirm_password is not None and new_password != confirm_password:
            return Response(
                {"detail": "Mật khẩu xác nhận không khớp."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(new_password) < 8:
            return Response(
                {"detail": "Mật khẩu mới phải có ít nhất 8 ký tự."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if old_password == new_password:
            return Response(
                {"detail": "Mật khẩu mới phải khác mật khẩu hiện tại."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = authenticate(request=request, username=username, password=old_password)
        if user is None:
            return Response(
                {"detail": "Tên đăng nhập hoặc mật khẩu hiện tại không đúng."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not user.is_active:
            return Response(
                {"detail": "Tài khoản đã bị khóa, không thể đổi mật khẩu."},
                status=status.HTTP_403_FORBIDDEN,
            )

        user.set_password(new_password)
        user.save(update_fields=["password"])
        # Hủy token cũ để bắt buộc đăng nhập lại bằng mật khẩu mới
        Token.objects.filter(user=user).delete()

        return Response({"detail": "Đổi mật khẩu thành công. Vui lòng đăng nhập lại."})


class BaseAuthenticatedViewSet(ModelViewSet):
    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [RoleBasedPermission]

    def _search_keyword(self):
        return (
            self.request.query_params.get("search")
            or self.request.query_params.get("q")
            or ""
        ).strip()


class KhoaViewSet(BaseAuthenticatedViewSet):
    queryset = Khoa.objects.all()
    serializer_class = KhoaSerializer
    lookup_field = "ma_khoa"

    def get_queryset(self):
        queryset = Khoa.objects.all()
        kw = self._search_keyword()
        if kw:
            queryset = queryset.filter(
                Q(ma_khoa__icontains=kw) | Q(ten_khoa__icontains=kw)
            )
        return queryset


class LopViewSet(BaseAuthenticatedViewSet):
    serializer_class = LopSerializer
    lookup_field = "ma_lop"

    def get_queryset(self):
        queryset = Lop.objects.select_related("ma_khoa").all()

        if get_user_role(self.request.user) == "giang_vien":
            gv = resolve_giang_vien(self.request.user)
            if gv is None:
                return queryset.none()
            assigned_class_ids = (
                PhanCongGiangVien.objects.filter(
                    ma_giang_vien=gv,
                    ma_hoc_phan__ma_lop__isnull=False,
                )
                .values_list("ma_hoc_phan__ma_lop_id", flat=True)
                .distinct()
            )
            queryset = queryset.filter(pk__in=assigned_class_ids)

        ma_khoa = (
            self.request.query_params.get("ma_khoa")
            or self.request.query_params.get("khoa")
            or ""
        ).strip()
        if ma_khoa:
            queryset = queryset.filter(ma_khoa_id=ma_khoa)

        kw = self._search_keyword()
        if kw:
            queryset = queryset.filter(
                Q(ma_lop__icontains=kw)
                | Q(ten_lop__icontains=kw)
                | Q(ma_khoa__ma_khoa__icontains=kw)
                | Q(ma_khoa__ten_khoa__icontains=kw)
            )

        return queryset


class SinhVienViewSet(BaseAuthenticatedViewSet):
    serializer_class = SinhVienSerializer
    lookup_field = "ma_sv"

    def get_queryset(self):
        queryset = SinhVien.objects.all()

        if get_user_role(self.request.user) == "giang_vien":
            gv = resolve_giang_vien(self.request.user)
            if gv is None:
                return queryset.none()
            assigned_hps = PhanCongGiangVien.objects.filter(ma_giang_vien=gv).values_list(
                "ma_hoc_phan_id", flat=True
            )
            assigned_classes = (
                PhanCongGiangVien.objects.filter(
                    ma_giang_vien=gv,
                    ma_hoc_phan__ma_lop__isnull=False,
                )
                .values_list("ma_hoc_phan__ma_lop_id", flat=True)
                .distinct()
            )
            queryset = queryset.filter(
                Q(ma_lop__in=assigned_classes)
                | Q(ds_dang_ky__ma_hoc_phan_id__in=assigned_hps, ds_dang_ky__trang_thai=True)
            ).distinct()

        ma_lop = (
            self.request.query_params.get("ma_lop")
            or self.request.query_params.get("lop")
            or ""
        ).strip()
        if ma_lop:
            queryset = queryset.filter(ma_lop__iexact=ma_lop)

        ma_khoa = (
            self.request.query_params.get("ma_khoa")
            or self.request.query_params.get("khoa")
            or ""
        ).strip()
        if ma_khoa:
            lop_ids = Lop.objects.filter(ma_khoa_id=ma_khoa).values_list("ma_lop", flat=True)
            queryset = queryset.filter(ma_lop__in=lop_ids)

        ma_hoc_ky = (
            self.request.query_params.get("ma_hoc_ky")
            or self.request.query_params.get("hocky")
            or ""
        ).strip()
        if ma_hoc_ky:
            lop_ids_hk = LopHocPhan.objects.filter(
                ma_hoc_ky_id=ma_hoc_ky, ma_lop__isnull=False
            ).values_list("ma_lop_id", flat=True)
            queryset = queryset.filter(
                Q(ma_lop__in=lop_ids_hk)
                | Q(ds_dang_ky__ma_hoc_phan__ma_hoc_ky_id=ma_hoc_ky, ds_dang_ky__trang_thai=True)
            ).distinct()

        ma_hp = (
            self.request.query_params.get("lophocphan")
            or self.request.query_params.get("ma_hp")
            or ""
        ).strip()
        if ma_hp:
            lhp = LopHocPhan.objects.filter(pk=ma_hp).first()
            if lhp:
                sync_course_section_enrollments(lhp)
            queryset = queryset.filter(
                ds_dang_ky__ma_hoc_phan_id=ma_hp,
                ds_dang_ky__trang_thai=True,
            ).distinct()

        kw = self._search_keyword()
        if kw:
            queryset = queryset.filter(
                Q(ma_sv__icontains=kw)
                | Q(ho_ten__icontains=kw)
                | Q(email__icontains=kw)
                | Q(ma_lop__icontains=kw)
            )

        return queryset


class GiangVienViewSet(BaseAuthenticatedViewSet):
    queryset = GiangVien.objects.select_related("ma_khoa", "user").all()
    serializer_class = GiangVienSerializer
    lookup_field = "ma_gv"

    def get_queryset(self):
        queryset = GiangVien.objects.select_related("ma_khoa", "user").all()
        ma_khoa = (
            self.request.query_params.get("ma_khoa")
            or self.request.query_params.get("khoa")
            or ""
        ).strip()
        if ma_khoa:
            queryset = queryset.filter(ma_khoa_id=ma_khoa)

        trang_thai = _parse_bool_param(self.request.query_params.get("trang_thai"))
        if trang_thai is not None:
            queryset = queryset.filter(trang_thai=trang_thai)

        kw = self._search_keyword()
        if kw:
            queryset = queryset.filter(
                Q(ma_gv__icontains=kw)
                | Q(ho_ten__icontains=kw)
                | Q(email__icontains=kw)
                | Q(ma_khoa__ma_khoa__icontains=kw)
                | Q(ma_khoa__ten_khoa__icontains=kw)
            )
        return queryset


class MonHocViewSet(BaseAuthenticatedViewSet):
    serializer_class = MonHocSerializer
    lookup_field = "ma_mon"

    def get_queryset(self):
        queryset = MonHoc.objects.select_related("ma_khoa").all()

        if get_user_role(self.request.user) == "giang_vien":
            gv = resolve_giang_vien(self.request.user)
            if gv is None:
                return queryset.none()
            assigned_subject_ids = (
                PhanCongGiangVien.objects.filter(ma_giang_vien=gv)
                .values_list("ma_hoc_phan__ma_mon_hoc_id", flat=True)
                .distinct()
            )
            queryset = queryset.filter(pk__in=assigned_subject_ids)

        ma_khoa = (
            self.request.query_params.get("ma_khoa")
            or self.request.query_params.get("khoa")
            or ""
        ).strip()
        if ma_khoa:
            queryset = queryset.filter(ma_khoa_id=ma_khoa)

        trang_thai = _parse_bool_param(self.request.query_params.get("trang_thai"))
        if trang_thai is not None:
            queryset = queryset.filter(trang_thai=trang_thai)

        kw = self._search_keyword()
        if kw:
            queryset = queryset.filter(
                Q(ma_mon__icontains=kw)
                | Q(ten_mon__icontains=kw)
                | Q(ma_khoa__ma_khoa__icontains=kw)
            )

        return queryset


class HocKyViewSet(BaseAuthenticatedViewSet):
    queryset = HocKy.objects.all()
    serializer_class = HocKySerializer
    lookup_field = "ma_hoc_ky"

    def get_queryset(self):
        queryset = HocKy.objects.all()
        nam_hoc = (self.request.query_params.get("nam_hoc") or "").strip()
        if nam_hoc:
            queryset = queryset.filter(nam_hoc__icontains=nam_hoc)

        trang_thai = _parse_bool_param(self.request.query_params.get("trang_thai"))
        if trang_thai is not None:
            queryset = queryset.filter(trang_thai=trang_thai)

        kw = self._search_keyword()
        if kw:
            queryset = queryset.filter(
                Q(ma_hoc_ky__icontains=kw)
                | Q(ten_hoc_ky__icontains=kw)
                | Q(nam_hoc__icontains=kw)
            )
        return queryset


class LopHocPhanViewSet(BaseAuthenticatedViewSet):
    serializer_class = LopHocPhanSerializer
    lookup_field = "ma_hp"

    def get_queryset(self):
        queryset = LopHocPhan.objects.select_related(
            "ma_mon_hoc",
            "ma_hoc_ky",
            "ma_lop",
        ).prefetch_related("ds_giang_vien__ma_giang_vien")

        if get_user_role(self.request.user) == "giang_vien":
            gv = resolve_giang_vien(self.request.user)
            if gv is None:
                return queryset.none()
            queryset = queryset.filter(ds_giang_vien__ma_giang_vien=gv)

        ma_hoc_ky = (
            self.request.query_params.get("ma_hoc_ky")
            or self.request.query_params.get("hocky")
            or ""
        ).strip()
        if ma_hoc_ky:
            queryset = queryset.filter(ma_hoc_ky_id=ma_hoc_ky)

        ma_mon = (
            self.request.query_params.get("ma_mon_hoc")
            or self.request.query_params.get("monhoc")
            or ""
        ).strip()
        if ma_mon:
            queryset = queryset.filter(ma_mon_hoc_id=ma_mon)

        ma_lop = (
            self.request.query_params.get("ma_lop")
            or self.request.query_params.get("lop")
            or ""
        ).strip()
        if ma_lop:
            queryset = queryset.filter(ma_lop_id=ma_lop)

        ma_khoa = (
            self.request.query_params.get("ma_khoa")
            or self.request.query_params.get("khoa")
            or ""
        ).strip()
        if ma_khoa:
            queryset = queryset.filter(ma_mon_hoc__ma_khoa_id=ma_khoa)

        khoa_diem = _parse_bool_param(self.request.query_params.get("khoa_diem"))
        if khoa_diem is not None:
            queryset = queryset.filter(khoa_diem=khoa_diem)

        kw = self._search_keyword()
        if kw:
            queryset = queryset.filter(
                Q(ma_hp__icontains=kw)
                | Q(ma_mon_hoc__ma_mon__icontains=kw)
                | Q(ma_mon_hoc__ten_mon__icontains=kw)
                | Q(ma_hoc_ky__ma_hoc_ky__icontains=kw)
                | Q(ma_lop__ma_lop__icontains=kw)
            )

        return queryset.distinct()


class PhanCongGiangVienViewSet(BaseAuthenticatedViewSet):
    serializer_class = PhanCongGiangVienSerializer
    lookup_field = "ma_phan_cong"

    def get_queryset(self):
        queryset = PhanCongGiangVien.objects.select_related(
            "ma_giang_vien",
            "ma_hoc_phan",
            "ma_hoc_phan__ma_mon_hoc",
        ).all()

        if get_user_role(self.request.user) == "giang_vien":
            gv = resolve_giang_vien(self.request.user)
            if gv is None:
                return queryset.none()
            queryset = queryset.filter(ma_giang_vien=gv)

        ma_gv = (self.request.query_params.get("ma_giang_vien") or "").strip()
        if ma_gv:
            queryset = queryset.filter(ma_giang_vien_id=ma_gv)

        ma_hp = (
            self.request.query_params.get("ma_hoc_phan")
            or self.request.query_params.get("lophocphan")
            or ""
        ).strip()
        if ma_hp:
            queryset = queryset.filter(ma_hoc_phan_id=ma_hp)

        return queryset


class DangKyViewSet(BaseAuthenticatedViewSet):
    """CRUD danh sách sinh viên đăng ký trong từng lớp học phần (bảng dang_ky)."""

    serializer_class = DangKySerializer
    lookup_field = "ma_dang_ky"

    def get_queryset(self):
        queryset = DangKy.objects.select_related(
            "ma_hoc_phan",
            "ma_hoc_phan__ma_mon_hoc",
            "ma_sv",
        ).all()

        if get_user_role(self.request.user) == "giang_vien":
            gv = resolve_giang_vien(self.request.user)
            if gv is None:
                return queryset.none()
            queryset = queryset.filter(ma_hoc_phan__ds_giang_vien__ma_giang_vien=gv).distinct()

        ma_hp = (
            self.request.query_params.get("ma_hoc_phan")
            or self.request.query_params.get("lophocphan")
            or ""
        ).strip()
        if ma_hp:
            lhp = LopHocPhan.objects.filter(pk=ma_hp).first()
            if lhp:
                sync_course_section_enrollments(lhp)
            queryset = queryset.filter(ma_hoc_phan_id=ma_hp)

        ma_sv = (self.request.query_params.get("ma_sv") or "").strip()
        if ma_sv:
            queryset = queryset.filter(ma_sv_id=ma_sv)

        return queryset


class TaiKhoanViewSet(BaseAuthenticatedViewSet):
    """Quản lý tài khoản người dùng (chỉ dành cho Admin)."""

    serializer_class = TaiKhoanSerializer
    queryset = User.objects.prefetch_related("groups").all().order_by("id")

    def get_queryset(self):
        queryset = User.objects.prefetch_related("groups").all().order_by("id")
        kw = self._search_keyword()
        if kw:
            queryset = queryset.filter(
                Q(username__icontains=kw) | Q(email__icontains=kw)
            )
        return queryset

    def get_permissions(self):
        class AdminOnly(BasePermission):
            def has_permission(inner_self, request, view):
                return (
                    bool(request.user and request.user.is_authenticated)
                    and get_user_role(request.user) == "admin"
                )

        return [AdminOnly()]

    @action(detail=True, methods=["post"], url_path="toggle-active")
    def toggle_active(self, request, pk=None):
        user = self.get_object()
        if user.pk == request.user.pk:
            return Response(
                {"detail": "Không thể tự khóa tài khoản đang đăng nhập."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.is_active = not user.is_active
        user.save(update_fields=["is_active"])
        if not user.is_active:
            Token.objects.filter(user=user).delete()
        return Response(
            {
                "id": user.pk,
                "is_active": user.is_active,
                "detail": "Đã cập nhật trạng thái tài khoản.",
            }
        )

    def destroy(self, request, *args, **kwargs):
        user = self.get_object()
        if user.pk == request.user.pk:
            return Response(
                {"detail": "Không thể tự xóa tài khoản đang đăng nhập."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return super().destroy(request, *args, **kwargs)


class BangDiemLopHocPhanView(APIView):
    """
    GET, PUT /api/lophocphan/<ma_hp>/diem/
    - Admin và giảng viên phụ trách lớp học phần được xem và nhập/sửa điểm.
    - Giảng viên không phụ trách hoặc sinh viên bị từ chối (403 Forbidden).
    - Khi lớp học phần đã khóa điểm (khoa_diem=True), mọi thao tác sửa điểm bị chặn.
    """

    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def _get_section_and_check_perm(self, request, ma_hp):
        lhp = get_object_or_404(
            LopHocPhan.objects.select_related("ma_mon_hoc", "ma_hoc_ky", "ma_lop"),
            pk=ma_hp,
        )
        if not user_can_manage_section(request.user, lhp):
            return lhp, Response(
                {"detail": "Bạn không có quyền truy cập hoặc nhập điểm cho lớp học phần này."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return lhp, None

    def get(self, request, ma_hp):
        lhp, error_resp = self._get_section_and_check_perm(request, ma_hp)
        if error_resp is not None:
            return error_resp

        rows = build_grade_rows_for_section(lhp)
        cap_nhat_trang_thai_diem_lhp(lhp)
        return Response(
            {
                "lop_hoc_phan": serialize_lop_hoc_phan_summary(lhp),
                "bang_diem": rows,
                "results": rows,
            }
        )

    def _extract_items_and_reason(self, data):
        ly_do = ""
        if isinstance(data, list):
            return data, ly_do
        if isinstance(data, dict):
            ly_do = str(data.get("ly_do") or data.get("reason") or "").strip()
            for list_key in ("bang_diem", "diem", "danh_sach", "items", "rows"):
                if isinstance(data.get(list_key), list):
                    return data[list_key], ly_do
            if any(k in data for k in ("ma_sv", "mssv", "sinh_vien")):
                return [data], ly_do
        return None, ly_do

    def _handle_update(self, request, ma_hp):
        lhp, error_resp = self._get_section_and_check_perm(request, ma_hp)
        if error_resp is not None:
            return error_resp

        if lhp.khoa_diem:
            return Response(
                {"detail": "Lớp học phần đã khóa điểm, không thể nhập hoặc chỉnh sửa điểm."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        items, default_reason = self._extract_items_and_reason(request.data)
        if items is None:
            return Response(
                {
                    "detail": (
                        "Dữ liệu gửi lên không đúng định dạng. "
                        "Hãy gửi danh sách điểm trong trường 'bang_diem' (hoặc mảng JSON các dòng điểm)."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        sync_course_section_enrollments(lhp)
        enrollment_map = {
            dk.ma_sv_id.upper(): dk
            for dk in DangKy.objects.filter(ma_hoc_phan=lhp, trang_thai=True).select_related(
                "ma_sv", "bang_diem"
            )
        }

        parsed_updates = []
        for idx, item in enumerate(items, start=1):
            if not isinstance(item, dict):
                return Response(
                    {"detail": f"Dòng dữ liệu thứ {idx} không hợp lệ."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            ma_sv = str(
                item.get("ma_sv") or item.get("mssv") or item.get("sinh_vien") or ""
            ).strip()
            if not ma_sv:
                return Response(
                    {"detail": f"Dòng dữ liệu thứ {idx} thiếu mã sinh viên (ma_sv)."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            dk = enrollment_map.get(ma_sv.upper())
            if dk is None:
                return Response(
                    {
                        "detail": (
                            f"Sinh viên '{ma_sv}' không thuộc danh sách đăng ký "
                            f"của lớp học phần '{lhp.ma_hp}'."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            existing_diem = getattr(dk, "bang_diem", None)

            def pick_raw(keys, current_val):
                for k in keys:
                    if k in item:
                        return item[k], True
                return current_val, False

            raw_cc, has_cc = pick_raw(("diem_cc", "chuyen_can", "cc"), existing_diem.diem_cc if existing_diem else None)
            raw_gk, has_gk = pick_raw(("diem_gk", "giua_ky", "gk"), existing_diem.diem_gk if existing_diem else None)
            raw_ck, has_ck = pick_raw(("diem_ck", "cuoi_ky", "ck"), existing_diem.diem_ck if existing_diem else None)

            try:
                diem_cc = _parse_score_field(raw_cc, "Điểm chuyên cần", dk.ma_sv_id) if has_cc else (existing_diem.diem_cc if existing_diem else None)
                diem_gk = _parse_score_field(raw_gk, "Điểm giữa kỳ", dk.ma_sv_id) if has_gk else (existing_diem.diem_gk if existing_diem else None)
                diem_ck = _parse_score_field(raw_ck, "Điểm cuối kỳ", dk.ma_sv_id) if has_ck else (existing_diem.diem_ck if existing_diem else None)
            except ValueError as err:
                return Response({"detail": str(err)}, status=status.HTTP_400_BAD_REQUEST)

            ghi_chu = (
                str(item.get("ghi_chu") or "").strip()
                if "ghi_chu" in item
                else (existing_diem.ghi_chu if existing_diem else "")
            )
            row_reason = str(item.get("ly_do") or default_reason or "").strip()
            parsed_updates.append((dk, diem_cc, diem_gk, diem_ck, ghi_chu, row_reason))

        updated_count = 0
        with transaction.atomic():
            for dk, diem_cc, diem_gk, diem_ck, ghi_chu, row_reason in parsed_updates:
                diem_obj = getattr(dk, "bang_diem", None)
                if diem_obj is None:
                    old_state = (None, None, None, None, "")
                    new_tk, new_chu = tinh_diem_tong_ket_va_chu(
                        diem_cc, diem_gk, diem_ck, mon_hoc=lhp.ma_mon_hoc
                    )
                    new_state = (diem_cc, diem_gk, diem_ck, new_tk, new_chu)
                    if new_state == old_state and not ghi_chu:
                        continue
                    diem_obj = Diem.objects.create(
                        dang_ky=dk,
                        diem_cc=diem_cc,
                        diem_gk=diem_gk,
                        diem_ck=diem_ck,
                        ghi_chu=ghi_chu,
                    )
                    dk.bang_diem = diem_obj
                else:
                    old_state = (
                        diem_obj.diem_cc,
                        diem_obj.diem_gk,
                        diem_obj.diem_ck,
                        diem_obj.diem_tk,
                        diem_obj.diem_chu,
                    )
                    diem_obj.diem_cc = diem_cc
                    diem_obj.diem_gk = diem_gk
                    diem_obj.diem_ck = diem_ck
                    diem_obj.ghi_chu = ghi_chu
                    diem_obj.cap_nhat_tong_ket(mon_hoc=lhp.ma_mon_hoc)
                    new_state = (
                        diem_obj.diem_cc,
                        diem_obj.diem_gk,
                        diem_obj.diem_ck,
                        diem_obj.diem_tk,
                        diem_obj.diem_chu,
                    )
                    if new_state == old_state and diem_obj.ghi_chu == ghi_chu:
                        diem_obj.save(update_fields=["ghi_chu"])
                        continue
                    diem_obj.save()

                if new_state != old_state:
                    updated_count += 1
                    LichSuSuaDiem.objects.create(
                        diem=diem_obj,
                        nguoi_sua=request.user,
                        diem_cc_cu=old_state[0],
                        diem_gk_cu=old_state[1],
                        diem_ck_cu=old_state[2],
                        diem_tk_cu=old_state[3],
                        diem_chu_cu=old_state[4],
                        diem_cc_moi=new_state[0],
                        diem_gk_moi=new_state[1],
                        diem_ck_moi=new_state[2],
                        diem_tk_moi=new_state[3],
                        diem_chu_moi=new_state[4],
                        ly_do=row_reason or ("Nhập điểm lần đầu" if all(v is None for v in old_state[:3]) else "Cập nhật điểm"),
                    )

            cap_nhat_trang_thai_diem_lhp(lhp)

        rows = build_grade_rows_for_section(lhp)
        return Response(
            {
                "detail": f"Đã lưu bảng điểm ({updated_count} sinh viên có thay đổi điểm).",
                "so_ban_ghi_cap_nhat": updated_count,
                "lop_hoc_phan": serialize_lop_hoc_phan_summary(lhp),
                "bang_diem": rows,
                "results": rows,
            }
        )

    def put(self, request, ma_hp):
        return self._handle_update(request, ma_hp)

    def patch(self, request, ma_hp):
        return self._handle_update(request, ma_hp)

    def post(self, request, ma_hp):
        return self._handle_update(request, ma_hp)


class KhoaDiemLopHocPhanView(APIView):
    """
    POST /api/lophocphan/<ma_hp>/khoa-diem/
    Chỉ Admin có quyền khóa điểm (và mở khóa khi truyền {"khoa_diem": false}).
    """

    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, ma_hp):
        if get_user_role(request.user) != "admin":
            return Response(
                {"detail": "Chỉ quản trị viên mới có quyền khóa hoặc mở khóa điểm lớp học phần."},
                status=status.HTTP_403_FORBIDDEN,
            )

        lhp = get_object_or_404(LopHocPhan, pk=ma_hp)
        raw_lock = request.data.get("khoa_diem", True) if isinstance(request.data, dict) else True
        if isinstance(raw_lock, bool):
            lock_value = raw_lock
        else:
            parsed = _parse_bool_param(raw_lock)
            lock_value = True if parsed is None else parsed

        lhp.khoa_diem = lock_value
        lhp.save(update_fields=["khoa_diem"])
        cap_nhat_trang_thai_diem_lhp(lhp)

        action_label = "Đã khóa điểm" if lhp.khoa_diem else "Đã mở khóa điểm"
        return Response(
            {
                "ma_hp": lhp.ma_hp,
                "khoa_diem": lhp.khoa_diem,
                "trang_thai_diem": lhp.trang_thai_diem,
                "detail": f"{action_label} lớp học phần {lhp.ma_hp}.",
            }
        )


class LichSuDiemLopHocPhanView(APIView):
    """GET /api/lophocphan/<ma_hp>/lich-su-diem/ — Xem lịch sử sửa điểm của một lớp học phần."""

    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, ma_hp):
        lhp = get_object_or_404(
            LopHocPhan.objects.select_related("ma_mon_hoc", "ma_hoc_ky", "ma_lop"),
            pk=ma_hp,
        )
        if not user_can_manage_section(request.user, lhp):
            return Response(
                {"detail": "Bạn không có quyền xem lịch sử sửa điểm của lớp học phần này."},
                status=status.HTTP_403_FORBIDDEN,
            )

        qs = LichSuSuaDiem.objects.select_related(
            "diem__dang_ky__ma_sv",
            "diem__dang_ky__ma_hoc_phan__ma_mon_hoc",
            "nguoi_sua",
        ).filter(diem__dang_ky__ma_hoc_phan=lhp)

        ma_sv = (request.query_params.get("ma_sv") or "").strip()
        if ma_sv:
            qs = qs.filter(diem__dang_ky__ma_sv_id=ma_sv)

        data = LichSuSuaDiemSerializer(qs, many=True).data
        return Response(
            {
                "lop_hoc_phan": serialize_lop_hoc_phan_summary(lhp),
                "lich_su": data,
                "results": data,
            }
        )


class LichSuSuaDiemListView(APIView):
    """GET /api/lich-su-sua-diem/?lophocphan=<ma_hp>&ma_sv=<ma_sv>"""

    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = get_user_role(request.user)
        if role not in {"admin", "giang_vien"}:
            return Response(
                {"detail": "Bạn không có quyền xem lịch sử sửa điểm."},
                status=status.HTTP_403_FORBIDDEN,
            )

        qs = LichSuSuaDiem.objects.select_related(
            "diem__dang_ky__ma_sv",
            "diem__dang_ky__ma_hoc_phan__ma_mon_hoc",
            "nguoi_sua",
        )

        ma_hp = (
            request.query_params.get("lophocphan")
            or request.query_params.get("ma_hp")
            or ""
        ).strip()
        if ma_hp:
            lhp = get_object_or_404(LopHocPhan, pk=ma_hp)
            if not user_can_manage_section(request.user, lhp):
                return Response(
                    {"detail": "Bạn không phụ trách lớp học phần này."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            qs = qs.filter(diem__dang_ky__ma_hoc_phan=lhp)
        elif role == "giang_vien":
            gv = resolve_giang_vien(request.user)
            if gv is None:
                qs = qs.none()
            else:
                qs = qs.filter(
                    diem__dang_ky__ma_hoc_phan__ds_giang_vien__ma_giang_vien=gv
                ).distinct()

        ma_sv = (request.query_params.get("ma_sv") or "").strip()
        if ma_sv:
            qs = qs.filter(diem__dang_ky__ma_sv_id=ma_sv)

        data = LichSuSuaDiemSerializer(qs, many=True).data
        return Response({"lich_su": data, "results": data})


def _compute_stats_from_scores(total_students, scores_and_letters):
    """Tính điểm TB, cao nhất, thấp nhất, tỷ lệ qua môn và phổ điểm từ danh sách (diem_tk, diem_chu)."""
    graded_count = len(scores_and_letters)
    ungraded_count = max(0, total_students - graded_count)
    pho_diem_chu = {"A": 0, "B": 0, "C": 0, "D": 0, "F": 0}
    pho_diem_he_10 = {
        "0.0 - 3.9": 0,
        "4.0 - 5.4": 0,
        "5.5 - 6.9": 0,
        "7.0 - 8.4": 0,
        "8.5 - 10.0": 0,
    }

    if graded_count == 0:
        return {
            "tong_sinh_vien": total_students,
            "so_da_co_diem": 0,
            "so_chua_co_diem": ungraded_count,
            "diem_trung_binh": 0.0,
            "diem_cao_nhat": 0.0,
            "diem_thap_nhat": 0.0,
            "so_qua_mon": 0,
            "so_truot_mon": 0,
            "ty_le_qua_mon": 0.0,
            "ty_le_truot_mon": 0.0,
            "pho_diem_chu": pho_diem_chu,
            "pho_diem_he_10": pho_diem_he_10,
        }

    numeric_scores = []
    pass_count = 0
    for score_dec, letter in scores_and_letters:
        val = float(score_dec)
        numeric_scores.append(val)
        if score_dec >= Decimal("4.0"):
            pass_count += 1

        ltr = (letter or "").upper()
        if ltr in pho_diem_chu:
            pho_diem_chu[ltr] += 1

        if score_dec < Decimal("4.0"):
            pho_diem_he_10["0.0 - 3.9"] += 1
        elif score_dec < Decimal("5.5"):
            pho_diem_he_10["4.0 - 5.4"] += 1
        elif score_dec < Decimal("7.0"):
            pho_diem_he_10["5.5 - 6.9"] += 1
        elif score_dec < Decimal("8.5"):
            pho_diem_he_10["7.0 - 8.4"] += 1
        else:
            pho_diem_he_10["8.5 - 10.0"] += 1

    fail_count = graded_count - pass_count
    avg_score = round(sum(numeric_scores) / graded_count, 2)
    max_score = round(max(numeric_scores), 2)
    min_score = round(min(numeric_scores), 2)
    pass_rate = round((pass_count / graded_count) * 100.0, 2)
    fail_rate = round(100.0 - pass_rate, 2)

    return {
        "tong_sinh_vien": total_students,
        "so_da_co_diem": graded_count,
        "so_chua_co_diem": ungraded_count,
        "diem_trung_binh": avg_score,
        "diem_cao_nhat": max_score,
        "diem_thap_nhat": min_score,
        "so_qua_mon": pass_count,
        "so_truot_mon": fail_count,
        "ty_le_qua_mon": pass_rate,
        "ty_le_truot_mon": fail_rate,
        "pho_diem_chu": pho_diem_chu,
        "pho_diem_he_10": pho_diem_he_10,
    }


class ThongKeDiemView(APIView):
    """
    GET /api/thongke/?lophocphan=<ma_hp>&hocky=<ma_hoc_ky>&khoa=<ma_khoa>&monhoc=<ma_mon>&lop=<ma_lop>
    - Admin: thống kê toàn trường hoặc theo bộ lọc.
    - Giảng viên: thống kê các lớp học phần của mình (gọi vào lớp của người khác -> 403).
    - Sinh viên: không có quyền (403).
    """

    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = get_user_role(request.user)
        if role not in {"admin", "giang_vien"}:
            return Response(
                {"detail": "Bạn không có quyền xem thống kê điểm."},
                status=status.HTTP_403_FORBIDDEN,
            )

        ma_hp = (
            request.query_params.get("lophocphan")
            or request.query_params.get("ma_hp")
            or ""
        ).strip()
        ma_hoc_ky = (
            request.query_params.get("hocky")
            or request.query_params.get("ma_hoc_ky")
            or ""
        ).strip()
        ma_khoa = (
            request.query_params.get("khoa")
            or request.query_params.get("ma_khoa")
            or ""
        ).strip()
        ma_mon = (
            request.query_params.get("monhoc")
            or request.query_params.get("ma_mon_hoc")
            or ""
        ).strip()
        ma_lop = (
            request.query_params.get("lop")
            or request.query_params.get("ma_lop")
            or ""
        ).strip()

        sections_qs = LopHocPhan.objects.select_related(
            "ma_mon_hoc",
            "ma_hoc_ky",
            "ma_lop",
        )

        if ma_hp:
            target_lhp = get_object_or_404(sections_qs, pk=ma_hp)
            if not user_can_manage_section(request.user, target_lhp):
                return Response(
                    {"detail": "Bạn không phụ trách lớp học phần này."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            sections_qs = sections_qs.filter(pk=target_lhp.pk)
        elif role == "giang_vien":
            gv = resolve_giang_vien(request.user)
            if gv is None:
                sections_qs = sections_qs.none()
            else:
                sections_qs = sections_qs.filter(ds_giang_vien__ma_giang_vien=gv).distinct()

        if ma_hoc_ky:
            sections_qs = sections_qs.filter(ma_hoc_ky_id=ma_hoc_ky)
        if ma_khoa:
            sections_qs = sections_qs.filter(ma_mon_hoc__ma_khoa_id=ma_khoa)
        if ma_mon:
            sections_qs = sections_qs.filter(ma_mon_hoc_id=ma_mon)
        if ma_lop:
            sections_qs = sections_qs.filter(ma_lop_id=ma_lop)

        sections = list(sections_qs.distinct())
        for lhp in sections:
            sync_course_section_enrollments(lhp)

        all_total_entries = 0
        all_scores = []
        per_section_stats = []

        for lhp in sections:
            enrollments = list(
                DangKy.objects.filter(ma_hoc_phan=lhp, trang_thai=True).select_related("bang_diem")
            )
            sec_total = len(enrollments)
            sec_scores = []
            for dk in enrollments:
                diem = getattr(dk, "bang_diem", None)
                if diem is not None and diem.diem_tk is not None:
                    sec_scores.append((Decimal(str(diem.diem_tk)), diem.diem_chu))

            all_total_entries += sec_total
            all_scores.extend(sec_scores)

            sec_summary = _compute_stats_from_scores(sec_total, sec_scores)
            per_section_stats.append(
                {
                    "ma_hp": lhp.ma_hp,
                    "ma_mon_hoc": lhp.ma_mon_hoc_id,
                    "ten_mon_hoc": lhp.ma_mon_hoc.ten_mon,
                    "so_tin_chi": lhp.ma_mon_hoc.so_tin_chi,
                    "ma_hoc_ky": lhp.ma_hoc_ky_id,
                    "ten_hoc_ky": lhp.ma_hoc_ky.ten_hoc_ky,
                    "ma_lop": lhp.ma_lop_id,
                    "khoa_diem": lhp.khoa_diem,
                    "trang_thai_diem": lhp.trang_thai_diem,
                    **sec_summary,
                }
            )

        overall = _compute_stats_from_scores(all_total_entries, all_scores)
        tong_quan = {
            "so_lop_hoc_phan": len(sections),
            **overall,
        }

        return Response(
            {
                "bo_loc": {
                    "lophocphan": ma_hp or None,
                    "hocky": ma_hoc_ky or None,
                    "khoa": ma_khoa or None,
                    "monhoc": ma_mon or None,
                    "lop": ma_lop or None,
                },
                "tong_quan": tong_quan,
                "so_lop_hoc_phan": len(sections),
                "tong_sinh_vien": overall["tong_sinh_vien"],
                "so_da_co_diem": overall["so_da_co_diem"],
                "so_chua_co_diem": overall["so_chua_co_diem"],
                "diem_trung_binh": overall["diem_trung_binh"],
                "diem_cao_nhat": overall["diem_cao_nhat"],
                "diem_thap_nhat": overall["diem_thap_nhat"],
                "so_qua_mon": overall["so_qua_mon"],
                "so_truot_mon": overall["so_truot_mon"],
                "ty_le_qua_mon": overall["ty_le_qua_mon"],
                "ty_le_truot_mon": overall["ty_le_truot_mon"],
                "pho_diem": overall["pho_diem_chu"],
                "pho_diem_chu": overall["pho_diem_chu"],
                "pho_diem_he_10": overall["pho_diem_he_10"],
                "theo_lop_hoc_phan": per_section_stats,
            }
        )


class GuiEmailBaoDiemView(APIView):
    """
    POST /api/lophocphan/<ma_hp>/gui-email/
    Gửi email thông báo điểm học phần cho sinh viên qua Gmail SMTP (App Password).
    """

    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request, ma_hp):
        lhp = get_object_or_404(
            LopHocPhan.objects.select_related("ma_mon_hoc", "ma_hoc_ky", "ma_lop"),
            pk=ma_hp,
        )
        if not user_can_manage_section(request.user, lhp):
            return Response(
                {"detail": "Bạn không có quyền gửi email báo điểm cho lớp học phần này."},
                status=status.HTTP_403_FORBIDDEN,
            )

        is_smtp_backend = "smtp" in (settings.EMAIL_BACKEND or "").lower()
        if is_smtp_backend and (not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD):
            return Response(
                {
                    "detail": (
                        "Máy chủ chưa cấu hình EMAIL_HOST_USER và EMAIL_HOST_PASSWORD "
                        "(App Password Gmail 16 ký tự) trong file .env."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        sync_course_section_enrollments(lhp)
        enrollments_qs = DangKy.objects.filter(
            ma_hoc_phan=lhp, trang_thai=True
        ).select_related("ma_sv", "bang_diem")

        ma_sv_list = request.data.get("ma_sv_list") if isinstance(request.data, dict) else None
        if isinstance(ma_sv_list, list) and ma_sv_list:
            clean_ids = [str(x).strip() for x in ma_sv_list if str(x).strip()]
            enrollments_qs = enrollments_qs.filter(ma_sv_id__in=clean_ids)

        mon = lhp.ma_mon_hoc
        hk = lhp.ma_hoc_ky
        from_email = settings.EMAIL_HOST_USER or "noreply@qldiem.local"

        sent_list = []
        skipped_no_grade = []
        skipped_no_email = []
        failed_list = []

        messages_to_send = []
        for dk in enrollments_qs:
            sv = dk.ma_sv
            diem = getattr(dk, "bang_diem", None)
            if diem is None or diem.diem_tk is None:
                skipped_no_grade.append(sv.ma_sv)
                continue
            if not (sv.email or "").strip():
                skipped_no_email.append(sv.ma_sv)
                continue

            ket_qua = "ĐẠT (Qua môn)" if Decimal(str(diem.diem_tk)) >= Decimal("4.0") else "KHÔNG ĐẠT (Học lại)"
            subject = f"[Thông báo điểm] {mon.ten_mon} ({lhp.ma_hp}) - {hk.ten_hoc_ky}"
            body = (
                f"Xin chào {sv.ho_ten} (Mã SV: {sv.ma_sv}),\n\n"
                f"Hệ thống Quản lý điểm thi sinh viên thông báo kết quả học phần của bạn:\n"
                f"- Học kỳ: {hk.ten_hoc_ky} ({hk.nam_hoc})\n"
                f"- Lớp học phần: {lhp.ma_hp}\n"
                f"- Môn học: {mon.ten_mon} ({mon.ma_mon}) - {mon.so_tin_chi} tín chỉ\n"
                f"- Trọng số: Chuyên cần {float(mon.trong_so_cc)*100:.0f}% | "
                f"Giữa kỳ {float(mon.trong_so_gk)*100:.0f}% | "
                f"Cuối kỳ {float(mon.trong_so_ck)*100:.0f}%\n\n"
                f"KẾT QUẢ ĐIỂM:\n"
                f"- Điểm chuyên cần: {diem.diem_cc}\n"
                f"- Điểm giữa kỳ:    {diem.diem_gk}\n"
                f"- Điểm cuối kỳ:    {diem.diem_ck}\n"
                f"- Điểm tổng kết:   {diem.diem_tk} (Điểm chữ: {diem.diem_chu})\n"
                f"- Kết quả:         {ket_qua}\n"
            )
            if diem.ghi_chu:
                body += f"- Ghi chú:         {diem.ghi_chu}\n"
            body += "\nTrân trọng,\nPhòng Đào tạo & Giảng viên phụ trách."

            msg = EmailMessage(
                subject=subject,
                body=body,
                from_email=from_email,
                to=[sv.email.strip()],
            )
            messages_to_send.append((sv, msg))

        if not messages_to_send:
            return Response(
                {
                    "ma_hp": lhp.ma_hp,
                    "so_email_da_gui": 0,
                    "so_bo_qua_chua_co_diem": len(skipped_no_grade),
                    "so_bo_qua_thieu_email": len(skipped_no_email),
                    "danh_sach_da_gui": [],
                    "loi_gui": [],
                    "detail": "Không có sinh viên nào đủ điều kiện gửi email (cần có đủ điểm tổng kết và địa chỉ email).",
                }
            )

        try:
            connection = get_connection(fail_silently=False)
            connection.open()
        except Exception as exc:
            return Response(
                {"detail": f"Không kết nối được máy chủ gửi email SMTP: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        try:
            for sv, msg in messages_to_send:
                msg.connection = connection
                try:
                    msg.send(fail_silently=False)
                    sent_list.append({"ma_sv": sv.ma_sv, "ho_ten": sv.ho_ten, "email": sv.email})
                except Exception as exc:
                    failed_list.append({"ma_sv": sv.ma_sv, "email": sv.email, "loi": str(exc)})
        finally:
            try:
                connection.close()
            except Exception:
                pass

        return Response(
            {
                "ma_hp": lhp.ma_hp,
                "so_email_da_gui": len(sent_list),
                "so_bo_qua_chua_co_diem": len(skipped_no_grade),
                "so_bo_qua_thieu_email": len(skipped_no_email),
                "danh_sach_da_gui": sent_list,
                "loi_gui": failed_list,
                "detail": f"Đã gửi thành công {len(sent_list)} email báo điểm.",
            }
        )


class DiemCaNhanView(APIView):
    """
    GET /api/toi/diem/
    - Sinh viên: chỉ xem bảng điểm và GPA tích lũy của chính mình.
    - Admin: có thể truyền ?ma_sv=<ma_sv> để tra cứu phiếu điểm cá nhân của một sinh viên.
    - Giảng viên: có thể truyền ?ma_sv=<ma_sv> để xem điểm các học phần mình phụ trách của sinh viên đó.
    """

    authentication_classes = [TokenAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        role = get_user_role(request.user)
        requested_ma_sv = (request.query_params.get("ma_sv") or "").strip()

        if role == "sinh_vien":
            sv = resolve_sinh_vien(request.user)
            if sv is None:
                return Response(
                    {
                        "detail": (
                            "Tài khoản sinh viên chưa được liên kết với hồ sơ sinh viên. "
                            "Hãy liên hệ quản trị viên."
                        )
                    },
                    status=status.HTTP_404_NOT_FOUND,
                )
            if requested_ma_sv and requested_ma_sv.lower() != sv.ma_sv.lower():
                return Response(
                    {"detail": "Sinh viên chỉ được phép xem điểm của chính mình."},
                    status=status.HTTP_403_FORBIDDEN,
                )
        elif role in {"admin", "giang_vien"}:
            if not requested_ma_sv:
                return Response(
                    {"detail": "Vui lòng truyền tham số ?ma_sv=<mã sinh viên> để xem điểm cá nhân."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            sv = get_object_or_404(SinhVien, pk=requested_ma_sv)
        else:
            return Response(
                {"detail": "Bạn không có quyền truy cập."},
                status=status.HTTP_403_FORBIDDEN,
            )

        sync_student_enrollments(sv)
        enrollments_qs = (
            DangKy.objects.filter(ma_sv=sv, trang_thai=True)
            .select_related(
                "ma_hoc_phan",
                "ma_hoc_phan__ma_mon_hoc",
                "ma_hoc_phan__ma_hoc_ky",
                "bang_diem",
            )
            .order_by("ma_hoc_phan__ma_hoc_ky__ngay_bat_dau", "ma_hoc_phan__ma_hp")
        )

        if role == "giang_vien":
            gv = resolve_giang_vien(request.user)
            if gv is None:
                return Response(
                    {"detail": "Tài khoản giảng viên chưa liên kết hồ sơ giảng viên."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            enrollments_qs = enrollments_qs.filter(
                ma_hoc_phan__ds_giang_vien__ma_giang_vien=gv
            ).distinct()

        ma_hoc_ky = (
            request.query_params.get("hocky")
            or request.query_params.get("ma_hoc_ky")
            or ""
        ).strip()
        if ma_hoc_ky:
            enrollments_qs = enrollments_qs.filter(ma_hoc_phan__ma_hoc_ky_id=ma_hoc_ky)

        lop_obj = Lop.objects.select_related("ma_khoa").filter(pk=sv.ma_lop).first()

        rows = []
        total_credits_graded = 0
        total_credits_passed = 0
        weighted_sum_10 = Decimal("0")
        weighted_sum_4 = Decimal("0")
        graded_subjects = 0

        for dk in enrollments_qs:
            lhp = dk.ma_hoc_phan
            mon = lhp.ma_mon_hoc
            hk = lhp.ma_hoc_ky
            diem = getattr(dk, "bang_diem", None)
            diem_tk_dec = Decimal(str(diem.diem_tk)) if (diem and diem.diem_tk is not None) else None
            diem_chu = diem.diem_chu if diem else ""
            qua_mon = (diem_tk_dec >= Decimal("4.0")) if diem_tk_dec is not None else None

            if diem_tk_dec is not None:
                graded_subjects += 1
                tc = int(mon.so_tin_chi)
                total_credits_graded += tc
                weighted_sum_10 += diem_tk_dec * Decimal(tc)
                gpa4 = quy_doi_diem_he_4(diem_chu)
                if gpa4 is not None:
                    weighted_sum_4 += gpa4 * Decimal(tc)
                if qua_mon:
                    total_credits_passed += tc

            rows.append(
                {
                    "ma_hp": lhp.ma_hp,
                    "ma_mon_hoc": mon.ma_mon,
                    "ten_mon_hoc": mon.ten_mon,
                    "so_tin_chi": mon.so_tin_chi,
                    "ma_hoc_ky": hk.ma_hoc_ky,
                    "ten_hoc_ky": hk.ten_hoc_ky,
                    "nam_hoc": hk.nam_hoc,
                    "trong_so_cc": float(mon.trong_so_cc),
                    "trong_so_gk": float(mon.trong_so_gk),
                    "trong_so_ck": float(mon.trong_so_ck),
                    "diem_cc": _to_float_or_none(diem.diem_cc) if diem else None,
                    "diem_gk": _to_float_or_none(diem.diem_gk) if diem else None,
                    "diem_ck": _to_float_or_none(diem.diem_ck) if diem else None,
                    "diem_tk": float(diem_tk_dec) if diem_tk_dec is not None else None,
                    "diem_chu": diem_chu,
                    "qua_mon": qua_mon,
                    "khoa_diem": lhp.khoa_diem,
                    "ghi_chu": diem.ghi_chu if diem else "",
                }
            )

        gpa_10 = (
            float((weighted_sum_10 / Decimal(total_credits_graded)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            if total_credits_graded > 0
            else 0.0
        )
        gpa_4 = (
            float((weighted_sum_4 / Decimal(total_credits_graded)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            if total_credits_graded > 0
            else 0.0
        )

        return Response(
            {
                "sinh_vien": {
                    "ma_sv": sv.ma_sv,
                    "ho_ten": sv.ho_ten,
                    "ngay_sinh": sv.ngay_sinh.isoformat() if sv.ngay_sinh else "",
                    "gioi_tinh": sv.gioi_tinh,
                    "ma_lop": sv.ma_lop,
                    "ten_lop": lop_obj.ten_lop if lop_obj else "",
                    "ma_khoa": lop_obj.ma_khoa_id if lop_obj else "",
                    "ten_khoa": lop_obj.ma_khoa.ten_khoa if lop_obj else "",
                    "email": sv.email,
                },
                "tong_ket": {
                    "so_mon_dang_ky": len(rows),
                    "so_mon_da_co_diem": graded_subjects,
                    "tong_tin_chi_da_hoc": total_credits_graded,
                    "tong_tin_chi_tich_luy": total_credits_passed,
                    "diem_tb_he_10": gpa_10,
                    "diem_tb_he_4": gpa_4,
                },
                "bang_diem": rows,
                "results": rows,
            }
        )
