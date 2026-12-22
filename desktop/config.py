import configparser
import os
from pathlib import Path
import sys


def _app_dir():
    """Thư mục chứa file thực thi (.exe khi đóng gói PyInstaller, hoặc desktop/ khi chạy mã nguồn)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _load_api_base_url():
    env_url = os.environ.get("QLDIEM_API_URL", "").strip()
    if env_url:
        return env_url.rstrip("/")

    ini_path = _app_dir() / "server_config.ini"
    if ini_path.is_file():
        parser = configparser.ConfigParser()
        try:
            parser.read(ini_path, encoding="utf-8-sig")
            url = parser.get("server", "api_base_url", fallback="").strip()
            if url:
                return url.rstrip("/")
        except configparser.Error:
            pass

    return "http://127.0.0.1:8000/api"


# Địa chỉ server Django REST. Có thể đổi trong server_config.ini cạnh file .exe khi chạy ở máy khác.
API_BASE_URL = _load_api_base_url()

# True = dùng dữ liệu giả trong api_client.py (làm giao diện khi API chưa xong)
USE_FAKE_DATA = False

APP_TITLE = "Quản lý điểm thi sinh viên"
FONT = ("Segoe UI", 10)
