"""V3.6.1 to V4.2 safe copy: source untouched, destination backed up before replacement.

This is not a row merge. Run with both servers stopped.
"""
import argparse,datetime,shutil,sqlite3
from contextlib import closing
from pathlib import Path
from scripts.backup_campus import backup
ROOT=Path(__file__).resolve().parents[1]

def counts(path):
 with closing(sqlite3.connect(path)) as c:
  if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Database integrity check failed')
  names={r[0] for r in c.execute('SELECT name FROM sqlite_master WHERE type="table"')}
  required={'users','activities','event_proposals','approved_events','post_event_reports'}
  if not required.issubset(names):raise ValueError('Not a compatible SCI Connect V3.6 database')
  return {n:c.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0] for n in required}

def main():
 p=argparse.ArgumentParser();p.add_argument('source',help='Extracted SCI Connect V3.6.1 project folder');p.add_argument('--confirm',action='store_true');args=p.parse_args()
 source=Path(args.source).expanduser().resolve();src=source/'data'/'sci_connect.sqlite3';dst=ROOT/'data'/'sci_connect.sqlite3'
 if source==ROOT.resolve() or not src.exists():raise SystemExit('Select a SEPARATE extracted V3.6.1 folder with a real database')
 print('SOURCE:',src,counts(src));print('DESTINATION:',dst,counts(dst) if dst.exists() else 'empty')
 print('Source application and files will NOT be modified.')
 if not args.confirm:
  print('DRY RUN SUCCESS. Confirmed mode replaces the V4.2 database after a verified rescue backup. Both servers must be stopped.');return
 rescue=backup('before_v36_import') if dst.exists() else None
 temp=ROOT/'data'/'sci_connect.incoming_v36.tmp';dst.parent.mkdir(exist_ok=True,parents=True);swapped=False;old=ROOT/'uploads.previous_v36'
 try:
  with closing(sqlite3.connect(f'file:{src.as_posix()}?mode=ro',uri=True)) as c, closing(sqlite3.connect(temp)) as d:c.backup(d)
  counts(temp)
  stage=ROOT/'uploads.incoming_v36'
  if stage.exists():shutil.rmtree(stage)
  if (source/'uploads').exists():shutil.copytree(source/'uploads',stage)
  else:stage.mkdir(parents=True)
  if (ROOT/'uploads').exists():
   if old.exists():shutil.rmtree(old)
   (ROOT/'uploads').rename(old)
  stage.rename(ROOT/'uploads');swapped=True
  if (source/'data'/'.ticket-signing-key').exists():shutil.copy2(source/'data'/'.ticket-signing-key',ROOT/'data'/'.ticket-signing-key')
  temp.replace(dst)
  if old.exists():shutil.rmtree(old)
  print('DATA IMPORT COMPLETE. Source unchanged. Resume V4.2; new tables initialize additively. Rescue backup:',rescue)
 except Exception:
  temp.unlink(missing_ok=True)
  if old.exists():
   if swapped and (ROOT/'uploads').exists():shutil.rmtree(ROOT/'uploads')
   if not (ROOT/'uploads').exists():old.rename(ROOT/'uploads')
  print('Import failed. Manual recovery from rescue backup:',rescue);raise
if __name__=='__main__':main()
