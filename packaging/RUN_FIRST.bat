@echo off
cd /d "%~dp0"
if not exist .truthlens_setup_done goto setup
if not exist backend\venv goto setup
call "%~dp0TruthLens.bat"
goto :eof

:setup
call "%~dp0setup_windows.bat"
