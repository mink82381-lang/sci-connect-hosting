"""Explicit, backed-up V3.1 -> V3.2 local-data import. No changes without --confirm.
Run while V3.2 server is stopped; schema is unchanged between these releases.
"""
import argparse, datetime, shutil, sqlite3, sys
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def count_rows(path, table):
 with closing(sqlite3.connect(path)) as con:
  if con.execute('PRAGMA quick_check').fetchone()[0]!='ok':
   raise RuntimeError(f'Integrity check failed: {path}')
  tables={row[0] for row in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
  if not {'users','activities','clubs'}.issubset(tables):
   raise RuntimeError(f'Expected SCI tables are missing from {path}; found {sorted(tables)}')
  return {table:con.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] for table in ['users','activities','clubs','memberships','attachments','workflow']}

def main():
 parser=argparse.ArgumentParser(description='Import SCI Connect V3 data without changing its source')
 parser.add_argument('previous_folder',help='Extracted SCI_Connect_V3.1 folder')
 parser.add_argument('--confirm',action='store_true',help='Explicit approval to replace V3.2 local demo database after backup')
 args=parser.parse_args()
 src=Path(args.previous_folder).expanduser().resolve(); source_db=src/'data'/'sci_connect.sqlite3'; source_uploads=src/'uploads'
 if not source_db.is_file():raise SystemExit('V3.1 database not found: '+str(source_db))
 dest_db=ROOT/'data'/'sci_connect.sqlite3';dest_uploads=ROOT/'uploads'
 try:src_counts=count_rows(source_db,'users');dst_counts=count_rows(dest_db,'users') if dest_db.exists() else {}
 except Exception as e:raise SystemExit(str(e))
 print('V3.1 source:',source_db,'records:',src_counts)
 print('V3.2 destination:',dest_db,'records:',dst_counts)
 if not args.confirm:
  print('DRY RUN ONLY: No files changed. Rerun with --confirm while the V3.2 server is stopped.')
  return
 if src==ROOT:raise SystemExit('Source and destination must be different folders')
 backup=ROOT/'backups'/('before_v31_import_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S'))
 backup.mkdir(parents=True,exist_ok=False)
 if dest_db.exists():
  with closing(sqlite3.connect(dest_db)) as existing, closing(sqlite3.connect(backup/'sci_connect.sqlite3')) as b:existing.backup(b)
 if dest_uploads.exists():shutil.copytree(dest_uploads,backup/'uploads',dirs_exist_ok=True)
 new_db=dest_db.with_suffix('.sqlite3.importing');new_db.parent.mkdir(exist_ok=True,parents=True)
 try:
  with closing(sqlite3.connect(source_db)) as incoming,closing(sqlite3.connect(new_db)) as output:incoming.backup(output)
  imported=count_rows(new_db,'users')
  # Stage uploads before replacing the existing copy. All existing files were backed up.
  new_uploads=ROOT/'uploads.importing'
  if new_uploads.exists():shutil.rmtree(new_uploads)
  if source_uploads.is_dir():shutil.copytree(source_uploads,new_uploads)
  else:new_uploads.mkdir()
  if dest_uploads.exists():shutil.rmtree(dest_uploads)
  new_uploads.rename(dest_uploads)
  new_db.replace(dest_db)
  print('IMPORTED:',imported,'Original V3.1 data unchanged. Previous V3.1.2 data saved to',backup)
 except Exception:
  new_db.unlink(missing_ok=True)
  print('Import was not completed. Previous V3.1.1 database backup is at',backup)
  raise
if __name__=='__main__':main()
