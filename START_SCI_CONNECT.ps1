# Optional PowerShell startup. Run inside folder: powershell -ExecutionPolicy Bypass -File .\START_SCI_CONNECT.ps1
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) { py -3 -m venv .venv }
& '.venv\Scripts\python.exe' -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Dependency setup failed.' }
# On Windows zoneinfo relies on the pip tzdata package for Asia/Kuala_Lumpur.
& '.venv\Scripts\python.exe' -c "from zoneinfo import ZoneInfo; ZoneInfo('Asia/Kuala_Lumpur')"
if ($LASTEXITCODE -ne 0) { throw 'Asia/Kuala_Lumpur timezone unavailable. Run: .venv\Scripts\python.exe -m pip install tzdata' }
& '.venv\Scripts\python.exe' -m app.seed
Start-Process 'http://127.0.0.1:8000'
& '.venv\Scripts\python.exe' -m uvicorn app.main:app --host 127.0.0.1 --port 8000
