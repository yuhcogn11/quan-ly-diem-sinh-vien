@echo off
chcp 65001 > nul
cd /d "%~dp0"

set "PYTHON_EXE="
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=%~dp0.venv\Scripts\python.exe"
    call ".venv\Scripts\activate.bat"
) else (
    where python >nul 2>nul && set "PYTHON_EXE=python"
)

if "%PYTHON_EXE%"=="" (
    where py >nul 2>nul && set "PYTHON_EXE=py"
)

if "%PYTHON_EXE%"=="" (
    echo [LOI] Khong tim thay Python hoac thu muc .venv. Hay cai Python va tao .venv truoc!
    pause
    exit /b 1
)

cd backend
echo [1/2] Kiem tra va cap nhat bang CSDL MySQL (migrate)...
"%PYTHON_EXE%" manage.py migrate --noinput
if errorlevel 1 (
    echo.
    echo [CANH BAO] Khong ket noi duoc MySQL hoac chua cau hinh file .env o thu muc goc.
    echo Hay kiem tra MySQL80 dang chay, da tao database qldiem, va DB_PASSWORD trong .env dung!
    echo.
    pause
    exit /b 1
)

echo [2/2] Dong bo du lieu hien co...
"%PYTHON_EXE%" manage.py seed_data --sync-only >nul 2>nul

echo.
echo Dang chay server Django tai http://127.0.0.1:8000 ...
echo Trang quan tri Admin: http://127.0.0.1:8000/admin/
echo De nguyen cua so nay. Dong cua so = tat server.
echo.
"%PYTHON_EXE%" manage.py runserver 127.0.0.1:8000
pause
