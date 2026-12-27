"""Consistent SQLite backup; safe to run while the local web server is running."""
from pathlib import Path
from datetime import datetime
import sqlite3
from contextlib import closing
from app.db import DATA
source=DATA/'sci_connect.sqlite3'
if not source.exists():raise SystemExit('Database not created yet')
target=DATA/f'sci_backup_{datetime.now().strftime("%Y%m%d_%H%M%S")}.sqlite3'
with closing(sqlite3.connect(source)) as src,closing(sqlite3.connect(target)) as dst:src.backup(dst)
print(f'Created backup: {target}')
