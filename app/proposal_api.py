"""SCI Connect V3.2 proposal-first APIs, isolated from V3.1 legacy activity routes.

All writes use the V3.1 CSRF/session dependency, persistent SQLAlchemy transactions,
role checks, optimistic version checks, append-only decisions and notifications.
"""
import csv, hashlib, io, json, re, secrets, zipfile
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form
from fastapi.responses import Response, FileResponse, StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from .db import User, Club, Membership, Activity, Attachment, SessionLocal, UPLOADS, now
from .proposal_models import (EventProposal, ProposalVersion, ProposalReview,
 ProposalAttachment, ApprovedEvent, PostEventReport, ReportVerification,
 FAQArticle, ExportRun, ExcelImportBatch, ExcelImportRow)
from .main import (db, actor, must_admin, audit, notify, get_setting,
 USR_COLS, CLUB_COLS, export_rows, safe_cell, valid_url)

router=APIRouter(prefix='/api',tags=['SCI proposals'])

# Source labels transcribed from original 2025/2026 institutional worksheets.
SOURCE_2026=[
 'NO.','NAME OF USR PROGRAM/ ACTIVITIES','USR/KTP','Date of the event',
 'Incharge Person','The Facebook Link','ATTACHMENT (LINK TO EVIDENCE FOR USR PROGRAM)',
 'COMMUNITY/ INDUSTRY','AMOUNT OF EXTERNAL FUND (RM)','AMOUNT OF OWN FUND (RM)',
 'No of external communities benefiting (ONLY NUMBER)','3ZERO','Proposal Paper',
 'DD Remark','Complete and followup\nResponse: (DD)',
 'DVCA: Update status of Statigic Plan\nResponse: Liliana',
 'University: Update status of Statigic Plan\nResponse: Liliana','SHIFT 1 -3 '
]
SOURCE_2025=[
 'NO.','NAME OF USR PROGRAM/ ACTIVITIES','USR/KTP','Date of the event',
 'Incharge Person','ATTACHMENT (LINK TO EVIDENCE FOR USR PROGRAM)',
 'COMMUNITY/ INDUSTRY','AMOUNT OF EXTERNAL FUND (RM)','AMOUNT OF OWN FUND (RM)',
 'No of external communities benefiting (ONLY NUMBER)','Description',
 'Update status of Statigic Plan'
]
TEMPLATES={'source_2026':SOURCE_2026,'source_2025':SOURCE_2025,'legacy_usr':USR_COLS,'club':CLUB_COLS}
EDITABLE={'title','category','classification_requested','is_3zero','club_id',
 'academic_year','start_at','end_at','venue','target_group','estimated_beneficiaries',
 'estimated_external_fund','estimated_own_fund','person_in_charge','organizer_email',
 'organization','adviser','venue_mode','capacity','expected_participants',
 'alternative_dates','logistics','rationale','objectives','agenda','outcomes_expected',
 'success_indicators','target_community','budget_items','partners','risk_plan',
 'consent_plan','declaration','public','proposal_note','supporting_organizers'}
TEXT_LIMITS={'title':220,'category':100,'venue':200,'target_group':150,
 'academic_year':30,'classification_requested':20,'start_at':35,'end_at':35}
ADMIN_ROLES=('admin','reviewer')

def text(v,maxlen=2000):return str(v or '').strip()[:maxlen]
def money(value):
 try:n=Decimal(str(value or '0'))
 except InvalidOperation:raise HTTPException(422,'Amounts must be valid numbers')
 if not n.is_finite() or n<0 or n>Decimal('1000000000'):raise HTTPException(422,'Amount out of range')
 return float(n.quantize(Decimal('0.01')))
def count(value):
 try:
  if isinstance(value,bool) or '.' in str(value or 0):raise ValueError()
  n=int(value or 0)
 except (ValueError,TypeError):raise HTTPException(422,'Beneficiary and participant counts must be whole numbers')
 if n<0 or n>1000000000:raise HTTPException(422,'Count out of range')
 return n

MY=ZoneInfo('Asia/Kuala_Lumpur')
def dt(v):
 try:
  d=datetime.fromisoformat(str(v).replace('Z','+00:00'))
  return d.replace(tzinfo=MY) if d.tzinfo is None else d
 except (ValueError,TypeError):raise HTTPException(422,'Use a valid ISO event date/time')

def is_owner(u,p):return p.owner_id==u.id
def may_view(u,p):return is_owner(u,p) or u.role in ADMIN_ROLES
def check_access(u,p):
 if not p:raise HTTPException(404,'Proposal not found')
 if not may_view(u,p):raise HTTPException(403,'This proposal belongs to another organizer')
def has_ended(p):
 try:return dt(p.end_at or p.start_at)<datetime.now(MY)
 except HTTPException:return False
def check_read(s,u,p):
 """Owner, SCI staff, or the lecturer who was asked to endorse this proposal (read only)."""
 if p:
  from .campus_models import Endorsement
  if s.scalar(select(Endorsement).where(Endorsement.proposal_id==p.id,Endorsement.endorser_id==u.id)):return
 check_access(u,p)
def notify_registrants(s,event_id,title,body):
 from .ecosystem_models import EventRegistration
 for r in s.scalars(select(EventRegistration).where(EventRegistration.event_id==event_id,EventRegistration.status=='registered')).all():
  notify(s,r.user_id,title,body,f'/portal/tickets/{r.id}')
def may_write(u,p):return is_owner(u,p) and p.status in ('draft','changes_requested') or u.role=='admin' and p.status=='draft'

def json_d(v):
 try:return json.loads(v or '{}')
 except (ValueError,TypeError):return {}

def proposal_data(p,s,details=False):
 c=s.get(Club,p.club_id) if p.club_id else None
 owner=s.get(User,p.owner_id)
 a=dict(id=p.id,ref=p.ref,title=p.title,category=p.category,
  classification_requested=p.classification_requested,classification_final=p.classification_final,
  is_3zero=p.is_3zero,club_id=p.club_id,club_name=c.name if c else '',
  club_code=c.club_code if c else '',cluster=c.cluster if c else '',advisor=c.advisor if c else '',
  academic_year=p.academic_year,start_at=p.start_at,end_at=p.end_at,
  venue=p.venue,target_group=p.target_group,estimated_beneficiaries=p.estimated_beneficiaries,
  estimated_external_fund=p.estimated_external_fund,estimated_own_fund=p.estimated_own_fund,
  owner_id=p.owner_id,owner_name=owner.name if owner else '',owner_role=owner.role if owner else '',
  status=p.status,event_status=p.event_status,report_status=p.report_status,
  version=p.version,public=p.public,created_at=p.created_at,updated_at=p.updated_at,
  submitted_at=p.submitted_at,decided_at=p.decided_at)
 if details:
  a['details']=json_d(p.payload)
  a['history']=[dict(action=v.to_status,from_status=v.from_status,comment=v.comment,
   conditions=v.conditions,actor=s.get(User,v.actor_id).name if s.get(User,v.actor_id) else 'SCI',created_at=v.created_at)
   for v in s.scalars(select(ProposalReview).where(ProposalReview.proposal_id==p.id).order_by(ProposalReview.id)).all()]
  a['attachments']=[dict(id=f.id,kind=f.kind,name=f.name,size=f.size,href=f'/api/proposal-files/{f.id}')
    for f in s.scalars(select(ProposalAttachment).where(ProposalAttachment.proposal_id==p.id)).all()]
  event=s.scalar(select(ApprovedEvent).where(ApprovedEvent.proposal_id==p.id))
  if event:
   report=s.scalar(select(PostEventReport).where(PostEventReport.event_id==event.id))
   a['event_id']=event.id
   a['post_report']=report_data(report) if report else None
 return a

def report_data(r):
 if not r:return None
 return dict(id=r.id,event_id=r.event_id,status=r.status,version=r.version,
  details=json_d(r.payload),actual_start=r.actual_start,actual_end=r.actual_end,
  actual_venue=r.actual_venue,beneficiaries=r.beneficiaries,
  external_fund=r.external_fund,own_fund=r.own_fund,outcome=r.outcome,
  social_url=r.social_url,submitted_at=r.submitted_at,verified_at=r.verified_at,
  activity_id=r.activity_id)

def apply_data(p,data,s,u):
 if not isinstance(data,dict):raise HTTPException(422,'A JSON object is required')
 unknown=set(data)-EDITABLE-{'version'}
 if unknown:raise HTTPException(422,'Unknown proposal fields: '+', '.join(sorted(unknown)[:5]))
 body=json_d(p.payload)
 for k,v in data.items():
  if k in ('version',):continue
  if k=='title':p.title=text(v,220)
  elif k=='category':p.category=text(v,100)
  elif k=='classification_requested':
   if v not in ('USR','KTP','Neither',''):raise HTTPException(422,'Invalid requested USR/KTP classification')
   p.classification_requested=v
  elif k=='is_3zero':p.is_3zero=bool(v)
  elif k=='club_id':
   if v in (None,'',0):p.club_id=None
   else:
    try:c=s.get(Club,int(v))
    except (TypeError,ValueError):raise HTTPException(422,'Invalid 3ZERO club')
    if not c or not c.active:raise HTTPException(422,'Club does not exist or is inactive')
    # Lecturer or admin may propose an academic collaboration; students must belong to club.
    if u.role=='student' and not s.scalar(select(Membership).where(Membership.club_id==c.id,Membership.user_id==u.id,Membership.active==True)):
     raise HTTPException(403,'You are not a member of that 3ZERO club')
    p.club_id=c.id
  elif k in ('start_at','end_at'):setattr(p,k,text(v,35))
  elif k=='venue':p.venue=text(v,200)
  elif k=='target_group':p.target_group=text(v,150)
  elif k=='academic_year':p.academic_year=text(v,30)
  elif k=='estimated_beneficiaries':p.estimated_beneficiaries=count(v)
  elif k in ('estimated_external_fund','estimated_own_fund'):setattr(p,k,money(v))
  elif k=='public':p.public=bool(v)
  elif k=='budget_items':
   if not isinstance(v,list) or len(v)>80:raise HTTPException(422,'Budget items must be a list of up to 80 rows')
   total=Decimal('0')
   for item in v:
    if not isinstance(item,dict):raise HTTPException(422,'Invalid itemized budget row')
    try:
     qty=Decimal(str(item.get('quantity') or 0)); unit=Decimal(str(item.get('unit_price') or 0))
    except (InvalidOperation, ValueError, TypeError):
     raise HTTPException(422,'Each budget quantity and unit price must be numeric')
    if not qty.is_finite() or not unit.is_finite() or qty<0 or unit<0 or qty>100000 or unit>100000000:
     raise HTTPException(422,'Budget item is out of range')
    total+=qty*unit
   if total>Decimal('1000000000'):raise HTTPException(422,'Budget too large')
   body[k]=v
  elif k=='declaration':body[k]=bool(v)
  elif k=='organizer_email':
   if v and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$',str(v)):raise HTTPException(422,'Invalid organizer email')
   body[k]=text(v,200)
  else:body[k]=text(v,6000)
 if not p.is_3zero:p.club_id=None
 if p.is_3zero and p.club_id:
  club=s.get(Club,p.club_id)
  if not club or not club.active:raise HTTPException(422,'3ZERO club inactive')
 p.payload=json.dumps(body,ensure_ascii=False)
 p.updated_at=now()

def validate_submit(p):
 body=json_d(p.payload);missing=[]
 for key,label,val in [('title','Event title',p.title),('category','Category',p.category),
  ('start_at','Event start',p.start_at),('end_at','Event end',p.end_at),
  ('venue','Proposed venue',p.venue),('rationale','Rationale',body.get('rationale')),
  ('objectives','Objectives',body.get('objectives')),('agenda','Programme or agenda',body.get('agenda')),
  ('organizer_email','Contact email',body.get('organizer_email'))]:
  if not str(val or '').strip():missing.append(label)
 if p.is_3zero and not p.club_id:missing.append('3ZERO club')
 if not body.get('declaration'):missing.append('Applicant declaration')
 if missing:raise HTTPException(422,{'fields':[v+' is required' for v in missing]})
 if dt(p.end_at)<=dt(p.start_at):raise HTTPException(422,'End must be after start')

def add_review(s,p,u,to_status,comment='',conditions=''):
 s.add(ProposalReview(proposal_id=p.id,actor_id=u.id,from_status=p.status,to_status=to_status,
  comment=text(comment,3000),conditions=text(conditions,3000)))
 p.status=to_status;p.version+=1;p.updated_at=now()

@router.get('/proposals')
def proposals(scope:str='mine',status:str='',q:str='',u:User=Depends(actor),s:Session=Depends(db)):
 if scope=='all' and u.role not in ADMIN_ROLES:raise HTTPException(403,'Review access required')
 stmt=select(EventProposal).order_by(EventProposal.id.desc())
 if scope!='all':stmt=stmt.where(EventProposal.owner_id==u.id)
 rows=s.scalars(stmt).all()
 return [proposal_data(p,s) for p in rows if (not status or p.status==status) and (not q or q.lower() in (p.title+' '+(p.ref or '')).lower())]

@router.get('/proposals/overview')
def overview(u:User=Depends(actor),s:Session=Depends(db)):
 rows=s.scalars(select(EventProposal) if u.role in ADMIN_ROLES else select(EventProposal).where(EventProposal.owner_id==u.id)).all()
 return dict(total=len(rows),draft=sum(p.status=='draft' for p in rows),pending=sum(p.status in ('submitted','in_review','resubmitted') for p in rows),
  changes=sum(p.status=='changes_requested' for p in rows),approved=sum(p.status=='approved' for p in rows),
  reports_due=sum(p.status=='approved' and p.report_status=='awaiting_submission' for p in rows),
  verified=sum(p.report_status=='verified' for p in rows),recent=[proposal_data(p,s) for p in rows[-6:][::-1]])

@router.post('/proposals')
def create_proposal(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 if u.role not in ('student','lecturer','admin'):raise HTTPException(403,'Your account cannot submit proposals')
 p=EventProposal(owner_id=u.id,academic_year=get_setting(s,'academic_year','2026/2027'))
 s.add(p);apply_data(p,data,s,u);s.flush()
 p.ref=f'SCI-PR-{datetime.now().year}-{p.id:05d}'
 s.add(ProposalReview(proposal_id=p.id,actor_id=u.id,to_status='draft',comment='Proposal draft created'))
 audit(s,u,'proposal_created','proposal',p.id);s.commit();return proposal_data(p,s,True)

@router.get('/proposals/{pid}')
def get_proposal(pid:int,u:User=Depends(actor),s:Session=Depends(db)):
 p=s.get(EventProposal,pid);check_read(s,u,p);return proposal_data(p,s,True)

@router.patch('/proposals/{pid}')
def edit_proposal(pid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 p=s.get(EventProposal,pid);check_access(u,p)
 if not may_write(u,p):raise HTTPException(409,'Proposal is locked until changes are requested')
 if data.get('version')!=p.version:raise HTTPException(409,'Proposal was changed elsewhere; reload before saving')
 apply_data(p,data,s,u);p.version+=1
 audit(s,u,'proposal_saved','proposal',p.id);s.commit();return proposal_data(p,s,True)

@router.post('/proposals/{pid}/submit')
def submit_proposal(pid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 p=s.get(EventProposal,pid);check_access(u,p)
 if not is_owner(u,p) or p.status not in ('draft','changes_requested'):raise HTTPException(409,'Only your draft/revision may be submitted')
 if data.get('version')!=p.version:raise HTTPException(409,'Proposal version changed')
 validate_submit(p)
 newstatus='resubmitted' if p.status=='changes_requested' else 'submitted'
 # Snapshot the canonical payload and header fields that were actually submitted.
 s.add(ProposalVersion(proposal_id=p.id,version=p.version,
  snapshot=json.dumps(proposal_data(p,s,False)|{'details':json_d(p.payload)},ensure_ascii=False),created_by=u.id))
 add_review(s,p,u,newstatus,'Submitted for SCI review')
 if newstatus=='resubmitted':
  # The content may have changed, so any earlier adviser decision must be made again.
  from .campus_models import Endorsement
  for e in s.scalars(select(Endorsement).where(Endorsement.proposal_id==p.id,Endorsement.status!='pending')).all():
   e.status='pending';e.updated_at=now()
   notify(s,e.endorser_id,'SCI endorsement requested again',p.ref+' · '+p.title,'/portal/endorsements')
 p.submitted_at=now()
 for reviewer in s.scalars(select(User).where(User.role.in_(ADMIN_ROLES),User.active==True)).all():
  notify(s,reviewer.id,'New SCI event proposal',p.ref+' · '+p.title,f'/admin/proposals/{p.id}/review')
 audit(s,u,'proposal_submitted','proposal',p.id);s.commit();return proposal_data(p,s,True)

@router.get('/reviews/inbox')
def review_inbox(u:User=Depends(actor),s:Session=Depends(db)):
 if u.role not in ADMIN_ROLES:raise HTTPException(403,'Review access required')
 rows=s.scalars(select(EventProposal).where(EventProposal.status.in_(['submitted','resubmitted','in_review'])).order_by(EventProposal.submitted_at,EventProposal.id)).all()
 return [proposal_data(p,s) for p in rows]

@router.post('/proposals/{pid}/decision')
def proposal_decision(pid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 if u.role not in ADMIN_ROLES:raise HTTPException(403,'Review access required')
 p=s.get(EventProposal,pid)
 if not p:raise HTTPException(404,'Proposal not found')
 if p.owner_id==u.id:raise HTTPException(403,'You cannot approve or review your own proposal')
 if p.status not in ('submitted','resubmitted','in_review'):raise HTTPException(409,'Proposal is not awaiting review')
 if data.get('version')!=p.version:raise HTTPException(409,'Review version conflict; refresh')
 decision=data.get('decision');comment=text(data.get('comment'),3000);conditions=text(data.get('conditions'),3000)
 if decision not in ('approved','rejected','changes_requested'):raise HTTPException(422,'Invalid decision')
 if u.role!='admin' and decision in ('approved','rejected'):raise HTTPException(403,'Final decisions require an SCI administrator')
 if decision!='approved' and len(comment)<5:raise HTTPException(422,'Explain requested changes or rejection')
 if decision=='approved':
  # Optional SCI-configured adviser gate; default stays disabled for backward compatibility.
  if p.owner_id and s.get(User,p.owner_id).role=='student' and get_setting(s,'require_adviser_endorsement','false')=='true':
   from .campus_models import Endorsement
   endorsed=s.scalar(select(Endorsement).where(Endorsement.proposal_id==p.id,Endorsement.status=='endorsed'))
   if not endorsed:raise HTTPException(409,'SCI adviser endorsement is required before final approval')
  validate_submit(p)
  classification=data.get('classification',p.classification_requested)
  if classification not in ('USR','KTP','Neither',''):raise HTTPException(422,'Invalid official classification')
  p.classification_final=classification;p.decided_at=now();p.event_status='approved_upcoming';p.report_status='awaiting_submission'
  public=bool(data.get('publish',False))
  s.add(ApprovedEvent(proposal_id=p.id,status='approved_upcoming',public=public))
  p.public=public
 add_review(s,p,u,decision,comment,conditions)
 notify(s,p.owner_id,'SCI event proposal '+decision.replace('_',' '),p.ref+' · '+(comment or p.title),f'/portal/proposals/{p.id}')
 audit(s,u,'proposal_decision_'+decision,'proposal',p.id,{'classification':p.classification_final,'conditions':conditions})
 s.commit();return proposal_data(p,s,True)

@router.get('/public/upcoming')
def public_upcoming(s:Session=Depends(db)):
 rows=s.scalars(select(ApprovedEvent).where(ApprovedEvent.public==True,ApprovedEvent.status.in_(['approved_upcoming','scheduled'])).order_by(ApprovedEvent.id.desc())).all()
 return [dict(id=e.id,title=p.title,category=p.category,start_at=p.start_at,end_at=p.end_at,
  venue=p.venue,summary=text(json_d(p.payload).get('agenda'),300),club_id=p.club_id) for e in rows
   if (p:=s.get(EventProposal,e.proposal_id)) and p.status=='approved' and not has_ended(p)]

@router.get('/public/upcoming/{eid}')
def public_upcoming_detail(eid:int,s:Session=Depends(db)):
 e=s.get(ApprovedEvent,eid)
 if not e or not e.public or e.status not in ('approved_upcoming','scheduled'):
  raise HTTPException(404,'Public upcoming event not found')
 p=s.get(EventProposal,e.proposal_id)
 if not p or p.status!='approved':raise HTTPException(404,'Public upcoming event not found')
 c=s.get(Club,p.club_id) if p.club_id else None
 return dict(id=e.id,title=p.title,category=p.category,start_at=p.start_at,end_at=p.end_at,
  venue=p.venue,community=p.target_group,is_3zero=p.is_3zero,club_name=c.name if c else '',
  agenda=text(json_d(p.payload).get('agenda'),3000),status=e.status)

@router.get('/events')
def events(scope:str='mine',u:User=Depends(actor),s:Session=Depends(db)):
 if scope=='all' and u.role not in ADMIN_ROLES:raise HTTPException(403,'Staff access required')
 rows=s.scalars(select(ApprovedEvent).order_by(ApprovedEvent.id.desc())).all()
 return [dict(id=e.id,proposal=proposal_data(p,s),status=e.status,public=e.public,
  report=report_data(s.scalar(select(PostEventReport).where(PostEventReport.event_id==e.id)))) for e in rows
  if (p:=s.get(EventProposal,e.proposal_id)) and (scope=='all' or p.owner_id==u.id)]

@router.get('/events/{eid}')
def get_event(eid:int,u:User=Depends(actor),s:Session=Depends(db)):
 e=s.get(ApprovedEvent,eid)
 if not e:raise HTTPException(404,'Event not found')
 p=s.get(EventProposal,e.proposal_id);check_access(u,p)
 r=s.scalar(select(PostEventReport).where(PostEventReport.event_id==eid))
 return dict(id=e.id,proposal=proposal_data(p,s,True),status=e.status,public=e.public,report=report_data(r))

@router.post('/events/{eid}/status')
def event_status(eid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);e=s.get(ApprovedEvent,eid)
 if not e:raise HTTPException(404,'Event not found')
 if data.get('status') not in ('scheduled','postponed','cancelled'):raise HTTPException(422,'Invalid event status')
 if e.status in ('completed_verified','cancelled'):raise HTTPException(409,'Event already finalized')
 reason=text(data.get('reason'),800)
 if data['status'] in ('cancelled','postponed') and len(reason)<5:raise HTTPException(422,'Explain the change')
 e.status=data['status'];e.reason=reason;e.updated_at=now()
 p=s.get(EventProposal,e.proposal_id);p.event_status=e.status
 if e.status=='cancelled':
  p.report_status='not_applicable'
  # Free every room and equipment booking held for this event.
  from .campus_models import ResourceRequest
  for r in s.scalars(select(ResourceRequest).where(ResourceRequest.proposal_id==p.id,ResourceRequest.status.in_(['pending','approved']))).all():
   r.status='cancelled';r.review_note='Released automatically: event cancelled';r.decided_at=now()
 notify_registrants(s,e.id,'Event '+e.status,p.title+(' — '+reason if reason else ''))
 notify(s,p.owner_id,'SCI event schedule updated',f'{p.title}: {e.status} — {reason}',f'/portal/events/{e.id}')
 audit(s,u,'event_'+e.status,'event',e.id,reason);s.commit();return {'status':e.status}

@router.put('/events/{eid}/post-event-report')
def save_report(eid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 e=s.get(ApprovedEvent,eid)
 if not e:raise HTTPException(404,'Event not found')
 p=s.get(EventProposal,e.proposal_id);check_access(u,p)
 if not (is_owner(u,p) or u.role=='admin'):raise HTTPException(403,'Only the event organizer can report')
 if e.status in ('cancelled',):raise HTTPException(409,'Cancelled event cannot be reported as completed')
 r=s.scalar(select(PostEventReport).where(PostEventReport.event_id==eid))
 if not r:r=PostEventReport(event_id=eid,reporter_id=u.id,status='draft',version=1);s.add(r)
 if r.status not in ('draft','changes_requested'):raise HTTPException(409,'Submitted reports are locked for verification')
 if data.get('version',r.version)!=r.version:raise HTTPException(409,'Report version conflict')
 for k in ('actual_start','actual_end','actual_venue','outcome','social_url'):
  if k in data:setattr(r,k,text(data[k],5000 if k=='outcome' else 300))
 if r.social_url and not valid_url(r.social_url):raise HTTPException(422,'Public social URL must be HTTPS')
 for k in ('beneficiaries',):
  if k in data:setattr(r,k,count(data[k]))
 for k in ('external_fund','own_fund'):
  if k in data:setattr(r,k,money(data[k]))
 body=json_d(r.payload)
 for k in ('evidence_url','description','followup','actual_participants','objectives_met','report_note'):
  if k in data:body[k]=text(data[k],5000)
 if 'confirmed_held' in data:body['confirmed_held']=data['confirmed_held'] is True or str(data['confirmed_held']).lower()=='true'
 if body.get('evidence_url') and not valid_url(body['evidence_url']):raise HTTPException(422,'Evidence URL must be HTTPS')
 r.payload=json.dumps(body,ensure_ascii=False);r.version+=1;r.updated_at=now()
 p.report_status=r.status
 audit(s,u,'post_report_saved','event',eid);s.commit();return report_data(r)

@router.post('/post-event-reports/{rid}/submit')
def submit_report(rid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 r=s.get(PostEventReport,rid)
 if not r:raise HTTPException(404,'Post-event report not found')
 e=s.get(ApprovedEvent,r.event_id);p=s.get(EventProposal,e.proposal_id);check_access(u,p)
 if not is_owner(u,p) or r.status not in ('draft','changes_requested'):raise HTTPException(409,'Report cannot be submitted')
 if data.get('version')!=r.version:raise HTTPException(409,'Report version conflict')
 if not r.actual_start or not r.actual_end or not r.outcome.strip():raise HTTPException(422,'Actual dates and outcomes are required')
 if not json_d(r.payload).get('confirmed_held'):raise HTTPException(422,'Confirm that the event actually took place')
 if dt(r.actual_end)<dt(r.actual_start):raise HTTPException(422,'Invalid event date range')
 if dt(r.actual_end)>datetime.now(MY):raise HTTPException(422,'An event cannot be reported completed before it ends')
 uploads=s.scalars(select(ProposalAttachment).where(ProposalAttachment.report_id==r.id,ProposalAttachment.kind=='evidence')).all()
 if not uploads and not json_d(r.payload).get('evidence_url'):raise HTTPException(422,'Evidence file or HTTPS evidence URL required')
 r.status='submitted';r.version+=1;r.submitted_at=now();p.report_status='submitted';e.status='completed_unverified';p.event_status='completed_unverified'
 for x in s.scalars(select(User).where(User.role=='admin',User.active==True)).all():notify(s,x.id,'Post-event report awaiting verification',p.title,f'/admin/post-event-reviews')
 audit(s,u,'post_report_submitted','report',r.id);s.commit();return report_data(r)

@router.get('/post-event-reviews')
def post_reviews(u:User=Depends(actor),s:Session=Depends(db)):
 if u.role not in ADMIN_ROLES:raise HTTPException(403,'Reviewer access required')
 rs=s.scalars(select(PostEventReport).where(PostEventReport.status=='submitted')).all()
 return [dict(**report_data(r),title=s.get(EventProposal,s.get(ApprovedEvent,r.event_id).proposal_id).title) for r in rs]

@router.post('/post-event-reports/{rid}/verify')
def verify_report(rid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);r=s.get(PostEventReport,rid)
 if not r:raise HTTPException(404,'Report not found')
 e=s.get(ApprovedEvent,r.event_id);p=s.get(EventProposal,e.proposal_id)
 if p.owner_id==u.id:raise HTTPException(403,'Self-verification is prohibited')
 if r.status!='submitted':raise HTTPException(409,'Report is not waiting for verification')
 if data.get('version')!=r.version:raise HTTPException(409,'Report version conflict')
 decision=data.get('decision');comment=text(data.get('comment'),1000)
 if decision not in ('verified','changes_requested'):raise HTTPException(422,'Invalid report decision')
 if decision=='changes_requested' and len(comment)<5:raise HTTPException(422,'State the missing evidence or correction')
 if decision=='verified':
  if r.activity_id:raise HTTPException(409,'Already verified')
  body=json_d(r.payload);pbody=json_d(p.payload)
  a=Activity(owner_id=p.owner_id,title=p.title,activity_type=p.category,
   club_id=p.club_id,start_date=r.actual_start[:10],end_date=r.actual_end[:10],
   in_charge=text(pbody.get('person_in_charge') or s.get(User,p.owner_id).name,180),
   social_url=r.social_url,evidence_url=body.get('evidence_url',''),
   community=p.target_group,external_fund=r.external_fund,own_fund=r.own_fund,
   beneficiaries=r.beneficiaries,description=r.outcome,status='approved',
   is_3zero=p.is_3zero,classification=p.classification_final if p.classification_final in ('USR','KTP') else '',
   academic_year=p.academic_year,is_public=bool(e.public),approved_at=now())
  s.add(a);s.flush();
  for f in s.scalars(select(ProposalAttachment).where(ProposalAttachment.proposal_id==p.id)).all():
   if (f.kind=='evidence' and f.report_id==r.id) or (f.kind=='proposal' and f.report_id is None):
    s.add(Attachment(activity_id=a.id,kind=f.kind,name=f.name,path=f.path,mime=f.mime,size=f.size))
  r.activity_id=a.id;r.verified_at=now();e.status='completed_verified';p.event_status='completed_verified'
 r.status=decision;r.version+=1;p.report_status=decision
 s.add(ReportVerification(report_id=r.id,actor_id=u.id,status=decision,comment=comment))
 notify(s,p.owner_id,'Post-event report '+decision.replace('_',' '),comment or p.title,f'/portal/events/{e.id}')
 audit(s,u,'post_report_'+decision,'report',r.id,{'activity_id':r.activity_id});s.commit();return report_data(r)

# Restrict uploads to authorized proposer/admin. Keep files in the existing protected upload directory.
@router.post('/proposals/{pid}/files')
async def proposal_upload(pid:int,kind:str=Form('proposal'),file:UploadFile=File(...),report_id:int=Form(0),
 u:User=Depends(actor),s:Session=Depends(db)):
 p=s.get(EventProposal,pid);check_access(u,p)
 if not is_owner(u,p) and u.role!='admin':raise HTTPException(403,'Not an organizer')
 if kind not in ('proposal','supporting','agenda','evidence'):raise HTTPException(422,'Unsupported attachment type')
 if kind!='evidence' and p.status not in ('draft','changes_requested'):raise HTTPException(409,'Proposal documents are locked')
 if kind=='evidence':
  r=s.get(PostEventReport,report_id)
  if not r or not s.get(ApprovedEvent,r.event_id) or s.get(ApprovedEvent,r.event_id).proposal_id!=pid or r.status not in ('draft','changes_requested'):raise HTTPException(409,'Only a draft post-event report accepts evidence')
 else:r=None
 name=Path(file.filename or 'attachment').name[:180];ext=Path(name).suffix.lower();mime=file.content_type or ''
 allowed={'.pdf':'application/pdf','.png':'image/png','.jpg':'image/jpeg','.jpeg':'image/jpeg','.docx':'application/vnd.openxmlformats-officedocument.wordprocessingml.document'}
 if ext not in allowed or allowed[ext]!=mime or kind=='proposal' and ext!='.pdf':raise HTTPException(422,'PDF/JPG/PNG/DOCX allowed; proposal paper must be PDF')
 limit=min(50,int(get_setting(s,'max_upload_mb','10')))*1024*1024
 content=await file.read(limit+1)
 if len(content)>limit:raise HTTPException(413,'File too large')
 if not (mime=='application/pdf' and content.startswith(b'%PDF-') or mime=='image/png' and content.startswith(b'\x89PNG\r\n\x1a\n') or mime=='image/jpeg' and content.startswith(b'\xff\xd8\xff') or ext=='.docx' and content.startswith(b'PK')):
  raise HTTPException(422,'Attachment content does not match selected format')
 if ext=='.docx':
  try:
   with zipfile.ZipFile(io.BytesIO(content)) as z:
    if 'word/document.xml' not in z.namelist():raise ValueError()
  except (zipfile.BadZipFile,ValueError):raise HTTPException(422,'Invalid DOCX document')
 key=secrets.token_hex(20)+ext;(UPLOADS/key).write_bytes(content)
 f=ProposalAttachment(proposal_id=p.id,report_id=r.id if r else None,uploader_id=u.id,
  kind=kind,name=name,path=key,mime=mime,size=len(content),sha256=hashlib.sha256(content).hexdigest())
 s.add(f);s.flush();audit(s,u,'proposal_file_uploaded','proposal',p.id,{'file_id':f.id,'kind':kind});s.commit()
 return dict(id=f.id,name=f.name,kind=f.kind,href=f'/api/proposal-files/{f.id}')

@router.get('/proposal-files/{fid}')
def proposal_file(fid:int,u:User=Depends(actor),s:Session=Depends(db)):
 f=s.get(ProposalAttachment,fid)
 if not f:raise HTTPException(404,'Document not found')
 p=s.get(EventProposal,f.proposal_id);check_read(s,u,p)
 path=UPLOADS/f.path
 if not path.is_file():raise HTTPException(404,'Document missing from storage')
 return FileResponse(path,media_type=f.mime,filename=f.name,content_disposition_type='attachment',headers={'Cache-Control':'no-store'})

@router.get('/exports/templates')
def export_templates(u:User=Depends(actor)):
 must_admin(u);return [{'id':key,'label':{'source_2026':'2026 SCI source-compatible (18)','source_2025':'2025 SCI source-compatible (12)',
  'legacy_usr':'V3.1 USR/KTP legacy (18)','club':'3ZERO club record (9)'}[key],'columns':cols} for key,cols in TEMPLATES.items()]

def official_rows(s,template,year='',club_id=0,classification=''):
 if template not in TEMPLATES:raise HTTPException(422,'Unknown template')
 if template=='club':return export_rows(s,'club',year,club_id)
 oldcols,oldrows,ids=export_rows(s,'usr',year,club_id)
 filtered=[(row,aid) for row,aid in zip(oldrows,ids) if not classification or row[2]==classification]
 rows=[];sources=[]
 for row,aid in filtered:
  if template=='legacy_usr':output=list(row)
  elif template=='source_2026':
   r=s.scalar(select(PostEventReport).where(PostEventReport.activity_id==aid))
   zero=s.get(EventProposal,s.get(ApprovedEvent,r.event_id).proposal_id).is_3zero if r else bool(s.get(Activity,aid).is_3zero)
   output=row[:11]+['Yes' if zero else 'No',row[12],row[13],row[14],row[15],row[16],row[17]]
  else:output=[row[i] for i in (0,1,2,3,4,6,7,8,9,10,11,16)]
  rows.append(output);sources.append(aid)
 return TEMPLATES[template],rows,sources

@router.get('/exports/v32/preview')
def export_preview_v32(template:str='source_2026',year:str='',club_id:int=0,classification:str='',
 u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);cols,rows,ids=official_rows(s,template,year,club_id,classification)
 return dict(template=template,columns=cols,rows=rows,count=len(rows),source_ids=ids,
  note='Historical V3.1 approved records remain legacy-approved; newly verified V3.2 event reports are independently verified.')

@router.get('/exports/v32/download')
def export_download_v32(template:str='source_2026',fmt:str='xlsx',year:str='',club_id:int=0,classification:str='',
 u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 if fmt not in ('csv','xlsx'):raise HTTPException(422,'Choose csv or xlsx')
 cols,rows,ids=official_rows(s,template,year,club_id,classification)
 filename=f'SCI_{template}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.{fmt}'
 s.add(ExportRun(actor_id=u.id,template=template,filters=json.dumps({'year':year,'club_id':club_id,'classification':classification}),row_count=len(rows)))
 audit(s,u,'v32_export','report',template,{'rows':len(rows),'format':fmt});s.commit()
 if fmt=='csv':
  out=io.StringIO();w=csv.writer(out);w.writerow(cols);w.writerows([[safe_cell(v) for v in row] for row in rows]);content=out.getvalue().encode('utf-8-sig')
  return Response(content,media_type='text/csv; charset=utf-8',headers={'Content-Disposition':f'attachment; filename="{filename}"'})
 from openpyxl import Workbook
 from openpyxl.styles import Font,PatternFill,Alignment
 from openpyxl.utils import get_column_letter
 book=Workbook();sheet=book.active;sheet.title='Official record';sheet.append(cols)
 for row in rows:sheet.append([safe_cell(v) for v in row])
 sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
 for cell in sheet[1]:cell.fill=PatternFill('solid',fgColor='237346');cell.font=Font(color='FFFFFF',bold=True);cell.alignment=Alignment(wrap_text=True,vertical='center')
 sheet.row_dimensions[1].height=60
 for idx,heading in enumerate(cols,1):sheet.column_dimensions[get_column_letter(idx)].width=min(42,max(16,len(heading.split('\n')[0])*.75))
 file=io.BytesIO();book.save(file);file.seek(0)
 return StreamingResponse(file,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':f'attachment; filename="{filename}"'})

@router.get('/admin/faq-articles')
def faq_admin(u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);return [dict(id=a.id,question=a.question,alternatives=a.alternatives,answer=a.answer,route=a.route,
 audience=a.audience,language=a.language,published=a.published,version=a.version) for a in s.scalars(select(FAQArticle).order_by(FAQArticle.id.desc())).all()]
@router.get('/public/faq-articles')
def faq_public(language:str='en',s:Session=Depends(db)):
 return [dict(id=a.id,question=a.question,alternatives=a.alternatives,answer=a.answer,route=a.route,audience=a.audience)
 for a in s.scalars(select(FAQArticle).where(FAQArticle.published==True,FAQArticle.language==language)).all() if a.audience=='all']
@router.post('/admin/faq-articles')
def faq_add(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 question=text(data.get('question'),300);answer=text(data.get('answer'),5000)
 if len(question)<5 or len(answer)<8:raise HTTPException(422,'FAQ question and answer required')
 route=text(data.get('route'),250)
 if route and (not route.startswith('/') or route.startswith('//')):raise HTTPException(422,'Only safe relative navigation links allowed')
 a=FAQArticle(question=question,answer=answer,alternatives=text(data.get('alternatives'),500),route=route,
  audience=data.get('audience') if data.get('audience') in ('all','student','lecturer','admin') else 'all',
  language='ms' if data.get('language')=='ms' else 'en',published=bool(data.get('published',True)),owner_id=u.id)
 s.add(a);s.flush();audit(s,u,'faq_created','faq',a.id);s.commit();return {'id':a.id}
@router.patch('/admin/faq-articles/{fid}')
def faq_edit(fid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);a=s.get(FAQArticle,fid)
 if not a:raise HTTPException(404,'FAQ entry missing')
 for k in ('question','answer','alternatives','route'):
  if k in data:setattr(a,k,text(data[k],5000 if k=='answer' else 500))
 if 'published' in data:a.published=bool(data['published'])
 if 'audience' in data:
  if data['audience'] not in ('all','student','lecturer','admin'):raise HTTPException(422,'Unknown audience')
  a.audience=data['audience']
 if a.route and (not a.route.startswith('/') or a.route.startswith('//')):raise HTTPException(422,'Invalid relative route')
 a.version+=1;a.reviewed_at=now();audit(s,u,'faq_updated','faq',fid);s.commit();return {'id':fid,'version':a.version}

# Workbook importer stages rows only. It deliberately never auto-publishes unverified historical records.
@router.post('/admin/excel-imports/stage')
async def excel_stage(sheet:str=Form('2026'),file:UploadFile=File(...),u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 if sheet not in ('2025','2026'):raise HTTPException(422,'Select 2025 or 2026')
 if not (file.filename or '').lower().endswith('.xlsx'):raise HTTPException(422,'Only XLSX files are allowed')
 content=await file.read(6*1024*1024+1)
 if len(content)>6*1024*1024:raise HTTPException(413,'Workbook too large')
 from openpyxl import load_workbook
 try:
  book=load_workbook(io.BytesIO(content),read_only=True,data_only=True)
  if sheet not in book.sheetnames:raise HTTPException(422,'Worksheet missing')
  ws=book[sheet];head=[ws.cell(2,i).value for i in range(1,(19 if sheet=='2026' else 13))]
  if head!=(SOURCE_2026 if sheet=='2026' else SOURCE_2025):raise HTTPException(422,'Workbook headings differ from the expected original schema')
 except (zipfile.BadZipFile,KeyError,ValueError) as e:raise HTTPException(422,'Cannot open workbook: '+str(e))
 batch=ExcelImportBatch(actor_id=u.id,source_name=Path(file.filename).name[:250],source_hash=hashlib.sha256(content).hexdigest(),sheet=sheet)
 s.add(batch);s.flush();warnings=[]
 for i,row in enumerate(ws.iter_rows(min_row=3,max_col=len(head),values_only=True),3):
  if not any(v not in (None,'') for v in row):continue
  title=str(row[1] or '').strip();issues=[]
  if not title:issues.append('Missing programme title / section divider')
  if str(row[0] or '').strip().upper() in ('JANUARY','FEBRUARY','MARCH','APRIL','MAY','JUNE','JULY','AUGUST','SEPTEMBER','OCTOBER','NOVEMBER','DECEMBER','UPCOMING'):
   issues.append('Month/section divider — do not import as event')
  if str(row[2] or '').strip()=='---':issues.append('Unclassified USR/KTP value (---) — manual review')
  elif row[2] not in ('USR','KTP',None,''):issues.append('Unknown USR/KTP classification')
  if isinstance(row[3],str) and '20205' in row[3]:issues.append('Suspicious year 20205')
  beneficiary_idx=10 if sheet=='2026' else 9
  if isinstance(row[beneficiary_idx],str):issues.append('Textual beneficiary value — manual review')
  raw=[v.isoformat() if isinstance(v,(datetime,)) else str(v) if v is not None and not isinstance(v,(int,float,bool,str)) else v for v in row]
  item=ExcelImportRow(batch_id=batch.id,source_row=i,raw_json=json.dumps(raw,ensure_ascii=False),warnings=json.dumps(issues),include=not issues)
  s.add(item)
  if issues:warnings.append({'row':i,'issues':issues})
 batch.warnings=json.dumps(warnings,ensure_ascii=False);audit(s,u,'excel_stage','import',batch.id,{'sheet':sheet,'warnings':len(warnings)});s.commit()
 return {'id':batch.id,'sheet':sheet,'source_hash':batch.source_hash,'warnings':warnings,'status':'staged'}

@router.get('/admin/excel-imports/{bid}')
def import_preview(bid:int,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);b=s.get(ExcelImportBatch,bid)
 if not b:raise HTTPException(404,'Import batch missing')
 rows=s.scalars(select(ExcelImportRow).where(ExcelImportRow.batch_id==bid).order_by(ExcelImportRow.source_row)).all()
 return {'id':b.id,'name':b.source_name,'sheet':b.sheet,'status':b.status,
  'rows':[{'row':r.source_row,'raw':json.loads(r.raw_json),'warnings':json.loads(r.warnings),'include':r.include,'committed':r.committed} for r in rows]}

@router.post('/admin/excel-imports/{bid}/commit')
def import_commit(bid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);b=s.get(ExcelImportBatch,bid)
 if not b:raise HTTPException(404,'Import batch missing')
 if b.status!='staged':raise HTTPException(409,'Batch already committed')
 # Deliberately archives the authorized source rows as historical staging; never publicly verifies them.
 selected=data.get('include_rows',[])
 if not isinstance(selected,list):raise HTTPException(422,'Choose source rows')
 for row in s.scalars(select(ExcelImportRow).where(ExcelImportRow.batch_id==bid)).all():
  row.include=row.source_row in selected;row.committed=row.include
 b.status='archived_unverified';audit(s,u,'excel_import_archived','import',bid,{'rows':len(selected)});s.commit()
 return {'status':b.status,'rows':len(selected),'note':'Imported rows are archived as unverified source records; they are NOT published or counted in official reports.'}
