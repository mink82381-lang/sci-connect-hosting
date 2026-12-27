import os, io, re, csv, json, hmac, secrets, hashlib, mimetypes, time, zipfile
from pathlib import Path
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse
from collections import defaultdict
from fastapi import FastAPI, Request, Response, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter
from .db import *

app=FastAPI(title='SCI Connect',docs_url='/api/docs' if os.getenv('SCI_DEV_DOCS')=='1' else None,redoc_url=None)
app.mount('/static',StaticFiles(directory=str(BASE/'static')),name='static')
COOKIE='sci_session'; ATTACH_LIMIT=10*1024*1024
LOGIN_ATTEMPTS={}
USR_COLS=['NO.','NAME OF USR PROGRAM / ACTIVITIES','USR/KTP','Date of the event','Incharge Person','The Facebook Link','ATTACHMENT (LINK TO EVIDENCE FOR USR PROGRAM)','COMMUNITY / INDUSTRY','AMOUNT OF EXTERNAL FUND (RM)','AMOUNT OF OWN FUND (RM)','No of external communities benefiting','Description','Proposal Paper','DD Remark','Complete and followup','DVCA: Update status of Strategic Plan','University: Update status of Strategic Plan','SHIFT 1-3']
CLUB_COLS=['Num','Name',"3 Zero Club's Name",'3Z Club ID','Cluster','Activities','Students Name / Students ID','Social Business Model','Up Coming activity']
ALLOWED_TYPES={'application/pdf':'.pdf','image/png':'.png','image/jpeg':'.jpg','application/vnd.openxmlformats-officedocument.wordprocessingml.document':'.docx'}

def db():
 with SessionLocal() as session: yield session

def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def pwd_hash(p):
 salt=secrets.token_hex(16); digest=hashlib.scrypt(p.encode(),salt=bytes.fromhex(salt),n=2**14,r=8,p=1).hex(); return f'scrypt${salt}${digest}'
def verify_pwd(p,stored):
 try:
  method,salt,digest=stored.split('$'); return method=='scrypt' and hmac.compare_digest(hashlib.scrypt(p.encode(),salt=bytes.fromhex(salt),n=2**14,r=8,p=1).hex(),digest)
 except Exception:return False

def get_session(request:Request,s:Session):
 cookie=request.cookies.get(COOKIE)
 if not cookie:return None,None
 sess=s.scalar(select(LoginSession).where(LoginSession.token_hash==sha(cookie)))
 if not sess:return None,None
 try:
  if datetime.now(timezone.utc)-datetime.fromisoformat(sess.created_at)>timedelta(hours=12):return None,None
 except (ValueError,TypeError):return None,None
 user=s.get(User,sess.user_id)
 return (user,sess) if user and user.active else (None,None)
def optional_user(request:Request,s:Session=Depends(db)):
 return get_session(request,s)[0]
def actor(request:Request,s:Session=Depends(db)):
 u,ss=get_session(request,s)
 if not u:raise HTTPException(401,'Please sign in')
 if request.method not in ('GET','HEAD','OPTIONS') and (not ss or not hmac.compare_digest(ss.csrf,request.headers.get('x-csrf-token',''))):raise HTTPException(403,'Invalid security token; refresh and sign in again')
 return u
def can_review(u):return u.role in ('admin','reviewer')
def must_admin(u):
 if u.role!='admin':raise HTTPException(403,'Administrator access required')
def must_review(u):
 if not can_review(u):raise HTTPException(403,'Reviewer access required')
def audit(s,u,act,entity='',id='',details=''):
 s.add(Audit(user_id=u.id if u else None,action=act,entity=entity,entity_id=str(id),details=json.dumps(details,ensure_ascii=False) if isinstance(details,(dict,list)) else str(details)))
def notify(s,user,title,body,href):
 if get_setting(s,'notifications','true')!='false':s.add(Notice(user_id=user,title=title,body=body,href=href))
def settings(s):return {x.key:x.value for x in s.scalars(select(Setting)).all()}
def get_setting(s,key,default=''):return s.get(Setting,key).value if s.get(Setting,key) else default
def club_dict(c,s,private=False):
 approved=s.scalars(select(Activity).where(Activity.club_id==c.id,Activity.status=='approved',Activity.is_public==True if not private else True)).all()
 d=dict(id=c.id,name=c.name,logo_url=f'/api/public/clubs/{c.id}/logo' if c.logo else '',club_code=c.club_code,cluster=c.cluster,advisor=c.advisor,model=c.model,summary=c.summary,logo=c.logo,active=c.active,public=c.public,activity_count=len(approved))
 if private:
  ms=s.scalars(select(Membership).where(Membership.club_id==c.id,Membership.active==True)).all()
  d['members']=[dict(id=m.id,user_id=m.user_id,name=s.get(User,m.user_id).name,student_id=s.get(User,m.user_id).student_id,role=m.role) for m in ms if s.get(User,m.user_id)]
  d['upcoming']=[up_dict(t) for t in s.scalars(select(Upcoming).where(Upcoming.club_id==c.id)).all()]
 return d

def up_dict(u):return dict(id=u.id,club_id=u.club_id,title=u.title,expected_date=u.expected_date,description=u.description,public=u.public)
def file_dict(f):return dict(id=f.id,name=f.name,kind=f.kind,size=f.size,href=f'/api/files/{f.id}')
def activity_dict(a,s,private=False):
 c=s.get(Club,a.club_id) if a.club_id else None
 d=dict(id=a.id,code=f'ACT-{(a.created_at or now())[:4]}-{a.id:05d}',title=a.title,activity_type=a.activity_type,club_id=a.club_id,club_name=c.name if c else '',cluster=c.cluster if c else '',club_code=c.club_code if c else '',advisor=c.advisor if c else '',start_date=a.start_date,end_date=a.end_date,in_charge=a.in_charge,community=a.community,beneficiaries=a.beneficiaries,description=a.description,academic_year=a.academic_year,status=a.status,is_3zero=a.is_3zero,created_at=a.created_at,approved_at=a.approved_at)
 if private:
  owner=s.get(User,a.owner_id)
  d.update(owner_id=a.owner_id,owner_name=owner.name if owner else '',social_url=a.social_url,evidence_url=a.evidence_url,external_fund=a.external_fund,own_fund=a.own_fund,custom_values=json.loads(a.custom_values or '{}'),is_public=a.is_public,classification=a.classification,dd_remark=a.dd_remark,complete_followup=a.complete_followup,dvca_plan=a.dvca_plan,university_plan=a.university_plan,shift=a.shift,version=a.version,upcoming_id=a.upcoming_id,submitted_at=a.submitted_at,updated_at=a.updated_at,attachments=[file_dict(f) for f in s.scalars(select(Attachment).where(Attachment.activity_id==a.id)).all()],history=[dict(action=e.action,comment=e.comment,created_at=e.created_at,actor=s.get(User,e.user_id).name if e.user_id and s.get(User,e.user_id) else 'System') for e in s.scalars(select(Workflow).where(Workflow.activity_id==a.id).order_by(Workflow.id)).all()])
 else:
  d['social_url']=a.social_url if a.social_url.startswith('https://') else ''
 return d

def valid_url(v):return not v or (isinstance(v,str) and v.startswith('https://') and bool(urlparse(v).netloc))
def as_id(v,label='Record'):
 try:return int(v)
 except (TypeError,ValueError):raise HTTPException(422,label+' ID must be a whole number')
def as_num(v,kind=float):
 try:n=kind(v or 0)
 except Exception:raise HTTPException(422,'Invalid numeric value')
 if n<0 or n>1000000000:raise HTTPException(422,'Numeric value out of range')
 return n
def editable(a,u):return u.role=='admin' or (a.owner_id==u.id and a.status in ('draft','changes_requested'))
def owned_club(s,u,club_id):
 return u.role=='admin' or s.scalar(select(Membership).where(Membership.club_id==club_id,Membership.user_id==u.id,Membership.active==True,Membership.role=='Key Person')) is not None

def submit_validation(a,s):
 errors=[]
 for key,label in [('title','Activity Name'),('activity_type','Activity Type'),('start_date','Event Start Date'),('in_charge','Person In-Charge')]:
  if not getattr(a,key):errors.append(label+' required')
 if a.is_3zero and not a.club_id:errors.append('3ZERO Club required')
 for f in s.scalars(select(CustomField).where(CustomField.required==True,CustomField.active==True,CustomField.visible==True)).all():
  v=json.loads(a.custom_values or '{}').get(f.field_key)
  if f.created_at and a.created_at and f.created_at > a.created_at:continue  # New requirements do not retroactively invalidate historic submissions
  missing = v is None or v=='' or v==[]
  if f.field_type=='checkbox' and v is not True:missing=True
  if f.field_type=='date_range' and (not isinstance(v,dict) or not v.get('start') or not v.get('end')):missing=True
  if missing:errors.append(f.label+' required')
 if errors:raise HTTPException(422,{'fields':errors})

def assign_activity(a,data,s,u,creating=False):
 previous_type=a.activity_type; previous_community=a.community
 for key in ['title','activity_type','start_date','end_date','in_charge','social_url','evidence_url','community','description']:
  if key in data:
   val=str(data[key] or '').strip(); setattr(a,key,val[:4000] if key in ('description','evidence_url') else val[:240])
 for key in ['social_url','evidence_url']:
  if not valid_url(getattr(a,key)):raise HTTPException(422,key+' must be a valid HTTPS URL')
 if a.end_date and a.start_date and a.end_date<a.start_date:raise HTTPException(422,'End date cannot precede start date')
 if 'activity_type' in data:
  allowed=[x.value for x in s.scalars(select(DropdownOption).where(DropdownOption.category=='activity_type',DropdownOption.active==True)).all()]
  if a.activity_type not in allowed and a.activity_type!=previous_type:raise HTTPException(422,'Select a valid activity type')
 a.is_3zero=a.activity_type=='3ZERO Club Activity'
 if a.is_3zero:
  cid=data.get('club_id',a.club_id)
  if cid:
   c=s.get(Club,as_id(cid,'Club'))
   if not c or not c.active:raise HTTPException(422,'Unknown or inactive club')
   if not owned_club(s,u,c.id):raise HTTPException(403,'Only the club Key Person may submit 3ZERO activities for this club')
   a.club_id=c.id
 else:a.club_id=None
 if 'community' in data and a.community:
  valid=[o.value for o in s.scalars(select(DropdownOption).where(DropdownOption.category=='community',DropdownOption.active==True)).all()]
  if a.community not in valid and a.community!=previous_community:raise HTTPException(422,'Unknown Community / Industry choice')
 for key in ('external_fund','own_fund'):
  if key in data:setattr(a,key,as_num(data[key]))
 if 'beneficiaries' in data:a.beneficiaries=as_num(data['beneficiaries'],int)
 if 'custom_values' in data:
  incoming=data['custom_values'] or {}; existing=json.loads(a.custom_values or '{}')
  for f in s.scalars(select(CustomField)).all():
   if f.field_key in incoming and f.active and f.visible and f.editable:
    v=incoming[f.field_key]
    if f.field_type=='number' and v not in ('',None):as_num(v)
    if f.field_type=='url' and not valid_url(v):raise HTTPException(422,f.label+' must be an HTTPS URL')
    if f.field_type=='dropdown' and v not in ('',None) and v not in json.loads(f.options or '[]') and v!=existing.get(f.field_key):raise HTTPException(422,f.label+' has an invalid option')
    if f.field_type=='date_range' and isinstance(v,dict) and v.get('start') and v.get('end') and v['end']<v['start']:raise HTTPException(422,f.label+' has an invalid date range')
    existing[f.field_key]=v
  a.custom_values=json.dumps(existing,ensure_ascii=False)
 if 'is_public' in data:a.is_public=bool(data['is_public'])
 if 'academic_year' in data and u.role=='admin':a.academic_year=str(data['academic_year'])[:25]
 a.updated_at=now()

def session_user_view(u,s=None):
 return dict(id=u.id,name=u.name,email=u.email,student_id=u.student_id,role=u.role,active=u.active)

@app.middleware('http')
async def security_headers(request:Request,call_next):
 if request.method not in ('GET','HEAD','OPTIONS'):
  origin=request.headers.get('origin')
  if origin and urlparse(origin).netloc!=request.headers.get('host'):
   return Response('Origin not permitted',status_code=403)
 response=await call_next(request)
 response.headers['X-Content-Type-Options']='nosniff';response.headers['Referrer-Policy']='strict-origin-when-cross-origin';response.headers['X-Frame-Options']='SAMEORIGIN'
 response.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' data:; style-src 'self' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'self'"
 return response

@app.exception_handler(IntegrityError)
async def duplicate_record(request:Request,exc:IntegrityError):
 return JSONResponse({'detail':'That name or ID is already used, or the record is still linked to something else'},status_code=409)

@app.get('/api/me')
def me(request:Request,s:Session=Depends(db)):
 u,ss=get_session(request,s)
 return {'user':session_user_view(u) if u else None,'csrf':ss.csrf if ss else None,'settings':settings(s)}

@app.post('/api/login')
def login(data:dict,request:Request,response:Response,s:Session=Depends(db)):
 email=str(data.get('email','')).lower().strip(); password=str(data.get('password',''))
 key=f'{request.client.host if request.client else "local"}:{email}';recent=[t for t in LOGIN_ATTEMPTS.get(key,[]) if time.time()-t<600]
 if len(recent)>=8:raise HTTPException(429,'Too many failed sign-ins. Try again later')
 u=s.scalar(select(User).where(User.email==email))
 if not u or not u.active or not verify_pwd(password,u.password_hash):
  LOGIN_ATTEMPTS[key]=recent+[time.time()];raise HTTPException(401,'Incorrect email or password')
 LOGIN_ATTEMPTS.pop(key,None)
 tok=secrets.token_urlsafe(40); ss=LoginSession(user_id=u.id,token_hash=sha(tok),csrf=secrets.token_urlsafe(32));s.add(ss);audit(s,u,'login','user',u.id);s.commit()
 response.set_cookie(COOKIE,tok,httponly=True,secure=(request.url.scheme=='https'),samesite='lax',max_age=60*60*12,path='/')
 return {'user':session_user_view(u),'csrf':ss.csrf}
@app.post('/api/logout')
def logout(request:Request,response:Response,u:User=Depends(actor),s:Session=Depends(db)):
 _,ss=get_session(request,s)
 if ss:s.delete(ss)
 audit(s,u,'logout','user',u.id);s.commit();response.delete_cookie(COOKIE,path='/');return {'ok':True}

@app.get('/api/public/home')
def public_home(s:Session=Depends(db)):
 apps=s.scalars(select(Activity).where(Activity.status=='approved',Activity.is_public==True).order_by(Activity.id.desc())).all() if get_setting(s,'public_activities','true')=='true' else []
 clubs=s.scalars(select(Club).where(Club.public==True,Club.active==True)).all()
 ups=[x for x in s.scalars(select(Upcoming).where(Upcoming.public==True).order_by(Upcoming.expected_date)).all() if (not x.expected_date or x.expected_date[:10]>=(datetime.now(timezone.utc)+timedelta(hours=8)).date().isoformat()) and s.get(Club,x.club_id) and s.get(Club,x.club_id).active and s.get(Club,x.club_id).public][:6]
 return {'counts':dict(activities=len(apps),clubs=len(clubs),beneficiaries=sum(a.beneficiaries or 0 for a in apps)),'activities':[activity_dict(a,s) for a in apps[:6]],'clubs':[club_dict(c,s) for c in clubs[:4]],'upcoming':[dict(up_dict(x),club_name=s.get(Club,x.club_id).name if s.get(Club,x.club_id) else '') for x in ups],'demo':get_setting(s,'demo_mode','false')=='true'}

@app.get('/api/public/activities')
def public_activities(q:str='',activity_type:str='',club_id:int=0,year:str='',s:Session=Depends(db)):
 if get_setting(s,'public_activities','true')!='true':return []
 rows=s.scalars(select(Activity).where(Activity.status=='approved',Activity.is_public==True).order_by(Activity.start_date.desc())).all()
 rows=[a for a in rows if (not q or q.lower() in (a.title+' '+a.description).lower()) and (not activity_type or a.activity_type==activity_type) and (not club_id or a.club_id==club_id) and (not year or (a.start_date or '').startswith(year))]
 return [activity_dict(a,s) for a in rows]
@app.get('/api/public/activities/{aid}')
def public_activity(aid:int,s:Session=Depends(db)):
 a=s.get(Activity,aid)
 if not a or a.status!='approved' or not a.is_public or get_setting(s,'public_activities','true')!='true':raise HTTPException(404,'Activity not published')
 return activity_dict(a,s)
@app.get('/api/public/clubs')
def public_clubs(q:str='',cluster:str='',s:Session=Depends(db)):
 rows=s.scalars(select(Club).where(Club.public==True,Club.active==True).order_by(Club.name)).all()
 return [club_dict(c,s) for c in rows if (not q or q.lower() in c.name.lower()) and (not cluster or c.cluster==cluster)]
@app.get('/api/public/clubs/{cid}')
def public_club(cid:int,s:Session=Depends(db)):
 c=s.get(Club,cid)
 if not c or not c.public or not c.active:raise HTTPException(404,'Club not published')
 d=club_dict(c,s)
 d['activities']=[activity_dict(a,s) for a in s.scalars(select(Activity).where(Activity.club_id==cid,Activity.status=='approved',Activity.is_public==True)).all()]
 d['upcoming']=[up_dict(x) for x in s.scalars(select(Upcoming).where(Upcoming.club_id==cid,Upcoming.public==True)).all()]
 return d

@app.get('/api/dashboard')
def dashboard(u:User=Depends(actor),s:Session=Depends(db)):
 all_acts=s.scalars(select(Activity)).all()
 mine=[a for a in all_acts if a.owner_id==u.id]
 notices=s.scalars(select(Notice).where(Notice.user_id==u.id,Notice.seen==False)).all()
 member=s.scalar(select(Membership).where(Membership.user_id==u.id,Membership.active==True))
 info={'user':session_user_view(u),'mine':dict(total=len(mine),pending=sum(a.status=='pending' for a in mine),approved=sum(a.status=='approved' for a in mine),changes=sum(a.status=='changes_requested' for a in mine)),'recent':[activity_dict(a,s,True) for a in sorted(mine,key=lambda x:x.id,reverse=True)[:6]],'unread':len(notices),'club':club_dict(s.get(Club,member.club_id),s) if member and s.get(Club,member.club_id) else None}
 if can_review(u):
  approved=[a for a in all_acts if a.status=='approved']
  info['admin']=dict(total=len(all_acts),pending=sum(a.status=='pending' for a in all_acts),approved=len(approved),clubs=s.scalar(select(func.count()).select_from(Club).where(Club.active==True)) or 0,usr=sum(a.classification=='USR' for a in approved),ktp=sum(a.classification=='KTP' for a in approved),beneficiaries=sum(a.beneficiaries or 0 for a in approved),external_fund=round(sum(a.external_fund or 0 for a in approved),2),own_fund=round(sum(a.own_fund or 0 for a in approved),2),queue=[activity_dict(a,s,True) for a in sorted(all_acts,key=lambda x:x.id,reverse=True) if a.status=='pending'][:7],clusters=[{'name':name,'count':len([c for c in s.scalars(select(Club)).all() if c.cluster==name and c.active])} for name in ['Zero Unemployment','Zero Poverty','Zero Net Carbon']])
 return info

@app.get('/api/activities')
def list_activities(scope:str='mine',q:str='',status:str='',activity_type:str='',club_id:int=0,year:str='',classification:str='',u:User=Depends(actor),s:Session=Depends(db)):
 if scope=='all':must_review(u)
 rows=s.scalars(select(Activity).order_by(Activity.id.desc())).all()
 if scope!='all':rows=[a for a in rows if a.owner_id==u.id]
 rows=[a for a in rows if (not q or q.lower() in a.title.lower() or q in str(a.id)) and (not status or a.status==status) and (not activity_type or a.activity_type==activity_type) and (not club_id or a.club_id==club_id) and (not year or a.academic_year==year) and (not classification or a.classification==classification)]
 return [activity_dict(a,s,True) for a in rows]
@app.get('/api/activities/{aid}')
def get_activity(aid:int,u:User=Depends(actor),s:Session=Depends(db)):
 a=s.get(Activity,aid)
 if not a:raise HTTPException(404,'Activity not found')
 if not can_review(u) and a.owner_id!=u.id:raise HTTPException(403,'Private activity')
 return activity_dict(a,s,True)
@app.post('/api/activities')
def create_activity(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 a=Activity(owner_id=u.id,academic_year=get_setting(s,'academic_year','2026/2027'),status='draft');s.add(a)
 assign_activity(a,data,s,u,True);s.flush()
 s.add(Workflow(activity_id=a.id,user_id=u.id,action='draft_created'))
 if data.get('submit'):
  submit_validation(a,s);a.status='pending';a.submitted_at=now();s.add(Workflow(activity_id=a.id,user_id=u.id,action='submitted'))
  for reviewer in s.scalars(select(User).where(User.role.in_(['admin','reviewer']),User.active==True)).all():notify(s,reviewer.id,'Activity awaiting review',a.title,f'/admin/activities/{a.id}/review')
 audit(s,u,'activity_created','activity',a.id);s.commit();return activity_dict(a,s,True)
@app.put('/api/activities/{aid}')
def update_activity(aid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 a=s.get(Activity,aid)
 if not a:raise HTTPException(404,'Activity not found')
 if not editable(a,u):raise HTTPException(403,'This activity is locked; only drafts or changes-requested records can be edited')
 if data.get('version') is not None and as_id(data['version'],'Version')!=a.version:raise HTTPException(409,'This record changed since you opened it. Reload before saving.')
 assign_activity(a,data,s,u);a.version+=1;s.add(Workflow(activity_id=a.id,user_id=u.id,action='edited',snapshot=json.dumps(data,ensure_ascii=False)))
 audit(s,u,'activity_edited','activity',a.id);s.commit();return activity_dict(a,s,True)
@app.post('/api/activities/{aid}/submit')
def submit_activity(aid:int,u:User=Depends(actor),s:Session=Depends(db)):
 a=s.get(Activity,aid)
 if not a or a.owner_id!=u.id or a.status not in ('draft','changes_requested'):raise HTTPException(403,'Only your draft or changes-requested activities can be submitted')
 submit_validation(a,s);a.status='pending';a.submitted_at=now();a.updated_at=now();a.version+=1;s.add(Workflow(activity_id=a.id,user_id=u.id,action='submitted'))
 for x in s.scalars(select(User).where(User.role.in_(['admin','reviewer']),User.active==True)).all():notify(s,x.id,'Activity awaiting review',a.title,f'/admin/activities/{a.id}/review')
 audit(s,u,'activity_submitted','activity',a.id);s.commit();return activity_dict(a,s,True)
@app.post('/api/activities/{aid}/review')
def review_activity(aid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_review(u);a=s.get(Activity,aid)
 if not a:raise HTTPException(404,'Activity not found')
 if a.owner_id==u.id:raise HTTPException(403,'You cannot review your own activity; another SCI reviewer must decide')
 if a.status!='pending':raise HTTPException(409,'Activity is no longer pending review')
 if data.get('version') is not None and as_id(data['version'],'Version')!=a.version:raise HTTPException(409,'Activity has changed; reload before reviewing')
 decision=data.get('decision')
 if decision not in ('approved','rejected','changes_requested'):raise HTTPException(422,'Unknown review decision')
 comment=str(data.get('comment','')).strip()
 if decision!='approved' and len(comment)<5:raise HTTPException(422,'Provide a meaningful reason for rejection or changes')
 cl=data.get('classification','')
 if cl not in ('USR','KTP',''):raise HTTPException(422,'Invalid classification')
 if decision=='approved':
  submit_validation(a,s)
  if cl not in ('USR','KTP'):raise HTTPException(422,'Classify the activity as USR or KTP before approval')
 for field in ['dd_remark','complete_followup','dvca_plan','university_plan','shift']:
  if field in data:setattr(a,field,str(data[field] or '')[:1500])
 a.classification=cl;a.status=decision;a.updated_at=now();a.version+=1
 if decision=='approved':a.approved_at=now();a.is_public=bool(data.get('is_public',a.is_public))
 s.add(Workflow(activity_id=a.id,user_id=u.id,action=decision,comment=comment))
 title={'approved':'Activity approved','rejected':'Activity rejected','changes_requested':'Changes requested'}[decision]
 notify(s,a.owner_id,title,a.title+(' — '+comment if comment else ''),f'/portal/activities/{a.id}')
 audit(s,u,'review_'+decision,'activity',a.id,{'comment':comment,'classification':cl});s.commit();return activity_dict(a,s,True)

@app.get('/api/clubs')
def clubs(q:str='',cluster:str='',u:User=Depends(actor),s:Session=Depends(db)):
 rows=s.scalars(select(Club).order_by(Club.name)).all()
 return [club_dict(c,s,True if u.role=='admin' else False) for c in rows if (not q or q.lower() in c.name.lower()) and (not cluster or c.cluster==cluster)]
@app.get('/api/clubs/{cid}')
def club(cid:int,u:User=Depends(actor),s:Session=Depends(db)):
 c=s.get(Club,cid)
 if not c:raise HTTPException(404,'Club not found')
 priv=(u.role=='admin' or s.scalar(select(Membership).where(Membership.club_id==cid,Membership.user_id==u.id,Membership.active==True)) is not None)
 d=club_dict(c,s,priv)
 d['activities']=[activity_dict(a,s,True if can_review(u) or a.owner_id==u.id else False) for a in s.scalars(select(Activity).where(Activity.club_id==cid)).all() if can_review(u) or a.owner_id==u.id or a.status=='approved']
 return d
@app.post('/api/clubs')
def add_club(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);name=str(data.get('name','')).strip();code=str(data.get('club_code','')).strip()
 if not name or not code:raise HTTPException(422,'Name and Club ID required')
 if s.scalar(select(Club).where(or_(Club.name==name,Club.club_code==code))):raise HTTPException(409,'Club name or ID already exists')
 c=Club(name=name,club_code=code,cluster=str(data.get('cluster','Zero Unemployment')),advisor=str(data.get('advisor','')),model=str(data.get('model','')),summary=str(data.get('summary','')),active=bool(data.get('active',True)),public=bool(data.get('public',True)));s.add(c);s.flush();audit(s,u,'club_created','club',c.id);s.commit();return club_dict(c,s,True)
@app.put('/api/clubs/{cid}')
def edit_club(cid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);c=s.get(Club,cid)
 if not c:raise HTTPException(404,'Club not found')
 for k in ['name','club_code','cluster','advisor','model','summary']:
  if k in data:setattr(c,k,str(data[k]).strip())
 for k in ['active','public']:
  if k in data:setattr(c,k,bool(data[k]))
 audit(s,u,'club_updated','club',c.id);s.commit();return club_dict(c,s,True)
@app.post('/api/clubs/{cid}/members')
def member_add(cid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 if not s.get(Club,cid):raise HTTPException(404,'Club not found')
 user=s.get(User,as_id(data.get('user_id',0),'User'))
 if not user:raise HTTPException(404,'User not found')
 role=data.get('role','Member')
 if role not in ('Member','Key Person'):raise HTTPException(422,'Invalid member role')
 m=s.scalar(select(Membership).where(Membership.user_id==user.id,Membership.club_id==cid))
 if m:m.active=True;m.role=role
 else:s.add(Membership(user_id=user.id,club_id=cid,role=role))
 audit(s,u,'club_member_added','club',cid,{'user_id':user.id,'role':role});s.commit();return {'ok':True}
@app.put('/api/clubs/{cid}/members/{mid}')
def member_edit(cid:int,mid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);m=s.get(Membership,mid)
 if not m or m.club_id!=cid:raise HTTPException(404,'Membership not found')
 role=data.get('role','Member')
 if role not in ('Member','Key Person'):raise HTTPException(422,'Invalid member role')
 m.role=role;m.active=bool(data.get('active',True));audit(s,u,'club_member_updated','club',cid);s.commit();return {'ok':True}
@app.delete('/api/clubs/{cid}/members/{mid}')
def member_remove(cid:int,mid:int,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);m=s.get(Membership,mid)
 if not m or m.club_id!=cid:raise HTTPException(404,'Membership not found')
 m.active=False;audit(s,u,'club_member_removed','club',cid);s.commit();return {'ok':True}
@app.post('/api/clubs/{cid}/logo')
async def club_logo_upload(cid:int,file:UploadFile=File(...),u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);c=s.get(Club,cid)
 if not c:raise HTTPException(404,'Club not found')
 mime=file.content_type or ''; ext=Path(file.filename or '').suffix.lower()
 if mime not in ('image/png','image/jpeg') or ext not in ('.png','.jpg','.jpeg'):raise HTTPException(422,'Club logos must be PNG or JPEG')
 content=await file.read(2*1024*1024+1)
 if len(content)>2*1024*1024:raise HTTPException(413,'Club logo must be under 2MB')
 if not (content.startswith(b'\x89PNG\r\n\x1a\n') if mime=='image/png' else content.startswith(b'\xff\xd8\xff')):raise HTTPException(422,'Invalid image contents')
 key='club_'+secrets.token_hex(16)+('.png' if mime=='image/png' else '.jpg')
 (UPLOADS/key).write_bytes(content);c.logo=key;audit(s,u,'club_logo_updated','club',cid);s.commit();return {'logo_url':f'/api/public/clubs/{cid}/logo'}
@app.get('/api/public/clubs/{cid}/logo')
def public_club_logo(cid:int,s:Session=Depends(db)):
 c=s.get(Club,cid)
 if not c or not c.public or not c.active or not c.logo:raise HTTPException(404,'No public club logo')
 path=UPLOADS/c.logo
 if not path.is_file():raise HTTPException(404,'Club logo missing')
 return FileResponse(path,media_type='image/png' if c.logo.endswith('.png') else 'image/jpeg',headers={'Cache-Control':'public,max-age=3600'})

@app.get('/api/my-club')
def myclub(u:User=Depends(actor),s:Session=Depends(db)):
 m=s.scalar(select(Membership).where(Membership.user_id==u.id,Membership.active==True))
 if not m:return None
 c=s.get(Club,m.club_id);d=club_dict(c,s,True);d['my_role']=m.role
 d['activities']=[activity_dict(a,s,a.owner_id==u.id) for a in s.scalars(select(Activity).where(Activity.club_id==c.id)).all() if a.status=='approved' or a.owner_id==u.id]
 return d

@app.get('/api/upcoming')
def upcoming(club_id:int=0,u:User=Depends(actor),s:Session=Depends(db)):
 rows=s.scalars(select(Upcoming).order_by(Upcoming.expected_date)).all()
 return [dict(up_dict(x),club_name=s.get(Club,x.club_id).name if s.get(Club,x.club_id) else '',converted_activity_id=(s.scalar(select(Activity).where(Activity.upcoming_id==x.id)).id if s.scalar(select(Activity).where(Activity.upcoming_id==x.id)) else None)) for x in rows if not club_id or x.club_id==club_id]
@app.post('/api/upcoming')
def new_upcoming(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);cid=as_id(data.get('club_id') or 0,'Club');title=str(data.get('title','')).strip()
 if not s.get(Club,cid) or not title:raise HTTPException(422,'Club and title required')
 x=Upcoming(club_id=cid,title=title,expected_date=str(data.get('expected_date','')),description=str(data.get('description','')),public=bool(data.get('public',False)));s.add(x);s.flush();audit(s,u,'upcoming_created','upcoming',x.id);s.commit();return up_dict(x)
@app.put('/api/upcoming/{uid}')
def edit_upcoming(uid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);x=s.get(Upcoming,uid)
 if not x:raise HTTPException(404,'Planned activity not found')
 for k in ['title','description','expected_date']:
  if k in data:setattr(x,k,str(data[k]))
 if 'public' in data:x.public=bool(data['public'])
 audit(s,u,'upcoming_updated','upcoming',uid);s.commit();return up_dict(x)
@app.delete('/api/upcoming/{uid}')
def delete_upcoming(uid:int,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);x=s.get(Upcoming,uid)
 if not x:raise HTTPException(404,'Planned activity not found')
 if s.scalar(select(Activity).where(Activity.upcoming_id==uid)):raise HTTPException(409,'Cannot remove converted planned activity')
 s.delete(x);audit(s,u,'upcoming_deleted','upcoming',uid);s.commit();return {'ok':True}
@app.post('/api/upcoming/{uid}/convert')
def convert_upcoming(uid:int,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);x=s.get(Upcoming,uid)
 if not x:raise HTTPException(404,'Planned activity not found')
 if s.scalar(select(Activity).where(Activity.upcoming_id==uid)):raise HTTPException(409,'This planned activity was already converted')
 a=Activity(owner_id=u.id,title=x.title,activity_type='3ZERO Club Activity',club_id=x.club_id,is_3zero=True,start_date=x.expected_date,description=x.description,academic_year=get_setting(s,'academic_year','2026/2027'),status='draft',upcoming_id=x.id);s.add(a);s.flush();s.add(Workflow(activity_id=a.id,user_id=u.id,action='converted_from_upcoming'));audit(s,u,'upcoming_converted','activity',a.id);s.commit();return activity_dict(a,s,True)

@app.get('/api/fields')
def fields(u:User=Depends(actor),s:Session=Depends(db)):
 rows=s.scalars(select(CustomField).order_by(CustomField.sort_order,CustomField.id)).all()
 return [dict(id=f.id,label=f.label,field_key=f.field_key,field_type=f.field_type,required=f.required,visible=f.visible,editable=f.editable,active=f.active,section=f.section,options=json.loads(f.options or '[]'),sort_order=f.sort_order) for f in rows if u.role=='admin' or (f.active and f.visible)]
@app.post('/api/fields')
def add_field(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);key=re.sub('[^a-z0-9_]','_',str(data.get('field_key','')).lower().strip())[:90];label=str(data.get('label','')).strip();kind=str(data.get('field_type','text'))
 if not key or not label or kind not in ('text','textarea','number','date','date_range','dropdown','multi_select','checkbox','url','file'):raise HTTPException(422,'Invalid field definition')
 if s.scalar(select(CustomField).where(CustomField.field_key==key)):raise HTTPException(409,'Field key already exists')
 f=CustomField(field_key=key,label=label,field_type=kind,required=bool(data.get('required',False)),visible=bool(data.get('visible',True)),editable=bool(data.get('editable',True)),active=True,section=str(data.get('section','Additional Information')),options=json.dumps(data.get('options',[])),sort_order=as_id(data.get('sort_order',100),'Sort order'));s.add(f);s.flush();audit(s,u,'field_created','field',f.id);s.commit();return {'id':f.id}
@app.put('/api/fields/{fid}')
def update_field(fid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);f=s.get(CustomField,fid)
 if not f:raise HTTPException(404,'Field not found')
 for k in ['label','section']:
  if k in data:setattr(f,k,str(data[k]))
 for k in ['required','visible','editable','active']:
  if k in data:setattr(f,k,bool(data[k]))
 if 'sort_order' in data:f.sort_order=as_id(data['sort_order'],'Sort order')
 if 'options' in data and f.field_type in ('dropdown','multi_select'):f.options=json.dumps(data['options'])
 audit(s,u,'field_updated','field',fid);s.commit();return {'ok':True}
@app.get('/api/dropdowns')
def dropdowns(u:User=Depends(actor),s:Session=Depends(db)):
 rows=s.scalars(select(DropdownOption).order_by(DropdownOption.sort_order,DropdownOption.id)).all()
 return [dict(id=o.id,category=o.category,value=o.value,active=o.active,sort_order=o.sort_order) for o in rows if u.role=='admin' or o.active]
@app.post('/api/dropdowns')
def add_dropdown(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);cat=str(data.get('category',''));v=str(data.get('value','')).strip()
 if cat not in ('activity_type','community','cluster') or not v:raise HTTPException(422,'Invalid category or value')
 if s.scalar(select(DropdownOption).where(DropdownOption.category==cat,DropdownOption.value==v)):raise HTTPException(409,'Option already exists')
 o=DropdownOption(category=cat,value=v,active=True,sort_order=as_id(data.get('sort_order',100),'Sort order'));s.add(o);s.flush();audit(s,u,'dropdown_added','option',o.id);s.commit();return {'id':o.id}
@app.put('/api/dropdowns/{oid}')
def update_dropdown(oid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);o=s.get(DropdownOption,oid)
 if not o:raise HTTPException(404,'Option not found')
 for k in ['value','active','sort_order']:
  if k in data:setattr(o,k,data[k])
 audit(s,u,'dropdown_updated','option',oid);s.commit();return {'ok':True}

@app.get('/api/users')
def users(q:str='',u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);rows=s.scalars(select(User).order_by(User.name)).all()
 return [session_user_view(x) for x in rows if not q or q.lower() in (x.name+' '+x.email+' '+(x.student_id or '')).lower()]
@app.post('/api/users')
def add_user(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);email=str(data.get('email','')).lower().strip();name=str(data.get('name','')).strip();role=data.get('role','student');pw=str(data.get('password',''))
 if not name or not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',email) or role not in ('student','lecturer','reviewer','admin') or len(pw)<12:raise HTTPException(422,'Valid name, email, role and password (12+ characters) required')
 if s.scalar(select(User).where(User.email==email)):raise HTTPException(409,'Email is already used')
 x=User(email=email,name=name,role=role,student_id=str(data.get('student_id','')),password_hash=pwd_hash(pw),active=True);s.add(x);s.flush();audit(s,u,'user_created','user',x.id);s.commit();return session_user_view(x)
@app.put('/api/users/{uid}')
def update_user(uid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);x=s.get(User,uid)
 if not x:raise HTTPException(404,'User not found')
 if uid==u.id and ('active' in data and not data['active'] or 'role' in data and data['role']!='admin'):raise HTTPException(409,'Cannot remove your own administrator access')
 if x.role=='admin' and ('role' in data and data['role']!='admin' or 'active' in data and not data['active']):
  count=s.scalar(select(func.count()).select_from(User).where(User.role=='admin',User.active==True))
  if count<=1:raise HTTPException(409,'Cannot disable the last administrator')
 for k in ['name','student_id']:
  if k in data:setattr(x,k,str(data[k]))
 if 'role' in data:
  if data['role'] not in ('student','lecturer','reviewer','admin'):raise HTTPException(422,'Invalid role')
  x.role=data['role']
 if 'active' in data:x.active=bool(data['active'])
 if data.get('password'):
  if len(data['password'])<12:raise HTTPException(422,'Password must be 12 characters or longer')
  x.password_hash=pwd_hash(data['password'])
  for active_session in s.scalars(select(LoginSession).where(LoginSession.user_id==uid)).all():s.delete(active_session)
 audit(s,u,'user_updated','user',uid);s.commit();return session_user_view(x)
@app.put('/api/profile')
def profile(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 if 'name' in data and len(str(data['name']).strip())>=2:u.name=str(data['name']).strip()
 audit(s,u,'profile_updated','user',u.id);s.commit();return session_user_view(u)
@app.get('/api/notifications')
def notifications(u:User=Depends(actor),s:Session=Depends(db)):
 return [dict(id=n.id,title=n.title,body=n.body,href=n.href,seen=n.seen,created_at=n.created_at) for n in s.scalars(select(Notice).where(Notice.user_id==u.id).order_by(Notice.id.desc())).all()]
@app.post('/api/notifications/{nid}/read')
def notice_read(nid:int,u:User=Depends(actor),s:Session=Depends(db)):
 n=s.get(Notice,nid)
 if not n or n.user_id!=u.id:raise HTTPException(404,'Notification not found')
 n.seen=True;s.commit();return {'ok':True}
@app.get('/api/settings')
def read_settings(u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);return settings(s)
@app.put('/api/settings')
def update_settings(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 for k in ('system_name','academic_year','max_upload_mb','public_activities','notifications','demo_mode'):
  if k in data:
   v=str(data[k]).lower() if isinstance(data[k],bool) else str(data[k])
   if k=='max_upload_mb' and (not v.isdigit() or int(v)>50 or int(v)<1):raise HTTPException(422,'Upload limit must be 1–50 MB')
   obj=s.get(Setting,k)
   if obj:obj.value=v
   else:s.add(Setting(key=k,value=v))
 audit(s,u,'settings_updated','settings','',data);s.commit();return settings(s)

@app.post('/api/activities/{aid}/files')
async def upload(aid:int,kind:str=Form('evidence'),file:UploadFile=File(...),u:User=Depends(actor),s:Session=Depends(db)):
 a=s.get(Activity,aid)
 if not a or not editable(a,u):raise HTTPException(403,'Activity cannot be edited')
 is_custom = kind.startswith('custom_') and s.scalar(select(CustomField).where(CustomField.field_key==kind[7:],CustomField.field_type=='file',CustomField.active==True)) is not None
 if kind not in ('evidence','proposal') and not is_custom:raise HTTPException(422,'Unknown file kind')
 name=Path(file.filename or 'attachment').name[:180];ext=Path(name).suffix.lower()
 mime=file.content_type or ''
 if mime not in ALLOWED_TYPES or ext not in (('.jpg','.jpeg') if mime=='image/jpeg' else (ALLOWED_TYPES[mime],)) or (kind=='proposal' and mime!='application/pdf'):raise HTTPException(422,'Only PDF, PNG, JPG, DOCX are allowed; proposals must be PDF')
 limit=min(int(get_setting(s,'max_upload_mb','10')),50)*1024*1024
 contents=await file.read(limit+1)
 if len(contents)>limit:raise HTTPException(413,'File is too large')
 signature=contents[:12]
 valid= (mime=='application/pdf' and signature.startswith(b'%PDF-')) or (mime=='image/png' and signature.startswith(b'\x89PNG\r\n\x1a\n')) or (mime=='image/jpeg' and signature.startswith(b'\xff\xd8\xff')) or (mime.endswith('document') and signature.startswith(b'PK'))
 if valid and mime.endswith('document'):
  try:
   with zipfile.ZipFile(io.BytesIO(contents)) as docx:
    valid='[Content_Types].xml' in docx.namelist() and 'word/document.xml' in docx.namelist()
  except zipfile.BadZipFile:valid=False
 if not valid:raise HTTPException(422,'File contents do not match the allowed file format')
 key=secrets.token_hex(18)+ext;(UPLOADS/key).write_bytes(contents)
 x=Attachment(activity_id=aid,kind=kind,name=name,path=key,mime=mime,size=len(contents));s.add(x);s.flush()
 if is_custom:
  values=json.loads(a.custom_values or '{}');values[kind[7:]]=f'Internal attachment #{x.id}';a.custom_values=json.dumps(values,ensure_ascii=False)
 audit(s,u,'attachment_uploaded','activity',aid,{'file_id':x.id,'kind':kind});s.commit();return file_dict(x)
@app.get('/api/files/{fid}')
def download_file(fid:int,u:User=Depends(actor),s:Session=Depends(db)):
 f=s.get(Attachment,fid)
 if not f:raise HTTPException(404,'File not found')
 a=s.get(Activity,f.activity_id)
 if not a or (not can_review(u) and a.owner_id!=u.id):raise HTTPException(403,'Not allowed to access file')
 path=UPLOADS/f.path
 if not path.is_file():raise HTTPException(404,'Stored file is missing')
 return FileResponse(path,media_type=f.mime,filename=f.name,content_disposition_type='attachment')

@app.get('/api/reports')
def reports(year:str='',club_id:int=0,activity_type:str='',classification:str='',date_from:str='',date_to:str='',u:User=Depends(actor),s:Session=Depends(db)):
 must_review(u)
 rows=s.scalars(select(Activity).where(Activity.status=='approved')).all()
 rows=[a for a in rows if (not year or a.academic_year==year) and (not club_id or a.club_id==club_id) and (not activity_type or a.activity_type==activity_type) and (not classification or a.classification==classification) and (not date_from or a.start_date>=date_from) and (not date_to or a.start_date<=date_to)]
 months=defaultdict(int);by_type=defaultdict(int);clusters=defaultdict(lambda:dict(count=0,beneficiaries=0));
 for a in rows:
  months[a.start_date[:7] or 'Unscheduled']+=1;by_type[a.activity_type]+=1
  if a.club_id and s.get(Club,a.club_id):
   c=s.get(Club,a.club_id).cluster;clusters[c]['count']+=1;clusters[c]['beneficiaries']+=a.beneficiaries or 0
 return dict(summary=dict(activities=len(rows),usr=sum(a.classification=='USR' for a in rows),ktp=sum(a.classification=='KTP' for a in rows),zero=sum(a.is_3zero for a in rows),research=sum(a.activity_type=='Research Activity' for a in rows),committee=sum(a.activity_type=='SCI Committee Activity' for a in rows),beneficiaries=sum(a.beneficiaries or 0 for a in rows),external_fund=round(sum(a.external_fund or 0 for a in rows),2),own_fund=round(sum(a.own_fund or 0 for a in rows),2)),months=[{'label':k,'count':v} for k,v in sorted(months.items())],types=[{'label':k,'count':v} for k,v in sorted(by_type.items())],clusters=[{'label':k,**v} for k,v in clusters.items()],sources=[activity_dict(a,s,True) for a in rows])

def export_rows(s,kind,year='',club_id=0,cluster=''):
 if kind=='usr':
  apps=s.scalars(select(Activity).where(Activity.status=='approved',Activity.classification.in_(['USR','KTP'])).order_by(Activity.start_date,Activity.id)).all()
  apps=[a for a in apps if (not year or a.academic_year==year) and (not club_id or a.club_id==club_id)]
  rows=[]
  for i,a in enumerate(apps,1):
   ev=s.scalar(select(Attachment).where(Attachment.activity_id==a.id,Attachment.kind=='evidence'))
   proposal=s.scalar(select(Attachment).where(Attachment.activity_id==a.id,Attachment.kind=='proposal'))
   rows.append([i,a.title,a.classification,a.start_date+(' to '+a.end_date if a.end_date and a.end_date!=a.start_date else ''),a.in_charge,a.social_url,a.evidence_url or (f'Internal attachment #{ev.id}' if ev else ''),a.community,float(a.external_fund or 0),float(a.own_fund or 0),int(a.beneficiaries or 0),a.description,(f'Internal attachment #{proposal.id}' if proposal else ''),a.dd_remark,a.complete_followup,a.dvca_plan,a.university_plan,a.shift])
  return USR_COLS,rows,[a.id for a in apps]
 cs=s.scalars(select(Club).order_by(Club.name)).all();cs=[c for c in cs if (not club_id or c.id==club_id) and (not cluster or c.cluster==cluster)]
 rows=[];sources=[]
 for idx,c in enumerate(cs,1):
  aa=s.scalars(select(Activity).where(Activity.club_id==c.id,Activity.status=='approved').order_by(Activity.start_date)).all();aa=[a for a in aa if not year or a.academic_year==year]
  ms=s.scalars(select(Membership).where(Membership.club_id==c.id,Membership.active==True)).all();ups=s.scalars(select(Upcoming).where(Upcoming.club_id==c.id)).all()
  members='; '.join(f'{s.get(User,m.user_id).name} / {s.get(User,m.user_id).student_id or "–"}' for m in ms if s.get(User,m.user_id))
  upcoming='; '.join(f'{x.title} ({x.expected_date or "TBD"})' for x in ups)
  rows.append([idx,c.advisor,c.name,c.club_code,c.cluster,'; '.join(f'{a.title} ({a.start_date})' for a in aa),members,c.model,upcoming]);sources.append(c.id)
 return CLUB_COLS,rows,sources

def safe_cell(v):
 if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')):return "'"+v
 return v if v is not None else ''
@app.get('/api/exports/preview')
def export_preview(kind:str='usr',year:str='',club_id:int=0,cluster:str='',u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 if kind not in ('usr','club'):raise HTTPException(422,'Unknown export type')
 columns,rows,sources=export_rows(s,kind,year,club_id,cluster)
 return {'columns':columns,'rows':rows,'source_ids':sources,'count':len(rows),'kind':kind,'year':year,'notice':'Official approved-only record. Source IDs are available in the admin preview.'}
@app.get('/api/exports/download')
def export_download(kind:str='usr',fmt:str='csv',year:str='',club_id:int=0,cluster:str='',u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 if kind not in ('usr','club') or fmt not in ('csv','xlsx'):raise HTTPException(422,'Invalid export parameters')
 columns,rows,sources=export_rows(s,kind,year,club_id,cluster)
 label='USR_KTP' if kind=='usr' else '3ZERO_Clubs'
 filename=f'SCI_{label}_{(year or "AllYears").replace("/","-")}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.{fmt}'
 audit(s,u,'export_download','report',kind,{'format':fmt,'year':year,'club_id':club_id,'cluster':cluster,'rows':len(rows),'schema':'v1'});s.commit()
 if fmt=='csv':
  out=io.StringIO();w=csv.writer(out);w.writerow(columns);w.writerows([[safe_cell(c) for c in row] for row in rows]);data=out.getvalue().encode('utf-8-sig')
  return Response(content=data,media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename="{filename}"'})
 wb=Workbook();ws=wb.active;ws.title='Official record';ws.append(columns)
 for row in rows:ws.append([safe_cell(c) for c in row])
 ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
 for c in ws[1]:c.fill=PatternFill('solid',fgColor='237346');c.font=Font(color='FFFFFF',bold=True);c.alignment=Alignment(vertical='center',wrap_text=True)
 ws.row_dimensions[1].height=35
 for idx,col in enumerate(columns,1):ws.column_dimensions[get_column_letter(idx)].width=min(55,max(15,len(col)*0.68))
 for row in ws.iter_rows(min_row=2):
  for cell in row:cell.alignment=Alignment(vertical='top',wrap_text=True)
 output=io.BytesIO();wb.save(output);output.seek(0)
 return StreamingResponse(output,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename="{filename}"'})
@app.get('/api/audit')
def audit_list(u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);rows=s.scalars(select(Audit).order_by(Audit.id.desc()).limit(100)).all();return [dict(id=x.id,actor=s.get(User,x.user_id).name if x.user_id and s.get(User,x.user_id) else 'System',action=x.action,entity=x.entity,entity_id=x.entity_id,details=x.details,created_at=x.created_at) for x in rows]

# V3.2 additive proposal-first routes are registered before the SPA catch-all.
from .proposal_api import router as proposal_router
app.include_router(proposal_router)
from .ecosystem_api import router as ecosystem_router
app.include_router(ecosystem_router)
from .campus_api import router as campus_router
app.include_router(campus_router)

# V4.2 installable local app. The service worker caches public static assets ONLY.
@app.get('/manifest.webmanifest')
def sci_manifest():return FileResponse(BASE/'static'/'manifest.webmanifest',media_type='application/manifest+json')
@app.get('/sw.js')
def sci_worker():return FileResponse(BASE/'static'/'sw.js',media_type='text/javascript',headers={'Service-Worker-Allowed':'/'})
@app.get('/offline.html')
def offline_page():return FileResponse(BASE/'static'/'offline.html',media_type='text/html')

# SPA fallback; the API remains separately protected above.
@app.get('/{full_path:path}',response_class=HTMLResponse)
def frontend(full_path:str=''):
 if full_path.startswith('api/') or full_path.startswith('static/'):raise HTTPException(404)
 return FileResponse(BASE/'static'/'index.html')

from . import campus_models  # register new additive tables before create_all
init_db()
from .ecosystem_models import migrate_ecosystem_schema
migrate_ecosystem_schema()

# SCI Connect V3.6: best-effort local in-app reminder dispatch while the
# application is running. This does not claim to send email or run while the
# Windows command window is closed. ReminderSent keys make it idempotent.
import asyncio as _sci_asyncio
import logging as _sci_logging

@app.on_event('startup')
async def _sci_reminder_start():
 async def sweep():
  while True:
   try:
    from .ecosystem_api import run_reminders
    with SessionLocal() as session:run_reminders(session)
   except Exception:
    _sci_logging.exception('SCI reminder sweep failed; retrying on the next interval')
   await _sci_asyncio.sleep(3600)
 app.state.sci_reminder_task=_sci_asyncio.create_task(sweep())

@app.on_event('shutdown')
async def _sci_reminder_stop():
 t=getattr(app.state,'sci_reminder_task',None)
 if t:
  t.cancel()
  try:await t
  except _sci_asyncio.CancelledError:pass
