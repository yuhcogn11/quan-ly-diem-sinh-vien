from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core import mail
from django.core.management import call_command
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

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


class BackendTV1APITests(APITestCase):
    def setUp(self):
        call_command("seed_data", verbosity=0)

    def _auth_client(self, username, password):
        client = APIClient()
        resp = client.post("/api/login/", {"username": username, "password": password}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK, resp.content)
        token = resp.data["token"]
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client, resp.data

    def test_01_ping_login_change_password_and_logout(self):
        anon = APIClient()
        ping = anon.get("/api/ping/")
        self.assertEqual(ping.status_code, status.HTTP_200_OK)
        self.assertEqual(ping.data["status"], "ok")

        client, data = self._auth_client("gv01", "Giangvien@123")
        self.assertEqual(data["role"], "giang_vien")
        self.assertEqual(data["ma_gv"], "GV01")
        self.assertIsNotNone(data["user_id"])

        # Đổi mật khẩu ngay từ màn hình đăng nhập (không cần gửi token)
        chg = anon.post(
            "/api/doi-mat-khau/",
            {
                "username": "gv01",
                "old_password": "Giangvien@123",
                "new_password": "NewPass@1234",
                "confirm_password": "NewPass@1234",
            },
            format="json",
        )
        self.assertEqual(chg.status_code, status.HTTP_200_OK)

        # Token cũ bị thu hồi sau khi đổi mật khẩu
        old_access = client.get("/api/lophocphan/")
        self.assertEqual(old_access.status_code, status.HTTP_401_UNAUTHORIZED)

        # Đăng nhập bằng mật khẩu mới và kiểm tra đăng xuất
        new_client, _ = self._auth_client("gv01", "NewPass@1234")
        out = new_client.post("/api/logout/", {}, format="json")
        self.assertEqual(out.status_code, status.HTTP_200_OK)
        after_out = new_client.get("/api/lophocphan/")
        self.assertEqual(after_out.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_02_existing_data_auto_link_and_enrollment_sync(self):
        """
        Kiểm tra tương thích dữ liệu có sẵn do giao diện TV2 tạo ra:
        - SinhVien và GiangVien chưa gán user_id
        - LopHocPhan có ma_lop nhưng chưa có bản ghi trong bảng dang_ky
        """
        khoa = Khoa.objects.get(pk="CNTT")
        lop = Lop.objects.create(ma_lop="TT36Z", ten_lop="CNTT K36Z", ma_khoa=khoa)
        gv_unlinked = GiangVien.objects.create(
            ma_gv="GV99",
            ho_ten="Giảng viên Chưa Nối User",
            email="gv99@thanglong.edu.vn",
            ma_khoa=khoa,
            user=None,
        )
        sv_unlinked = SinhVien.objects.create(
            ma_sv="SV999",
            ho_ten="Sinh viên Có Sẵn",
            ngay_sinh=date(2006, 2, 10),
            gioi_tinh="Nam",
            email="sv999@st.thanglong.edu.vn",
            ma_lop="TT36Z",
            user=None,
        )
        mon = MonHoc.objects.get(pk="IT101")
        hk = HocKy.objects.get(pk="HK1_2627")
        lhp = LopHocPhan.objects.create(
            ma_hp="LHP_EXIST",
            ma_mon_hoc=mon,
            ma_hoc_ky=hk,
            ma_lop=lop,
        )
        PhanCongGiangVien.objects.create(ma_giang_vien=gv_unlinked, ma_hoc_phan=lhp)

        # Tạo tài khoản như màn Quản lý tài khoản của TV2 (chỉ gán Group, không gán user_id vào GiangVien/SinhVien)
        u_gv = User.objects.create_user(username="gv99", email="gv99@thanglong.edu.vn", password="Password@123")
        u_gv.groups.add(Group.objects.get(name="giang_vien"))

        u_sv = User.objects.create_user(username="sv999", email="sv999@st.thanglong.edu.vn", password="Password@123")
        u_sv.groups.add(Group.objects.get(name="sinh_vien"))

        # Lúc đầu chưa có dòng DangKy nào cho LHP_EXIST
        self.assertEqual(DangKy.objects.filter(ma_hoc_phan=lhp).count(), 0)

        gv_client, gv_login = self._auth_client("gv99", "Password@123")
        self.assertEqual(gv_login["ma_gv"], "GV99")
        gv_unlinked.refresh_from_db()
        self.assertEqual(gv_unlinked.user_id, u_gv.id)

        # Giảng viên thấy lớp học phần của mình và bảng điểm tự động nạp SV999 thuộc lớp TT36Z
        sections_resp = gv_client.get("/api/lophocphan/")
        self.assertEqual(sections_resp.status_code, status.HTTP_200_OK)
        self.assertEqual([x["ma_hp"] for x in sections_resp.data], ["LHP_EXIST"])

        grades_resp = gv_client.get("/api/lophocphan/LHP_EXIST/diem/")
        self.assertEqual(grades_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(grades_resp.data["bang_diem"]), 1)
        self.assertEqual(grades_resp.data["bang_diem"][0]["ma_sv"], "SV999")

        # Sinh viên đăng nhập tự nối hồ sơ và xem được điểm cá nhân
        sv_client, sv_login = self._auth_client("sv999", "Password@123")
        self.assertEqual(sv_login["ma_sv"], "SV999")
        sv_unlinked.refresh_from_db()
        self.assertEqual(sv_unlinked.user_id, u_sv.id)

        my_grades = sv_client.get("/api/toi/diem/")
        self.assertEqual(my_grades.status_code, status.HTTP_200_OK)
        self.assertEqual(my_grades.data["sinh_vien"]["ma_sv"], "SV999")
        self.assertEqual(len(my_grades.data["bang_diem"]), 1)

    def test_03_three_roles_catalog_permissions_and_filtering(self):
        admin_client, _ = self._auth_client("admin", "Admin@123")
        gv_client, _ = self._auth_client("gv01", "Giangvien@123")
        sv_client, _ = self._auth_client("sv01", "Sinhvien@123")

        # Admin lọc danh sách sinh viên theo lớp, khoa và từ khóa
        res_filter = admin_client.get("/api/sinhvien/?ma_lop=TT35A&search=SV001")
        self.assertEqual(res_filter.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res_filter.data), 1)
        self.assertEqual(res_filter.data[0]["ma_sv"], "SV001")

        # Giảng viên được GET danh mục nhưng bị chặn 403 khi POST/PUT/DELETE hoặc vào /api/taikhoan/
        self.assertEqual(gv_client.get("/api/khoa/").status_code, status.HTTP_200_OK)
        self.assertEqual(gv_client.get("/api/hocky/").status_code, status.HTTP_200_OK)
        self.assertEqual(
            gv_client.post("/api/khoa/", {"ma_khoa": "TEST", "ten_khoa": "Khoa Test"}).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(gv_client.delete("/api/sinhvien/SV001/").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(gv_client.get("/api/taikhoan/").status_code, status.HTTP_403_FORBIDDEN)

        # Giảng viên 01 chỉ thấy lớp học phần của mình (không thấy LHP_CTDL01 của GV02)
        gv01_lhps = [x["ma_hp"] for x in gv_client.get("/api/lophocphan/").data]
        self.assertIn("LHP_PY01", gv01_lhps)
        self.assertNotIn("LHP_CTDL01", gv01_lhps)

        # Sinh viên bị chặn 403 ở tất cả API danh mục và tài khoản
        for path in ("/api/sinhvien/", "/api/khoa/", "/api/lophocphan/", "/api/taikhoan/"):
            self.assertEqual(sv_client.get(path).status_code, status.HTTP_403_FORBIDDEN)

    def test_04_grade_calculation_lecturer_403_history_and_lock(self):
        admin_client, _ = self._auth_client("admin", "Admin@123")
        gv01_client, _ = self._auth_client("gv01", "Giangvien@123")
        gv02_client, _ = self._auth_client("gv02", "Giangvien@123")

        # Kịch bản bảo vệ: GV02 gọi thẳng API sửa điểm lớp của GV01 -> bị chặn 403!
        forbidden_put = gv02_client.put(
            "/api/lophocphan/LHP_DB01/diem/",
            {"bang_diem": [{"ma_sv": "SV001", "diem_cc": 1, "diem_gk": 1, "diem_ck": 1}]},
            format="json",
        )
        self.assertEqual(forbidden_put.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            gv02_client.get("/api/lophocphan/LHP_DB01/diem/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # Điểm ngoài khoảng 0-10 bị từ chối 400
        bad_score = gv01_client.put(
            "/api/lophocphan/LHP_DB01/diem/",
            {"bang_diem": [{"ma_sv": "SV002", "diem_cc": 11, "diem_gk": 7, "diem_ck": 8}]},
            format="json",
        )
        self.assertEqual(bad_score.status_code, status.HTTP_400_BAD_REQUEST)

        # GV01 cập nhật điểm hợp lệ cho LHP_DB01 (trọng số 0.1 / 0.3 / 0.6)
        # SV002: 8.0*0.1 + 7.0*0.3 + 8.5*0.6 = 0.8 + 2.1 + 5.1 = 8.00 -> Điểm chữ B
        ok_put = gv01_client.put(
            "/api/lophocphan/LHP_DB01/diem/",
            {
                "ly_do": "Bổ sung điểm thi cuối kỳ",
                "bang_diem": [
                    {"ma_sv": "SV002", "diem_cc": 8.0, "diem_gk": 7.0, "diem_ck": 8.5},
                ],
            },
            format="json",
        )
        self.assertEqual(ok_put.status_code, status.HTTP_200_OK)
        sv002_row = next(r for r in ok_put.data["bang_diem"] if r["ma_sv"] == "SV002")
        self.assertEqual(sv002_row["diem_tk"], 8.0)
        self.assertEqual(sv002_row["diem_chu"], "B")

        # Kiểm tra lịch sử sửa điểm đã ghi lại người sửa và lý do
        hist = gv01_client.get("/api/lophocphan/LHP_DB01/lich-su-diem/?ma_sv=SV002")
        self.assertEqual(hist.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(hist.data["lich_su"]), 2)
        latest = hist.data["lich_su"][0]
        self.assertEqual(latest["nguoi_sua_username"], "gv01")
        self.assertEqual(latest["ly_do"], "Bổ sung điểm thi cuối kỳ")
        self.assertEqual(Decimal(str(latest["diem_tk_moi"])), Decimal("8.00"))

        # Giảng viên không được phép khóa điểm (403); Admin khóa điểm thành công (200)
        self.assertEqual(
            gv01_client.post("/api/lophocphan/LHP_DB01/khoa-diem/", {}).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        lock_resp = admin_client.post("/api/lophocphan/LHP_DB01/khoa-diem/", {}, format="json")
        self.assertEqual(lock_resp.status_code, status.HTTP_200_OK)
        self.assertTrue(lock_resp.data["khoa_diem"])
        self.assertEqual(lock_resp.data["trang_thai_diem"], "Đã khóa")

        # Sau khi khóa điểm, không thể sửa điểm nữa
        locked_edit = gv01_client.put(
            "/api/lophocphan/LHP_DB01/diem/",
            {"bang_diem": [{"ma_sv": "SV002", "diem_cc": 5, "diem_gk": 5, "diem_ck": 5}]},
            format="json",
        )
        self.assertEqual(locked_edit.status_code, status.HTTP_400_BAD_REQUEST)

    def test_05_weight_update_recalculates_unlocked_grades(self):
        admin_client, _ = self._auth_client("admin", "Admin@123")
        # IT101 đang có trọng số 0.1 / 0.3 / 0.6; SV002 có CC=8.5, GK=7.5, CK=8.0 -> TK = 0.85 + 2.25 + 4.80 = 7.90 (B)
        # Đổi trọng số IT101 thành 0.5 / 0.2 / 0.3 -> TK mới = 4.25 + 1.50 + 2.40 = 8.15 (B)
        upd = admin_client.put(
            "/api/monhoc/IT101/",
            {
                "ma_mon": "IT101",
                "ten_mon": "Lập trình phát triển ứng dụng Python",
                "so_tin_chi": 3,
                "ma_khoa": "CNTT",
                "trong_so_cc": "0.500",
                "trong_so_gk": "0.200",
                "trong_so_ck": "0.300",
                "trang_thai": True,
            },
            format="json",
        )
        self.assertEqual(upd.status_code, status.HTTP_200_OK)
        diem_sv2 = Diem.objects.get(dang_ky__ma_hoc_phan_id="LHP_PY01", dang_ky__ma_sv_id="SV002")
        self.assertEqual(diem_sv2.diem_tk, Decimal("8.15"))

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_06_statistics_email_and_student_personal_transcript(self):
        admin_client, _ = self._auth_client("admin", "Admin@123")
        gv01_client, _ = self._auth_client("gv01", "Giangvien@123")
        sv01_client, _ = self._auth_client("sv01", "Sinhvien@123")

        # Thống kê LHP_PY01 (5 SV với đủ 5 mức A, B, C, D, F; 4 SV qua môn = 80%)
        st = gv01_client.get("/api/thongke/?lophocphan=LHP_PY01")
        self.assertEqual(st.status_code, status.HTTP_200_OK)
        self.assertEqual(st.data["tong_sinh_vien"], 5)
        self.assertEqual(st.data["so_da_co_diem"], 5)
        self.assertEqual(st.data["ty_le_qua_mon"], 80.0)
        self.assertEqual(st.data["pho_diem_chu"], {"A": 1, "B": 1, "C": 1, "D": 1, "F": 1})

        # GV01 không xem được thống kê lớp của GV02
        self.assertEqual(
            gv01_client.get("/api/thongke/?lophocphan=LHP_CTDL01").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        # Sinh viên không xem được thống kê
        self.assertEqual(sv01_client.get("/api/thongke/").status_code, status.HTTP_403_FORBIDDEN)

        # Gửi email báo điểm lớp LHP_PY01
        email_resp = gv01_client.post("/api/lophocphan/LHP_PY01/gui-email/", {}, format="json")
        self.assertEqual(email_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(email_resp.data["so_email_da_gui"], 5)
        self.assertEqual(len(mail.outbox), 5)
        self.assertIn("Lập trình phát triển ứng dụng Python", mail.outbox[0].subject)

        # Sinh viên xem điểm của chính mình và không xem được của bạn khác
        mine = sv01_client.get("/api/toi/diem/")
        self.assertEqual(mine.status_code, status.HTTP_200_OK)
        self.assertEqual(mine.data["sinh_vien"]["ma_sv"], "SV001")
        self.assertEqual(mine.data["tong_ket"]["so_mon_da_co_diem"], 2)
        self.assertGreater(mine.data["tong_ket"]["diem_tb_he_10"], 8.5)

        other = sv01_client.get("/api/toi/diem/?ma_sv=SV002")
        self.assertEqual(other.status_code, status.HTTP_403_FORBIDDEN)

        # Admin xem được phiếu điểm của bất kỳ sinh viên nào qua ?ma_sv=
        admin_view_sv = admin_client.get("/api/toi/diem/?ma_sv=SV002")
        self.assertEqual(admin_view_sv.status_code, status.HTTP_200_OK)
        self.assertEqual(admin_view_sv.data["sinh_vien"]["ma_sv"], "SV002")

        # Chạy lại seed_data lần nữa không tạo bản ghi trùng lặp
        before_counts = (Khoa.objects.count(), SinhVien.objects.count(), Diem.objects.count())
        call_command("seed_data", verbosity=0)
        after_counts = (Khoa.objects.count(), SinhVien.objects.count(), Diem.objects.count())
        self.assertEqual(before_counts, after_counts)
