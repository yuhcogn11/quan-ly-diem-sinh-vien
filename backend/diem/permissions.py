
from rest_framework.permissions import BasePermission, SAFE_METHODS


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


class RoleBasedPermission(BasePermission):

    ADMIN_ONLY = {
        "KhoaViewSet",
        "GiangVienViewSet",
        "HocKyViewSet",
        "PhanCongGiangVienViewSet",
    }

    LECTURER_READ_ONLY = {
        "SinhVienViewSet",
        "LopViewSet",
        "MonHocViewSet",
        "LopHocPhanViewSet",
        "PhanCongGiangVienViewSet",
    }

    def has_permission(self, request, view):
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
