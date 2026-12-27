# V4.2 Database Safety, Restore and Windows Migration

## Data sources

- SQLite: `data/sci_connect.sqlite3` holds accounts, password hashes, club records, activity history, proposal versions, approval history, source exports and all new V4.2 tables.
- `uploads/` contains private proposal/evidence files.
- `data/.ticket-signing-key` signs local QR tokens. Preserve it with any imported ticket data to avoid invalidating existing issued tickets.
- `.venv/` is local runtime; it is **not** database content and does not need to be migrated.

## Before upgrading from V3.6.1

1. Leave the old extracted V3.6.1 directory untouched. Extract V4.2 separately.
2. Stop all SCI Connect servers. The same port 8000 cannot be used by both.
3. Run `BACKUP_SCI_CONNECT.bat` in the original installation if available or make a verified copy of that installation's `data/`, `uploads/` and signing key.
4. In the new V4.2 directory, run `MIGRATE_V3_6_DATA.bat` and paste the path to the **extracted older project**. It performs a dry run first and shows source/destination record counts.
5. Enter exact `IMPORT` to proceed. Confirmed import performs a consistent SQLite copy, creates a rescue backup of the new destination, replaces the destination database and copies uploads/signing key. The source is untouched. This process **replaces** destination data and **does not merge** two divergent databases.
6. Start V4.2 normally. The new tables are created additively by SQLAlchemy without dropping previous tables or altering old export formats.

## Backup and restore

- `BACKUP_SCI_CONNECT.bat` invokes `scripts/backup_campus.py`, makes a unique time-stamped folder under `backups/`, calls SQLite's online `backup` API, runs `PRAGMA integrity_check`, copies uploads/key and writes SHA-256 hashes for each output file.
- `RESTORE_SCI_CONNECT.bat` first verifies the manifest/hash list without changing data, then requires the exact `RESTORE` confirmation. It also makes a rescue backup of the existing target before replacement. Stop the server before restoring.
- A broken or missing file causes verification to fail rather than silently restoring partial data.
- Do not publish backups or upload them to public collaboration tools: they contain personal records and authentication material.

## What this does not guarantee

- This is **local administrative data safety**, not an audited enterprise disaster-recovery service.
- The runtime cannot verify the local Windows computer is virus-free, fully patched or physically secure.
- Two separately edited databases cannot be automatically reconciled. Data merging requires an explicit conflict-safe reconciliation procedure.
- The helper cannot make file replacement across SQLite and a Windows directory truly atomic if Windows locks files. On error, preserve the printed rescue backup and recover deliberately.
- We have not validated institutional records retention or privacy policy; an IT/security team must approve public deployment.
