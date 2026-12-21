from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import GiangVien, PhanCongGiangVien, SinhVien


ROLE_ALIASES = {
    "admin": "admin",
    "administrator": "admin",
    "quan_tri_vien": "admin",
    "quản trị viên": "admin",
    "giang_vien": "giang_vien",
    "giangvien": "giang_vien",
    "giảng viên": "giang_vien",
    "sinh_vien": "sinh_vien",
    "sinhvien": "sinh_vien",
    "sinh viên": "sinh_vien",
}


def get_user_role(user):
    if not user or not user.is_authenticated:
        return None

    if user.is_superuser:
        return "admin"

    for field_name in ("role", "vai_tro", "user_role"):
        value = getattr(user, field_name, None)

        if isinstance(value, str):
            role = value.strip().lower()
            role = ROLE_ALIASES.get(role, role)

            if role in {"admin", "giang_vien", "sinh_vien"}:
                return role

    for group_name in user.groups.values_list("name", flat=True):
        role = group_name.strip().lower()
        role = ROLE_ALIASES.get(role, role)

        if role in {"admin", "giang_vien", "sinh_vien"}:
            return role

    return None


def resolve_giang_vien(user):
    """Tìm hồ sơ GiangVien ứng với tài khoản đang đăng nhập (tự động gắn user_id nếu khớp mã GV hoặc email)."""
    if not user or not user.is_authenticated:
        return None

    gv = GiangVien.objects.filter(user=user).first()
    if gv is not None:
        return gv

    if get_user_role(user) != "giang_vien":
        return None

    username = (user.get_username() or "").strip()
    if username:
        gv = GiangVien.objects.filter(user__isnull=True, ma_gv__iexact=username).first()
        if gv is not None:
            gv.user = user
            gv.save(update_fields=["user"])
            return gv

    email = (getattr(user, "email", "") or "").strip()
    if email:
        matches = list(GiangVien.objects.filter(user__isnull=True, email__iexact=email)[:2])
        if len(matches) == 1:
            gv = matches[0]
            gv.user = user
            gv.save(update_fields=["user"])
            return gv

    return None


def resolve_sinh_vien(user):
    """Tìm hồ sơ SinhVien ứng với tài khoản đang đăng nhập (tự động gắn user_id nếu khớp mã SV hoặc email)."""
    if not user or not user.is_authenticated:
        return None

    sv = SinhVien.objects.filter(user=user).first()
    if sv is not None:
        return sv

    if get_user_role(user) != "sinh_vien":
        return None

    username = (user.get_username() or "").strip()
    if username:
        sv = SinhVien.objects.filter(user__isnull=True, ma_sv__iexact=username).first()
        if sv is not None:
            sv.user = user
            sv.save(update_fields=["user"])
            return sv

    email = (getattr(user, "email", "") or "").strip()
    if email:
        matches = list(SinhVien.objects.filter(user__isnull=True, email__iexact=email)[:2])
        if len(matches) == 1:
            sv = matches[0]
            sv.user = user
            sv.save(update_fields=["user"])
            return sv

    return None


def user_can_manage_section(user, lop_hoc_phan):
    """Kiểm tra người dùng có quyền quản lý/nhập điểm/thống kê/gửi email cho lớp học phần hay không."""
    role = get_user_role(user)
    if role == "admin":
        return True
    if role == "giang_vien":
        gv = resolve_giang_vien(user)
        if gv is None:
            return False
        return PhanCongGiangVien.objects.filter(
            ma_giang_vien=gv,
            ma_hoc_phan=lop_hoc_phan,
        ).exists()
    return False


class RoleBasedPermission(BasePermission):
    """
    Phân quyền cho các API danh mục:
    - Admin: toàn quyền CRUD
    - Giảng viên: chỉ xem (GET/HEAD/OPTIONS) các danh mục phục vụ tra cứu/lọc; sửa/xóa bị chặn 403
    - Sinh viên: không được truy cập danh mục quản trị (403)
    """

    LECTURER_READ_ONLY = {
        "KhoaViewSet",
        "LopViewSet",
        "SinhVienViewSet",
        "GiangVienViewSet",
        "MonHocViewSet",
        "HocKyViewSet",
        "LopHocPhanViewSet",
        "PhanCongGiangVienViewSet",
        "DangKyViewSet",
    }

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        role = get_user_role(request.user)
        view_name = view.__class__.__name__

        if role == "admin":
            return True

        if role == "giang_vien":
            return (
                view_name in self.LECTURER_READ_ONLY
                and request.method in SAFE_METHODS
            )

        return False
