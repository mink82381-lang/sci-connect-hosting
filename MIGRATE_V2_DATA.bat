@echo off
setlocal
cd /d "%~dp0"
echo ==================================================
echo SCI Connect V3 - optional V2 data import
 echo ==================================================
echo Close BOTH the V2 and V3 application before continuing.
echo This operation backs up the V3 database and uploads first.
echo The original V2 folder will not be modified.
echo.
set /p "V2DIR=Enter the full folder path to SCI_Connect_V2: "
if not exist "%V2DIR%\data\sci_connect.sqlite3" (
 echo Cannot find the V2 database at that location.
 pause
 exit /b 1
)
python scripts\import_v2_data.py "%V2DIR%"
echo.
set /p "ANSWER=Type IMPORT to proceed (anything else cancels): "
if /I not "%ANSWER%"=="IMPORT" (
 echo Cancelled. No changes made.
 pause
 exit /b 0
)
python scripts\import_v2_data.py "%V2DIR%" --confirm
pause
