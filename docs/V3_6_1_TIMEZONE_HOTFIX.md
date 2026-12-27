# SCI Connect V3.6.1 — Windows timezone startup fix

## Symptom

On Windows, the first launch installs dependencies successfully and then fails while importing `app/ecosystem_api.py` with:

```
zoneinfo._common.ZoneInfoNotFoundError: 'No time zone found with key Asia/Kuala_Lumpur'
```

## Cause

`zoneinfo.ZoneInfo('Asia/Kuala_Lumpur')` requires an IANA time-zone database. Standard Windows Python distributions typically lack the OS database. The V3.6 `requirements.txt` omitted the `tzdata` fallback package.

## Fix in this release

- Added `tzdata>=2024.1` to `requirements.txt`.
- The Windows batch launcher now checks for the Malaysia time zone on every launch. If missing, it installs `tzdata`, even when `.venv/sci_dependencies_ready.txt` already exists.
- PowerShell checks time-zone availability after installing requirements.
- Added `FIX_TIMEZONE.bat` for repairing an existing extracted V3.6 installation without copying or replacing its database.

## Repair existing V3.6 without downloading a new build

From Command Prompt in your existing `SCI_Connect_V3_6` directory:

```
.venv\Scripts\python.exe -m pip install tzdata
```

Then run `START_SCI_CONNECT.bat` again. Or copy `FIX_TIMEZONE.bat` into the same directory as the existing launcher and double-click it.

## Data safety

This dependency fix does not modify or migrate SQLite data, event records, assets, users or uploads. **Do not overwrite your existing populated `data/` directory with the sample database from a new archive.**

## Validation

The app's Python dependency initialization and existing automated tests should be run after extraction. Windows-specific launcher and hardware behavior require local testing; this fix does not claim independent Windows execution.
