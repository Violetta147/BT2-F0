@echo off
setlocal
cd /d "%~dp0"
python f0_compare.py evaluate
if errorlevel 1 (
  echo Chay that bai. Kiem tra Python va cai: python -m pip install -r requirements.txt
  pause
  exit /b 1
)
echo Ket qua: results\comparison
pause
