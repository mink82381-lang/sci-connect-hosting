"""V3.2 end-to-end API tests (role rules, proposal revisions, verified export and files)."""
import io,os,tempfile,csv,sys
from pathlib import Path
os.environ.setdefault('SCI_DATA_DIR',tempfile.mkdtemp(prefix='sci_v32_test_'))
os.environ.setdefault('SCI_UPLOAD_DIR',os.environ['SCI_DATA_DIR']+'/uploads')
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
from app.main import app,USR_COLS,CLUB_COLS
from app.seed import main as seed
from app.proposal_api import SOURCE_2025,SOURCE_2026
seed()

def session(email):
 c=TestClient(app);r=c.post('/api/login',json={'email':email,'password':'SCI-Connect-Demo-2026!'})
 assert r.status_code==200,r.text
 return c,{'X-CSRF-Token':r.json()['csrf']}

def send(c,url,payload,headers,method='post'):
 return getattr(c,method)(url,json=payload,headers=headers)

def test_v32_proposal_submission_revision_approval_and_verified_report():
 s,sh=session('student@sci.demo');a,ah=session('admin@sci.demo')
 created=send(s,'/api/proposals',{'title':'Community Coding Camp','category':'Academic Workshop','academic_year':'2026/2027',
 'start_at':'2026-11-15T09:00','end_at':'2026-11-15T16:00','venue':'SCI Lab 2','target_group':'Community',
 'estimated_beneficiaries':40,'estimated_external_fund':140.5,'estimated_own_fund':170.75,'classification_requested':'KTP',
 'organizer_email':'student@sci.demo','rationale':'Teach the foundations of programming','objectives':'Improve digital literacy',
 'agenda':'Morning Python and afternoon activities','person_in_charge':'SCI Student','declaration':True},sh)
 assert created.status_code==200,created.text;p=created.json();pid=p['id'];assert p['ref'].startswith('SCI-PR-') and p['status']=='draft'
 assert TestClient(app).get(f'/api/proposals/{pid}').status_code==401
 user2,u2h=session('member@sci.demo');assert user2.get(f'/api/proposals/{pid}').status_code==403
 assert send(s,f'/api/proposals/{pid}/submit',{'version':p['version']+1},sh).status_code==409
 p=send(s,f'/api/proposals/{pid}/submit',{'version':p['version']},sh).json();assert p['status']=='submitted'
 assert a.get('/api/reviews/inbox').status_code==200
 assert send(s,f'/api/proposals/{pid}/decision',{'version':p['version'],'decision':'approved'},sh).status_code==403
 rev=send(a,f'/api/proposals/{pid}/decision',{'version':p['version'],'decision':'changes_requested','comment':'Please supply your revised agenda'},ah)
 assert rev.status_code==200,rev.text;p=rev.json();assert p['status']=='changes_requested'
 edited=send(s,f'/api/proposals/{pid}',{'version':p['version'],'agenda':'Revised lesson plan with 2 practice projects'},sh,'patch')
 assert edited.status_code==200,edited.text;p=edited.json()
 p=send(s,f'/api/proposals/{pid}/submit',{'version':p['version']},sh).json();assert p['status']=='resubmitted'
 approved=send(a,f'/api/proposals/{pid}/decision',{'version':p['version'],'decision':'approved','classification':'KTP','publish':True},ah)
 assert approved.status_code==200,approved.text;p=approved.json();assert p['status']=='approved' and p['event_status']=='approved_upcoming'
 eid=p['event_id']
 assert send(a,f'/api/proposals/{pid}/decision',{'version':p['version'],'decision':'approved'},ah).status_code==409
 # This event's date has passed: its page stays public, but it is no longer listed as upcoming.
 assert TestClient(app).get(f'/api/public/upcoming/{eid}').json()['title']=='Community Coding Camp'
 assert not any(x['title']=='Community Coding Camp' for x in TestClient(app).get('/api/public/upcoming').json())
 assert TestClient(app).get(f'/api/public/upcoming/{eid}').json()['title']=='Community Coding Camp'
 before=a.get('/api/exports/v32/preview?template=source_2026').json()
 assert before['columns']==SOURCE_2026 and before['count']>=0
 assert 'Community Coding Camp' not in [row[1] for row in before['rows']]
 assert a.get('/api/reports').status_code==200
 rpt=send(s,f'/api/events/{eid}/post-event-report',{'actual_start':'2026-11-15T09:00','actual_end':'2026-11-15T16:00',
 'actual_venue':'SCI Lab 2','beneficiaries':36,'external_fund':120,'own_fund':160,
 'outcome':'36 attendees practised coding skills','confirmed_held':True,'evidence_url':'https://example.edu/evidence.pdf'},sh,'put')
 assert rpt.status_code==200,rpt.text;rid=rpt.json()['id']
 submitted=send(s,f'/api/post-event-reports/{rid}/submit',{'version':rpt.json()['version']},sh)
 assert submitted.status_code==200,submitted.text
 assert s.get('/api/events/'+str(eid)).json()['report']['status']=='submitted'
 verified=send(a,f'/api/post-event-reports/{rid}/verify',{'version':submitted.json()['version'],'decision':'verified'},ah)
 assert verified.status_code==200,verified.text;v=verified.json();assert v['activity_id'] is not None
 assert send(a,f'/api/post-event-reports/{rid}/verify',{'version':submitted.json()['version'],'decision':'verified'},ah).status_code==409
 after=a.get('/api/exports/v32/preview?template=source_2026').json()
 assert len(after['columns'])==18 and v['activity_id'] in after['source_ids']
 row=after['rows'][after['source_ids'].index(v['activity_id'])];assert row[10]==36 and row[11]=='No'
 for template,cols in [('source_2026',SOURCE_2026),('source_2025',SOURCE_2025),('legacy_usr',USR_COLS),('club',CLUB_COLS)]:
  preview=a.get('/api/exports/v32/preview?template='+template).json();assert preview['columns']==cols
  csvr=a.get('/api/exports/v32/download?fmt=csv&template='+template)
  assert csvr.status_code==200 and list(csv.reader(io.StringIO(csvr.content.decode('utf-8-sig'))))[0]==cols
  xl=a.get('/api/exports/v32/download?fmt=xlsx&template='+template)
  assert xl.status_code==200 and xl.content[:2]==b'PK'

def test_v32_lecturer_self_approval_files_and_curated_faq():
 admin,h=session('admin@sci.demo')
 c=send(admin,'/api/users',{'name':'SCI Demo Lecturer','email':'lecturer@sci.demo','password':'SCI-Connect-Demo-2026!','role':'lecturer'},h)
 assert c.status_code in (200,409),c.text
 lc,lh=session('lecturer@sci.demo')
 p=send(lc,'/api/proposals',{'title':'Faculty Research Colloquium','category':'Research Activity'},lh)
 assert p.status_code==200,p.text
 pid=p.json()['id'];assert p.json()['is_3zero']==False
 assert send(lc,f'/api/proposals/{pid}/decision',{'decision':'approved','version':1},lh).status_code==403
 assert lc.get('/api/admin/faq-articles').status_code==403
 created=send(admin,'/api/admin/faq-articles',{'question':'Can lecturers submit proposals?','answer':'Yes. Authorized lecturer accounts can use New Proposal.','route':'/portal/proposals/new'},h)
 assert created.status_code==200,created.text
 found=TestClient(app).get('/api/public/faq-articles').json();assert any('lecturers' in x['question'] for x in found)
 pdf=b'%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF'
 upload=lc.post(f'/api/proposals/{pid}/files',data={'kind':'proposal'},files={'file':('proposal.pdf',pdf,'application/pdf')},headers=lh)
 assert upload.status_code==200,upload.text
 assert lc.get(upload.json()['href']).status_code==200
 outsider,oh=session('student@sci.demo');assert outsider.get(upload.json()['href']).status_code==403

def test_v32_unauthorized_3zero_and_login_protection():
 student,sh=session('student@sci.demo');admin,ah=session('admin@sci.demo')
 clubs=admin.get('/api/clubs').json()
 assert clubs
 no=send(student,'/api/proposals',{'title':'Unauthorized 3ZERO','is_3zero':True,'club_id':clubs[0]['id']},sh)
 assert no.status_code==403
 assert student.post('/api/proposals',json={'title':'No CSRF'}).status_code==403
 assert student.get('/api/reviews/inbox').status_code==403
 assert student.get('/api/exports/v32/preview').status_code==403

def test_v32_invalid_budget_and_future_completion_are_rejected():
 student,sh=session('student@sci.demo')
 bad=send(student,'/api/proposals',{'title':'Bad Budget','budget_items':[{'category':'Equipment','quantity':'invalid','unit_price':'50'}]},sh)
 assert bad.status_code==422,bad.text
 p=send(student,'/api/proposals',{'title':'Future Software Workshop','category':'Research Activity',
  'start_at':'2027-01-15T09:00','end_at':'2027-01-15T16:00','venue':'SCI Campus',
  'organizer_email':'student@sci.demo','rationale':'Learning','objectives':'Research',
  'agenda':'Hands-on tutorials','declaration':True},sh).json()
 p=send(student,f"/api/proposals/{p['id']}/submit",{'version':p['version']},sh).json()
 admin,ah=session('admin@sci.demo')
 p=send(admin,f"/api/proposals/{p['id']}/decision",{'version':p['version'],'decision':'approved'},ah).json()
 eid=p['event_id']
 rpt=send(student,f'/api/events/{eid}/post-event-report',{'actual_start':'2027-01-15T09:00',
   'actual_end':'2027-01-15T16:00','outcome':'Reported too early','confirmed_held':True,
   'evidence_url':'https://example.edu/not-yet.pdf'},sh,'put').json()
 attempt=send(student,f"/api/post-event-reports/{rpt['id']}/submit",{'version':rpt['version']},sh)
 assert attempt.status_code==422 and 'before it ends' in attempt.text
 assert admin.get('/api/exports/v32/preview?template=source_2026').status_code==200
