"""V3.3–V3.6 API acceptance: calendar, secure signed QR,
attendance, content publishing, reporting and safe role boundaries."""
import os, tempfile, sys, io
from pathlib import Path
os.environ.setdefault('SCI_DATA_DIR',tempfile.mkdtemp(prefix='sci_ecosystem_test_'))
os.environ.setdefault('SCI_UPLOAD_DIR',os.environ['SCI_DATA_DIR']+'/uploads')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from app.main import app
from app.seed import main as seed
from app.db import SessionLocal
from app.proposal_models import EventProposal, ApprovedEvent
seed()

PASSWORD='SCI-Connect-Demo-2026!'
def signin(email):
 c=TestClient(app);r=c.post('/api/login',json={'email':email,'password':PASSWORD});assert r.status_code==200,r.text
 return c,{'X-CSRF-Token':r.json()['csrf']}
def write(c,path,payload,headers,method='post'):
 return getattr(c,method)(path,json=payload,headers=headers)
def event_fixture(name,day='2027-08-12'):
 stu,sh=signin('student@sci.demo');adm,ah=signin('admin@sci.demo');other,oh=signin('member@sci.demo')
 d={'title':name,'category':'Academic Workshop','start_at':day+'T08:00','end_at':day+'T14:00',
 'venue':'SCI Seminar Room A','organizer_email':'student@sci.demo','rationale':'Digital inclusion and computational literacy workshop for local students.',
 'objectives':'Introduce participants to practical digital tools and independent problem solving.',
 'agenda':'Welcome, interactive coding practice, group presentations, closing reflections.',
 'declaration':True}
 p=write(stu,'/api/proposals',d,sh);assert p.status_code==200,p.text;p=p.json()
 p=write(stu,f'/api/proposals/{p["id"]}/submit',{'version':p['version']},sh).json()
 approved=write(adm,f'/api/proposals/{p["id"]}/decision',{'version':p['version'],'decision':'approved','publish':True,'classification':'KTP'},ah)
 assert approved.status_code==200,approved.text;p=approved.json()
 return stu,sh,adm,ah,other,oh,p

def test_ecosystem_calendar_conflict_templates_and_readiness():
 stu,sh,admin,ah,other,oh,p=event_fixture('Digital Skills Fair Calendar')
 cal=TestClient(app).get('/api/ecosystem/calendar?view=month&anchor=2027-08-12').json()
 assert any(e['title']=='Digital Skills Fair Calendar' for e in cal['events'])
 assert stu.get('/api/ecosystem/calendar?include_private=true').status_code==403
 conflict=stu.get('/api/ecosystem/conflicts?start_at=2027-08-12T09:00&end_at=2027-08-12T10:00&venue=SCI%20Seminar%20Room%20A').json()
 assert conflict['status']=='advisory_only' and conflict['conflicts']
 assert stu.post('/api/ecosystem/templates',json={'name':'Illegal'},headers=sh).status_code==403
 t=write(admin,'/api/ecosystem/templates',{'name':'Research colloquium','category':'Research Activity','fields':{'objectives':'Learn from research presentations'}},ah)
 assert t.status_code==200,t.text
 assert any(q['name']=='Research colloquium' for q in stu.get('/api/ecosystem/templates').json())
 r=stu.get(f'/api/ecosystem/readiness/{p["id"]}')
 assert r.status_code==200 and 'score' in r.json() and r.json()['source'].startswith('rule-based')
 assert other.get(f'/api/ecosystem/readiness/{p["id"]}').status_code==403

def test_ecosystem_registration_qr_checkin_feedback_and_pdf():
 stu,sh,admin,ah,attendee,atthead,p=event_fixture('SCI QR Workshop')
 eid=p['event_id']
 assert attendee.post(f'/api/ecosystem/events/{eid}/register',headers=atthead,json={}).status_code==409
 cfg=write(admin,f'/api/ecosystem/engagement/{eid}',{'registration_open':True,'capacity':1,'certificates_enabled':True,'feedback_open':True},ah,'patch')
 assert cfg.status_code==200,cfg.text
 r=write(attendee,f'/api/ecosystem/events/{eid}/register',{},atthead)
 assert r.status_code==200,r.text;ticket=r.json();rid=ticket['id'];code=ticket['ticket_code']
 assert code.startswith('SCI-') and len(code)>=38
 repeat=write(attendee,f'/api/ecosystem/events/{eid}/register',{},atthead)
 assert repeat.json()['id']==rid
 assert stu.get('/api/ecosystem/tickets/'+str(rid)).status_code==404
 qr=attendee.get(ticket['qr_url']);assert qr.status_code==200 and b'<svg' in qr.content
 assert attendee.get(ticket['certificate_url']).status_code==409
 assert write(attendee,'/api/ecosystem/check-in',{'ticket_code':code},atthead).status_code==403
 wrong=write(admin,'/api/ecosystem/check-in',{'ticket_code':code[:-1]+('1' if code.endswith('0') else '0')},ah)
 assert wrong.status_code==404
 checked=write(admin,'/api/ecosystem/check-in',{'ticket_code':code},ah)
 assert checked.status_code==200,checked.text
 assert checked.json()['status']=='checked_in'
 assert write(admin,'/api/ecosystem/check-in',{'ticket_code':code},ah).json()['status']=='already_checked_in'
 feedback=write(attendee,f'/api/ecosystem/tickets/{rid}/feedback',{'rating':5,'comment':'Very helpful session'},atthead)
 assert feedback.status_code==200,feedback.text
 assert write(attendee,f'/api/ecosystem/tickets/{rid}/feedback',{'rating':4},atthead).status_code==409
 summary=admin.get(f'/api/ecosystem/events/{eid}/feedback-summary').json()
 assert summary['count']==1 and summary['average_rating']==5
 assert attendee.get(ticket['certificate_url']).status_code==409
 with SessionLocal() as session:
  ev=session.get(ApprovedEvent,eid);ev.status='completed_verified';session.commit()
 pdf=attendee.get(ticket['certificate_url']);assert pdf.status_code==200,pdf.text[:300] if pdf.status_code!=200 else ''
 assert pdf.content.startswith(b'%PDF')
 assert 'Participation' in pdf.headers['content-disposition']

def test_ecosystem_content_studio_media_and_role_security():
 admin,ah=signin('admin@sci.demo');student,sh=signin('student@sci.demo');anon=TestClient(app)
 assert student.get('/api/ecosystem/content').status_code==403
 assert anon.get('/api/ecosystem/content/public').status_code==200
 val=write(admin,'/api/ecosystem/content/hero_title',{'value':'Computing for people. Innovation for all.','version':0,'publish':False},ah,'put')
 assert val.status_code==200,val.text
 assert anon.get('/api/ecosystem/content/public').json()['hero_title']!='Computing for people. Innovation for all.'
 val=write(admin,'/api/ecosystem/content/hero_title',{'value':'Computing for people. Innovation for all.','version':val.json()['version'],'publish':True},ah,'put')
 assert val.status_code==200,val.text
 assert anon.get('/api/ecosystem/content/public').json()['hero_title']=='Computing for people. Innovation for all.'
 assert write(student,'/api/ecosystem/content/hero_title',{'value':'hack'},sh,'put').status_code==403
 from PIL import Image
 b=io.BytesIO();Image.new('RGB',(160,100),(33,130,59)).save(b,format='PNG')
 uploaded=admin.post('/api/ecosystem/media',headers=ah,files={'file':('sci.png',b.getvalue(),'image/png')})
 assert uploaded.status_code==200,uploaded.text;mid=uploaded.json()['id']
 assert anon.get(f'/api/ecosystem/media/{mid}').status_code==404
 edit=write(admin,f'/api/ecosystem/media/{mid}',{'published':True,'alt':'SCI green background'},ah,'patch')
 assert edit.status_code==200
 assert anon.get(f'/api/ecosystem/media/{mid}').status_code==200
 assert write(admin,'/api/ecosystem/content/hero_media_id',{'value':str(mid),'publish':True},ah,'put').status_code==200

def test_ecosystem_admin_analytics_and_reminders_not_public():
 stu,sh=signin('student@sci.demo');adm,ah=signin('admin@sci.demo')
 assert stu.get('/api/ecosystem/analytics').status_code==403
 r=adm.get('/api/ecosystem/analytics')
 assert r.status_code==200,r.text
 data=r.json();assert 'verified_completed' in data['totals'] and data['source_links']['proposals']=='/admin/proposals'
 assert stu.post('/api/ecosystem/reminders/run',headers=sh,json={}).status_code==403
 result=adm.post('/api/ecosystem/reminders/run',headers=ah,json={})
 assert result.status_code==200 and result.json()['delivery']=='in-app only'
