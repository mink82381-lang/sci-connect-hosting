@echo off
setlocal
cd /d "%~dp0"
title SCI Connect V3.1 - Import your V3 data
echo =====================================================
echo  SCI Connect V3.1 - OPTIONAL V3 DATA IMPORT
echo =====================================================
echo Stop BOTH V3 and V3.1 servers before proceeding.
echo The original V3 folder remains unchanged.
echo V3.1 data and uploads will be backed up first.
echo.
set /p "OLDDIR=Enter the full extracted SCI_Connect_V3 folder path: "
if not exist "%OLDDIR%\data\sci_connect.sqlite3" (
 echo Could not find a V3 SQLite database in that folder.
 pause
 exit /b 1
)
python scripts\import_previous_data.py "%OLDDIR%"
echo.
set /p "ANSWER=Type IMPORT to proceed, or anything else to cancel: "
if /I not "%ANSWER%"=="IMPORT" (
 echo No changes made.
 pause
 exit /b 0
)
python scripts\import_previous_data.py "%OLDDIR%" --confirm
pause
