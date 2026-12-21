from decimal import Decimal, ROUND_HALF_UP

from django.contrib.auth.models import Group, User
from rest_framework import serializers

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
from .permissions import get_user_role, resolve_giang_vien, resolve_sinh_vien


def sync_student_enrollments(sinh_vien):
    """Tự động đăng ký sinh viên vào các lớp học phần mở cho lớp hành chính của sinh viên đó."""
    ma_lop = (sinh_vien.ma_lop or "").strip()
    if not ma_lop:
        return
    sections = LopHocPhan.objects.filter(ma_lop__ma_lop__iexact=ma_lop)
    for lhp in sections:
        DangKy.objects.get_or_create(ma_hoc_phan=lhp, ma_sv=sinh_vien)


def sync_course_section_enrollments(lop_hoc_phan):
    """Đảm bảo mọi sinh viên thuộc lớp hành chính của lớp học phần đều có bản ghi trong bảng dang_ky."""
    if not lop_hoc_phan.ma_lop_id:
        return
    ma_lop = lop_hoc_phan.ma_lop_id.strip()
    existing_sv_ids = set(
        DangKy.objects.filter(ma_hoc_phan=lop_hoc_phan).values_list("ma_sv_id", flat=True)
    )
    students = SinhVien.objects.filter(ma_lop__iexact=ma_lop).exclude(ma_sv__in=existing_sv_ids)
    new_rows = [DangKy(ma_hoc_phan=lop_hoc_phan, ma_sv=sv) for sv in students]
    if new_rows:
        DangKy.objects.bulk_create(new_rows, ignore_conflicts=True)


def auto_link_profile_to_existing_user(instance, target_role, code_value):
    """Tự động liên kết hồ sơ SinhVien/GiangVien với tài khoản User cùng vai trò nếu khớp mã hoặc email."""
    if instance.user_id is not None:
        return instance

    candidates = User.objects.filter(groups__name=target_role)
    if target_role == "giang_vien":
        candidates = candidates.filter(thong_tin_giang_vien__isnull=True)
    else:
        candidates = candidates.filter(thong_tin_sinh_vien__isnull=True)

    matched_user = None
    if code_value:
        matched_user = candidates.filter(username__iexact=code_value.strip()).first()

    if matched_user is None and instance.email:
        email_matches = list(candidates.filter(email__iexact=instance.email.strip())[:2])
        if len(email_matches) == 1:
            matched_user = email_matches[0]

    if matched_user is not None:
        instance.user = matched_user
        instance.save(update_fields=["user"])

    return instance


class SinhVienSerializer(serializers.ModelSerializer):
    user_id = serializers.PrimaryKeyRelatedField(
        source="user",
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = SinhVien
        fields = [
            "ma_sv",
            "ho_ten",
            "ngay_sinh",
            "gioi_tinh",
            "email",
            "ma_lop",
            "user_id",
        ]

    def create(self, validated_data):
        sv = super().create(validated_data)
        auto_link_profile_to_existing_user(sv, "sinh_vien", sv.ma_sv)
        sync_student_enrollments(sv)
        return sv

    def update(self, instance, validated_data):
        sv = super().update(instance, validated_data)
        auto_link_profile_to_existing_user(sv, "sinh_vien", sv.ma_sv)
        sync_student_enrollments(sv)
        return sv


class KhoaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Khoa
        fields = ["ma_khoa", "ten_khoa"]


class LopSerializer(serializers.ModelSerializer):
    ma_khoa = serializers.SlugRelatedField(
        slug_field="ma_khoa",
        queryset=Khoa.objects.all(),
    )
    ten_khoa = serializers.CharField(source="ma_khoa.ten_khoa", read_only=True)

    class Meta:
        model = Lop
        fields = ["ma_lop", "ten_lop", "ma_khoa", "ten_khoa"]


class GiangVienSerializer(serializers.ModelSerializer):
    ma_khoa = serializers.SlugRelatedField(
        slug_field="ma_khoa",
        queryset=Khoa.objects.all(),
    )
    ten_khoa = serializers.CharField(source="ma_khoa.ten_khoa", read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(
        source="user",
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = GiangVien
        fields = [
            "ma_gv",
            "ho_ten",
            "email",
            "ma_khoa",
            "ten_khoa",
            "trang_thai",
            "user_id",
        ]

    def create(self, validated_data):
        gv = super().create(validated_data)
        auto_link_profile_to_existing_user(gv, "giang_vien", gv.ma_gv)
        return gv

    def update(self, instance, validated_data):
        gv = super().update(instance, validated_data)
        auto_link_profile_to_existing_user(gv, "giang_vien", gv.ma_gv)
        return gv


class MonHocSerializer(serializers.ModelSerializer):
    ma_khoa = serializers.SlugRelatedField(
        slug_field="ma_khoa",
        queryset=Khoa.objects.all(),
    )
    ten_khoa = serializers.CharField(source="ma_khoa.ten_khoa", read_only=True)

    class Meta:
        model = MonHoc
        fields = [
            "ma_mon",
            "ten_mon",
            "so_tin_chi",
            "ma_khoa",
            "ten_khoa",
            "trong_so_cc",
            "trong_so_gk",
            "trong_so_ck",
            "trang_thai",
        ]

    def validate_so_tin_chi(self, value):
        if value <= 0:
            raise serializers.ValidationError("Số tín chỉ phải lớn hơn 0.")
        return value

    def validate(self, attrs):
        cc = attrs.get(
            "trong_so_cc",
            self.instance.trong_so_cc if self.instance else Decimal("0.100"),
        )
        gk = attrs.get(
            "trong_so_gk",
            self.instance.trong_so_gk if self.instance else Decimal("0.300"),
        )
        ck = attrs.get(
            "trong_so_ck",
            self.instance.trong_so_ck if self.instance else Decimal("0.600"),
        )

        for field_name, val in (
            ("trong_so_cc", cc),
            ("trong_so_gk", gk),
            ("trong_so_ck", ck),
        ):
            if Decimal(str(val)) < Decimal("0"):
                raise serializers.ValidationError({field_name: "Trọng số không được âm."})

        total = Decimal(str(cc)) + Decimal(str(gk)) + Decimal(str(ck))
        if abs(total - Decimal("100")) <= Decimal("0.01"):
            attrs["trong_so_cc"] = (Decimal(str(cc)) / Decimal("100")).quantize(
                Decimal("0.001"), rounding=ROUND_HALF_UP
            )
            attrs["trong_so_gk"] = (Decimal(str(gk)) / Decimal("100")).quantize(
                Decimal("0.001"), rounding=ROUND_HALF_UP
            )
            attrs["trong_so_ck"] = (Decimal(str(ck)) / Decimal("100")).quantize(
                Decimal("0.001"), rounding=ROUND_HALF_UP
            )
        elif abs(total - Decimal("1")) > Decimal("0.005"):
            raise serializers.ValidationError(
                "Tổng 3 trọng số điểm (chuyên cần + giữa kỳ + cuối kỳ) phải bằng 1.0 (hoặc 100%)."
            )
        return attrs

    def update(self, instance, validated_data):
        old_weights = (instance.trong_so_cc, instance.trong_so_gk, instance.trong_so_ck)
        mon_hoc = super().update(instance, validated_data)
        new_weights = (mon_hoc.trong_so_cc, mon_hoc.trong_so_gk, mon_hoc.trong_so_ck)

        if old_weights != new_weights:
            # Tự động tính lại điểm tổng kết và điểm chữ cho các lớp học phần chưa khóa điểm
            grades = Diem.objects.select_related(
                "dang_ky__ma_hoc_phan__ma_mon_hoc"
            ).filter(
                dang_ky__ma_hoc_phan__ma_mon_hoc=mon_hoc,
                dang_ky__ma_hoc_phan__khoa_diem=False,
            )
            for diem in grades:
                diem.cap_nhat_tong_ket(mon_hoc=mon_hoc)
                diem.save(update_fields=["diem_tk", "diem_chu", "cap_nhat_luc"])

        return mon_hoc


class HocKySerializer(serializers.ModelSerializer):
    class Meta:
        model = HocKy
        fields = [
            "ma_hoc_ky",
            "ten_hoc_ky",
            "nam_hoc",
            "hoc_ky",
            "ngay_bat_dau",
            "ngay_ket_thuc",
            "trang_thai",
        ]

    def validate(self, attrs):
        start = attrs.get(
            "ngay_bat_dau",
            self.instance.ngay_bat_dau if self.instance else None,
        )
        end = attrs.get(
            "ngay_ket_thuc",
            self.instance.ngay_ket_thuc if self.instance else None,
        )
        if start and end and end < start:
            raise serializers.ValidationError(
                {"ngay_ket_thuc": "Ngày kết thúc phải lớn hơn hoặc bằng ngày bắt đầu."}
            )
        return attrs


class LopHocPhanSerializer(serializers.ModelSerializer):
    ma_mon_hoc = serializers.SlugRelatedField(
        slug_field="ma_mon",
        queryset=MonHoc.objects.all(),
    )
    ma_hoc_ky = serializers.SlugRelatedField(
        slug_field="ma_hoc_ky",
        queryset=HocKy.objects.all(),
    )
    ma_lop = serializers.SlugRelatedField(
        slug_field="ma_lop",
        queryset=Lop.objects.all(),
        allow_null=True,
        required=False,
    )
    ten_mon_hoc = serializers.CharField(source="ma_mon_hoc.ten_mon", read_only=True)
    so_tin_chi = serializers.IntegerField(source="ma_mon_hoc.so_tin_chi", read_only=True)
    trong_so_cc = serializers.DecimalField(
        source="ma_mon_hoc.trong_so_cc", max_digits=5, decimal_places=3, read_only=True
    )
    trong_so_gk = serializers.DecimalField(
        source="ma_mon_hoc.trong_so_gk", max_digits=5, decimal_places=3, read_only=True
    )
    trong_so_ck = serializers.DecimalField(
        source="ma_mon_hoc.trong_so_ck", max_digits=5, decimal_places=3, read_only=True
    )
    ten_hoc_ky = serializers.CharField(source="ma_hoc_ky.ten_hoc_ky", read_only=True)
    ten_lop = serializers.SerializerMethodField()
    giang_vien_phu_trach = serializers.SerializerMethodField()

    class Meta:
        model = LopHocPhan
        fields = [
            "ma_hp",
            "ma_mon_hoc",
            "ten_mon_hoc",
            "so_tin_chi",
            "trong_so_cc",
            "trong_so_gk",
            "trong_so_ck",
            "ma_hoc_ky",
            "ten_hoc_ky",
            "ma_lop",
            "ten_lop",
            "giang_vien_phu_trach",
            "trang_thai_diem",
            "khoa_diem",
        ]

    def get_ten_lop(self, obj):
        return obj.ma_lop.ten_lop if obj.ma_lop else ""

    def get_giang_vien_phu_trach(self, obj):
        assignments = obj.ds_giang_vien.select_related("ma_giang_vien").all()
        return [
            f"{pc.ma_giang_vien.ma_gv} - {pc.ma_giang_vien.ho_ten}"
            for pc in assignments
        ]

    def create(self, validated_data):
        lhp = super().create(validated_data)
        sync_course_section_enrollments(lhp)
        return lhp

    def update(self, instance, validated_data):
        lhp = super().update(instance, validated_data)
        sync_course_section_enrollments(lhp)
        return lhp


class PhanCongGiangVienSerializer(serializers.ModelSerializer):
    ma_giang_vien = serializers.SlugRelatedField(
        slug_field="ma_gv",
        queryset=GiangVien.objects.all(),
    )
    ma_hoc_phan = serializers.SlugRelatedField(
        slug_field="ma_hp",
        queryset=LopHocPhan.objects.all(),
    )
    ten_giang_vien = serializers.CharField(source="ma_giang_vien.ho_ten", read_only=True)
    ten_mon_hoc = serializers.CharField(
        source="ma_hoc_phan.ma_mon_hoc.ten_mon", read_only=True
    )

    class Meta:
        model = PhanCongGiangVien
        fields = [
            "ma_phan_cong",
            "ma_giang_vien",
            "ten_giang_vien",
            "ma_hoc_phan",
            "ten_mon_hoc",
            "vai_tro",
        ]
        read_only_fields = ["ma_phan_cong"]


class DangKySerializer(serializers.ModelSerializer):
    ma_hoc_phan = serializers.SlugRelatedField(
        slug_field="ma_hp",
        queryset=LopHocPhan.objects.all(),
    )
    ma_sv = serializers.SlugRelatedField(
        slug_field="ma_sv",
        queryset=SinhVien.objects.all(),
    )
    ho_ten_sv = serializers.CharField(source="ma_sv.ho_ten", read_only=True)
    ma_lop_sv = serializers.CharField(source="ma_sv.ma_lop", read_only=True)
    ten_mon_hoc = serializers.CharField(
        source="ma_hoc_phan.ma_mon_hoc.ten_mon", read_only=True
    )

    class Meta:
        model = DangKy
        fields = [
            "ma_dang_ky",
            "ma_hoc_phan",
            "ten_mon_hoc",
            "ma_sv",
            "ho_ten_sv",
            "ma_lop_sv",
            "ngay_dang_ky",
            "trang_thai",
        ]
        read_only_fields = ["ma_dang_ky", "ngay_dang_ky"]


class LichSuSuaDiemSerializer(serializers.ModelSerializer):
    ma_hp = serializers.CharField(source="diem.dang_ky.ma_hoc_phan_id", read_only=True)
    ten_mon_hoc = serializers.CharField(
        source="diem.dang_ky.ma_hoc_phan.ma_mon_hoc.ten_mon", read_only=True
    )
    ma_sv = serializers.CharField(source="diem.dang_ky.ma_sv_id", read_only=True)
    ho_ten_sv = serializers.CharField(source="diem.dang_ky.ma_sv.ho_ten", read_only=True)
    nguoi_sua_username = serializers.SerializerMethodField()

    class Meta:
        model = LichSuSuaDiem
        fields = [
            "ma_lich_su",
            "ma_hp",
            "ten_mon_hoc",
            "ma_sv",
            "ho_ten_sv",
            "nguoi_sua",
            "nguoi_sua_username",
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
        ]

    def get_nguoi_sua_username(self, obj):
        return obj.nguoi_sua.username if obj.nguoi_sua else ""


class TaiKhoanSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()
    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "is_active", "role", "password"]
        read_only_fields = ["id", "role"]

    def get_role(self, obj):
        names = set(obj.groups.values_list("name", flat=True))
        for role in ("admin", "giang_vien", "sinh_vien"):
            if role in names:
                return role
        return "admin" if obj.is_superuser else "Chưa gán vai trò"

    def validate_username(self, value):
        qs = User.objects.filter(username=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("Tên đăng nhập đã tồn tại.")
        return value

    def validate(self, attrs):
        if self.instance is None and not attrs.get("password"):
            raise serializers.ValidationError(
                {"password": "Vui lòng nhập mật khẩu ban đầu."}
            )
        has_role_in_payload = "role" in self.initial_data
        role = self.initial_data.get("role")
        if self.instance is None or has_role_in_payload:
            if role not in {"admin", "giang_vien", "sinh_vien"}:
                raise serializers.ValidationError({"role": "Vai trò không hợp lệ."})
        return attrs

    def _auto_link_user(self, user):
        role = get_user_role(user)
        if role == "giang_vien":
            resolve_giang_vien(user)
        elif role == "sinh_vien":
            resolve_sinh_vien(user)

    def create(self, validated_data):
        password = validated_data.pop("password")
        role = self.initial_data.get("role")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.set([group])
        self._auto_link_user(user)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        role = self.initial_data.get("role")
        for key, value in validated_data.items():
            setattr(instance, key, value)
        if password:
            instance.set_password(password)
        instance.save()
        if role in {"admin", "giang_vien", "sinh_vien"}:
            group, _ = Group.objects.get_or_create(name=role)
            instance.groups.set([group])
        self._auto_link_user(instance)
        return instance
