"""SCI Connect integration tests: actual login, permissions, workflow, dynamic fields and exports."""
import io, csv, os, sys, pytest, tempfile, atexit, shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
TEST_DIR=tempfile.mkdtemp(prefix='sci_connect_tests_')
os.environ['SCI_DATA_DIR']=TEST_DIR
os.environ['SCI_UPLOAD_DIR']=TEST_DIR+'/uploads'
atexit.register(lambda: shutil.rmtree(TEST_DIR,ignore_errors=True))
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from app.main import app, USR_COLS, CLUB_COLS
from app.seed import main as seed_demo
seed_demo()

client=TestClient(app)

def login(email):
 c=TestClient(app)
 r=c.post('/api/login',json={'email':email,'password':'SCI-Connect-Demo-2026!'})
 assert r.status_code==200,r.text
 return c,r.json()['csrf']
def post(c,url,data,csrf,method='post'):
 return getattr(c,method)(url,json=data,headers={'X-CSRF-Token':csrf})

def test_public_only_approved():
 r=client.get('/api/public/activities');assert r.status_code==200
 assert all(a['status']=='approved' for a in r.json())
 assert client.get('/api/public/activities/2').status_code==404
 assert client.get('/api/activities/2').status_code==401

def test_security_and_roles():
 student,token=login('student@sci.demo')
 assert student.get('/api/admin/audit').status_code==404
 assert student.get('/api/exports/preview').status_code==403
 assert student.get('/api/activities/2').status_code==403
 assert student.post('/api/activities',json={}).status_code==403  # no CSRF
 assert post(student,'/api/clubs',{'name':'Not allowed'},token).status_code==403
 assert student.get('/api/files/99999').status_code==404

def test_full_student_review_export_workflow():
 student,sct=login('student@sci.demo');admin,act=login('admin@sci.demo')
 draft=post(student,'/api/activities',{'title':'SCI Integration Research Test','activity_type':'Research Activity','start_date':'2026-11-26','in_charge':'SCI Demo Student','description':'End-to-end working record','community':'AIU Students','beneficiaries':17,'is_public':True},sct)
 assert draft.status_code==200,draft.text;a=draft.json();aid=a['id'];assert a['status']=='draft'
 assert client.get('/api/public/activities/'+str(aid)).status_code==404
 submitted=post(student,f'/api/activities/{aid}/submit',{},sct);assert submitted.status_code==200,submitted.text
 assert submitted.json()['status']=='pending'
 request=post(admin,f'/api/activities/{aid}/review',{'decision':'changes_requested','classification':'USR','comment':'Please expand the activity outcomes','version':submitted.json()['version']},act)
 assert request.status_code==200,request.text
 notes=student.get('/api/notifications').json();assert any('Changes requested' in n['title'] for n in notes)
 amended=post(student,f'/api/activities/{aid}',{'description':'Enhanced outcomes and objectives.','version':request.json()['version']},sct,'put')
 assert amended.status_code==200,amended.text
 resub=post(student,f'/api/activities/{aid}/submit',{},sct);assert resub.status_code==200
 approved=post(admin,f'/api/activities/{aid}/review',{'decision':'approved','classification':'USR','is_public':True,'version':resub.json()['version']},act)
 assert approved.status_code==200,approved.text
 assert client.get(f'/api/public/activities/{aid}').status_code==200
 preview=admin.get('/api/exports/preview?kind=usr&year=2026/2027')
 assert preview.status_code==200;d=preview.json();assert d['columns']==USR_COLS and aid in d['source_ids']
 csvr=admin.get('/api/exports/download?kind=usr&fmt=csv&year=2026/2027')
 assert csvr.status_code==200;records=list(csv.reader(io.StringIO(csvr.content.decode('utf-8-sig'))));assert records[0]==USR_COLS
 assert len(records)==len(d['rows'])+1
 xlsx=admin.get('/api/exports/download?kind=usr&fmt=xlsx&year=2026/2027')
 assert xlsx.status_code==200;wb=load_workbook(io.BytesIO(xlsx.content));sheet=wb.active
 assert [c.value for c in sheet[1]]==USR_COLS and sheet.max_row==len(d['rows'])+1
 assert sheet.freeze_panes=='A2'

def test_3zero_club_and_upcoming_conversion():
 admin,act=login('admin@sci.demo');officer,oct=login('officer@sci.demo')
 c=admin.get('/api/clubs').json()[0];program=next(c for c in admin.get('/api/clubs').json() if c['name']=='ProgramMatrix')
 proposed=post(officer,'/api/activities',{'title':'Authorized Club Activity Test','activity_type':'3ZERO Club Activity','club_id':program['id'],'start_date':'2026-12-01','in_charge':'ProgramMatrix Officer'},oct)
 assert proposed.status_code==200,proposed.text
 assert proposed.json()['club_code']==program['club_code']
 nonmember,nt=login('student@sci.demo')
 denied=post(nonmember,'/api/activities',{'title':'Unauthorized 3ZERO','activity_type':'3ZERO Club Activity','club_id':program['id'],'start_date':'2026-12-01','in_charge':'Student'},nt)
 assert denied.status_code==403
 upcoming=post(admin,'/api/upcoming',{'club_id':program['id'],'title':'Planned Demo Initiative','expected_date':'2027-01-06'},act)
 assert upcoming.status_code==200,upcoming.text;uid=upcoming.json()['id']
 converted=post(admin,f'/api/upcoming/{uid}/convert',{},act)
 assert converted.status_code==200,converted.text and converted.json()['status']=='draft'
 again=post(admin,f'/api/upcoming/{uid}/convert',{},act);assert again.status_code==409
 cpreview=admin.get('/api/exports/preview?kind=club')
 assert cpreview.status_code==200 and cpreview.json()['columns']==CLUB_COLS
 assert any(row[2]=='ProgramMatrix' for row in cpreview.json()['rows'])
 assert admin.get('/api/exports/download?kind=club&fmt=xlsx').status_code==200
 assert client.get('/api/exports/download?kind=club&fmt=xlsx').status_code==401

def test_dynamic_fields_and_user_controls():
 admin,act=login('admin@sci.demo');student,sct=login('student@sci.demo')
 field=post(admin,'/api/fields',{'label':'SCI Validation Identifier','field_key':'sci_validation_test','field_type':'text','required':True},act)
 assert field.status_code==200,field.text
 draft=post(student,'/api/activities',{'title':'Incomplete Dynamic Test','activity_type':'Research Activity','start_date':'2026-12-09','in_charge':'SCI Demo Student'},sct)
 assert draft.status_code==200
 submitted=post(student,f"/api/activities/{draft.json()['id']}/submit",{},sct)
 assert submitted.status_code==422
 updated=post(student,f"/api/activities/{draft.json()['id']}",{'custom_values':{'sci_validation_test':'SCI-OK'},'version':draft.json()['version']},sct,'put')
 assert updated.status_code==200,updated.text
 assert post(student,f"/api/activities/{draft.json()['id']}/submit",{},sct).status_code==200
 off=post(admin,f"/api/fields/{field.json()['id']}",{'active':False},act,'put')
 assert off.status_code==200
 still=student.get(f"/api/activities/{draft.json()['id']}").json()['custom_values'];assert still['sci_validation_test']=='SCI-OK'


def test_private_attachment_and_public_club_logo():
 student,sct=login('student@sci.demo');admin,act=login('admin@sci.demo')
 draft=post(student,'/api/activities',{'title':'Attachment security test','activity_type':'Research Activity'},sct).json()
 pdf=b'%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF'
 upload=student.post(f"/api/activities/{draft['id']}/files",data={'kind':'evidence'},files={'file':('evidence.pdf',pdf,'application/pdf')},headers={'X-CSRF-Token':sct})
 assert upload.status_code==200,upload.text
 fid=upload.json()['id']
 assert student.get(f'/api/files/{fid}').status_code==200
 assert client.get(f'/api/files/{fid}').status_code==401
 outsider,ot=login('member@sci.demo')
 assert outsider.get(f'/api/files/{fid}').status_code==403
 club=next(c for c in admin.get('/api/clubs').json() if c['name']=='ProgramMatrix')
 png=b'\x89PNG\r\n\x1a\n'+b'fake-preview-data'
 logo=admin.post(f"/api/clubs/{club['id']}/logo",files={'file':('logo.png',png,'image/png')},headers={'X-CSRF-Token':act})
 assert logo.status_code==200,logo.text
 assert client.get(f"/api/public/clubs/{club['id']}/logo").content==png
