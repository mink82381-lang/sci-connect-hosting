@echo off
setlocal
cd /d "%~dp0"
echo.
echo SCI CONNECT V4.4 - VERIFIED LOCAL BACKUP
echo Keep backup folders private; they include account information and personal records.
echo Stop the server before copying data or restoring a backup.
echo.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -m scripts.backup_campus
) else (
  py -3 -m scripts.backup_campus
)
if errorlevel 1 echo Backup did not complete successfully.
pause
