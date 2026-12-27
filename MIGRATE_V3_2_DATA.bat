@echo off
setlocal
cd /d "%~dp0"
title SCI Connect V3.6 - import existing V3.2 records
echo ==========================================================
echo   SCI CONNECT V3.6 - OPTIONAL V3.2 DATA IMPORT
echo ==========================================================
echo Stop BOTH previous and current server windows first.
echo WARNING: This makes a BACKUP then REPLACES local V3.6 data.
echo This does not merge competing changes.
echo.
set /p "OLDDIR=Full extracted V3.2 folder path: "
if not exist "%OLDDIR%\data\sci_connect.sqlite3" (
 echo V3.2 database not found. No changes made.
 pause
 exit /b 1
)
if exist ".venv\Scripts\python.exe" (set "PYCMD=.venv\Scripts\python.exe") else (set "PYCMD=py -3")
%PYCMD% -m scripts.import_v32_data "%OLDDIR%"
if errorlevel 1 goto :error
echo.
set /p "ANSWER=Type IMPORT to confirm, or anything else to cancel: "
if /I not "%ANSWER%"=="IMPORT" (echo Cancelled. & pause & exit /b 0)
%PYCMD% -m scripts.import_v32_data "%OLDDIR%" --confirm
if errorlevel 1 goto :error
echo.
echo Import completed. Restart SCI Connect V3.6.
pause
exit /b 0
:error
echo Import failed. See the messages above; do not discard backup folders.
pause
exit /b 1
