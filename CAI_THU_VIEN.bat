@echo off
setlocal
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Cai thu vien that bai. Kiem tra Python va ket noi Internet.
  pause
  exit /b 1
)
echo Da cai xong. Chay CHAY_NGAY.bat de danh gia.
pause
