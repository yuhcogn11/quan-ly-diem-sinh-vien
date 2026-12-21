from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


SCORE_VALIDATORS = [
    MinValueValidator(Decimal("0.00"), message="Điểm không được nhỏ hơn 0."),
    MaxValueValidator(Decimal("10.00"), message="Điểm không được lớn hơn 10."),
]


def normalize_weights(trong_so_cc, trong_so_gk, trong_so_ck):
    """Chuẩn hóa bộ 3 trọng số về hệ số tổng bằng 1 (hỗ trợ cả 0.1/0.3/0.6 và 10/30/60)."""
    w_cc = Decimal(str(trong_so_cc if trong_so_cc is not None else "0.1"))
    w_gk = Decimal(str(trong_so_gk if trong_so_gk is not None else "0.3"))
    w_ck = Decimal(str(trong_so_ck if trong_so_ck is not None else "0.6"))
    total = w_cc + w_gk + w_ck
    if abs(total - Decimal("100")) <= Decimal("0.01"):
        return w_cc / Decimal("100"), w_gk / Decimal("100"), w_ck / Decimal("100")
    if total > 0 and abs(total - Decimal("1")) <= Decimal("0.01"):
        return w_cc, w_gk, w_ck
    if total > 0:
        return w_cc / total, w_gk / total, w_ck / total
    return Decimal("0.1"), Decimal("0.3"), Decimal("0.6")


def quy_doi_diem_chu(diem_tk):
    """Quy đổi điểm tổng kết hệ 10 sang điểm chữ: A >= 8.5, B >= 7.0, C >= 5.5, D >= 4.0, < 4.0 là F."""
    if diem_tk is None:
        return ""
    score = Decimal(str(diem_tk))
    if score >= Decimal("8.5"):
        return "A"
    if score >= Decimal("7.0"):
        return "B"
    if score >= Decimal("5.5"):
        return "C"
    if score >= Decimal("4.0"):
        return "D"
    return "F"


def quy_doi_diem_he_4(diem_chu):
    """Quy đổi điểm chữ sang thang điểm 4 phục vụ tính GPA tích lũy."""
    mapping = {
        "A": Decimal("4.0"),
        "B": Decimal("3.0"),
        "C": Decimal("2.0"),
        "D": Decimal("1.0"),
        "F": Decimal("0.0"),
    }
    return mapping.get((diem_chu or "").upper())


def tinh_diem_tong_ket_va_chu(diem_cc, diem_gk, diem_ck, mon_hoc=None):
    """Tính điểm tổng kết (làm tròn 2 chữ số thập phân) và điểm chữ theo trọng số môn học."""
    if diem_cc is None or diem_gk is None or diem_ck is None:
        return None, ""

    if mon_hoc is not None:
        w_cc, w_gk, w_ck = normalize_weights(
            mon_hoc.trong_so_cc,
            mon_hoc.trong_so_gk,
            mon_hoc.trong_so_ck,
        )
    else:
        w_cc, w_gk, w_ck = Decimal("0.1"), Decimal("0.3"), Decimal("0.6")

    raw = (
        Decimal(str(diem_cc)) * w_cc
        + Decimal(str(diem_gk)) * w_gk
        + Decimal(str(diem_ck)) * w_ck
    )
    diem_tk = raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    diem_chu = quy_doi_diem_chu(diem_tk)
    return diem_tk, diem_chu


class Khoa(models.Model):
    ma_khoa = models.CharField(max_length=20, primary_key=True)
    ten_khoa = models.CharField(max_length=150, unique=True)

    class Meta:
        db_table = "khoa"
        ordering = ["ma_khoa"]
        verbose_name = "Khoa"
        verbose_name_plural = "Danh sách khoa"

    def __str__(self):
        return f"{self.ma_khoa} - {self.ten_khoa}"


class Lop(models.Model):
    ma_lop = models.CharField(max_length=20, primary_key=True)
    ten_lop = models.CharField(max_length=150)
    ma_khoa = models.ForeignKey(
        Khoa,
        on_delete=models.PROTECT,
        db_column="ma_khoa",
        related_name="ds_lop",
    )

    class Meta:
        db_table = "lop"
        ordering = ["ma_lop"]
        verbose_name = "Lớp hành chính"
        verbose_name_plural = "Danh sách lớp"

    def __str__(self):
        return f"{self.ma_lop} - {self.ten_lop}"


class SinhVien(models.Model):
    ma_sv = models.CharField(max_length=20, primary_key=True)
    ho_ten = models.CharField(max_length=100)
    ngay_sinh = models.DateField()
    gioi_tinh = models.CharField(
        max_length=10,
        choices=[("Nam", "Nam"), ("Nữ", "Nữ"), ("Khác", "Khác")],
    )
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
        verbose_name = "Sinh viên"
        verbose_name_plural = "Danh sách sinh viên"

    def __str__(self):
        return f"{self.ma_sv} - {self.ho_ten}"


class GiangVien(models.Model):
    ma_gv = models.CharField(max_length=20, primary_key=True)
    ho_ten = models.CharField(max_length=100)
    email = models.EmailField(max_length=254, blank=True)
    ma_khoa = models.ForeignKey(
        Khoa,
        on_delete=models.PROTECT,
        db_column="ma_khoa",
        related_name="ds_giang_vien",
    )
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
        verbose_name = "Giảng viên"
        verbose_name_plural = "Danh sách giảng viên"

    def __str__(self):
        return f"{self.ma_gv} - {self.ho_ten}"


class MonHoc(models.Model):
    ma_mon = models.CharField(max_length=20, primary_key=True)
    ten_mon = models.CharField(max_length=150)
    so_tin_chi = models.PositiveSmallIntegerField()
    ma_khoa = models.ForeignKey(
        Khoa,
        on_delete=models.PROTECT,
        db_column="ma_khoa",
        related_name="ds_mon_hoc",
    )
    trong_so_cc = models.DecimalField(max_digits=5, decimal_places=3, default=0.100)
    trong_so_gk = models.DecimalField(max_digits=5, decimal_places=3, default=0.300)
    trong_so_ck = models.DecimalField(max_digits=5, decimal_places=3, default=0.600)
    trang_thai = models.BooleanField(default=True)

    class Meta:
        db_table = "mon_hoc"
        ordering = ["ma_mon"]
        verbose_name = "Môn học"
        verbose_name_plural = "Danh sách môn học"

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
        verbose_name = "Học kỳ"
        verbose_name_plural = "Danh sách học kỳ"

    def __str__(self):
        return f"{self.ma_hoc_ky} - {self.ten_hoc_ky}"


class LopHocPhan(models.Model):
    ma_hp = models.CharField(max_length=20, primary_key=True)
    ma_mon_hoc = models.ForeignKey(
        MonHoc,
        on_delete=models.PROTECT,
        db_column="ma_mon_hoc",
        related_name="ds_lop_hoc_phan",
    )
    ma_hoc_ky = models.ForeignKey(
        HocKy,
        on_delete=models.PROTECT,
        db_column="ma_hoc_ky",
        related_name="ds_lop_hoc_phan",
    )
    ma_lop = models.ForeignKey(
        Lop,
        on_delete=models.PROTECT,
        db_column="ma_lop",
        related_name="ds_lop_hoc_phan",
        null=True,
        blank=True,
    )
    trang_thai_diem = models.CharField(max_length=30, default="Chưa nhập")
    khoa_diem = models.BooleanField(default=False)

    class Meta:
        db_table = "lop_hoc_phan"
        ordering = ["ma_hp"]
        verbose_name = "Lớp học phần"
        verbose_name_plural = "Danh sách lớp học phần"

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
        verbose_name = "Phân công giảng viên"
        verbose_name_plural = "Phân công giảng viên"
        constraints = [
            models.UniqueConstraint(
                fields=["ma_giang_vien", "ma_hoc_phan"],
                name="uq_phan_cong_gv_hp",
            )
        ]

    def __str__(self):
        return f"{self.ma_giang_vien} - {self.ma_hoc_phan} ({self.vai_tro})"


class DangKy(models.Model):
    """Bảng đăng ký sinh viên vào lớp học phần (bảng dang_ky trong kế hoạch)."""

    ma_dang_ky = models.BigAutoField(primary_key=True)
    ma_hoc_phan = models.ForeignKey(
        LopHocPhan,
        on_delete=models.CASCADE,
        db_column="ma_hoc_phan",
        related_name="ds_dang_ky",
    )
    ma_sv = models.ForeignKey(
        SinhVien,
        on_delete=models.CASCADE,
        db_column="ma_sv",
        related_name="ds_dang_ky",
    )
    ngay_dang_ky = models.DateField(auto_now_add=True)
    trang_thai = models.BooleanField(default=True)

    class Meta:
        db_table = "dang_ky"
        ordering = ["ma_hoc_phan", "ma_sv"]
        verbose_name = "Đăng ký lớp học phần"
        verbose_name_plural = "Danh sách đăng ký học phần"
        constraints = [
            models.UniqueConstraint(
                fields=["ma_hoc_phan", "ma_sv"],
                name="uq_dang_ky_hp_sv",
            )
        ]

    def __str__(self):
        return f"{self.ma_hoc_phan_id} - {self.ma_sv_id}"


class Diem(models.Model):
    """Bảng điểm của từng sinh viên trong lớp học phần (bảng diem trong kế hoạch)."""

    ma_diem = models.BigAutoField(primary_key=True)
    dang_ky = models.OneToOneField(
        DangKy,
        on_delete=models.CASCADE,
        db_column="ma_dang_ky",
        related_name="bang_diem",
    )
    diem_cc = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=SCORE_VALIDATORS,
    )
    diem_gk = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=SCORE_VALIDATORS,
    )
    diem_ck = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=SCORE_VALIDATORS,
    )
    diem_tk = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=SCORE_VALIDATORS,
    )
    diem_chu = models.CharField(max_length=2, blank=True, default="")
    ghi_chu = models.CharField(max_length=255, blank=True, default="")
    cap_nhat_luc = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "diem"
        ordering = ["dang_ky__ma_hoc_phan", "dang_ky__ma_sv"]
        verbose_name = "Điểm sinh viên"
        verbose_name_plural = "Bảng điểm sinh viên"

    def clean(self):
        for field_name, label in (
            ("diem_cc", "Điểm chuyên cần"),
            ("diem_gk", "Điểm giữa kỳ"),
            ("diem_ck", "Điểm cuối kỳ"),
        ):
            val = getattr(self, field_name)
            if val is not None and (Decimal(str(val)) < Decimal("0") or Decimal(str(val)) > Decimal("10")):
                raise ValidationError({field_name: f"{label} phải nằm trong khoảng từ 0 đến 10."})

    def cap_nhat_tong_ket(self, mon_hoc=None):
        if mon_hoc is None and self.dang_ky_id:
            mon_hoc = self.dang_ky.ma_hoc_phan.ma_mon_hoc
        self.diem_tk, self.diem_chu = tinh_diem_tong_ket_va_chu(
            self.diem_cc,
            self.diem_gk,
            self.diem_ck,
            mon_hoc=mon_hoc,
        )

    @property
    def qua_mon(self):
        if self.diem_tk is None:
            return None
        return Decimal(str(self.diem_tk)) >= Decimal("4.0")

    def save(self, *args, **kwargs):
        self.cap_nhat_tong_ket()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.dang_ky} | TK: {self.diem_tk if self.diem_tk is not None else '-'} ({self.diem_chu or '-'})"


class LichSuSuaDiem(models.Model):
    """Bảng lưu vết lịch sử nhập và chỉnh sửa điểm (bảng lich_su_sua_diem trong kế hoạch)."""

    ma_lich_su = models.BigAutoField(primary_key=True)
    diem = models.ForeignKey(
        Diem,
        on_delete=models.CASCADE,
        db_column="ma_diem",
        related_name="lich_su",
    )
    nguoi_sua = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column="nguoi_sua_id",
        related_name="lich_su_sua_diem",
    )
    thoi_gian = models.DateTimeField(auto_now_add=True)
    diem_cc_cu = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    diem_gk_cu = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    diem_ck_cu = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    diem_tk_cu = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    diem_chu_cu = models.CharField(max_length=2, blank=True, default="")
    diem_cc_moi = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    diem_gk_moi = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    diem_ck_moi = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    diem_tk_moi = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    diem_chu_moi = models.CharField(max_length=2, blank=True, default="")
    ly_do = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "lich_su_sua_diem"
        ordering = ["-thoi_gian", "-ma_lich_su"]
        verbose_name = "Lịch sử sửa điểm"
        verbose_name_plural = "Lịch sử sửa điểm"

    def __str__(self):
        user_str = self.nguoi_sua.username if self.nguoi_sua else "Hệ thống"
        return f"[{self.thoi_gian:%Y-%m-%d %H:%M}] {self.diem.dang_ky} bởi {user_str}"
