@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ========================================
echo  TruthLens setup (Windows)
echo ========================================
echo.

where winget >nul 2>&1
if %ERRORLEVEL%==0 (
  echo Installing Python, ffmpeg, and yt-dlp if needed...
  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
  winget install -e --id Gyan.FFmpeg --accept-package-agreements --accept-source-agreements
  winget install -e --id yt-dlp.yt-dlp --accept-package-agreements --accept-source-agreements
) else (
  echo winget was not found. Install Python 3.12, ffmpeg, and yt-dlp, then run this again.
)

set "PYTHON_BIN="
where py >nul 2>&1 && set "PYTHON_BIN=py -3.12"
if not defined PYTHON_BIN where python >nul 2>&1 && set "PYTHON_BIN=python"
if not defined PYTHON_BIN (
  echo Could not find Python. Install Python 3.12 from https://www.python.org/downloads/ then re-run setup.
  pause
  exit /b 1
)

echo Creating virtual environment...
%PYTHON_BIN% -m venv backend\venv
call backend\venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
python ensure_env.py
set DJANGO_SETTINGS_MODULE=truthlens.settings.desktop
set TRUTHLENS_FRONTEND_DIST=%cd%\frontend-dist
pushd backend
python manage.py migrate
popd

echo. > .truthlens_setup_done
echo.
echo Setup finished. Opening TruthLens...
call "%~dp0TruthLens.bat"
endlocal
