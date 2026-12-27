"""V4.4 regressions: every fault found in the V4.3 review stays fixed."""
import os,sys,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.environ.setdefault('SCI_DATA_DIR',tempfile.mkdtemp(prefix='sci_v44_'))
os.environ.setdefault('SCI_UPLOAD_DIR',os.environ['SCI_DATA_DIR']+'/uploads')
sys.path.insert(0,str(ROOT))
import pytest
from fastapi.testclient import TestClient
from app.main import app,pwd_hash
from app.db import SessionLocal,User,DATA
from app.seed import main as seed
seed()
PW='Regression-2026!'

def login(name,role):
 """A fresh account per role, so other test files cannot interfere."""
 email=f'{name}@v44.test'
 with SessionLocal() as s:
  if not s.query(User).filter_by(email=email).first():
   s.add(User(name=name,email=email,role=role,password_hash=pwd_hash(PW)));s.commit()
 c=TestClient(app,raise_server_exceptions=False);r=c.post('/api/login',json={'email':email,'password':PW})
 assert r.status_code==200,r.text
 c.headers['x-csrf-token']=r.json()['csrf'];c.uid=r.json()['user']['id'];return c
@pytest.fixture(scope='module')
def who():
 return {n:login('v44'+n,r) for n,r in dict(admin='admin',reviewer='reviewer',student='student',guest='student',lecturer='lecturer').items()}
def ok(r,code=200):
 assert r.status_code==code,(r.status_code,r.text);return r.json()
def propose(c,title,start='2030-03-01T10:00',end='2030-03-01T12:00'):
 p=ok(c.post('/api/proposals',json=dict(title=title,category='Workshop',start_at=start,end_at=end,venue='Lab',rationale='r'*50,objectives='o'*50,agenda='a'*50,organizer_email='a@b.co',declaration=True)))
 return p['id']
def version(c,pid):return ok(c.get(f'/api/proposals/{pid}'))['version']
def submit(c,pid):return c.post(f'/api/proposals/{pid}/submit',json={'version':version(c,pid)})
def decide(c,pid,decision='approved',**k):return c.post(f'/api/proposals/{pid}/decision',json=dict(version=version(c,pid),decision=decision,classification='USR',publish=True,**k))
def event(w,title,capacity=0,**k):
 pid=propose(w['student'],title,**k);ok(submit(w['student'],pid));eid=ok(decide(w['admin'],pid))['event_id']
 ok(w['admin'].patch(f'/api/ecosystem/engagement/{eid}',json={'registration_open':True,'capacity':capacity,'certificates_enabled':True}))
 return pid,eid
def booking(w,pid,venue):
 r=ok(w['student'].post('/api/campus/requests',json={'proposal_id':pid,'venue_id':venue}))
 return w['admin'].post(f"/api/campus/admin/requests/{r['id']}/decision",json={'decision':'approved'}),r['id']

def test_no_self_review(who):
 a=ok(who['reviewer'].post('/api/activities',json={'title':'Own','activity_type':'Research Activity','start_date':'2026-05-01','in_charge':'me','submit':True}))
 body={'decision':'approved','classification':'USR'}
 ok(who['reviewer'].post(f"/api/activities/{a['id']}/review",json=body),403)
 ok(who['admin'].post(f"/api/activities/{a['id']}/review",json=body))

def test_demo_mode_controls_checkin(who):
 _,eid=event(who,'Checkin window');t=ok(who['guest'].post(f'/api/ecosystem/events/{eid}/register',json={}))
 assert ok(who['admin'].put('/api/settings',json={'demo_mode':False}))['demo_mode']=='false'
 ok(who['admin'].post('/api/ecosystem/check-in',json={'ticket_code':t['ticket_code']}),409)
 ok(who['admin'].put('/api/settings',json={'demo_mode':True}))
 # Volunteer hours need a real check-in first
 ok(who['guest'].post(f'/api/campus/events/{eid}/volunteer-hours',json={'minutes':30}),403)
 ok(who['admin'].post('/api/ecosystem/check-in',json={'ticket_code':t['ticket_code']}))
 ok(who['guest'].post(f'/api/campus/events/{eid}/volunteer-hours',json={'minutes':30}))
 ok(who['guest'].post(f"/api/ecosystem/tickets/{t['id']}/cancel",json={}),409)

def test_cancel_registration_frees_one_seat(who):
 _,eid=event(who,'One seat',capacity=1)
 reg=lambda n:who[n].post(f'/api/ecosystem/events/{eid}/register',json={})
 t=ok(reg('guest'));ok(reg('lecturer'),409)
 cancel=lambda n:who[n].post(f"/api/ecosystem/tickets/{t['id']}/cancel",json={})
 ok(cancel('lecturer'),404);ok(cancel('guest'));ok(cancel('guest'),409)
 ok(who['admin'].post('/api/ecosystem/check-in',json={'ticket_code':t['ticket_code']}),409)
 l=ok(reg('lecturer'));ok(reg('guest'),409)
 ok(who['lecturer'].post(f"/api/ecosystem/tickets/{l['id']}/cancel",json={}))
 assert ok(reg('guest'))['status']=='registered'

def test_cancelled_event_frees_room_and_tells_people(who):
 v=ok(who['admin'].post('/api/campus/admin/venues',json={'name':'V44 Hall','capacity':9}))['id']
 pid,eid=event(who,'Doomed');t=ok(who['guest'].post(f'/api/ecosystem/events/{eid}/register',json={}))
 ok(booking(who,pid,v)[0])
 other,_=event(who,'Replacement');r,rid=booking(who,other,v);assert r.status_code==409
 ok(who['admin'].post(f'/api/events/{eid}/status',json={'status':'cancelled','reason':'speaker is ill'}))
 ok(who['admin'].post(f'/api/campus/admin/requests/{rid}/decision',json={'decision':'approved'}))
 assert any(n['title']=='Event cancelled' for n in ok(who['guest'].get('/api/notifications')))
 # A ticket holder can still open the ticket page
 assert ok(who['guest'].get(f'/api/ecosystem/engagement/{eid}'))['registration_open'] is False
 ok(who['guest'].get(f"/api/ecosystem/tickets/{t['id']}"))
 ok(TestClient(app).get(f'/api/ecosystem/engagement/{eid}'),404)

def test_moved_event_moves_booking(who):
 v=ok(who['admin'].post('/api/campus/admin/venues',json={'name':'V44 Room','capacity':9}))['id']
 pid,_=event(who,'Moving');r,rid=booking(who,pid,v);ok(r)
 ask=lambda ch:who['student'].post(f'/api/campus/proposals/{pid}/amendments',json={'changes':ch,'reason':'the speaker moved the date'})
 ok(ask({'start_at':'2030-04-01T10:00'}),422)
 a=ok(ask({'start_at':'2030-04-01T10:00','end_at':'2030-04-01T13:00'}))
 ok(who['admin'].post(f"/api/campus/admin/amendments/{a['id']}/decision",json={'decision':'approved'}))
 b=next(x for x in ok(who['student'].get('/api/campus/requests')) if x['id']==rid)
 assert (b['start_at'],b['end_at'],b['status'])==('2030-04-01T10:00','2030-04-01T13:00','pending')

def test_endorsement_cycle(who):
 S,L,A=who['student'],who['lecturer'],who['admin']
 ok(A.put('/api/campus/admin/workflow-policy',json={'require_adviser_endorsement':True}))
 try:
  pid=propose(S,'Needs adviser');ok(L.get(f'/api/proposals/{pid}'),403)
  e=ok(S.post(f'/api/campus/proposals/{pid}/endorsements',json={'lecturer_id':L.uid}))['id'];ok(submit(S,pid))
  ok(L.get(f'/api/proposals/{pid}'));ok(L.patch(f'/api/proposals/{pid}',json={'version':version(L,pid),'title':'x'}),403)
  say=lambda d,c='':L.post(f'/api/campus/endorsements/{e}/decision',json={'decision':d,'comment':c})
  ok(say('changes_requested','please fix the agenda'))
  assert ok(S.get(f'/api/proposals/{pid}'))['status']=='changes_requested'
  ok(submit(S,pid));ok(decide(A,pid),409);ok(say('endorsed'))
  # Rewriting after endorsement needs a new endorsement
  ok(decide(A,pid,'changes_requested',comment='tweak it'))
  ok(S.patch(f'/api/proposals/{pid}',json={'version':version(S,pid),'title':'Something else'}));ok(submit(S,pid))
  ok(decide(A,pid),409);ok(say('endorsed'));ok(decide(A,pid))
 finally:ok(A.put('/api/campus/admin/workflow-policy',json={'require_adviser_endorsement':False}))

def test_past_events_leave_upcoming(who):
 event(who,'Long gone',start='2025-01-01T10:00',end='2025-01-01T12:00');event(who,'Still coming')
 titles=[x['title'] for x in ok(who['guest'].get('/api/public/upcoming'))]
 assert 'Still coming' in titles and 'Long gone' not in titles

def test_bad_input_is_explained(who):
 A=who['admin'];clubs=ok(A.get('/api/clubs'))
 ok(A.put(f"/api/clubs/{clubs[0]['id']}",json={'name':clubs[1]['name']}),409)
 ok(A.post(f"/api/clubs/{clubs[0]['id']}/members",json={'user_id':'abc'}),422)
 ok(A.post('/api/activities',json={'title':'x','club_id':'zz','activity_type':'3ZERO Club Activity'}),422)
 ok(submit(who['student'],propose(who['student'],'tz','2030-03-01T10:00','2030-03-01T12:00+08:00')))

def test_csp_safe_front_end(who):
 page=who['guest'].get('/');assert '<script>' not in page.text and "'unsafe-inline'" not in page.headers['content-security-policy']
 for f in (ROOT/'static').glob('*.js'):
  if f.name!='csp-styles.js':assert ' style="' not in f.read_text(encoding='utf-8'),f.name

def test_restore_and_import_release_files_first(tmp_path,monkeypatch):
 """Windows refuses to replace an open file, so no SQLite handle may still be open at the swap."""
 import sqlite3
 from scripts import backup_campus as b,migrate_v36_data as m
 opened=[]
 class Tracked(sqlite3.Connection):
  def __init__(self,*a,**k):super().__init__(*a,**k);self.live=True;opened.append(self)
  def close(self):self.live=False;super().close()
 real=sqlite3.connect;fail=[False]
 monkeypatch.setattr(sqlite3,'connect',lambda *a,**k:real(*a,**{**k,'factory':Tracked}))
 swap=Path.replace
 def strict(self,target):
  if fail[0] or any(c.live for c in opened):raise PermissionError('file in use')
  return swap(self,target)
 monkeypatch.setattr(Path,'replace',strict)
 for n in('new','old'):
  (tmp_path/n/'data').mkdir(parents=True);(tmp_path/n/'uploads').mkdir();(tmp_path/n/'uploads'/(n+'.pdf')).write_text(n)
  src=real(DATA/'sci_connect.sqlite3');dst=real(tmp_path/n/'data/sci_connect.sqlite3');src.backup(dst);dst.close();src.close()
 new=tmp_path/'new'
 for mod in(b,m):monkeypatch.setattr(mod,'ROOT',new)
 monkeypatch.setattr(b,'DATA',new/'data');monkeypatch.setattr(b,'SOURCE',new/'data/sci_connect.sqlite3')
 names=lambda:sorted(x.name for x in (new/'uploads').iterdir())
 saved=b.backup();b.restore(saved,True);assert names()==['new.pdf']
 monkeypatch.setattr(sys,'argv',['x',str(tmp_path/'old'),'--confirm'])
 fail[0]=True
 with pytest.raises(PermissionError):m.main()
 assert names()==['new.pdf']          # failed import leaves uploads as they were
 fail[0]=False;m.main();assert names()==['old.pdf']
 fail[0]=True
 with pytest.raises(PermissionError):b.restore(saved,True)
 assert names()==['old.pdf']
