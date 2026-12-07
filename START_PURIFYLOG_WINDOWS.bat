@echo off
setlocal
cd /d "%~dp0"
title PurifyLog

echo.
echo ========================================
echo   PurifyLog
echo ========================================
echo.
echo Uses Python standard library. No packages will be installed.

if defined PURIFYLOG_PYTHON (
  "%PURIFYLOG_PYTHON%" launch.py --diagnose
  if not errorlevel 1 (
    "%PURIFYLOG_PYTHON%" launch.py %*
    goto :end
  )
  goto :missing
)

rem Python that comes with this package (the "_Windows" download): nothing to install.
if exist "%~dp0python\python.exe" (
  "%~dp0python\python.exe" launch.py --diagnose >nul 2>nul
  if not errorlevel 1 (
    "%~dp0python\python.exe" launch.py %*
    goto :end
  )
)

where py >nul 2>nul
if %errorlevel%==0 (
  py -3 launch.py --diagnose >nul 2>nul
  if not errorlevel 1 (
    py -3 launch.py %*
    goto :end
  )
)

where python >nul 2>nul
if %errorlevel%==0 (
  python launch.py --diagnose >nul 2>nul
  if not errorlevel 1 (
    python launch.py %*
    goto :end
  )
)

for %%P in ("%USERPROFILE%\miniconda3\python.exe" "%USERPROFILE%\anaconda3\python.exe" "%LOCALAPPDATA%\miniconda3\python.exe" "%LOCALAPPDATA%\anaconda3\python.exe") do (
  if exist %%P (
    %%P launch.py --diagnose >nul 2>nul
    if not errorlevel 1 (
      %%P launch.py %*
      goto :end
    )
  )
)

:missing
echo A working Python 3.8 or newer was not found.
echo Open an existing Anaconda/Miniconda prompt in this folder and run:
echo   python launch.py --diagnose
echo   python launch.py
echo Or set PURIFYLOG_PYTHON to the full path of an existing python.exe.
echo No reinstall and no pip or conda install are needed.
echo.
pause

:end
endlocal
