@echo off
setlocal
cd /d "%~dp0"
echo.
echo  SCI CONNECT V3.6 - OPTIONAL SAMPLE EVENT
 echo  Creates a clearly labeled synthetic event in DEMO MODE only.
 echo  Do NOT use this on a database with real institutional records.
 echo.
choice /M "Create sample SCI event for calendar and QR registration testing"
if errorlevel 2 exit /b 0
if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" -m scripts.seed_ecosystem_demo
) else (
 py -3 -m scripts.seed_ecosystem_demo
)
echo.
pause
