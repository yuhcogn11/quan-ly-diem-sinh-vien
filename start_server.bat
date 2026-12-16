@echo off
chcp 65001 > nul
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"
cd backend
echo Dang chay server Django tai http://127.0.0.1:8000 ...
echo De nguyen cua so nay. Dong cua so = tat server.
python manage.py runserver 127.0.0.1:8000
pause
