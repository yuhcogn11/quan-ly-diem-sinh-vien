-- =============================================================================
-- CƠ SỞ DỮ LIỆU MẪU: ỨNG DỤNG QUẢN LÝ ĐIỂM THI SINH VIÊN (MySQL 8.0 / MariaDB)
-- Tạo CSDL qldiem, cấu trúc toàn bộ bảng Django + bảng nghiệp vụ và dữ liệu mẫu.
-- Thiết kế an toàn (IF NOT EXISTS + INSERT IGNORE): tương thích với dữ liệu có sẵn
-- và khớp hoàn toàn với chuỗi lệnh `python manage.py migrate` của Django 5.2.
--
-- Tài khoản mẫu (mật khẩu đã băm PBKDF2-SHA256 chuẩn Django):
--   Admin      : admin / Admin@123
--   Giảng viên : gv01  / Giangvien@123 (GV01 - phụ trách LHP_PY01, LHP_DB01)
--                gv02  / Giangvien@123 (GV02 - phụ trách LHP_CTDL01)
--                gv03  / Giangvien@123 (GV03 - phụ trách LHP_KT01)
--   Sinh viên  : sv01  / Sinhvien@123  (SV001 - lớp TT35A)
--                sv02  / Sinhvien@123  (SV002 - lớp TT35A)
--                sv03  / Sinhvien@123  (SV003 - lớp TT35A)
-- =============================================================================

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

CREATE DATABASE IF NOT EXISTS `qldiem` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `qldiem`;

-- -----------------------------------------------------------------------------
-- 1. BẢNG HỆ THỐNG DJANGO (AUTH, CONTENTTYPES, SESSIONS, ADMIN, DRF TOKEN)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `django_migrations` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `django_content_type` (
  `id` int NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `auth_permission` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`),
  CONSTRAINT `auth_permission_content_type_id_2f476e4b_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `auth_group` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `auth_group_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `group_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_group_permissions_group_id_b120cbf9_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `auth_user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `auth_user_groups` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `group_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_groups_user_id_group_id_94350c0c_uniq` (`user_id`,`group_id`),
  KEY `auth_user_groups_group_id_97559544_fk_auth_group_id` (`group_id`),
  CONSTRAINT `auth_user_groups_group_id_97559544_fk_auth_group_id` FOREIGN KEY (`group_id`) REFERENCES `auth_group` (`id`),
  CONSTRAINT `auth_user_groups_user_id_6a12ed8b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `auth_user_user_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` (`user_id`,`permission_id`),
  KEY `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` (`permission_id`),
  CONSTRAINT `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` FOREIGN KEY (`permission_id`) REFERENCES `auth_permission` (`id`),
  CONSTRAINT `auth_user_user_permissions_user_id_a95ead1b_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `django_admin_log` (
  `id` int NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint unsigned NOT NULL,
  `change_message` longtext NOT NULL,
  `content_type_id` int DEFAULT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_auth_user_id` (`user_id`),
  CONSTRAINT `django_admin_log_content_type_id_c4bce8eb_fk_django_co` FOREIGN KEY (`content_type_id`) REFERENCES `django_content_type` (`id`),
  CONSTRAINT `django_admin_log_user_id_c564eba6_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `authtoken_token` (
  `key` varchar(40) NOT NULL,
  `created` datetime(6) NOT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`key`),
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `authtoken_token_user_id_35299eff_fk_auth_user_id` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 2. CÁC BẢNG NGHIỆP VỤ QUẢN LÝ ĐIỂM SINH VIÊN (APP DIEM)
-- -----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS `khoa` (
  `ma_khoa` varchar(20) NOT NULL,
  `ten_khoa` varchar(150) NOT NULL,
  PRIMARY KEY (`ma_khoa`),
  UNIQUE KEY `ten_khoa` (`ten_khoa`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `lop` (
  `ma_lop` varchar(20) NOT NULL,
  `ten_lop` varchar(150) NOT NULL,
  `ma_khoa` varchar(20) NOT NULL,
  PRIMARY KEY (`ma_lop`),
  KEY `lop_ma_khoa_fk` (`ma_khoa`),
  CONSTRAINT `lop_ma_khoa_fk` FOREIGN KEY (`ma_khoa`) REFERENCES `khoa` (`ma_khoa`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `sinh_vien` (
  `ma_sv` varchar(20) NOT NULL,
  `ho_ten` varchar(100) NOT NULL,
  `ngay_sinh` date NOT NULL,
  `gioi_tinh` varchar(10) NOT NULL,
  `email` varchar(254) NOT NULL,
  `ma_lop` varchar(20) NOT NULL,
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`ma_sv`),
  UNIQUE KEY `user_id` (`user_id`),
  CONSTRAINT `sinh_vien_user_id_fk` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `giang_vien` (
  `ma_gv` varchar(20) NOT NULL,
  `ho_ten` varchar(100) NOT NULL,
  `email` varchar(254) NOT NULL,
  `trang_thai` tinyint(1) NOT NULL DEFAULT '1',
  `ma_khoa` varchar(20) NOT NULL,
  `user_id` int DEFAULT NULL,
  PRIMARY KEY (`ma_gv`),
  UNIQUE KEY `user_id` (`user_id`),
  KEY `giang_vien_ma_khoa_fk` (`ma_khoa`),
  CONSTRAINT `giang_vien_ma_khoa_fk` FOREIGN KEY (`ma_khoa`) REFERENCES `khoa` (`ma_khoa`),
  CONSTRAINT `giang_vien_user_id_fk` FOREIGN KEY (`user_id`) REFERENCES `auth_user` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `mon_hoc` (
  `ma_mon` varchar(20) NOT NULL,
  `ten_mon` varchar(150) NOT NULL,
  `so_tin_chi` smallint unsigned NOT NULL,
  `trong_so_cc` decimal(5,3) NOT NULL DEFAULT '0.100',
  `trong_so_gk` decimal(5,3) NOT NULL DEFAULT '0.300',
  `trong_so_ck` decimal(5,3) NOT NULL DEFAULT '0.600',
  `trang_thai` tinyint(1) NOT NULL DEFAULT '1',
  `ma_khoa` varchar(20) NOT NULL,
  PRIMARY KEY (`ma_mon`),
  KEY `mon_hoc_ma_khoa_fk` (`ma_khoa`),
  CONSTRAINT `mon_hoc_ma_khoa_fk` FOREIGN KEY (`ma_khoa`) REFERENCES `khoa` (`ma_khoa`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `hoc_ky` (
  `ma_hoc_ky` varchar(20) NOT NULL,
  `ten_hoc_ky` varchar(100) NOT NULL,
  `nam_hoc` varchar(20) NOT NULL,
  `hoc_ky` varchar(20) NOT NULL,
  `ngay_bat_dau` date NOT NULL,
  `ngay_ket_thuc` date NOT NULL,
  `trang_thai` tinyint(1) NOT NULL DEFAULT '1',
  PRIMARY KEY (`ma_hoc_ky`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `lop_hoc_phan` (
  `ma_hp` varchar(20) NOT NULL,
  `trang_thai_diem` varchar(30) NOT NULL DEFAULT 'Chưa nhập',
  `khoa_diem` tinyint(1) NOT NULL DEFAULT '0',
  `ma_hoc_ky` varchar(20) NOT NULL,
  `ma_lop` varchar(20) DEFAULT NULL,
  `ma_mon_hoc` varchar(20) NOT NULL,
  PRIMARY KEY (`ma_hp`),
  KEY `lhp_ma_hoc_ky_fk` (`ma_hoc_ky`),
  KEY `lhp_ma_lop_fk` (`ma_lop`),
  KEY `lhp_ma_mon_hoc_fk` (`ma_mon_hoc`),
  CONSTRAINT `lhp_ma_hoc_ky_fk` FOREIGN KEY (`ma_hoc_ky`) REFERENCES `hoc_ky` (`ma_hoc_ky`),
  CONSTRAINT `lhp_ma_lop_fk` FOREIGN KEY (`ma_lop`) REFERENCES `lop` (`ma_lop`),
  CONSTRAINT `lhp_ma_mon_hoc_fk` FOREIGN KEY (`ma_mon_hoc`) REFERENCES `mon_hoc` (`ma_mon`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `phan_cong_giang_vien` (
  `ma_phan_cong` bigint NOT NULL AUTO_INCREMENT,
  `vai_tro` varchar(50) NOT NULL DEFAULT 'Giảng viên phụ trách',
  `ma_giang_vien` varchar(20) NOT NULL,
  `ma_hoc_phan` varchar(20) NOT NULL,
  PRIMARY KEY (`ma_phan_cong`),
  UNIQUE KEY `uq_phan_cong_gv_hp` (`ma_giang_vien`,`ma_hoc_phan`),
  KEY `pcgv_ma_hoc_phan_fk` (`ma_hoc_phan`),
  CONSTRAINT `pcgv_ma_giang_vien_fk` FOREIGN KEY (`ma_giang_vien`) REFERENCES `giang_vien` (`ma_gv`),
  CONSTRAINT `pcgv_ma_hoc_phan_fk` FOREIGN KEY (`ma_hoc_phan`) REFERENCES `lop_hoc_phan` (`ma_hp`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `dang_ky` (
  `ma_dang_ky` bigint NOT NULL AUTO_INCREMENT,
  `ngay_dang_ky` date NOT NULL,
  `trang_thai` tinyint(1) NOT NULL DEFAULT '1',
  `ma_hoc_phan` varchar(20) NOT NULL,
  `ma_sv` varchar(20) NOT NULL,
  PRIMARY KEY (`ma_dang_ky`),
  UNIQUE KEY `uq_dang_ky_hp_sv` (`ma_hoc_phan`,`ma_sv`),
  KEY `dang_ky_ma_sv_fk` (`ma_sv`),
  CONSTRAINT `dang_ky_ma_hoc_phan_fk` FOREIGN KEY (`ma_hoc_phan`) REFERENCES `lop_hoc_phan` (`ma_hp`) ON DELETE CASCADE,
  CONSTRAINT `dang_ky_ma_sv_fk` FOREIGN KEY (`ma_sv`) REFERENCES `sinh_vien` (`ma_sv`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `diem` (
  `ma_diem` bigint NOT NULL AUTO_INCREMENT,
  `diem_cc` decimal(4,2) DEFAULT NULL,
  `diem_gk` decimal(4,2) DEFAULT NULL,
  `diem_ck` decimal(4,2) DEFAULT NULL,
  `diem_tk` decimal(4,2) DEFAULT NULL,
  `diem_chu` varchar(2) NOT NULL DEFAULT '',
  `ghi_chu` varchar(255) NOT NULL DEFAULT '',
  `cap_nhat_luc` datetime(6) NOT NULL,
  `ma_dang_ky` bigint NOT NULL,
  PRIMARY KEY (`ma_diem`),
  UNIQUE KEY `ma_dang_ky` (`ma_dang_ky`),
  CONSTRAINT `diem_ma_dang_ky_fk` FOREIGN KEY (`ma_dang_ky`) REFERENCES `dang_ky` (`ma_dang_ky`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `lich_su_sua_diem` (
  `ma_lich_su` bigint NOT NULL AUTO_INCREMENT,
  `thoi_gian` datetime(6) NOT NULL,
  `diem_cc_cu` decimal(4,2) DEFAULT NULL,
  `diem_gk_cu` decimal(4,2) DEFAULT NULL,
  `diem_ck_cu` decimal(4,2) DEFAULT NULL,
  `diem_tk_cu` decimal(4,2) DEFAULT NULL,
  `diem_chu_cu` varchar(2) NOT NULL DEFAULT '',
  `diem_cc_moi` decimal(4,2) DEFAULT NULL,
  `diem_gk_moi` decimal(4,2) DEFAULT NULL,
  `diem_ck_moi` decimal(4,2) DEFAULT NULL,
  `diem_tk_moi` decimal(4,2) DEFAULT NULL,
  `diem_chu_moi` varchar(2) NOT NULL DEFAULT '',
  `ly_do` varchar(255) NOT NULL DEFAULT '',
  `ma_diem` bigint NOT NULL,
  `nguoi_sua_id` int DEFAULT NULL,
  PRIMARY KEY (`ma_lich_su`),
  KEY `lssd_ma_diem_fk` (`ma_diem`),
  KEY `lssd_nguoi_sua_fk` (`nguoi_sua_id`),
  CONSTRAINT `lssd_ma_diem_fk` FOREIGN KEY (`ma_diem`) REFERENCES `diem` (`ma_diem`) ON DELETE CASCADE,
  CONSTRAINT `lssd_nguoi_sua_fk` FOREIGN KEY (`nguoi_sua_id`) REFERENCES `auth_user` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- -----------------------------------------------------------------------------
-- 3. ĐÁNH DẤU MIGRATIONS CỦA DJANGO (TRÁNH LỖI KHI CHẠY python manage.py migrate)
-- -----------------------------------------------------------------------------
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'contenttypes', '0001_initial', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'contenttypes' AND `name` = '0001_initial');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0001_initial', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0001_initial');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'admin', '0001_initial', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'admin' AND `name` = '0001_initial');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'admin', '0002_logentry_remove_auto_add', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'admin' AND `name` = '0002_logentry_remove_auto_add');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'admin', '0003_logentry_add_action_flag_choices', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'admin' AND `name` = '0003_logentry_add_action_flag_choices');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'contenttypes', '0002_remove_content_type_name', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'contenttypes' AND `name` = '0002_remove_content_type_name');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0002_alter_permission_name_max_length', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0002_alter_permission_name_max_length');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0003_alter_user_email_max_length', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0003_alter_user_email_max_length');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0004_alter_user_username_opts', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0004_alter_user_username_opts');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0005_alter_user_last_login_null', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0005_alter_user_last_login_null');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0006_require_contenttypes_0002', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0006_require_contenttypes_0002');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0007_alter_validators_add_error_messages', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0007_alter_validators_add_error_messages');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0008_alter_user_username_max_length', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0008_alter_user_username_max_length');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0009_alter_user_last_name_max_length', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0009_alter_user_last_name_max_length');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0010_alter_group_name_max_length', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0010_alter_group_name_max_length');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0011_update_proxy_permissions', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0011_update_proxy_permissions');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'auth', '0012_alter_user_first_name_max_length', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'auth' AND `name` = '0012_alter_user_first_name_max_length');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'authtoken', '0001_initial', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'authtoken' AND `name` = '0001_initial');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'authtoken', '0002_auto_20160226_1747', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'authtoken' AND `name` = '0002_auto_20160226_1747');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'authtoken', '0003_tokenproxy', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'authtoken' AND `name` = '0003_tokenproxy');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'authtoken', '0004_alter_tokenproxy_options', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'authtoken' AND `name` = '0004_alter_tokenproxy_options');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'diem', '0001_initial', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'diem' AND `name` = '0001_initial');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'diem', '0002_khoa', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'diem' AND `name` = '0002_khoa');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'diem', '0003_lop', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'diem' AND `name` = '0003_lop');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'diem', '0004_tv2_catalogs', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'diem' AND `name` = '0004_tv2_catalogs');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'diem', '0005_account_links_and_assignment', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'diem' AND `name` = '0005_account_links_and_assignment');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'diem', '0006_dangky_diem_lichsu', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'diem' AND `name` = '0006_dangky_diem_lichsu');
INSERT INTO `django_migrations` (`app`, `name`, `applied`) SELECT 'sessions', '0001_initial', '2026-12-21 12:00:00.000000' FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `django_migrations` WHERE `app` = 'sessions' AND `name` = '0001_initial');

-- -----------------------------------------------------------------------------
-- 4. DỮ LIỆU MẪU: VAI TRÒ, TÀI KHOẢN, DANH MỤC, LỚP HỌC PHẦN, ĐIỂM & LỊCH SỬ
-- -----------------------------------------------------------------------------
INSERT IGNORE INTO `auth_group` (`id`, `name`) VALUES (1, 'admin');
INSERT IGNORE INTO `auth_group` (`id`, `name`) VALUES (2, 'giang_vien');
INSERT IGNORE INTO `auth_group` (`id`, `name`) VALUES (3, 'sinh_vien');

INSERT IGNORE INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (1, 'pbkdf2_sha256$1000000$F9fDQNSMnlaejhuH7WaIGk$ISe5FXLHkqb1MwhoghZ4oQ6Fh4y51AmqejkH45X+VOM=', NULL, 1, 'admin', '', '', 'admin@thanglong.edu.vn', 1, 1, '2026-12-21 12:00:00.000000');
INSERT IGNORE INTO `auth_user_groups` (`user_id`, `group_id`) SELECT u.`id`, g.`id` FROM `auth_user` u, `auth_group` g WHERE u.`username` = 'admin' AND g.`name` = 'admin';
INSERT IGNORE INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (2, 'pbkdf2_sha256$1000000$ti2mjeUgdcQPw2sKp0zFfO$keSUp+YSnSccwypmUGQpkegvAkg+nnYPrenqrtjO280=', NULL, 0, 'gv01', '', '', 'cuongnh@thanglong.edu.vn', 0, 1, '2026-12-21 12:00:00.000000');
INSERT IGNORE INTO `auth_user_groups` (`user_id`, `group_id`) SELECT u.`id`, g.`id` FROM `auth_user` u, `auth_group` g WHERE u.`username` = 'gv01' AND g.`name` = 'giang_vien';
INSERT IGNORE INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (3, 'pbkdf2_sha256$1000000$9WFCADCTtve2CY5bIpkocx$vfxW/pha0WZBNbNiU3h6H7/hQxGy28V216/DgIv31OE=', NULL, 0, 'gv02', '', '', 'tuantm@thanglong.edu.vn', 0, 1, '2026-12-21 12:00:00.000000');
INSERT IGNORE INTO `auth_user_groups` (`user_id`, `group_id`) SELECT u.`id`, g.`id` FROM `auth_user` u, `auth_group` g WHERE u.`username` = 'gv02' AND g.`name` = 'giang_vien';
INSERT IGNORE INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (4, 'pbkdf2_sha256$1000000$pAcE3BrjgkTRz87F9q6oyV$s6ZOJfdYQGZcZxAoXmdlHLjUdl14YpZLdGSYpeQ8vwI=', NULL, 0, 'gv03', '', '', 'lanht@thanglong.edu.vn', 0, 1, '2026-12-21 12:00:00.000000');
INSERT IGNORE INTO `auth_user_groups` (`user_id`, `group_id`) SELECT u.`id`, g.`id` FROM `auth_user` u, `auth_group` g WHERE u.`username` = 'gv03' AND g.`name` = 'giang_vien';
INSERT IGNORE INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (5, 'pbkdf2_sha256$1000000$GObVn40adA9tOcFgG0mG73$NdMUtNl8fPlAHaykV1/W85XAJLJ9An2WWprxOCGSx6k=', NULL, 0, 'sv01', '', '', 'sv001@st.thanglong.edu.vn', 0, 1, '2026-12-21 12:00:00.000000');
INSERT IGNORE INTO `auth_user_groups` (`user_id`, `group_id`) SELECT u.`id`, g.`id` FROM `auth_user` u, `auth_group` g WHERE u.`username` = 'sv01' AND g.`name` = 'sinh_vien';
INSERT IGNORE INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (6, 'pbkdf2_sha256$1000000$rTw0IeUmJd2O0PLZXHQtd3$hFw9agxSpssw179u1TLvdAS5cV/Oeusq3YWFJL1Bzw8=', NULL, 0, 'sv02', '', '', 'sv002@st.thanglong.edu.vn', 0, 1, '2026-12-21 12:00:00.000000');
INSERT IGNORE INTO `auth_user_groups` (`user_id`, `group_id`) SELECT u.`id`, g.`id` FROM `auth_user` u, `auth_group` g WHERE u.`username` = 'sv02' AND g.`name` = 'sinh_vien';
INSERT IGNORE INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES (7, 'pbkdf2_sha256$1000000$hlUdLgyvF5TSYBahV1a9T7$3ShQImjMUcEkCMDxXbSOnEZBkuP94t6wgE9rtfH8ayE=', NULL, 0, 'sv03', '', '', 'sv003@st.thanglong.edu.vn', 0, 1, '2026-12-21 12:00:00.000000');
INSERT IGNORE INTO `auth_user_groups` (`user_id`, `group_id`) SELECT u.`id`, g.`id` FROM `auth_user` u, `auth_group` g WHERE u.`username` = 'sv03' AND g.`name` = 'sinh_vien';

INSERT IGNORE INTO `khoa` (`ma_khoa`, `ten_khoa`) VALUES ('CNTT', 'Công nghệ thông tin');
INSERT IGNORE INTO `khoa` (`ma_khoa`, `ten_khoa`) VALUES ('KTQL', 'Kinh tế - Quản lý');
INSERT IGNORE INTO `khoa` (`ma_khoa`, `ten_khoa`) VALUES ('NN', 'Ngôn ngữ');

INSERT IGNORE INTO `lop` (`ma_lop`, `ten_lop`, `ma_khoa`) VALUES ('KT35A', 'Quản trị kinh doanh K35A', 'KTQL');
INSERT IGNORE INTO `lop` (`ma_lop`, `ten_lop`, `ma_khoa`) VALUES ('TT35A', 'Công nghệ thông tin K35A', 'CNTT');
INSERT IGNORE INTO `lop` (`ma_lop`, `ten_lop`, `ma_khoa`) VALUES ('TT35B', 'Công nghệ thông tin K35B', 'CNTT');

INSERT IGNORE INTO `giang_vien` (`ma_gv`, `ho_ten`, `email`, `trang_thai`, `ma_khoa`, `user_id`) VALUES ('GV01', 'Nguyễn Hùng Cường', 'cuongnh@thanglong.edu.vn', 1, 'CNTT', (SELECT `id` FROM `auth_user` WHERE `username` = 'gv01'));
INSERT IGNORE INTO `giang_vien` (`ma_gv`, `ho_ten`, `email`, `trang_thai`, `ma_khoa`, `user_id`) VALUES ('GV02', 'Trần Minh Tuấn', 'tuantm@thanglong.edu.vn', 1, 'CNTT', (SELECT `id` FROM `auth_user` WHERE `username` = 'gv02'));
INSERT IGNORE INTO `giang_vien` (`ma_gv`, `ho_ten`, `email`, `trang_thai`, `ma_khoa`, `user_id`) VALUES ('GV03', 'Hoàng Thanh Lan', 'lanht@thanglong.edu.vn', 1, 'KTQL', (SELECT `id` FROM `auth_user` WHERE `username` = 'gv03'));

INSERT IGNORE INTO `mon_hoc` (`ma_mon`, `ten_mon`, `so_tin_chi`, `trong_so_cc`, `trong_so_gk`, `trong_so_ck`, `trang_thai`, `ma_khoa`) VALUES ('EC101', 'Kinh tế vi mô', 3, 0.100, 0.300, 0.600, 1, 'KTQL');
INSERT IGNORE INTO `mon_hoc` (`ma_mon`, `ten_mon`, `so_tin_chi`, `trong_so_cc`, `trong_so_gk`, `trong_so_ck`, `trang_thai`, `ma_khoa`) VALUES ('IT101', 'Lập trình phát triển ứng dụng Python', 3, 0.100, 0.300, 0.600, 1, 'CNTT');
INSERT IGNORE INTO `mon_hoc` (`ma_mon`, `ten_mon`, `so_tin_chi`, `trong_so_cc`, `trong_so_gk`, `trong_so_ck`, `trang_thai`, `ma_khoa`) VALUES ('IT102', 'Hệ quản trị cơ sở dữ liệu MySQL', 3, 0.100, 0.300, 0.600, 1, 'CNTT');
INSERT IGNORE INTO `mon_hoc` (`ma_mon`, `ten_mon`, `so_tin_chi`, `trong_so_cc`, `trong_so_gk`, `trong_so_ck`, `trang_thai`, `ma_khoa`) VALUES ('IT103', 'Cấu trúc dữ liệu và giải thuật', 4, 0.200, 0.300, 0.500, 1, 'CNTT');

INSERT IGNORE INTO `hoc_ky` (`ma_hoc_ky`, `ten_hoc_ky`, `nam_hoc`, `hoc_ky`, `ngay_bat_dau`, `ngay_ket_thuc`, `trang_thai`) VALUES ('HK1_2627', 'Học kỳ 1 năm học 2026-2027', '2026-2027', '1', '2026-09-01', '2027-01-15', 1);
INSERT IGNORE INTO `hoc_ky` (`ma_hoc_ky`, `ten_hoc_ky`, `nam_hoc`, `hoc_ky`, `ngay_bat_dau`, `ngay_ket_thuc`, `trang_thai`) VALUES ('HK2_2627', 'Học kỳ 2 năm học 2026-2027', '2026-2027', '2', '2027-02-01', '2027-06-15', 1);

INSERT IGNORE INTO `sinh_vien` (`ma_sv`, `ho_ten`, `ngay_sinh`, `gioi_tinh`, `email`, `ma_lop`, `user_id`) VALUES ('SV001', 'Phạm Gia Huy', '2005-03-15', 'Nam', 'sv001@st.thanglong.edu.vn', 'TT35A', (SELECT `id` FROM `auth_user` WHERE `username` = 'sv01'));
INSERT IGNORE INTO `sinh_vien` (`ma_sv`, `ho_ten`, `ngay_sinh`, `gioi_tinh`, `email`, `ma_lop`, `user_id`) VALUES ('SV002', 'Nguyễn Thị Mai Anh', '2005-07-22', 'Nữ', 'sv002@st.thanglong.edu.vn', 'TT35A', (SELECT `id` FROM `auth_user` WHERE `username` = 'sv02'));
INSERT IGNORE INTO `sinh_vien` (`ma_sv`, `ho_ten`, `ngay_sinh`, `gioi_tinh`, `email`, `ma_lop`, `user_id`) VALUES ('SV003', 'Trần Quốc Bảo', '2005-11-05', 'Nam', 'sv003@st.thanglong.edu.vn', 'TT35A', (SELECT `id` FROM `auth_user` WHERE `username` = 'sv03'));
INSERT IGNORE INTO `sinh_vien` (`ma_sv`, `ho_ten`, `ngay_sinh`, `gioi_tinh`, `email`, `ma_lop`, `user_id`) VALUES ('SV004', 'Lê Thu Hà', '2005-01-30', 'Nữ', 'sv004@st.thanglong.edu.vn', 'TT35A', NULL);
INSERT IGNORE INTO `sinh_vien` (`ma_sv`, `ho_ten`, `ngay_sinh`, `gioi_tinh`, `email`, `ma_lop`, `user_id`) VALUES ('SV005', 'Đỗ Minh Khôi', '2005-09-12', 'Nam', 'sv005@st.thanglong.edu.vn', 'TT35A', NULL);
INSERT IGNORE INTO `sinh_vien` (`ma_sv`, `ho_ten`, `ngay_sinh`, `gioi_tinh`, `email`, `ma_lop`, `user_id`) VALUES ('SV006', 'Vũ Hoàng Nam', '2005-04-18', 'Nam', 'sv006@st.thanglong.edu.vn', 'TT35B', NULL);
INSERT IGNORE INTO `sinh_vien` (`ma_sv`, `ho_ten`, `ngay_sinh`, `gioi_tinh`, `email`, `ma_lop`, `user_id`) VALUES ('SV007', 'Bùi Ngọc Ánh', '2005-08-09', 'Nữ', 'sv007@st.thanglong.edu.vn', 'TT35B', NULL);
INSERT IGNORE INTO `sinh_vien` (`ma_sv`, `ho_ten`, `ngay_sinh`, `gioi_tinh`, `email`, `ma_lop`, `user_id`) VALUES ('SV008', 'Đặng Phương Thảo', '2005-12-25', 'Nữ', 'sv008@st.thanglong.edu.vn', 'KT35A', NULL);

INSERT IGNORE INTO `lop_hoc_phan` (`ma_hp`, `trang_thai_diem`, `khoa_diem`, `ma_hoc_ky`, `ma_lop`, `ma_mon_hoc`) VALUES ('LHP_CTDL01', 'Đã nhập', 0, 'HK1_2627', 'TT35B', 'IT103');
INSERT IGNORE INTO `lop_hoc_phan` (`ma_hp`, `trang_thai_diem`, `khoa_diem`, `ma_hoc_ky`, `ma_lop`, `ma_mon_hoc`) VALUES ('LHP_DB01', 'Đang nhập', 0, 'HK1_2627', 'TT35A', 'IT102');
INSERT IGNORE INTO `lop_hoc_phan` (`ma_hp`, `trang_thai_diem`, `khoa_diem`, `ma_hoc_ky`, `ma_lop`, `ma_mon_hoc`) VALUES ('LHP_KT01', 'Đã khóa', 1, 'HK1_2627', 'KT35A', 'EC101');
INSERT IGNORE INTO `lop_hoc_phan` (`ma_hp`, `trang_thai_diem`, `khoa_diem`, `ma_hoc_ky`, `ma_lop`, `ma_mon_hoc`) VALUES ('LHP_PY01', 'Đã nhập', 0, 'HK1_2627', 'TT35A', 'IT101');

INSERT IGNORE INTO `phan_cong_giang_vien` (`vai_tro`, `ma_giang_vien`, `ma_hoc_phan`) VALUES ('Giảng viên phụ trách', 'GV01', 'LHP_PY01');
INSERT IGNORE INTO `phan_cong_giang_vien` (`vai_tro`, `ma_giang_vien`, `ma_hoc_phan`) VALUES ('Giảng viên phụ trách', 'GV01', 'LHP_DB01');
INSERT IGNORE INTO `phan_cong_giang_vien` (`vai_tro`, `ma_giang_vien`, `ma_hoc_phan`) VALUES ('Giảng viên phụ trách', 'GV02', 'LHP_CTDL01');
INSERT IGNORE INTO `phan_cong_giang_vien` (`vai_tro`, `ma_giang_vien`, `ma_hoc_phan`) VALUES ('Giảng viên phụ trách', 'GV03', 'LHP_KT01');

INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_PY01', 'SV001');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_PY01', 'SV002');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_PY01', 'SV003');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_PY01', 'SV004');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_PY01', 'SV005');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_DB01', 'SV001');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_DB01', 'SV002');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_DB01', 'SV003');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_DB01', 'SV004');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_DB01', 'SV005');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_CTDL01', 'SV006');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_CTDL01', 'SV007');
INSERT IGNORE INTO `dang_ky` (`ngay_dang_ky`, `trang_thai`, `ma_hoc_phan`, `ma_sv`) VALUES ('2026-09-05', 1, 'LHP_KT01', 'SV008');

INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('9.50', '9.00', '9.00', '9.05', 'A', 'Sinh viên xuất sắc', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_PY01' AND `ma_sv` = 'SV001'));
INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('8.50', '7.50', '8.00', '7.90', 'B', '', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_PY01' AND `ma_sv` = 'SV002'));
INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('7.00', '6.00', '6.00', '6.10', 'C', '', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_PY01' AND `ma_sv` = 'SV003'));
INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('6.00', '4.50', '4.50', '4.65', 'D', '', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_PY01' AND `ma_sv` = 'SV004'));
INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('4.00', '3.00', '2.50', '2.80', 'F', 'Cần cố gắng hơn', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_PY01' AND `ma_sv` = 'SV005'));
INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('9.00', '8.50', '8.50', '8.55', 'A', '', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_DB01' AND `ma_sv` = 'SV001'));
INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('8.00', '7.00', NULL, NULL, '', 'Chưa thi cuối kỳ', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_DB01' AND `ma_sv` = 'SV002'));
INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('8.00', '7.50', '7.50', '7.60', 'B', '', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_CTDL01' AND `ma_sv` = 'SV006'));
INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('9.00', '8.50', '9.00', '8.85', 'A', '', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_CTDL01' AND `ma_sv` = 'SV007'));
INSERT IGNORE INTO `diem` (`diem_cc`, `diem_gk`, `diem_ck`, `diem_tk`, `diem_chu`, `ghi_chu`, `cap_nhat_luc`, `ma_dang_ky`) VALUES ('8.50', '8.00', '8.00', '8.05', 'B', 'Đã chốt điểm', '2026-12-21 12:00:00.000000', (SELECT `ma_dang_ky` FROM `dang_ky` WHERE `ma_hoc_phan` = 'LHP_KT01' AND `ma_sv` = 'SV008'));

INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '9.50', '9.00', '9.00', '9.05', 'A', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV001'), (SELECT `id` FROM `auth_user` WHERE `username` = 'gv01') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV001'));
INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '8.50', '7.50', '8.00', '7.90', 'B', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV002'), (SELECT `id` FROM `auth_user` WHERE `username` = 'gv01') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV002'));
INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '7.00', '6.00', '6.00', '6.10', 'C', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV003'), (SELECT `id` FROM `auth_user` WHERE `username` = 'gv01') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV003'));
INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '6.00', '4.50', '4.50', '4.65', 'D', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV004'), (SELECT `id` FROM `auth_user` WHERE `username` = 'gv01') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV004'));
INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '4.00', '3.00', '2.50', '2.80', 'F', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV005'), (SELECT `id` FROM `auth_user` WHERE `username` = 'gv01') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_PY01' AND dk.`ma_sv` = 'SV005'));
INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '9.00', '8.50', '8.50', '8.55', 'A', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_DB01' AND dk.`ma_sv` = 'SV001'), (SELECT `id` FROM `auth_user` WHERE `username` = 'gv01') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_DB01' AND dk.`ma_sv` = 'SV001'));
INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '8.00', '7.00', NULL, NULL, '', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_DB01' AND dk.`ma_sv` = 'SV002'), (SELECT `id` FROM `auth_user` WHERE `username` = 'gv01') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_DB01' AND dk.`ma_sv` = 'SV002'));
INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '8.00', '7.50', '7.50', '7.60', 'B', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_CTDL01' AND dk.`ma_sv` = 'SV006'), (SELECT `id` FROM `auth_user` WHERE `username` = 'gv02') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_CTDL01' AND dk.`ma_sv` = 'SV006'));
INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '9.00', '8.50', '9.00', '8.85', 'A', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_CTDL01' AND dk.`ma_sv` = 'SV007'), (SELECT `id` FROM `auth_user` WHERE `username` = 'gv02') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_CTDL01' AND dk.`ma_sv` = 'SV007'));
INSERT INTO `lich_su_sua_diem` (`thoi_gian`, `diem_cc_cu`, `diem_gk_cu`, `diem_ck_cu`, `diem_tk_cu`, `diem_chu_cu`, `diem_cc_moi`, `diem_gk_moi`, `diem_ck_moi`, `diem_tk_moi`, `diem_chu_moi`, `ly_do`, `ma_diem`, `nguoi_sua_id`) SELECT '2026-12-21 12:00:00.000000', NULL, NULL, NULL, NULL, '', '8.50', '8.00', '8.00', '8.05', 'B', 'Khởi tạo dữ liệu mẫu', (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_KT01' AND dk.`ma_sv` = 'SV008'), (SELECT `id` FROM `auth_user` WHERE `username` = 'admin') FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM `lich_su_sua_diem` WHERE `ma_diem` = (SELECT d.`ma_diem` FROM `diem` d JOIN `dang_ky` dk ON d.`ma_dang_ky` = dk.`ma_dang_ky` WHERE dk.`ma_hoc_phan` = 'LHP_KT01' AND dk.`ma_sv` = 'SV008'));

SET FOREIGN_KEY_CHECKS = 1;
