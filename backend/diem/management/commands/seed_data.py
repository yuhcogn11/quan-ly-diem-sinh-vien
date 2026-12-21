from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction

from diem.models import (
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
from diem.permissions import resolve_giang_vien, resolve_sinh_vien
from diem.serializers import sync_course_section_enrollments
from diem.views import cap_nhat_trang_thai_diem_lhp


class Command(BaseCommand):
    help = (
        "Đồng bộ dữ liệu hiện có (liên kết tài khoản, đăng ký lớp học phần, trạng thái điểm) "
        "và chèn dữ liệu mẫu an toàn (không ghi đè hay xóa dữ liệu đã có)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--sync-only",
            action="store_true",
            help="Chỉ đồng bộ dữ liệu có sẵn trong CSDL, không tạo thêm bản ghi mẫu mới.",
        )
        parser.add_argument(
            "--reset-passwords",
            action="store_true",
            help="Đặt lại mật khẩu mặc định cho các tài khoản mẫu nếu đã tồn tại.",
        )

    def _sync_existing_data(self):
        for role_name in ("admin", "giang_vien", "sinh_vien"):
            Group.objects.get_or_create(name=role_name)

        # Tự động gắn user_id cho GiangVien/SinhVien đã tạo qua giao diện mà chưa nối user_id
        for user in User.objects.prefetch_related("groups").all():
            resolve_giang_vien(user)
            resolve_sinh_vien(user)

        # Tự động tạo dòng dang_ky cho các lớp học phần đã có ma_lop và sinh viên cùng ma_lop
        for lhp in LopHocPhan.objects.all():
            sync_course_section_enrollments(lhp)
            cap_nhat_trang_thai_diem_lhp(lhp)

    @transaction.atomic
    def handle(self, *args, **options):
        sync_only = options["sync_only"]
        reset_passwords = options["reset_passwords"]

        self._sync_existing_data()
        if sync_only:
            self.stdout.write(
                self.style.SUCCESS("Đã đồng bộ xong toàn bộ dữ liệu hiện có trong CSDL.")
            )
            return

        # 1. Nhóm vai trò
        grp_admin, _ = Group.objects.get_or_create(name="admin")
        grp_gv, _ = Group.objects.get_or_create(name="giang_vien")
        grp_sv, _ = Group.objects.get_or_create(name="sinh_vien")

        def ensure_user(username, password, email, group, is_staff=False, is_superuser=False):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "is_active": True,
                    "is_staff": is_staff,
                    "is_superuser": is_superuser,
                },
            )
            if created or reset_passwords:
                user.set_password(password)
                user.save(update_fields=["password"])
            if not user.groups.exists():
                user.groups.add(group)
            return user

        admin_user = ensure_user(
            "admin", "Admin@123", "admin@thanglong.edu.vn", grp_admin, is_staff=True, is_superuser=True
        )
        gv01_user = ensure_user("gv01", "Giangvien@123", "cuongnh@thanglong.edu.vn", grp_gv)
        gv02_user = ensure_user("gv02", "Giangvien@123", "tuantm@thanglong.edu.vn", grp_gv)
        gv03_user = ensure_user("gv03", "Giangvien@123", "lanht@thanglong.edu.vn", grp_gv)

        sv01_user = ensure_user("sv01", "Sinhvien@123", "sv001@st.thanglong.edu.vn", grp_sv)
        sv02_user = ensure_user("sv02", "Sinhvien@123", "sv002@st.thanglong.edu.vn", grp_sv)
        sv03_user = ensure_user("sv03", "Sinhvien@123", "sv003@st.thanglong.edu.vn", grp_sv)

        # 2. Khoa
        khoas = [
            ("CNTT", "Công nghệ thông tin"),
            ("KTQL", "Kinh tế - Quản lý"),
            ("NN", "Ngôn ngữ"),
        ]
        khoa_objs = {}
        for ma_khoa, ten_khoa in khoas:
            obj = Khoa.objects.filter(pk=ma_khoa).first()
            if obj is None:
                # Tránh lỗi unique ten_khoa nếu CSDL đã có khoa trùng tên với mã khác
                obj = Khoa.objects.filter(ten_khoa=ten_khoa).first()
            if obj is None:
                obj = Khoa.objects.create(ma_khoa=ma_khoa, ten_khoa=ten_khoa)
            khoa_objs[ma_khoa] = obj

        # 3. Lớp hành chính
        lops = [
            ("TT35A", "Công nghệ thông tin K35A", khoa_objs["CNTT"]),
            ("TT35B", "Công nghệ thông tin K35B", khoa_objs["CNTT"]),
            ("KT35A", "Quản trị kinh doanh K35A", khoa_objs["KTQL"]),
        ]
        lop_objs = {}
        for ma_lop, ten_lop, khoa in lops:
            obj, _ = Lop.objects.get_or_create(
                ma_lop=ma_lop,
                defaults={"ten_lop": ten_lop, "ma_khoa": khoa},
            )
            lop_objs[ma_lop] = obj

        # 4. Giảng viên
        giang_viens = [
            ("GV01", "Nguyễn Hùng Cường", "cuongnh@thanglong.edu.vn", khoa_objs["CNTT"], gv01_user),
            ("GV02", "Trần Minh Tuấn", "tuantm@thanglong.edu.vn", khoa_objs["CNTT"], gv02_user),
            ("GV03", "Hoàng Thanh Lan", "lanht@thanglong.edu.vn", khoa_objs["KTQL"], gv03_user),
        ]
        gv_objs = {}
        for ma_gv, ho_ten, email, khoa, u in giang_viens:
            linked_u = u if not GiangVien.objects.filter(user=u).exists() else None
            obj, _ = GiangVien.objects.get_or_create(
                ma_gv=ma_gv,
                defaults={
                    "ho_ten": ho_ten,
                    "email": email,
                    "ma_khoa": khoa,
                    "trang_thai": True,
                    "user": linked_u,
                },
            )
            if obj.user_id is None and linked_u is not None:
                obj.user = linked_u
                obj.save(update_fields=["user"])
            gv_objs[ma_gv] = obj

        # 5. Môn học
        mon_hocs = [
            ("IT101", "Lập trình phát triển ứng dụng Python", 3, khoa_objs["CNTT"], Decimal("0.100"), Decimal("0.300"), Decimal("0.600")),
            ("IT102", "Hệ quản trị cơ sở dữ liệu MySQL", 3, khoa_objs["CNTT"], Decimal("0.100"), Decimal("0.300"), Decimal("0.600")),
            ("IT103", "Cấu trúc dữ liệu và giải thuật", 4, khoa_objs["CNTT"], Decimal("0.200"), Decimal("0.300"), Decimal("0.500")),
            ("EC101", "Kinh tế vi mô", 3, khoa_objs["KTQL"], Decimal("0.100"), Decimal("0.300"), Decimal("0.600")),
        ]
        mon_objs = {}
        for ma_mon, ten_mon, tc, khoa, cc, gk, ck in mon_hocs:
            obj, _ = MonHoc.objects.get_or_create(
                ma_mon=ma_mon,
                defaults={
                    "ten_mon": ten_mon,
                    "so_tin_chi": tc,
                    "ma_khoa": khoa,
                    "trong_so_cc": cc,
                    "trong_so_gk": gk,
                    "trong_so_ck": ck,
                    "trang_thai": True,
                },
            )
            mon_objs[ma_mon] = obj

        # 6. Học kỳ
        hoc_kys = [
            ("HK1_2627", "Học kỳ 1 năm học 2026-2027", "2026-2027", "1", date(2026, 9, 1), date(2027, 1, 15)),
            ("HK2_2627", "Học kỳ 2 năm học 2026-2027", "2026-2027", "2", date(2027, 2, 1), date(2027, 6, 15)),
        ]
        hk_objs = {}
        for ma_hk, ten_hk, nam_hoc, hk_num, bd, kt in hoc_kys:
            obj, _ = HocKy.objects.get_or_create(
                ma_hoc_ky=ma_hk,
                defaults={
                    "ten_hoc_ky": ten_hk,
                    "nam_hoc": nam_hoc,
                    "hoc_ky": hk_num,
                    "ngay_bat_dau": bd,
                    "ngay_ket_thuc": kt,
                    "trang_thai": True,
                },
            )
            hk_objs[ma_hk] = obj

        # 7. Sinh viên
        sinh_viens = [
            ("SV001", "Phạm Gia Huy", date(2005, 3, 15), "Nam", "sv001@st.thanglong.edu.vn", "TT35A", sv01_user),
            ("SV002", "Nguyễn Thị Mai Anh", date(2005, 7, 22), "Nữ", "sv002@st.thanglong.edu.vn", "TT35A", sv02_user),
            ("SV003", "Trần Quốc Bảo", date(2005, 11, 5), "Nam", "sv003@st.thanglong.edu.vn", "TT35A", sv03_user),
            ("SV004", "Lê Thu Hà", date(2005, 1, 30), "Nữ", "sv004@st.thanglong.edu.vn", "TT35A", None),
            ("SV005", "Đỗ Minh Khôi", date(2005, 9, 12), "Nam", "sv005@st.thanglong.edu.vn", "TT35A", None),
            ("SV006", "Vũ Hoàng Nam", date(2005, 4, 18), "Nam", "sv006@st.thanglong.edu.vn", "TT35B", None),
            ("SV007", "Bùi Ngọc Ánh", date(2005, 8, 9), "Nữ", "sv007@st.thanglong.edu.vn", "TT35B", None),
            ("SV008", "Đặng Phương Thảo", date(2005, 12, 25), "Nữ", "sv008@st.thanglong.edu.vn", "KT35A", None),
        ]
        sv_objs = {}
        for ma_sv, ho_ten, ns, gt, email, ma_lop, u in sinh_viens:
            linked_u = u if (u and not SinhVien.objects.filter(user=u).exists()) else None
            obj, _ = SinhVien.objects.get_or_create(
                ma_sv=ma_sv,
                defaults={
                    "ho_ten": ho_ten,
                    "ngay_sinh": ns,
                    "gioi_tinh": gt,
                    "email": email,
                    "ma_lop": ma_lop,
                    "user": linked_u,
                },
            )
            if obj.user_id is None and linked_u is not None:
                obj.user = linked_u
                obj.save(update_fields=["user"])
            sv_objs[ma_sv] = obj

        # 8. Lớp học phần & Phân công giảng viên
        lhp_specs = [
            ("LHP_PY01", mon_objs["IT101"], hk_objs["HK1_2627"], lop_objs["TT35A"], False, gv_objs["GV01"]),
            ("LHP_DB01", mon_objs["IT102"], hk_objs["HK1_2627"], lop_objs["TT35A"], False, gv_objs["GV01"]),
            ("LHP_CTDL01", mon_objs["IT103"], hk_objs["HK1_2627"], lop_objs["TT35B"], False, gv_objs["GV02"]),
            ("LHP_KT01", mon_objs["EC101"], hk_objs["HK1_2627"], lop_objs["KT35A"], True, gv_objs["GV03"]),
        ]
        lhp_objs = {}
        for ma_hp, mon, hk, lop, locked, gv in lhp_specs:
            lhp, _ = LopHocPhan.objects.get_or_create(
                ma_hp=ma_hp,
                defaults={
                    "ma_mon_hoc": mon,
                    "ma_hoc_ky": hk,
                    "ma_lop": lop,
                    "khoa_diem": locked,
                    "trang_thai_diem": "Đã khóa" if locked else "Chưa nhập",
                },
            )
            PhanCongGiangVien.objects.get_or_create(
                ma_giang_vien=gv,
                ma_hoc_phan=lhp,
                defaults={"vai_tro": "Giảng viên phụ trách"},
            )
            sync_course_section_enrollments(lhp)
            lhp_objs[ma_hp] = lhp

        # 9. Điểm mẫu đa dạng (đầy đủ A, B, C, D, F) để thống kê và biểu đồ chạy ngay
        sample_grades = [
            # LHP_PY01 (đủ điểm cả 5 SV lớp TT35A: A, B, C, D, F)
            ("LHP_PY01", "SV001", "9.50", "9.00", "9.00", "Sinh viên xuất sắc", gv01_user),
            ("LHP_PY01", "SV002", "8.50", "7.50", "8.00", "", gv01_user),
            ("LHP_PY01", "SV003", "7.00", "6.00", "6.00", "", gv01_user),
            ("LHP_PY01", "SV004", "6.00", "4.50", "4.50", "", gv01_user),
            ("LHP_PY01", "SV005", "4.00", "3.00", "2.50", "Cần cố gắng hơn", gv01_user),
            # LHP_DB01 (đang nhập dở 2/5 SV để demo nhập tiếp)
            ("LHP_DB01", "SV001", "9.00", "8.50", "8.50", "", gv01_user),
            ("LHP_DB01", "SV002", "8.00", "7.00", None, "Chưa thi cuối kỳ", gv01_user),
            # LHP_CTDL01 (lớp của GV02 - dùng test chặn 403 khi GV01 gọi sang)
            ("LHP_CTDL01", "SV006", "8.00", "7.50", "7.50", "", gv02_user),
            ("LHP_CTDL01", "SV007", "9.00", "8.50", "9.00", "", gv02_user),
            # LHP_KT01 (đã khóa điểm)
            ("LHP_KT01", "SV008", "8.50", "8.00", "8.00", "Đã chốt điểm", admin_user),
        ]

        for ma_hp, ma_sv, cc, gk, ck, note, editor in sample_grades:
            lhp = lhp_objs[ma_hp]
            sv = sv_objs[ma_sv]
            dk, _ = DangKy.objects.get_or_create(ma_hoc_phan=lhp, ma_sv=sv)
            if not hasattr(dk, "bang_diem"):
                diem_obj = Diem.objects.create(
                    dang_ky=dk,
                    diem_cc=Decimal(cc) if cc is not None else None,
                    diem_gk=Decimal(gk) if gk is not None else None,
                    diem_ck=Decimal(ck) if ck is not None else None,
                    ghi_chu=note,
                )
                LichSuSuaDiem.objects.create(
                    diem=diem_obj,
                    nguoi_sua=editor,
                    diem_cc_moi=diem_obj.diem_cc,
                    diem_gk_moi=diem_obj.diem_gk,
                    diem_ck_moi=diem_obj.diem_ck,
                    diem_tk_moi=diem_obj.diem_tk,
                    diem_chu_moi=diem_obj.diem_chu,
                    ly_do="Khởi tạo dữ liệu mẫu",
                )

        for lhp in LopHocPhan.objects.all():
            cap_nhat_trang_thai_diem_lhp(lhp)

        self.stdout.write(
            self.style.SUCCESS(
                "Đã khởi tạo và đồng bộ dữ liệu mẫu thành công! "
                "Tài khoản thử nghiệm: admin/Admin@123, gv01/Giangvien@123, gv02/Giangvien@123, sv01/Sinhvien@123"
            )
        )
