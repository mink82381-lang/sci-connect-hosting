"""Keep test files independent: undo password changes each one makes to the shared demo accounts."""
import pytest
@pytest.fixture(autouse=True,scope='module')
def _restore_passwords():
 import sys
 if 'app.main' not in sys.modules:yield;return
 from app.db import SessionLocal,User
 from app.main import LOGIN_ATTEMPTS
 with SessionLocal() as s:before={u.id:u.password_hash for u in s.query(User)}
 yield
 LOGIN_ATTEMPTS.clear()
 with SessionLocal() as s:
  for u in s.query(User):
   if u.id in before:u.password_hash=before[u.id]
  s.commit()
