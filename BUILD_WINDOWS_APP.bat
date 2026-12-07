@echo off
setlocal
cd /d "%~dp0"
title Build PurifyLog Windows App

echo This creates a local build environment and installs PyInstaller into it.
echo It does NOT modify PurifyLog's runtime dependencies.
echo.

where py >nul 2>nul
if not %errorlevel%==0 (
  echo The Python launcher "py" was not found.
  echo Install Python 3.11 or 3.12 first.
  pause
  exit /b 1
)

if not exist .buildvenv (
  py -3 -m venv .buildvenv
)
call .buildvenv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install pyinstaller

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

set EXTRA=
if exist expert_s2.json set EXTRA=%EXTRA% --add-data "expert_s2.json;."
if exist edition.json set EXTRA=%EXTRA% --add-data "edition.json;."
pyinstaller --noconfirm --clean --onedir --name PurifyLog --add-data "static;static" %EXTRA% app.py

if errorlevel 1 (
  echo.
  echo Build failed.
  pause
  exit /b 1
)

echo.
echo Build complete:
echo   %CD%\dist\PurifyLog\PurifyLog.exe
echo.
echo Copy the whole dist\PurifyLog folder, not only the EXE.
pause
endlocal
