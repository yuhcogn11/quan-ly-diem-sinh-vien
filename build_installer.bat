@echo off
chcp 65001 > nul
cd /d "%~dp0"

echo ======================================================================
echo   DONG GOI UNG DUNG QUAN LY DIEM THI SINH VIEN (PyInstaller + Inno)
echo ======================================================================
echo.

set "PYTHON_EXE="
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
) else if exist "..\quan-ly-diem-sinh-vien-main\.venv\Scripts\python.exe" (
    set "PYTHON_EXE=%~dp0..\quan-ly-diem-sinh-vien-main\.venv\Scripts\python.exe"
) else (
    where python >nul 2>nul && set "PYTHON_EXE=python"
)

if "%PYTHON_EXE%"=="" (
    where py >nul 2>nul && set "PYTHON_EXE=py"
)

if "%PYTHON_EXE%"=="" (
    echo [LOI] Khong tim thay Python hoac .venv. Hay cai thu vien truoc!
    pause
    exit /b 1
)

echo [Buoc 1/2] Dong goi ung dung Desktop thanh .exe bang PyInstaller...
"%PYTHON_EXE%" -m PyInstaller QuanLyDiemSinhVien.spec --noconfirm --clean
if errorlevel 1 (
    echo [LOI] PyInstaller dong goi that bai!
    pause
    exit /b 1
)

copy /Y "installer\server_config.ini" "dist\QuanLyDiemSinhVien\server_config.ini" >nul
echo [OK] Da tao ban chay doc lap tai: dist\QuanLyDiemSinhVien\QuanLyDiemSinhVien.exe
echo.

echo [Buoc 2/2] Tao bo cai dat setup.exe bang Inno Setup 6...
set "ISCC_EXE="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC_EXE=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC_EXE=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC_EXE=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if "%ISCC_EXE%"=="" (
    echo [THONG BAO] May chua cai Inno Setup 6 nen chua bien dich tu dong file setup.iss.
    echo   - Tai Inno Setup 6 mien phi tai: https://jrsoftware.org/isdl.php
    echo   - Cai xong, chay lai build_installer.bat ^(hoac mo installer\setup.iss va bam Compile^)
    echo   - File bo cai se xuat ra tai: installer\Output\setup.exe
    pause
    exit /b 0
)

"%ISCC_EXE%" "installer\setup.iss"
if errorlevel 1 (
    echo [LOI] Bien dich Inno Setup that bai!
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo   HOAN TAT! Bo cai dat da san sang tai: installer\Output\setup.exe
echo ======================================================================
pause
