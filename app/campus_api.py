"""SCI Connect V3.7–V4.2 campus workflows. Local deployment, no invented external integrations."""
import io,json,secrets,hashlib,os,sqlite3
from datetime import datetime,timezone,timedelta
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
from pathlib import Path
from fastapi import APIRouter,Depends,HTTPException,Request
from fastapi.responses import Response,StreamingResponse
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from .db import User,LoginSession,Club,Notice,Setting,Audit,SessionLocal,DATA,now
from .proposal_models import EventProposal,ApprovedEvent,ProposalVersion,FAQArticle,PostEventReport
from .ecosystem_models import EventRegistration,EventFeedback
from .campus_models import (UserPreference,Endorsement,Amendment,BudgetItem,Venue,Resource,
 ResourceRequest,EventTask,VolunteerHours,LeadershipRecord,IntegrationConfig)
from .main import actor,db,must_admin,as_id,notify,audit,verify_pwd,pwd_hash,sha,get_session,get_setting
from .proposal_api import apply_data,proposal_data,add_review,notify_registrants,MY
from .ecosystem_api import _readiness,_conflict_list

router=APIRouter(prefix='/api/campus',tags=['SCI V4.2'])

def clean(v,cap=300):return str(v or '').strip()[:cap]
def obj(text):
 try:return json.loads(text or '{}')
 except (TypeError,ValueError):return {}
def require(cond,msg='Access denied'):
 if not cond:raise HTTPException(403,msg)
def missing(o,msg='Record not found'):
 if not o:raise HTTPException(404,msg)
 return o
def authorized(u,p,staff=False):
 missing(p,'Proposal not found')
 require(u.role in ('admin','reviewer') or (not staff and p.owner_id==u.id),'Private proposal')
 return p
def admin(u):require(u.role=='admin','SCI administrator access required')
def staff(u):require(u.role in ('admin','reviewer'),'SCI staff access required')
def event_pair(s,eid,u,staff_only=False):
 e=missing(s.get(ApprovedEvent,eid),'Event not found');p=missing(s.get(EventProposal,e.proposal_id))
 if staff_only:staff(u)
 else:authorized(u,p)
 return e,p

def cents(n):
 try:x=Decimal(str(n))
 except (InvalidOperation,TypeError):raise HTTPException(422,'Invalid RM amount')
 if not x.is_finite() or x<0 or x>Decimal('10000000'):raise HTTPException(422,'Amount must be between RM 0 and RM 10,000,000')
 return int((x*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
def date(v):
 z=clean(v,35)
 try:
  t=datetime.fromisoformat(z)
  if len(z)<16 or t.year<2020 or t.year>2100:raise ValueError()
  # One format (Malaysia local time) so stored times always compare correctly.
  if t.tzinfo:t=t.astimezone(MY).replace(tzinfo=None)
 except ValueError:raise HTTPException(422,'Use a valid ISO event date and time')
 return t.isoformat(timespec='minutes')

def scoped_event(s,eid,u):
 e=missing(s.get(ApprovedEvent,eid),'Event not found');p=missing(s.get(EventProposal,e.proposal_id))
 authorized(u,p);return e,p

# V3.7: account safety, preferences, integration state (no fabricated SSO/email connection).
@router.get('/health')
def health(s:Session=Depends(db)):
 return {'status':'ok','version':'4.4','database':'reachable','environment':'local','accounts_external':False}

@router.get('/preferences')
def preferences(u:User=Depends(actor),s:Session=Depends(db)):
 p=s.get(UserPreference,u.id)
 return {'language':p.language if p else 'en','reminders':p.reminders if p else True,
         'reduced_motion':p.reduced_motion if p else False}

@router.put('/preferences')
def preferences_save(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 p=s.get(UserPreference,u.id)
 if not p:p=UserPreference(user_id=u.id);s.add(p)
 if 'language' in data:
  if data['language'] not in ('en','ms'):raise HTTPException(422,'Supported languages: English, Bahasa Melayu')
  p.language=data['language']
 for k in ('reminders','reduced_motion'):
  if k in data:
   if not isinstance(data[k],bool):raise HTTPException(422,k+' must be boolean')
   setattr(p,k,data[k])
 p.updated_at=now();s.commit();return {'language':p.language,'reminders':p.reminders,'reduced_motion':p.reduced_motion}

@router.get('/security/sessions')
def sessions(request:Request,u:User=Depends(actor),s:Session=Depends(db)):
 token=request.cookies.get('sci_session','')
 rows=s.scalars(select(LoginSession).where(LoginSession.user_id==u.id).order_by(LoginSession.id.desc())).all()
 return [{'id':r.id,'created_at':r.created_at,'current':r.token_hash==sha(token)} for r in rows]

@router.post('/security/signout-other-sessions')
def revoke(request:Request,u:User=Depends(actor),s:Session=Depends(db)):
 current=sha(request.cookies.get('sci_session',''))
 rows=s.scalars(select(LoginSession).where(LoginSession.user_id==u.id)).all()
 n=0
 for r in rows:
  if r.token_hash!=current:s.delete(r);n+=1
 audit(s,u,'other_sessions_revoked','user',u.id,{'count':n});s.commit();return {'revoked':n}

@router.post('/security/password')
def change_password(data:dict,request:Request,u:User=Depends(actor),s:Session=Depends(db)):
 current=str(data.get('current',''));new=str(data.get('new',''))
 if not verify_pwd(current,u.password_hash):raise HTTPException(403,'Incorrect current password')
 if len(new)<12 or len(new)>128 or not any(c.isalpha() for c in new) or not any(c.isdigit() for c in new):raise HTTPException(422,'Use at least 12 characters including letters and numbers')
 u.password_hash=pwd_hash(new)
 current_token=sha(request.cookies.get('sci_session',''))
 for sess in s.scalars(select(LoginSession).where(LoginSession.user_id==u.id)).all():
  if sess.token_hash!=current_token:s.delete(sess)
 audit(s,u,'password_changed','user',u.id);s.commit();return {'changed':True,'other_sessions_revoked':True}

@router.get('/admin/integrations')
def integrations(u:User=Depends(actor),s:Session=Depends(db)):
 admin(u);names=['institutional_sso','smtp_notifications','calendar_provider']
 return [{'name':n,'status':(s.get(IntegrationConfig,n).mode if s.get(IntegrationConfig,n) else 'not_connected'),
 'enabled':bool(s.get(IntegrationConfig,n).enabled) if s.get(IntegrationConfig,n) else False,
 'note':'Not connected to institutional services. Provider configuration and authorization required.'} for n in names]

@router.get('/admin/workflow-policy')
def workflow_policy(u:User=Depends(actor),s:Session=Depends(db)):
 admin(u)
 return {'require_adviser_endorsement':get_setting(s,'require_adviser_endorsement','false')=='true',
 'note':'Optional rule; the actual SCI approval hierarchy must be confirmed by authorized university staff.'}

@router.put('/admin/workflow-policy')
def workflow_policy_save(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 admin(u)
 value=data.get('require_adviser_endorsement')
 if not isinstance(value,bool):raise HTTPException(422,'Boolean setting required')
 setting=s.get(Setting,'require_adviser_endorsement')
 if not setting:setting=Setting(key='require_adviser_endorsement',value='false');s.add(setting)
 setting.value='true' if value else 'false'
 audit(s,u,'workflow_policy_changed','setting','require_adviser_endorsement',{'enabled':value});s.commit()
 return {'require_adviser_endorsement':value}

# V3.8: explicit adviser endorsement, documented approved amendments, budget lines.
@router.get('/lecturers')
def lecturer_directory(u:User=Depends(actor),s:Session=Depends(db)):
 return [{'id':r.id,'name':r.name} for r in s.scalars(select(User).where(User.role=='lecturer',User.active==True).order_by(User.name)).all()]

@router.get('/proposals/{pid}/endorsements')
def endorsements(pid:int,u:User=Depends(actor),s:Session=Depends(db)):
 p=missing(s.get(EventProposal,pid));require(u.role in ('admin','reviewer') or p.owner_id==u.id or s.scalar(select(Endorsement).where(Endorsement.proposal_id==pid,Endorsement.endorser_id==u.id)) is not None)
 return [{'id':x.id,'endorser_id':x.endorser_id,'endorser':s.get(User,x.endorser_id).name,'status':x.status,'comment':x.comment,'updated_at':x.updated_at}
  for x in s.scalars(select(Endorsement).where(Endorsement.proposal_id==pid)).all()]

@router.post('/proposals/{pid}/endorsements')
def assign_endorser(pid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 p=authorized(u,s.get(EventProposal,pid))
 require(u.role=='admin' or p.owner_id==u.id,'Only proposer or admin can request endorsement')
 if p.status not in ('draft','submitted','resubmitted','changes_requested','in_review'):raise HTTPException(409,'Endorsements only allowed before decision')
 lecturer=missing(s.get(User,as_id(data.get('lecturer_id') or 0,'Lecturer')),'Lecturer not found')
 require(lecturer.active and lecturer.role=='lecturer' and lecturer.id!=p.owner_id,'Choose another active lecturer')
 item=s.scalar(select(Endorsement).where(Endorsement.proposal_id==pid,Endorsement.endorser_id==lecturer.id))
 if item and item.status=='pending':raise HTTPException(409,'This lecturer already has your request')
 if item and item.status=='endorsed':raise HTTPException(409,'This lecturer already endorsed the proposal')
 if item:item.status='pending';item.updated_at=now()
 else:item=Endorsement(proposal_id=pid,endorser_id=lecturer.id)
 s.add(item);s.flush();notify(s,lecturer.id,'SCI endorsement requested',p.ref+' · '+p.title,f'/portal/endorsements');audit(s,u,'endorsement_requested','proposal',pid,{'endorser_id':lecturer.id});s.commit()
 return {'id':item.id,'status':item.status}

@router.get('/endorsements/mine')
def my_endorsements(u:User=Depends(actor),s:Session=Depends(db)):
 require(u.role in ('lecturer','admin'),'Lecturer role required')
 return [{'id':e.id,'proposal_id':e.proposal_id,'title':s.get(EventProposal,e.proposal_id).title,'status':e.status,'comment':e.comment}
         for e in s.scalars(select(Endorsement).where(Endorsement.endorser_id==u.id).order_by(Endorsement.id.desc())).all()]

@router.post('/endorsements/{iid}/decision')
def endorser_decision(iid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 e=missing(s.get(Endorsement,iid));require(e.endorser_id==u.id,'Only assigned lecturer can endorse')
 p=missing(s.get(EventProposal,e.proposal_id));
 if e.status!='pending' or p.status not in ('submitted','resubmitted','in_review'):raise HTTPException(409,'Endorsement is no longer open')
 decision=clean(data.get('decision'),20);comment=clean(data.get('comment'),2000)
 if decision not in ('endorsed','changes_requested'):raise HTTPException(422,'Invalid endorsement decision')
 if decision=='changes_requested' and len(comment)<8:raise HTTPException(422,'Explain the needed correction')
 e.status=decision;e.comment=comment;e.updated_at=now()
 # Return the proposal to the student so they can actually make the requested correction.
 if decision=='changes_requested':add_review(s,p,u,'changes_requested','Adviser: '+comment)
 notify(s,p.owner_id,'SCI adviser endorsement',decision.replace('_',' ').title()+' · '+p.title,f'/portal/proposals/{p.id}')
 audit(s,u,'endorsement_'+decision,'proposal',p.id);s.commit();return {'id':e.id,'status':decision}

@router.get('/proposals/{pid}/amendments')
def amendments(pid:int,u:User=Depends(actor),s:Session=Depends(db)):
 p=authorized(u,s.get(EventProposal,pid))
 return [{'id':a.id,'payload':obj(a.payload),'reason':a.reason,'status':a.status,'decision_note':a.decision_note,
          'created_at':a.created_at,'decided_at':a.decided_at} for a in s.scalars(select(Amendment).where(Amendment.proposal_id==pid).order_by(Amendment.id.desc())).all()]

@router.post('/proposals/{pid}/amendments')
def request_amendment(pid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 p=authorized(u,s.get(EventProposal,pid));require(p.owner_id==u.id,'Only organizer can request amendment')
 if p.status!='approved' or p.event_status=='completed_verified':raise HTTPException(409,'Only approved, not-finalized proposals can be amended')
 if s.scalar(select(Amendment).where(Amendment.proposal_id==pid,Amendment.status=='pending')):raise HTTPException(409,'Resolve current amendment first')
 allowed={'title','start_at','end_at','venue','agenda','objectives','estimated_external_fund','estimated_own_fund'}
 changes=data.get('changes',{});reason=clean(data.get('reason'),1000)
 if not isinstance(changes,dict) or not changes or any(k not in allowed for k in changes):raise HTTPException(422,'Supply allowed amended fields')
 if len(reason)<10:raise HTTPException(422,'Give a clear reason for the amendment')
 for k,v in changes.items():
  if k in ('start_at','end_at'):date(v)
  elif k in ('estimated_external_fund','estimated_own_fund'):cents(v)
  else:require(isinstance(v,str),'Invalid field type')
 if date(changes.get('end_at') or p.end_at)<=date(changes.get('start_at') or p.start_at):raise HTTPException(422,'The new end must be after the new start; change both dates')
 a=Amendment(proposal_id=pid,author_id=u.id,payload=json.dumps(changes),original=json.dumps(proposal_data(p,s,True)),reason=reason)
 s.add(a);s.flush()
 for r in s.scalars(select(User).where(User.role=='admin',User.active==True)).all():notify(s,r.id,'Event amendment awaiting SCI review',p.title,f'/admin/amendments')
 audit(s,u,'amendment_requested','proposal',pid,{'amendment_id':a.id});s.commit();return {'id':a.id,'status':a.status}

@router.get('/admin/amendments')
def amendment_inbox(u:User=Depends(actor),s:Session=Depends(db)):
 staff(u)
 return [{'id':a.id,'proposal_id':a.proposal_id,'title':s.get(EventProposal,a.proposal_id).title,
          'changes':obj(a.payload),'reason':a.reason,'status':a.status} for a in s.scalars(select(Amendment).order_by(Amendment.id.desc())).all()]

@router.post('/admin/amendments/{iid}/decision')
def decide_amendment(iid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 admin(u);a=missing(s.get(Amendment,iid));p=missing(s.get(EventProposal,a.proposal_id))
 if a.status!='pending' or p.status!='approved':raise HTTPException(409,'Amendment not available')
 require(p.owner_id!=u.id,'Cannot approve own amendment')
 decision=clean(data.get('decision'),16);note=clean(data.get('note'),1500)
 if decision not in ('approved','rejected'):raise HTTPException(422,'Invalid amendment decision')
 if decision=='rejected' and len(note)<5:raise HTTPException(422,'Rejection reason required')
 if decision=='approved':
  changes=obj(a.payload);body=obj(p.payload);before=(p.start_at,p.end_at,p.venue)
  for k,v in changes.items():
   if k in ('title','venue','start_at','end_at'):
    setattr(p,k,clean(v,220 if k=='title' else 200))
   elif k in ('estimated_external_fund','estimated_own_fund'):setattr(p,k,cents(v)/100)
   else:body[k]=clean(v,5000)
  if p.start_at and p.end_at and date(p.end_at)<=date(p.start_at):raise HTTPException(422,'Amended event end must follow start')
  p.payload=json.dumps(body,ensure_ascii=False);p.version+=1;p.updated_at=now()
  if before!=(p.start_at,p.end_at,p.venue):rebook(s,p,before)
  s.add(ProposalVersion(proposal_id=p.id,version=p.version,snapshot=json.dumps(proposal_data(p,s,True),default=str),created_by=u.id))
 a.status=decision;a.decision_note=note;a.decided_by=u.id;a.decided_at=now()
 notify(s,p.owner_id,'Event amendment '+decision,p.title+': '+(note or 'Decision recorded'),f'/portal/proposals/{p.id}')
 audit(s,u,'amendment_'+decision,'proposal',p.id,{'amendment_id':a.id});s.commit();return {'id':iid,'status':decision}

def rebook(s,p,before):
 """Move this event's bookings with its new dates and send them back for confirmation."""
 t=lambda v:datetime.fromisoformat(date(v))
 ds=t(p.start_at)-t(before[0]);de=t(p.end_at)-t(before[1])
 for r in s.scalars(select(ResourceRequest).where(ResourceRequest.proposal_id==p.id,ResourceRequest.status.in_(['pending','approved']))).all():
  start,end=t(r.start_at),t(r.end_at);new=start+ds;fin=end+de
  if fin<=new:fin=new+(end-start)
  r.start_at=new.isoformat(timespec='minutes');r.end_at=fin.isoformat(timespec='minutes')
  if r.status=='approved':
   r.status='pending';r.decided_at=None;r.review_note='Event details changed; SCI must confirm this booking again'
   notify(s,r.owner_id,'Booking needs confirming again',p.title+': the event date or venue changed',f'/portal/operations')
 e=s.scalar(select(ApprovedEvent).where(ApprovedEvent.proposal_id==p.id))
 if e:notify_registrants(s,e.id,'Event details changed',f'{p.title}: {p.start_at.replace("T"," ")} at {p.venue}')

def budget_dict(b):return {'id':b.id,'label':b.label,'quantity':b.quantity,'unit_cost':b.unit_cost_cents/100,'estimated':b.unit_cost_cents*b.quantity/100,
 'approved':b.approved_cents/100,'actual':b.actual_cents/100,'funding_source':b.funding_source,'receipt_file_id':b.receipt_file_id}

@router.get('/proposals/{pid}/budget')
def budget(pid:int,u:User=Depends(actor),s:Session=Depends(db)):
 p=authorized(u,s.get(EventProposal,pid))
 items=s.scalars(select(BudgetItem).where(BudgetItem.proposal_id==pid).order_by(BudgetItem.id)).all()
 return {'items':[budget_dict(b) for b in items], 'total_estimated':sum(b.unit_cost_cents*b.quantity for b in items)/100,
 'total_approved':sum(b.approved_cents for b in items)/100,'total_actual':sum(b.actual_cents for b in items)/100,'currency':'MYR'}

@router.post('/proposals/{pid}/budget')
def budget_add(pid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 p=authorized(u,s.get(EventProposal,pid));require(u.role=='admin' or (p.owner_id==u.id and p.status in ('draft','changes_requested')),'Budget locked')
 label=clean(data.get('label'),160)
 if len(label)<3:raise HTTPException(422,'Provide budget item name')
 try:q=int(data.get('quantity',1))
 except (ValueError,TypeError):raise HTTPException(422,'Invalid quantity')
 if q<1 or q>100000:raise HTTPException(422,'Quantity out of range')
 source=clean(data.get('funding_source'),60)
 if source not in ('own','external'):raise HTTPException(422,'Funding must be own or external')
 b=BudgetItem(proposal_id=pid,label=label,quantity=q,unit_cost_cents=cents(data.get('unit_cost',0)),funding_source=source)
 s.add(b);s.flush();audit(s,u,'budget_item_created','proposal',pid,{'item_id':b.id});s.commit();return budget_dict(b)

@router.patch('/budget/{bid}')
def budget_update(bid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 b=missing(s.get(BudgetItem,bid));p=authorized(u,s.get(EventProposal,b.proposal_id))
 owner_edit=p.owner_id==u.id and p.status in ('draft','changes_requested')
 require(owner_edit or u.role=='admin','Budget editing not permitted')
 if 'label' in data and (owner_edit or u.role=='admin'):b.label=clean(data['label'],160)
 if 'quantity' in data:
  try:n=int(data['quantity'])
  except (TypeError,ValueError):raise HTTPException(422,'Invalid quantity')
  if n<1 or n>100000:raise HTTPException(422,'Invalid quantity')
  b.quantity=n
 if 'unit_cost' in data:b.unit_cost_cents=cents(data['unit_cost'])
 for k in ('approved','actual'):
  if k in data:
   admin(u);setattr(b,k+'_cents',cents(data[k]))
 b.updated_at=now();audit(s,u,'budget_item_updated','proposal',p.id,{'item_id':bid});s.commit();return budget_dict(b)

# V3.9: venue/resource directory and reviewed requests. A request is NOT a confirmed booking.
@router.get('/resources')
def resources(u:User=Depends(actor),s:Session=Depends(db)):
 venues=s.scalars(select(Venue).where(Venue.active==True).order_by(Venue.name)).all()
 equipment=s.scalars(select(Resource).where(Resource.active==True).order_by(Resource.name)).all()
 return {'venues':[{'id':v.id,'name':v.name,'location':v.location,'capacity':v.capacity} for v in venues],
 'equipment':[{'id':r.id,'name':r.name,'category':r.category,'total':r.total} for r in equipment]}

@router.post('/admin/venues')
def venue_add(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 admin(u);name=clean(data.get('name'),150)
 if not name:raise HTTPException(422,'Venue name required')
 try:capacity=int(data.get('capacity') or 0)
 except (TypeError,ValueError):raise HTTPException(422,'Invalid capacity')
 if capacity<0:raise HTTPException(422,'Capacity cannot be negative')
 if s.scalar(select(Venue).where(Venue.name==name)):raise HTTPException(409,'Venue already exists')
 v=Venue(name=name,location=clean(data.get('location'),250),capacity=capacity,managed_by=u.id)
 s.add(v);s.flush();audit(s,u,'venue_added','venue',v.id);s.commit();return {'id':v.id}

@router.post('/admin/equipment')
def equipment_add(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 admin(u);name=clean(data.get('name'),150)
 if not name:raise HTTPException(422,'Equipment name required')
 try:total=int(data.get('total',1))
 except (TypeError,ValueError):raise HTTPException(422,'Invalid quantity')
 if total<1 or total>100000:raise HTTPException(422,'Quantity out of range')
 r=Resource(name=name,total=total,category=clean(data.get('category'),70));s.add(r);s.flush()
 audit(s,u,'equipment_added','resource',r.id);s.commit();return {'id':r.id}

def resource_dict(s,r):
 return {'id':r.id,'proposal_id':r.proposal_id,'title':s.get(EventProposal,r.proposal_id).title,'venue_id':r.venue_id,
 'resource_id':r.resource_id,'quantity':r.quantity,'start_at':r.start_at,'end_at':r.end_at,
 'status':r.status,'note':r.note,'review_note':r.review_note}

@router.get('/requests')
def requests(u:User=Depends(actor),s:Session=Depends(db)):
 rows=s.scalars(select(ResourceRequest).order_by(ResourceRequest.id.desc())).all()
 return [resource_dict(s,r) for r in rows if u.role in ('admin','reviewer') or r.owner_id==u.id]

@router.post('/requests')
def resource_request(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 try:pid=int(data.get('proposal_id'));vid=int(data['venue_id']) if data.get('venue_id') else None;rid=int(data['resource_id']) if data.get('resource_id') else None;quantity=int(data.get('quantity',1))
 except (TypeError,ValueError):raise HTTPException(422,'Invalid resource references')
 p=authorized(u,s.get(EventProposal,pid));require(p.owner_id==u.id or u.role=='admin','Only organizer can request resources')
 if bool(vid)==bool(rid):raise HTTPException(422,'Choose one venue or equipment item')
 if vid:missing(s.get(Venue,vid),'Venue missing')
 if rid:missing(s.get(Resource,rid),'Equipment missing')
 if quantity<1 or quantity>1000 or (vid and quantity!=1):raise HTTPException(422,'Invalid quantity')
 start=date(data.get('start_at') or p.start_at);end=date(data.get('end_at') or p.end_at)
 if end<=start:raise HTTPException(422,'End must follow start')
 r=ResourceRequest(proposal_id=pid,venue_id=vid,resource_id=rid,quantity=quantity,start_at=start,end_at=end,owner_id=u.id,note=clean(data.get('note'),1000))
 s.add(r);s.flush();audit(s,u,'resource_requested','proposal',pid,{'request':r.id});s.commit();return resource_dict(s,r)

@router.post('/admin/requests/{rid}/decision')
def decide_request(rid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 admin(u);r=missing(s.get(ResourceRequest,rid));p=missing(s.get(EventProposal,r.proposal_id))
 if r.status!='pending':raise HTTPException(409,'Request already decided')
 decision=clean(data.get('decision'),20);note=clean(data.get('note'),1000)
 if decision not in ('approved','rejected'):raise HTTPException(422,'Invalid decision')
 if decision=='rejected' and len(note)<5:raise HTTPException(422,'Reason required')
 if decision=='approved':
  if p.event_status=='cancelled':raise HTTPException(409,'This event was cancelled')
  if p.status!='approved':raise HTTPException(409,'Approve SCI proposal before confirming venue/equipment')
  overlaps=s.scalars(select(ResourceRequest).where(ResourceRequest.id!=r.id,ResourceRequest.status=='approved',ResourceRequest.start_at<r.end_at,ResourceRequest.end_at>r.start_at)).all()
  if r.venue_id and any(x.venue_id==r.venue_id for x in overlaps):raise HTTPException(409,'Venue unavailable: another confirmed reservation overlaps')
  if r.resource_id:
   item=missing(s.get(Resource,r.resource_id));used=sum(x.quantity for x in overlaps if x.resource_id==r.resource_id)
   if used+r.quantity>item.total:raise HTTPException(409,'Insufficient equipment available in this period')
 r.status=decision;r.review_note=note;r.reviewer_id=u.id;r.decided_at=now()
 notify(s,r.owner_id,'SCI resource request '+decision,(p.title+' · '+(note or 'Request processed')),f'/portal/operations')
 audit(s,u,'resource_'+decision,'resource_request',rid);s.commit();return resource_dict(s,r)

@router.get('/events/{eid}/tasks')
def tasks(eid:int,u:User=Depends(actor),s:Session=Depends(db)):
 e,p=event_pair(s,eid,u)
 return [{'id':t.id,'title':t.title,'details':t.details,'owner_id':t.owner_id,'status':t.status,'due_at':t.due_at}
         for t in s.scalars(select(EventTask).where(EventTask.event_id==eid).order_by(EventTask.id)).all()]

@router.post('/events/{eid}/tasks')
def task_add(eid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 e,p=event_pair(s,eid,u);require(u.role=='admin' or p.owner_id==u.id,'Only organizer can add tasks')
 title=clean(data.get('title'),180)
 if len(title)<3:raise HTTPException(422,'Task title required')
 owner_id=as_id(data.get('owner_id') or u.id,'Task owner')
 # Task delegation is limited to the proposer or administrators unless extended by institutional permission policy.
 require(owner_id in (p.owner_id,u.id) or s.get(User,owner_id) and s.get(User,owner_id).role=='admin','Choose the organizer or SCI administrator')
 t=EventTask(event_id=eid,title=title,details=clean(data.get('details'),2000),owner_id=owner_id,due_at=clean(data.get('due_at'),35),created_by=u.id)
 s.add(t);s.flush();notify(s,owner_id,'SCI event task',title,f'/portal/operations')
 audit(s,u,'task_created','event',eid);s.commit();return {'id':t.id,'status':t.status}

@router.patch('/tasks/{tid}')
def task_update(tid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 t=missing(s.get(EventTask,tid));e,p=event_pair(s,t.event_id,u)
 require(u.role=='admin' or p.owner_id==u.id or t.owner_id==u.id,'Not assigned to task')
 new=clean(data.get('status'),20)
 if new not in ('todo','in_progress','done'):raise HTTPException(422,'Invalid task status')
 t.status=new;t.updated_at=now();audit(s,u,'task_status','task',tid,{'status':new});s.commit();return {'id':tid,'status':new}

# V4.0: verified participation records only. No claimed academic transcript or university seal.
@router.get('/passport')
def passport(u:User=Depends(actor),s:Session=Depends(db)):
 registrations=s.scalars(select(EventRegistration).where(EventRegistration.user_id==u.id,EventRegistration.checked_in_at.is_not(None))).all()
 attended=[]
 for r in registrations:
  e=s.get(ApprovedEvent,r.event_id)
  if not e:continue
  p=s.get(EventProposal,e.proposal_id)
  if not p:continue
  attended.append({'registration_id':r.id,'event_id':e.id,'title':p.title,'date':p.start_at,'checked_in_at':r.checked_in_at,'source':'staff-checked attendance'})
 hours=s.scalars(select(VolunteerHours).where(VolunteerHours.user_id==u.id,VolunteerHours.status=='verified')).all()
 hour_entries=[{'id':h.id,'event_id':h.event_id,'minutes':h.minutes,'hours':round(h.minutes/60,2),'note':h.note,'verified_at':h.verified_at} for h in hours]
 roles=s.scalars(select(LeadershipRecord).where(LeadershipRecord.user_id==u.id)).all()
 return {'owner':u.name,'student_id':u.student_id,'attended':attended,'volunteer_entries':hour_entries,
 'volunteer_minutes':sum(h.minutes for h in hours),'leadership':[{'title':r.title,'club_id':r.club_id,'since':r.since,'until':r.until} for r in roles],
 'note':'Unofficial SCI Connect participation portfolio; source-backed, not an official academic transcript.'}

@router.post('/events/{eid}/volunteer-hours')
def log_volunteer(eid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 e=missing(s.get(ApprovedEvent,eid),'Event not found');p=missing(s.get(EventProposal,e.proposal_id))
 attended=s.scalar(select(EventRegistration).where(EventRegistration.event_id==eid,EventRegistration.user_id==u.id,EventRegistration.checked_in_at.is_not(None)))
 require(attended is not None or p.owner_id==u.id or u.role in ('admin','reviewer'),'Volunteer hours open after SCI staff check you in to this event')
 try:minutes=int(data.get('minutes',0))
 except (TypeError,ValueError):raise HTTPException(422,'Invalid minutes')
 if minutes<1 or minutes>1440:raise HTTPException(422,'Minutes must be between 1 and 1,440')
 if e.status not in ('completed_verified','completed_unverified','scheduled','approved_upcoming'):raise HTTPException(409,'Cannot log hours for cancelled event')
 item=VolunteerHours(event_id=eid,user_id=u.id,minutes=minutes,note=clean(data.get('note'),700),submitted_by=u.id)
 s.add(item);s.flush();audit(s,u,'volunteer_hours_submitted','event',eid);s.commit();return {'id':item.id,'status':item.status}

@router.get('/admin/volunteer-hours')
def pending_hours(u:User=Depends(actor),s:Session=Depends(db)):
 staff(u);return [{'id':v.id,'event_id':v.event_id,'name':s.get(User,v.user_id).name,'minutes':v.minutes,'status':v.status,'note':v.note} for v in s.scalars(select(VolunteerHours).order_by(VolunteerHours.id.desc())).all()]

@router.post('/admin/volunteer-hours/{hid}/verify')
def verify_hours(hid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 admin(u);h=missing(s.get(VolunteerHours,hid));e,p=event_pair(s,h.event_id,u)
 if h.status!='pending':raise HTTPException(409,'Hours already reviewed')
 if h.user_id==u.id:raise HTTPException(403,'Cannot verify own volunteer hours')
 report=s.scalar(select(PostEventReport).where(PostEventReport.event_id==e.id,PostEventReport.status=='verified'))
 if not report:raise HTTPException(409,'Post-event report must be independently verified first')
 d=clean(data.get('decision'),16)
 if d not in ('verified','rejected'):raise HTTPException(422,'Invalid decision')
 h.status=d;h.verified_by=u.id;h.verified_at=now()
 notify(s,h.user_id,'Volunteer hours '+d,f'{h.minutes} minutes recorded',f'/portal/passport')
 audit(s,u,'volunteer_'+d,'volunteer_hours',hid);s.commit();return {'status':d}

@router.post('/admin/leadership')
def leadership(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 admin(u)
 user=missing(s.get(User,as_id(data.get('user_id') or 0,'User')),'Student not found')
 if user.role not in ('student','lecturer'):raise HTTPException(422,'Select student or lecturer')
 title=clean(data.get('title'),150)
 if len(title)<3:raise HTTPException(422,'Title required')
 cid=as_id(data['club_id'],'Club') if data.get('club_id') else None
 if cid:missing(s.get(Club,cid))
 entry=LeadershipRecord(user_id=user.id,club_id=cid,title=title,since=clean(data.get('since'),16),until=clean(data.get('until'),16),verified_by=u.id)
 s.add(entry);s.flush();audit(s,u,'leadership_verified','user',user.id,{'record_id':entry.id});s.commit();return {'id':entry.id}

@router.get('/passport.pdf')
def passport_pdf(u:User=Depends(actor),s:Session=Depends(db)):
 from reportlab.lib.pagesizes import A4
 from reportlab.pdfgen.canvas import Canvas
 # Compose from checked-in and separately verified source data; no trust in client-sent achievements.
 result=passport(u,s);buffer=io.BytesIO();c=Canvas(buffer,pagesize=A4);y=A4[1]-66
 c.setFont('Helvetica-Bold',19);c.drawString(45,y,'SCI Connect / Participation Portfolio');y-=28
 c.setFont('Helvetica',10);c.drawString(45,y,'LOCAL RECORD — NOT AN OFFICIAL ACADEMIC TRANSCRIPT');y-=26
 c.drawString(45,y,'Name: '+u.name[:70]);y-=27
 c.drawString(45,y,'Verified check-ins: '+str(len(result['attended'])));y-=20
 for item in result['attended'][:22]:
  c.drawString(55,y,(item['title'][:69]+' / '+(item['date'] or '')[:10]));y-=17
  if y<80:c.showPage();y=A4[1]-60;c.setFont('Helvetica',10)
 c.drawString(45,y-8,'Verified volunteer hours: '+str(round(result['volunteer_minutes']/60,2)));y-=40
 for item in result['leadership'][:12]:
  c.drawString(55,y,item['title'][:75]);y-=17
  if y<80:c.showPage();y=A4[1]-60;c.setFont('Helvetica',10)
 c.setFont('Helvetica',9);c.drawString(45,43,'Generated from recorded SCI Connect check-in, volunteer and leadership entries.');c.save();buffer.seek(0)
 return StreamingResponse(buffer,media_type='application/pdf',headers={'Content-Disposition':'attachment; filename="SCI_Connect_Participation_Portfolio.pdf"','Cache-Control':'no-store'})

# V4.1: fully explainable, rule-based intelligence, not generative or institutional policy.
@router.get('/insights/{pid}')
def insights(pid:int,u:User=Depends(actor),s:Session=Depends(db)):
 p=authorized(u,s.get(EventProposal,pid));r=_readiness(s,p)
 items=[]
 for field in r['missing']:items.append({'id':'required_field','severity':'action','message':'Complete '+field,'source':'proposal #'+str(pid),'action':'/portal/proposals/'+str(pid)+'/edit'})
 for issue in r['suggestions']:items.append({'id':'proposal_quality','severity':'advisory','message':issue,'source':'readiness checks, proposal #'+str(pid),'action':'/portal/proposals/'+str(pid)+'/edit'})
 budget_items=s.scalars(select(BudgetItem).where(BudgetItem.proposal_id==pid)).all()
 proposed=sum(x.quantity*x.unit_cost_cents for x in budget_items)/100
 funding=round((p.estimated_external_fund or 0)+(p.estimated_own_fund or 0),2)
 if budget_items and abs(proposed-funding)>0.01:items.append({'id':'budget_mismatch','severity':'advisory','message':f'Itemized budget RM {proposed:,.2f} differs from declared funding RM {funding:,.2f}',
 'source':'budget line items and proposal estimates','action':'/portal/operations'})
 endors=s.scalars(select(Endorsement).where(Endorsement.proposal_id==pid)).all()
 if endors and not any(x.status=='endorsed' for x in endors):items.append({'id':'endorsement_pending','severity':'advisory','message':'Requested adviser endorsement has not been granted','source':'proposal endorsement records','action':'/portal/endorsements'})
 return {'proposal_id':pid,'readiness_score':r['score'],'rules':items,'mode':'deterministic','approval_decision':'none',
 'note':'Decision support only; users and SCI administrators remain responsible for validation and approval.'}

@router.get('/knowledge/search')
def knowledge(q:str='',language:str='en',u:User=Depends(actor),s:Session=Depends(db)):
 query=clean(q,200).lower();words=[w for w in query.split() if len(w)>=3]
 if not words:return {'matches':[],'mode':'curated'}
 rows=s.scalars(select(FAQArticle).where(FAQArticle.published==True,FAQArticle.language==('ms' if language=='ms' else 'en'))).all()
 out=[]
 for f in rows:
  if f.audience!='all' and f.audience!=u.role:continue
  source=(f.question+' '+(f.alternatives or '')).lower();score=sum(2 if w in f.question.lower() else 1 for w in words if w in source)
  if score:out.append({'question':f.question,'answer':f.answer,'route':f.route,'article_id':f.id,'last_reviewed':f.reviewed_at,'score':score})
 return {'matches':sorted(out,key=lambda x:-x['score'])[:5], 'mode':'curated keyword ranking', 'note':'Only published SCI FAQ entries; no generative AI.'}

@router.get('/analytics')
def analytics(u:User=Depends(actor),s:Session=Depends(db)):
 staff(u)
 proposals=s.scalars(select(EventProposal)).all()
 reg=s.scalar(select(func.count(EventRegistration.id)).where(EventRegistration.status=='registered')) or 0
 checked=s.scalar(select(func.count(EventRegistration.id)).where(EventRegistration.checked_in_at.is_not(None))) or 0
 verified=s.scalar(select(func.count(PostEventReport.id)).where(PostEventReport.status=='verified')) or 0
 return {'proposals':{'total':len(proposals),'awaiting':sum(x.status in ('submitted','resubmitted','in_review') for x in proposals),
 'approved':sum(x.status=='approved' for x in proposals)},'registration':{'count':reg,'checked_in':checked},
 'verified_reports':verified,'sources':['event_proposals','event_registrations','post_event_reports'],
 'note':'Only verified post-event records count as verified outcomes. Registrations are not attendance.'}

# V4.2: authorized calendar data as iCalendar download; no external sync claims.
@router.get('/events/{eid}/calendar.ics')
def calendar_ics(eid:int,u:User=Depends(actor),s:Session=Depends(db)):
 e=missing(s.get(ApprovedEvent,eid));p=missing(s.get(EventProposal,e.proposal_id))
 if not e.public and p.owner_id!=u.id and u.role not in ('admin','reviewer'):raise HTTPException(403,'Event is not public')
 if e.status in ('cancelled',):raise HTTPException(409,'Event is cancelled')
 def dt(v):
  try:return datetime.fromisoformat(v).strftime('%Y%m%dT%H%M%S')
  except (TypeError,ValueError):raise HTTPException(422,'Event date not valid for calendar export')
 def esc(v):return clean(v,200).replace('\\','\\\\').replace(';','\\;').replace(',','\\,').replace('\n','\\n')
 out='\r\n'.join(['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//SCI Connect//V4.2//EN','CALSCALE:GREGORIAN','BEGIN:VEVENT',
 f'UID:sci-event-{eid}@sci.local',f'DTSTAMP:{datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")}',
 f'DTSTART;TZID=Asia/Kuala_Lumpur:{dt(p.start_at)}',f'DTEND;TZID=Asia/Kuala_Lumpur:{dt(p.end_at)}',
 'SUMMARY:'+esc(p.title),'LOCATION:'+esc(p.venue),'DESCRIPTION:SCI event / subject to confirmed venue and organizer details','END:VEVENT','END:VCALENDAR',''])
 return Response(out,media_type='text/calendar; charset=utf-8',headers={'Content-Disposition':f'attachment; filename="SCI_Event_{eid}.ics"','Cache-Control':'no-store'})
