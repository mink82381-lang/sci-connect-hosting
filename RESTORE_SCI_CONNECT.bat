@echo off
setlocal
cd /d "%~dp0"
echo SCI CONNECT V4.4 - RESTORE VERIFIED BACKUP
echo IMPORTANT: Stop all SCI Connect servers before restoring.
set /p "SOURCE=Paste full path of verified backup folder: "
if not defined SOURCE goto :end
set "SOURCE=%SOURCE:"=%"
if exist ".venv\Scripts\python.exe" (set "PYTHON=.venv\Scripts\python.exe") else (set "PYTHON=python")
%PYTHON% -m scripts.backup_campus --restore "%SOURCE%"
if errorlevel 1 goto :end
set /p "CONFIRM=Type RESTORE to back up current data and restore the selected backup: "
if /I not "%CONFIRM%"=="RESTORE" goto :end
%PYTHON% -m scripts.backup_campus --restore "%SOURCE%" --confirm
:end
pause
