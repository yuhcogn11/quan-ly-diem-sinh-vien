import tkinter as tk
from tkinter import messagebox

from views.student_view import StudentView
from views.faculty_view import FacultyView
from views.lop_view import ClassView
from views.giang_vien_view import LecturerView
from views.mon_hoc_view import SubjectView
from views.hoc_ky_view import SemesterView
from views.lop_hoc_phan_view import CourseSectionView
from views.phan_cong_giang_vien_view import LecturerAssignmentView
from views.my_course_sections_view import MyCourseSectionsView
from views.account_management_view import AccountManagementView


class HomeView(tk.Frame):
    def __init__(self, master, role, on_logout):
        super().__init__(master, bg="#F3F6FC")
        self.role = self.normalize_role(role)
        self.on_logout = on_logout
        self.pack(fill="both", expand=True)
        self.create_widgets()

    def normalize_role(self, role):
        if isinstance(role, dict):
            role = role.get("role") or role.get("vai_tro") or role.get("name")
        if not isinstance(role, str):
            return None
        role = role.strip().lower()
        aliases = {
            "admin": "admin",
            "administrator": "admin",
            "quản trị viên": "admin",
            "quan_tri_vien": "admin",
            "giangvien": "giang_vien",
            "giảng viên": "giang_vien",
            "giang_vien": "giang_vien",
            "sinhvien": "sinh_vien",
            "sinh viên": "sinh_vien",
            "sinh_vien": "sinh_vien",
        }
        return aliases.get(role, role)

    def require_admin(self):
        if self.role != "admin":
            messagebox.showwarning(
                "Không có quyền truy cập",
                "Chức năng này chỉ dành cho quản trị viên."
            )
            return False
        return True

    def create_widgets(self):
        topbar = tk.Frame(self, bg="#1769AA", height=65)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)

        tk.Label(
            topbar,
            text="QUẢN LÝ ĐIỂM THI SINH VIÊN",
            font=("Segoe UI", 16, "bold"),
            bg="#1769AA",
            fg="white",
        ).pack(side="left", padx=25)

        role_names = {
            "admin": "Quản trị viên",
            "giang_vien": "Giảng viên",
            "sinh_vien": "Sinh viên",
        }
        tk.Label(
            topbar,
            text=f"Vai trò: {role_names.get(self.role, 'Chưa xác định')}",
            font=("Segoe UI", 10),
            bg="#1769AA",
            fg="white",
        ).pack(side="right", padx=25)

        menu = tk.Frame(self, bg="white", height=48)
        menu.pack(fill="x")
        menu.pack_propagate(False)

        if self.role == "admin":
            items = [
                ("Trang chủ", self.show_home),
                ("Khoa", self.show_faculty),
                ("Lớp", self.show_class),
                ("Sinh viên", self.show_student),
                ("Giảng viên", self.show_lecturer),
                ("Môn học", self.show_subject),
                ("Học kỳ", self.show_semester),
                ("Lớp học phần", self.show_course_section),
                ("Phân công giảng viên", self.show_lecturer_assignment),
                ("Quản lý tài khoản", self.show_account_management),
            ]
        elif self.role == "giang_vien":
            items = [
                ("Trang chủ", self.show_home),
                ("Lớp học phần được phân công", self.show_my_course_sections),
            ]
        else:
            items = [("Trang chủ", self.show_home)]

        for label, command in items:
            tk.Button(
                menu,
                text=label,
                font=("Segoe UI", 9),
                bg="white",
                fg="#26364A",
                activebackground="#EAF2FA",
                relief="flat",
                cursor="hand2",
                command=command,
            ).pack(side="left", padx=4, pady=5)

        tk.Button(
            menu,
            text="Đăng xuất",
            font=("Segoe UI", 9, "bold"),
            bg="#FCE8E8",
            fg="#C0392B",
            relief="flat",
            cursor="hand2",
            command=self.logout,
        ).pack(side="right", padx=12, pady=5)

        self.content = tk.Frame(self, bg="#F3F6FC")
        self.content.pack(fill="both", expand=True)
        self.show_home()

    def clear_content(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    def show_home(self):
        self.clear_content()
        tk.Label(
            self.content,
            text="TRANG CHỦ",
            font=("Segoe UI", 22, "bold"),
            fg="#26364A",
            bg="#F3F6FC",
        ).pack(anchor="w", padx=30, pady=(30, 10))

        welcome = "Chào mừng bạn đến với hệ thống quản lý điểm thi sinh viên."
        if self.role == "giang_vien":
            welcome += "\nChọn “Lớp học phần được phân công” để xem các lớp bạn phụ trách."
        elif self.role == "admin":
            welcome += "\nQuản trị viên có thể quản lý danh mục và phân công giảng viên."
        tk.Label(
            self.content,
            text=welcome,
            font=("Segoe UI", 12),
            fg="#68778B",
            bg="#F3F6FC",
            justify="left",
        ).pack(anchor="w", padx=30)

    def _open_admin_view(self, view_class):
        if not self.require_admin():
            return
        self.clear_content()
        view_class(self.content).pack(fill="both", expand=True)

    def show_student(self):
        self._open_admin_view(StudentView)

    def show_faculty(self):
        self._open_admin_view(FacultyView)

    def show_class(self):
        self._open_admin_view(ClassView)

    def show_lecturer(self):
        self._open_admin_view(LecturerView)

    def show_subject(self):
        self._open_admin_view(SubjectView)

    def show_semester(self):
        self._open_admin_view(SemesterView)

    def show_course_section(self):
        self._open_admin_view(CourseSectionView)

    def show_lecturer_assignment(self):
        self._open_admin_view(LecturerAssignmentView)

    def show_account_management(self):
        self._open_admin_view(AccountManagementView)

    def show_my_course_sections(self):
        if self.role != "giang_vien":
            messagebox.showwarning(
                "Không có quyền truy cập",
                "Chức năng này chỉ dành cho giảng viên."
            )
            return
        self.clear_content()
        MyCourseSectionsView(self.content).pack(fill="both", expand=True)

    def logout(self):
        if messagebox.askyesno("Xác nhận", "Bạn có muốn đăng xuất không?"):
            self.on_logout()
