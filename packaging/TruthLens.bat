@echo off
cd /d "%~dp0"
if not exist backend\venv (
  echo Setup has not finished yet. Double-click RUN_FIRST.bat first.
  pause
  exit /b 1
)
call backend\venv\Scripts\activate.bat
set DJANGO_SETTINGS_MODULE=truthlens.settings.desktop
set TRUTHLENS_FRONTEND_DIST=%cd%\frontend-dist
python launch_truthlens.py
pause
