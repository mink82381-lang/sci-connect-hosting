"""Dry-run-first, backed-up import of populated V3.2 SQLite to V3.6.

This is a database REPLACEMENT after a full backup, not a row merge.
It deliberately does not run on launch; never writes to the source folder.
"""
import argparse
import datetime
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
REQUIRED={'users','activities','clubs','event_proposals','approved_events','post_event_reports'}
TABLES=['users','activities','clubs','memberships','attachments','event_proposals','approved_events','post_event_reports','proposal_attachments']


def stats(path):
 with closing(sqlite3.connect(path)) as db:
  if db.execute('PRAGMA quick_check').fetchone()[0]!='ok':raise ValueError('SQLite integrity check failed: '+str(path))
  tables={x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
  if not REQUIRED.issubset(tables):raise ValueError('Not an SCI Connect V3.2 database: '+str(sorted(REQUIRED-tables)))
  return {t:db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in TABLES if t in tables}


def copydb(source,target):
 target.parent.mkdir(exist_ok=True,parents=True)
 with closing(sqlite3.connect(source)) as src,closing(sqlite3.connect(target)) as dst:src.backup(dst)
 stats(target)


def main():
 parser=argparse.ArgumentParser(description='Safely import an extracted SCI Connect V3.2 project folder into V3.6')
 parser.add_argument('previous_folder',help='Extracted V3.2 folder containing data/sci_connect.sqlite3')
 parser.add_argument('--confirm',action='store_true',help='Backup and replace V3.6 destination, after source verification')
 a=parser.parse_args()
 source=Path(a.previous_folder).expanduser().resolve()
 if source==ROOT.resolve():raise SystemExit('Refusing: choose a separate extracted V3.2 folder.')
 src_db=source/'data'/'sci_connect.sqlite3';dst_db=ROOT/'data'/'sci_connect.sqlite3'
 if not src_db.is_file():raise SystemExit('Source V3.2 database is missing: '+str(src_db))
 try:source_stats=stats(src_db);dst_stats=stats(dst_db) if dst_db.exists() else {}
 except (ValueError,sqlite3.Error) as exc:raise SystemExit('Could not verify data: '+str(exc))
 print('SOURCE V3.2:',src_db,'\nRecord counts:',source_stats)
 print('DESTINATION V3.6:',dst_db,'\nRecord counts:',dst_stats)
 if not a.confirm:
  print('DRY RUN COMPLETE. No files changed. Stop BOTH SCI Connect servers before confirmed import.')
  print('WARNING: Confirmed import REPLACES the destination database after a backup; it does not merge rows.')
  return
 stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
 backup=ROOT/'backups'/('before_v32_import_'+stamp)
 backup.mkdir(parents=True)
 if dst_db.exists():copydb(dst_db,backup/'sci_connect.sqlite3')
 if (ROOT/'uploads').is_dir():shutil.copytree(ROOT/'uploads',backup/'uploads')
 if (ROOT/'data'/'.ticket-signing-key').exists():shutil.copy2(ROOT/'data'/'.ticket-signing-key',backup/'ticket-signing-key')
 incoming=ROOT/'data'/(f'sci_connect.import_{stamp}.sqlite3')
 try:
  copydb(src_db,incoming)
  # Stage copies before committing to the destination. No destructive import of partial uploads.
  stage=ROOT/('uploads.import_'+stamp)
  if (source/'uploads').is_dir():shutil.copytree(source/'uploads',stage)
  else:stage.mkdir()
  old_uploads=ROOT/('uploads.backup_'+stamp)
  if (ROOT/'uploads').exists():(ROOT/'uploads').rename(old_uploads)
  stage.rename(ROOT/'uploads')
  incoming.replace(dst_db)
  if old_uploads.exists():shutil.rmtree(old_uploads)
  print('SUCCESS: Imported V3.2 data. The original source is unchanged.')
  print('V3.6 destination backup:',backup)
  print('Restart V3.6; additive V3.6 tables and non-destructive migration initialize automatically.')
 except Exception as exc:
  incoming.unlink(missing_ok=True)
  print('IMPORT ERROR:',exc)
  print('Inspect backup before any retry:',backup)
  raise

if __name__=='__main__':main()
