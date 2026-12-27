"""SCI Connect data safety: consistent online SQLite backup plus local attachments.

Run with application stopped before packaging/restoring. Does not upload or email data.
"""
import argparse,datetime,hashlib,json,shutil,sqlite3
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data';SOURCE=DATA/'sci_connect.sqlite3'

def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def backup(label='manual'):
 if not SOURCE.exists():raise SystemExit('No database exists to back up. Launch SCI Connect once first.')
 stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
 target=ROOT/'backups'/f'{label}_{stamp}';target.mkdir(parents=True)
 src=sqlite3.connect(f'file:{SOURCE.as_posix()}?mode=ro',uri=True)
 try:
  dst=sqlite3.connect(str(target/'sci_connect.sqlite3'))
  try:src.backup(dst)
  finally:dst.close()
 finally:src.close()
 db=sqlite3.connect(target/'sci_connect.sqlite3')
 try:
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Backup integrity check failed')
  tables=[r[0] for r in db.execute('SELECT name FROM sqlite_master WHERE type="table"')]
  counts={t:db.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in ('users','activities','event_proposals','approved_events','event_registrations','campus_budget_items') if t in tables}
 finally:db.close()
 if (ROOT/'uploads').exists():shutil.copytree(ROOT/'uploads',target/'uploads',dirs_exist_ok=True)
 if (DATA/'.ticket-signing-key').exists():shutil.copy2(DATA/'.ticket-signing-key',target/'ticket-signing-key')
 files={str(p.relative_to(target)):digest(p) for p in target.rglob('*') if p.is_file() and p.name!='manifest.json'}
 (target/'manifest.json').write_text(json.dumps({'version':'4.4','created_at':datetime.datetime.now().astimezone().isoformat(),'counts':counts,'files_sha256':files,
 'warning':'Contains private university data, sessions and QR signing keys. Store securely; do not share publicly.'},indent=2),encoding='utf-8')
 print('Verified SCI backup:',target,'\nRecord counts:',counts,'\nFile count:',len(files))
 return target

def inspect(folder):
 folder=Path(folder).resolve();manifest=folder/'manifest.json'
 if not manifest.exists():raise ValueError('Missing verified backup manifest')
 info=json.loads(manifest.read_text(encoding='utf-8'))
 for name,expected in info['files_sha256'].items():
  path=(folder/name).resolve()
  if not path.is_relative_to(folder) or not path.exists() or digest(path)!=expected:raise ValueError('Backup integrity mismatch: '+name)
 return info

def restore(folder,confirm=False):
 folder=Path(folder).resolve();info=inspect(folder)
 print('Verified backup has:',info.get('counts',{}))
 print('Restore target:',SOURCE)
 if not confirm:
  print('DRY RUN ONLY. No files changed. Stop SCI Connect before running --confirm.');return
 rescue=backup('before_restore') if SOURCE.exists() else None
 tmp=DATA/'sci_connect.restore.tmp';swapped=False
 try:
  shutil.copy2(folder/'sci_connect.sqlite3',tmp)
  with closing(sqlite3.connect(tmp)) as db:
   if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Restored database invalid')
  incoming=ROOT/'uploads.incoming_restore'
  if incoming.exists():shutil.rmtree(incoming)
  shutil.copytree(folder/'uploads',incoming) if (folder/'uploads').exists() else incoming.mkdir()
  # Commit DB last after staging other files. Uploads are rolled back if the DB swap fails.
  live=ROOT/'uploads';previous=ROOT/'uploads.prev_restore'
  if live.exists():
   if previous.exists():shutil.rmtree(previous)
   live.rename(previous)
  incoming.rename(live);swapped=True
  if (folder/'ticket-signing-key').exists():shutil.copy2(folder/'ticket-signing-key',DATA/'.ticket-signing-key')
  tmp.replace(SOURCE)
  if (ROOT/'uploads.prev_restore').exists():shutil.rmtree(ROOT/'uploads.prev_restore')
  print('RESTORED. Rescue backup:',rescue)
 except Exception:
  tmp.unlink(missing_ok=True)
  live=ROOT/'uploads';previous=ROOT/'uploads.prev_restore'
  if previous.exists():
   if swapped and live.exists():shutil.rmtree(live)
   if not live.exists():previous.rename(live)
  print('Restore interrupted: review rescue backup',rescue)
  raise

if __name__=='__main__':
 parser=argparse.ArgumentParser(description='SCI Connect local verified backup/restore')
 parser.add_argument('--restore',help='Path to an existing SCI Connect verified backup folder')
 parser.add_argument('--confirm',action='store_true',help='Actually restore an inspected backup; omitted means dry run')
 args=parser.parse_args()
 if args.restore:restore(args.restore,args.confirm)
 else:backup()
