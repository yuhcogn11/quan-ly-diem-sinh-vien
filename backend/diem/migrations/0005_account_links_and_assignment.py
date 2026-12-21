import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("diem", "0004_tv2_catalogs"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="sinhvien",
            name="user",
            field=models.OneToOneField(
                blank=True,
                db_column="user_id",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="thong_tin_sinh_vien",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.AddField(
            model_name="giangvien",
            name="user",
            field=models.OneToOneField(
                blank=True,
                db_column="user_id",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="thong_tin_giang_vien",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.CreateModel(
            name="PhanCongGiangVien",
            fields=[
                (
                    "ma_phan_cong",
                    models.BigAutoField(
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                (
                    "vai_tro",
                    models.CharField(
                        default="Giảng viên phụ trách",
                        max_length=50,
                    ),
                ),
                (
                    "ma_giang_vien",
                    models.ForeignKey(
                        db_column="ma_giang_vien",
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="ds_phan_cong",
                        to="diem.giangvien",
                    ),
                ),
                (
                    "ma_hoc_phan",
                    models.ForeignKey(
                        db_column="ma_hoc_phan",
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="ds_giang_vien",
                        to="diem.lophocphan",
                    ),
                ),
            ],
            options={
                "db_table": "phan_cong_giang_vien",
                "ordering": ["ma_phan_cong"],
            },
        ),
        migrations.AddConstraint(
            model_name="phanconggiangvien",
            constraint=models.UniqueConstraint(
                fields=("ma_giang_vien", "ma_hoc_phan"),
                name="uq_phan_cong_gv_hp",
            ),
        ),
    ]
