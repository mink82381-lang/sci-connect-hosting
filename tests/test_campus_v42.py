"""Real SCI Connect V4.2 operations and security regression tests with temporary demo-only DB."""
import os,tempfile,sys
from pathlib import Path
os.environ.setdefault('SCI_DATA_DIR',tempfile.mkdtemp(prefix='sci_v42_tests_'))
os.environ.setdefault('SCI_UPLOAD_DIR',os.environ['SCI_DATA_DIR']+'/uploads')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from sqlalchemy import select
from app.main import app
from app.seed import main as seed
from app.db import SessionLocal,User,now
from app.proposal_models import PostEventReport
seed()

PASS='SCI-Connect-Demo-2026!'
def user(email,secret=PASS):
 c=TestClient(app);res=c.post('/api/login',json={'email':email,'password':secret})
 assert res.status_code==200,res.text
 return c,{'X-CSRF-Token':res.json()['csrf']}
def action(c,header,path,payload,method='post'):
 return getattr(c,method)(path,json=payload,headers=header)

def proposal(s,sh,title,day='2026-11-01'):
 r=action(s,sh,'/api/proposals',{'title':title,'category':'Academic Workshop','academic_year':'2026/2027',
 'start_at':day+'T09:00','end_at':day+'T16:00','venue':'SCI Demo Hall', 'target_group':'Students',
 'estimated_beneficiaries':30,'estimated_external_fund':50,'estimated_own_fund':100,
 'classification_requested':'KTP','organizer_email':'student@sci.demo','rationale':'Build digital literacy for AIU participants',
 'objectives':'Teach and practice the foundations of computer science','agenda':'Morning workshop followed by peer learning',
 'person_in_charge':'SCI Demo Student','declaration':True})
 assert r.status_code==200,r.text;return r.json()
def submit(s,sh,p):
 r=action(s,sh,f"/api/proposals/{p['id']}/submit",{'version':p['version']});assert r.status_code==200,r.text;return r.json()
def approve(a,ah,p,publish=False):
 r=action(a,ah,f"/api/proposals/{p['id']}/decision",{'version':p['version'],'decision':'approved','classification':'KTP','publish':publish})
 assert r.status_code==200,r.text;return r.json()

def test_01_account_security_preferences_and_sessions():
 c,h=user('member@sci.demo');other,oh=user('member@sci.demo')
 s=c.get('/api/campus/security/sessions');assert s.status_code==200 and len(s.json())>=2
 assert c.get('/api/campus/preferences').json()['language']=='en'
 pref=action(c,h,'/api/campus/preferences',{'language':'ms','reminders':False,'reduced_motion':True},'put')
 assert pref.status_code==200 and pref.json()['language']=='ms'
 assert action(c,h,'/api/campus/preferences',{'language':'xx'},'put').status_code==422
 r=action(c,h,'/api/campus/security/signout-other-sessions',{})
 assert r.status_code==200 and r.json()['revoked']>=1
 assert other.get('/api/me').json()['user'] is None
 assert action(c,h,'/api/campus/security/password',{'current':'wrong','new':'another_strong_123'}).status_code==403
 good=action(c,h,'/api/campus/security/password',{'current':PASS,'new':'Another-SCI-Password-123'})
 assert good.status_code==200,good.text
 assert user('member@sci.demo','Another-SCI-Password-123')[0].get('/api/me').json()['user']

def test_02_adviser_gate_budget_and_ownership():
 s,sh=user('student@sci.demo');a,ah=user('admin@sci.demo')
 lecturer=action(a,ah,'/api/users',{'name':'SCI Lecturer V42','email':'lecturer42@sci.demo','password':PASS,'role':'lecturer'})
 assert lecturer.status_code in (200,409),lecturer.text
 with SessionLocal() as db:lid=db.scalar(select(User).where(User.email=='lecturer42@sci.demo')).id
 l,lh=user('lecturer42@sci.demo')
 p=proposal(s,sh,'V42 Coding Outreach')
 budget=action(s,sh,f"/api/campus/proposals/{p['id']}/budget",{'label':'Refreshments','quantity':15,'unit_cost':'6.30','funding_source':'own'})
 assert budget.status_code==200,budget.text;item=budget.json()
 assert s.get(f"/api/campus/proposals/{p['id']}/budget").json()['total_estimated']==94.5
 unauthorized,_=user('officer@sci.demo')
 assert unauthorized.get(f"/api/campus/proposals/{p['id']}/budget").status_code==403
 assert action(s,sh,f"/api/campus/budget/{item['id']}",{'approved':99},'patch').status_code==403
 assert action(a,ah,f"/api/campus/budget/{item['id']}",{'approved':100,'actual':80},'patch').status_code==200
 policy=action(a,ah,'/api/campus/admin/workflow-policy',{'require_adviser_endorsement':True},'put')
 assert policy.status_code==200,policy.text
 assigned=action(s,sh,f"/api/campus/proposals/{p['id']}/endorsements",{'lecturer_id':lid})
 assert assigned.status_code==200,assigned.text
 p=submit(s,sh,p)
 fail=action(a,ah,f"/api/proposals/{p['id']}/decision",{'version':p['version'],'decision':'approved','classification':'KTP'})
 assert fail.status_code==409,fail.text
 approval=action(l,lh,f"/api/campus/endorsements/{assigned.json()['id']}/decision",{'decision':'endorsed'})
 assert approval.status_code==200,approval.text
 p=approve(a,ah,p)
 assert p['status']=='approved'
 action(a,ah,'/api/campus/admin/workflow-policy',{'require_adviser_endorsement':False},'put')


def test_03_approved_amendments_and_review_history():
 s,sh=user('student@sci.demo');a,ah=user('admin@sci.demo')
 p=submit(s,sh,proposal(s,sh,'SCI Event Amendment Test'))
 p=approve(a,ah,p)
 r=action(s,sh,f"/api/campus/proposals/{p['id']}/amendments",{'changes':{'venue':'New SCI Demonstration Room'},'reason':'Room maintenance requires relocation'})
 assert r.status_code==200,r.text
 pending=action(s,sh,f"/api/campus/proposals/{p['id']}/amendments",{'changes':{'venue':'Another'},'reason':'Please move room again'})
 assert pending.status_code==409
 decided=action(a,ah,f"/api/campus/admin/amendments/{r.json()['id']}/decision",{'decision':'approved','note':'Room change accepted'})
 assert decided.status_code==200,decided.text
 assert s.get(f"/api/proposals/{p['id']}").json()['venue']=='New SCI Demonstration Room'
 assert action(a,ah,f"/api/campus/admin/amendments/{r.json()['id']}/decision",{'decision':'approved'}).status_code==409

def test_04_venue_conflicts_tasks_resources():
 s,sh=user('student@sci.demo');a,ah=user('admin@sci.demo')
 p1=approve(a,ah,submit(s,sh,proposal(s,sh,'V42 Venue Event One','2026-11-02')))
 p2=approve(a,ah,submit(s,sh,proposal(s,sh,'V42 Venue Event Two','2026-11-02')))
 venue=action(a,ah,'/api/campus/admin/venues',{'name':'SCI Verified Demo Venue','capacity':60})
 assert venue.status_code==200,venue.text;vid=venue.json()['id']
 r1=action(s,sh,'/api/campus/requests',{'proposal_id':p1['id'],'venue_id':vid,'quantity':1,'start_at':'2026-11-02T09:00','end_at':'2026-11-02T11:00'})
 r2=action(s,sh,'/api/campus/requests',{'proposal_id':p2['id'],'venue_id':vid,'quantity':1,'start_at':'2026-11-02T10:00','end_at':'2026-11-02T12:00'})
 assert r1.status_code==200 and r2.status_code==200,(r1.text,r2.text)
 assert action(s,sh,f"/api/campus/admin/requests/{r1.json()['id']}/decision",{'decision':'approved'}).status_code==403
 approved=action(a,ah,f"/api/campus/admin/requests/{r1.json()['id']}/decision",{'decision':'approved'})
 assert approved.status_code==200,approved.text
 blocked=action(a,ah,f"/api/campus/admin/requests/{r2.json()['id']}/decision",{'decision':'approved'})
 assert blocked.status_code==409,blocked.text
 tid=action(s,sh,f"/api/campus/events/{p1['event_id']}/tasks",{'title':'Prepare venue and projector'})
 assert tid.status_code==200,tid.text
 assert action(s,sh,f"/api/campus/tasks/{tid.json()['id']}",{'status':'done'},'patch').status_code==200
 assert s.get(f"/api/campus/events/{p1['event_id']}/tasks").json()[0]['status']=='done'

def test_05_passport_volunteering_and_pdf():
 s,sh=user('student@sci.demo');a,ah=user('admin@sci.demo')
 p=approve(a,ah,submit(s,sh,proposal(s,sh,'V42 Verified Outreach','2026-11-01')),publish=True)
 eid=p['event_id']
 hour=action(s,sh,f'/api/campus/events/{eid}/volunteer-hours',{'minutes':135,'note':'Managed registration and room setup'})
 assert hour.status_code==200,hour.text
 before=a.post(f"/api/campus/admin/volunteer-hours/{hour.json()['id']}/verify",json={'decision':'verified'},headers=ah)
 assert before.status_code==409,before.text
 report=action(s,sh,f'/api/events/{eid}/post-event-report',{'actual_start':'2026-11-01T09:00','actual_end':'2026-11-01T16:00',
 'actual_venue':'SCI Demo Hall','beneficiaries':30,'external_fund':40,'own_fund':50,'outcome':'Completed the event and recorded evidence',
 'confirmed_held':True,'evidence_url':'https://example.edu/evidence.pdf'},'put')
 assert report.status_code==200,report.text
 r=action(s,sh,f"/api/post-event-reports/{report.json()['id']}/submit",{'version':report.json()['version']})
 assert r.status_code==200,r.text
 v=action(a,ah,f"/api/post-event-reports/{report.json()['id']}/verify",{'version':r.json()['version'],'decision':'verified'})
 assert v.status_code==200,v.text
 verified=action(a,ah,f"/api/campus/admin/volunteer-hours/{hour.json()['id']}/verify",{'decision':'verified'})
 assert verified.status_code==200,verified.text
 pdf=s.get('/api/campus/passport.pdf')
 assert pdf.status_code==200 and pdf.content[:4]==b'%PDF'
 assert s.get('/api/campus/passport').json()['volunteer_minutes']>=135
 assert s.get(f'/api/campus/events/{eid}/calendar.ics').status_code==200
 assert TestClient(app).get(f'/api/campus/events/{eid}/calendar.ics').status_code==401

def test_06_source_grounded_insights_and_integrations():
 s,sh=user('student@sci.demo');a,ah=user('admin@sci.demo')
 p=proposal(s,sh,'V42 Insights Event','2026-11-03')
 report=s.get(f"/api/campus/insights/{p['id']}")
 assert report.status_code==200 and report.json()['mode']=='deterministic'
 assert 'rules' in report.json()
 assert s.get('/api/campus/analytics').status_code==403
 analytics=a.get('/api/campus/analytics');assert analytics.status_code==200
 connectors=a.get('/api/campus/admin/integrations').json()
 assert all(v['status']=='not_connected' for v in connectors)
 assert s.get('/api/campus/admin/integrations').status_code==403
 assert TestClient(app).get('/manifest.webmanifest').status_code==200
 assert TestClient(app).get('/sw.js').status_code==200
 assert TestClient(app).get('/offline.html').status_code==200
