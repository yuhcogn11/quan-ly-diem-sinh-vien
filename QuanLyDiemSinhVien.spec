# -*- mode: python ; coding: utf-8 -*-
"""
Cấu hình PyInstaller đóng gói ứng dụng Desktop Tkinter (phần việc TV4 - Phần 8).
Chạy từ thư mục gốc dự án:
    pyinstaller QuanLyDiemSinhVien.spec --noconfirm --clean
"""

import os
from pathlib import Path

project_root = Path(SPECPATH).resolve()
desktop_dir = project_root / "desktop"

# Tự động nhúng bộ font tiếng Việt (.ttf) vào thư mục fonts/ bên trong bản đóng gói
# để xuất PDF bằng reportlab không bao giờ bị lỗi ô vuông trên máy sạch.
datas = []
win_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
bundled_any_font = False
for font_file in ("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"):
    candidate = win_fonts / font_file
    if candidate.is_file():
        datas.append((str(candidate), "fonts"))
        bundled_any_font = True

if not bundled_any_font:
    try:
        import matplotlib
        mpl_ttf = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
        for font_file in (
            "DejaVuSans.ttf",
            "DejaVuSans-Bold.ttf",
            "DejaVuSans-Oblique.ttf",
            "DejaVuSans-BoldOblique.ttf",
        ):
            candidate = mpl_ttf / font_file
            if candidate.is_file():
                datas.append((str(candidate), "fonts"))
    except Exception:
        pass

server_ini = project_root / "installer" / "server_config.ini"
if server_ini.is_file():
    datas.append((str(server_ini), "."))

hiddenimports = [
    "tkinter",
    "tkinter.ttk",
    "tkinter.messagebox",
    "tkinter.filedialog",
    "requests",
    "openpyxl",
    "openpyxl.chart",
    "reportlab",
    "reportlab.pdfbase.ttfonts",
    "reportlab.platypus",
    "matplotlib",
    "matplotlib.backends.backend_tkagg",
    "PIL._tkinter_finder",
]

a = Analysis(
    [str(desktop_dir / "main.py")],
    pathex=[str(desktop_dir)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "django",
        "rest_framework",
        "pymysql",
        "pytest",
        "IPython",
        "scipy",
        "pandas",
    ],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="QuanLyDiemSinhVien",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="QuanLyDiemSinhVien",
)
