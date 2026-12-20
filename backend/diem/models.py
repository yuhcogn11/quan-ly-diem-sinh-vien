from django.conf import settings
from django.db import models


class Khoa(models.Model):
    ma_khoa = models.CharField(max_length=20, primary_key=True)
    ten_khoa = models.CharField(max_length=150, unique=True)
    class Meta:
        db_table = "khoa"
        ordering = ["ma_khoa"]
    def __str__(self):
        return f"{self.ma_khoa} - {self.ten_khoa}"


class Lop(models.Model):
    ma_lop = models.CharField(max_length=20, primary_key=True)
    ten_lop = models.CharField(max_length=150)
    ma_khoa = models.ForeignKey(Khoa, on_delete=models.PROTECT, db_column="ma_khoa", related_name="ds_lop")
    class Meta:
        db_table = "lop"
        ordering = ["ma_lop"]
    def __str__(self):
        return f"{self.ma_lop} - {self.ten_lop}"


class SinhVien(models.Model):
    ma_sv = models.CharField(max_length=20, primary_key=True)
    ho_ten = models.CharField(max_length=100)
    ngay_sinh = models.DateField()
    gioi_tinh = models.CharField(max_length=10, choices=[("Nam", "Nam"), ("Nữ", "Nữ"), ("Khác", "Khác")])
    email = models.EmailField(max_length=254)
    ma_lop = models.CharField(max_length=20)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="thong_tin_sinh_vien",
        db_column="user_id",
    )
    class Meta:
        db_table = "sinh_vien"
        ordering = ["ma_sv"]
    def __str__(self):
        return f"{self.ma_sv} - {self.ho_ten}"


# Các model dưới đây được bổ sung theo các trường mà giao diện TV2 đang sử dụng.
class GiangVien(models.Model):
    ma_gv = models.CharField(max_length=20, primary_key=True)
    ho_ten = models.CharField(max_length=100)
    email = models.EmailField(max_length=254, blank=True)
    ma_khoa = models.ForeignKey(Khoa, on_delete=models.PROTECT, db_column="ma_khoa", related_name="ds_giang_vien")
    trang_thai = models.BooleanField(default=True)
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="thong_tin_giang_vien",
        db_column="user_id",
    )
    class Meta:
        db_table = "giang_vien"
        ordering = ["ma_gv"]
    def __str__(self):
        return f"{self.ma_gv} - {self.ho_ten}"


class MonHoc(models.Model):
    ma_mon = models.CharField(max_length=20, primary_key=True)
    ten_mon = models.CharField(max_length=150)
    so_tin_chi = models.PositiveSmallIntegerField()
    ma_khoa = models.ForeignKey(Khoa, on_delete=models.PROTECT, db_column="ma_khoa", related_name="ds_mon_hoc")
    trong_so_cc = models.DecimalField(max_digits=5, decimal_places=3, default=0.100)
    trong_so_gk = models.DecimalField(max_digits=5, decimal_places=3, default=0.300)
    trong_so_ck = models.DecimalField(max_digits=5, decimal_places=3, default=0.600)
    trang_thai = models.BooleanField(default=True)
    class Meta:
        db_table = "mon_hoc"
        ordering = ["ma_mon"]
    def __str__(self):
        return f"{self.ma_mon} - {self.ten_mon}"


class HocKy(models.Model):
    ma_hoc_ky = models.CharField(max_length=20, primary_key=True)
    ten_hoc_ky = models.CharField(max_length=100)
    nam_hoc = models.CharField(max_length=20)
    hoc_ky = models.CharField(max_length=20)
    ngay_bat_dau = models.DateField()
    ngay_ket_thuc = models.DateField()
    trang_thai = models.BooleanField(default=True)
    class Meta:
        db_table = "hoc_ky"
        ordering = ["ma_hoc_ky"]
    def __str__(self):
        return f"{self.ma_hoc_ky} - {self.ten_hoc_ky}"


class LopHocPhan(models.Model):
    ma_hp = models.CharField(max_length=20, primary_key=True)
    ma_mon_hoc = models.ForeignKey(MonHoc, on_delete=models.PROTECT, db_column="ma_mon_hoc", related_name="ds_lop_hoc_phan")
    ma_hoc_ky = models.ForeignKey(HocKy, on_delete=models.PROTECT, db_column="ma_hoc_ky", related_name="ds_lop_hoc_phan")
    ma_lop = models.ForeignKey(Lop, on_delete=models.PROTECT, db_column="ma_lop", related_name="ds_lop_hoc_phan", null=True, blank=True)
    trang_thai_diem = models.CharField(max_length=30, default="Chưa nhập")
    khoa_diem = models.BooleanField(default=False)
    class Meta:
        db_table = "lop_hoc_phan"
        ordering = ["ma_hp"]
    def __str__(self):
        return self.ma_hp



class PhanCongGiangVien(models.Model):
    ma_phan_cong = models.BigAutoField(primary_key=True)
    ma_giang_vien = models.ForeignKey(
        GiangVien,
        on_delete=models.PROTECT,
        db_column="ma_giang_vien",
        related_name="ds_phan_cong",
    )
    ma_hoc_phan = models.ForeignKey(
        LopHocPhan,
        on_delete=models.CASCADE,
        db_column="ma_hoc_phan",
        related_name="ds_giang_vien",
    )
    vai_tro = models.CharField(
        max_length=50,
        default="Giảng viên phụ trách",
    )

    class Meta:
        db_table = "phan_cong_giang_vien"
        ordering = ["ma_phan_cong"]
        constraints = [
            models.UniqueConstraint(
                fields=["ma_giang_vien", "ma_hoc_phan"],
                name="uq_phan_cong_gv_hp",
            )
        ]

    def __str__(self):
        return f"{self.ma_giang_vien} - {self.ma_hoc_phan} ({self.vai_tro})"
