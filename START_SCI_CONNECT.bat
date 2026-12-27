@echo off
setlocal
cd /d "%~dp0"
title SCI Connect - School of Computing and Informatics
echo.
echo  =========================================================
echo  SCI CONNECT V4.4 - SCI Event Proposals and Approvals
 echo  Albukhary International University - LOCAL DEMO
 echo  =========================================================
echo.
where py >nul 2>nul
if %errorlevel%==0 (set "PYCMD=py -3") else (set "PYCMD=python")
if not exist ".venv\Scripts\python.exe" (
  echo  Creating local Python environment...
  %PYCMD% -m venv .venv
  if errorlevel 1 goto :fail
)
call ".venv\Scripts\activate.bat"
if not exist ".venv\sci_dependencies_ready.txt" (
  echo  Installing SCI Connect dependencies...
  python -m pip install --disable-pip-version-check -r requirements.txt
  if errorlevel 1 goto :fail
  echo ready>".venv\sci_dependencies_ready.txt"
)
REM Windows does not always include the IANA timezone database.
REM Verify the Malaysia time zone even if dependencies were marked ready.
".venv\Scripts\python.exe" -c "from zoneinfo import ZoneInfo; ZoneInfo('Asia/Kuala_Lumpur')" >nul 2>nul
if errorlevel 1 (
  echo.
  echo  Installing missing timezone data required by SCI Connect...
  ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check "tzdata>=2024.1"
  if errorlevel 1 goto :fail
  ".venv\Scripts\python.exe" -c "from zoneinfo import ZoneInfo; print('Malaysia timezone verified:', ZoneInfo('Asia/Kuala_Lumpur'))"
  if errorlevel 1 goto :fail
)
python -m app.seed
if errorlevel 1 goto :fail
 echo.
echo  SCI Connect V4.4 is running at http://127.0.0.1:8000
 echo  Press Ctrl+C in this window to stop the server.
echo.
start "" "http://127.0.0.1:8000"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
pause
exit /b 0
:fail
echo.
echo  Startup encountered an error. Check the message above; Python 3.11+ and internet may be required.
pause
exit /b 1
