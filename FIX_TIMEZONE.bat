@echo off
setlocal
cd /d "%~dp0"
title SCI Connect - Repair Malaysia Timezone
echo.
echo  SCI Connect V3.6 - Windows timezone repair
echo.
if not exist ".venv\Scripts\python.exe" (
  echo  No virtual environment found here. Place this file beside START_SCI_CONNECT.bat.
  echo  Or run START_SCI_CONNECT.bat once to create .venv.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check "tzdata>=2024.1"
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -c "from zoneinfo import ZoneInfo; print('Verified:',ZoneInfo('Asia/Kuala_Lumpur'))"
if errorlevel 1 goto :fail
echo.
echo  Timezone repaired. Now double-click START_SCI_CONNECT.bat.
pause
exit /b 0
:fail
echo.
echo  Repair failed. Please check Python and internet connectivity.
pause
exit /b 1
