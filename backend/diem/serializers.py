from rest_framework import serializers

from .models import (
    SinhVien, Khoa, Lop, GiangVien, MonHoc, HocKy,
    LopHocPhan, PhanCongGiangVien,
)


class SinhVienSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = SinhVien
        fields = [
            "ma_sv", "ho_ten", "ngay_sinh", "gioi_tinh",
            "email", "ma_lop", "user_id",
        ]


class KhoaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Khoa
        fields = ["ma_khoa", "ten_khoa"]


class LopSerializer(serializers.ModelSerializer):
    ma_khoa = serializers.SlugRelatedField(
        slug_field="ma_khoa",
        queryset=Khoa.objects.all(),
    )

    class Meta:
        model = Lop
        fields = ["ma_lop", "ten_lop", "ma_khoa"]


class GiangVienSerializer(serializers.ModelSerializer):
    ma_khoa = serializers.SlugRelatedField(
        slug_field="ma_khoa",
        queryset=Khoa.objects.all(),
    )
    user_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = GiangVien
        fields = [
            "ma_gv", "ho_ten", "email", "ma_khoa",
            "trang_thai", "user_id",
        ]


class MonHocSerializer(serializers.ModelSerializer):
    ma_khoa = serializers.SlugRelatedField(
        slug_field="ma_khoa",
        queryset=Khoa.objects.all(),
    )

    class Meta:
        model = MonHoc
        fields = [
            "ma_mon", "ten_mon", "so_tin_chi", "ma_khoa",
            "trong_so_cc", "trong_so_gk", "trong_so_ck",
            "trang_thai",
        ]


class HocKySerializer(serializers.ModelSerializer):
    class Meta:
        model = HocKy
        fields = [
            "ma_hoc_ky", "ten_hoc_ky", "nam_hoc", "hoc_ky",
            "ngay_bat_dau", "ngay_ket_thuc", "trang_thai",
        ]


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

    class Meta:
        model = LopHocPhan
        fields = [
            "ma_hp", "ma_mon_hoc", "ma_hoc_ky", "ma_lop",
            "trang_thai_diem", "khoa_diem",
        ]


class PhanCongGiangVienSerializer(serializers.ModelSerializer):
    ma_giang_vien = serializers.SlugRelatedField(
        slug_field="ma_gv",
        queryset=GiangVien.objects.all(),
    )
    ma_hoc_phan = serializers.SlugRelatedField(
        slug_field="ma_hp",
        queryset=LopHocPhan.objects.all(),
    )

    class Meta:
        model = PhanCongGiangVien
        fields = [
            "ma_phan_cong", "ma_giang_vien",
            "ma_hoc_phan", "vai_tro",
        ]
        read_only_fields = ["ma_phan_cong"]


from django.contrib.auth.models import User, Group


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
            raise serializers.ValidationError({"password": "Vui lòng nhập mật khẩu ban đầu."})
        role = self.initial_data.get("role")
        if role not in {"admin", "giang_vien", "sinh_vien"}:
            raise serializers.ValidationError({"role": "Vai trò không hợp lệ."})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        role = self.initial_data.get("role")
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.set([group])
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        role = self.initial_data.get("role")
        for key, value in validated_data.items():
            setattr(instance, key, value)
        if password:
            instance.set_password(password)
        instance.save()
        if role:
            group, _ = Group.objects.get_or_create(name=role)
            instance.groups.set([group])
        return instance
