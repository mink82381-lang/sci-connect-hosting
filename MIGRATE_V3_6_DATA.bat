@echo off
setlocal
cd /d "%~dp0"
echo SCI Connect V3.6.1 to V4.4 DATA IMPORT (REPLACEMENT, NOT MERGE)
echo Stop both versions before importing.
set /p "OLD=Path to extracted SCI_Connect_V3_6 folder: "
if not defined OLD goto :end
set "OLD=%OLD:"=%"
if exist ".venv\Scripts\python.exe" (set "PYTHON=.venv\Scripts\python.exe") else (set "PYTHON=python")
%PYTHON% -m scripts.migrate_v36_data "%OLD%"
if errorlevel 1 goto :end
set /p "CONFIRM=This will replace V4.4 data after backup. Type IMPORT to proceed: "
if /I not "%CONFIRM%"=="IMPORT" goto :end
%PYTHON% -m scripts.migrate_v36_data "%OLD%" --confirm
:end
pause
