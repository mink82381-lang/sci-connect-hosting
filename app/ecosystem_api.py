"""SCI Connect V3.3–V3.6: calendar, templates, registration/QR, feedback,
content studio and deterministic (not generative) SCI intelligence.

All additions are relational; existing V3.2 activity, approval and export paths
remain unchanged. This module deliberately does not import or auto-publish the
institutional spreadsheet.
"""
import csv, hashlib, hmac, io, json, os, secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from fastapi.responses import Response, FileResponse
from sqlalchemy import select, func, update
from sqlalchemy.orm import Session
from .db import BASE, DATA, UPLOADS, User, Club, Notice, Audit, now
from .main import db, actor, optional_user, must_admin, audit, notify, get_setting
from .proposal_models import (EventProposal, ApprovedEvent, PostEventReport,
 ProposalReview, ProposalVersion, ProposalAttachment)
from .ecosystem_models import (ProposalTemplate, EventEngagement,
 EventRegistration, EventFeedback, ContentBlock, MediaAsset, ReminderSent)

router=APIRouter(prefix='/api/ecosystem',tags=['SCI ecosystem V3.3–3.6'])
MY=ZoneInfo('Asia/Kuala_Lumpur')
CONTENT_DEFAULTS={
 'hero_title':'Ideas in motion. Impact in the making.',
 'hero_subtitle':'From individual ideas to one connected computing community. Discover the activities, research and 3ZERO initiatives shaping SCI at Albukhary International University.',
 'hero_eyebrow':'PARTICLE GENESIS / SCI CONNECT',
 'announcement':'',
 'activity_heading':'Ideas in action',
 'section_message':'Research, teaching, student engagement and community initiatives — one connected SCI ecosystem.',
 'hero_media_id':'',
 'hero_media_position':'50% 50%',
}
PUBLIC_EVENT_STATES=('approved_upcoming','scheduled')


def _json(raw, fallback=None):
 try:return json.loads(raw or '{}')
 except (ValueError,TypeError):return {} if fallback is None else fallback

def _str(v,n=500):return str(v or '').strip()[:n]

def _stamp(v):
 if not v:return None
 try:
  d=datetime.fromisoformat(v.replace('Z','+00:00'))
  return d.replace(tzinfo=MY) if d.tzinfo is None else d.astimezone(MY)
 except (TypeError,ValueError):return None

def _iso_date(v):
 try:return datetime.strptime(v[:10],'%Y-%m-%d').date()
 except (TypeError,ValueError):raise HTTPException(422,'Use a valid YYYY-MM-DD date')

def _event(s,e):
 p=s.get(EventProposal,e.proposal_id)
 return (p,e) if p else (None,None)

def _event_card(s,e,private=False):
 p=s.get(EventProposal,e.proposal_id)
 if not p:return None
 d=dict(id=e.id,title=p.title,category=p.category,start_at=p.start_at,end_at=p.end_at,
   venue=p.venue,status=e.status,club_id=p.club_id,is_3zero=p.is_3zero,
   public=e.public)
 if private:d.update(owner_id=p.owner_id,proposal_id=p.id,ref=p.ref,
   estimated_beneficiaries=p.estimated_beneficiaries)
 return d

def _engagement(s,event_id):
 x=s.get(EventEngagement,event_id)
 return x

def _public_event(s,event_id):
 e=s.get(ApprovedEvent,event_id)
 if not e or not e.public or e.status not in PUBLIC_EVENT_STATES:raise HTTPException(404,'Published upcoming event not found')
 p=s.get(EventProposal,e.proposal_id)
 if not p or p.status!='approved':raise HTTPException(404,'Published upcoming event not found')
 return e,p

def _staff(u):
 if not u or u.role not in ('admin','reviewer'):raise HTTPException(403,'SCI staff access required')

def _auth_event(s,event_id,u):
 e=s.get(ApprovedEvent,event_id)
 if not e:raise HTTPException(404,'Event not found')
 p=s.get(EventProposal,e.proposal_id)
 if not p or (p.owner_id!=u.id and u.role not in ('admin','reviewer')):raise HTTPException(403,'Not authorized for this event')
 return e,p

# V3.3 — calendar, safety-first venue warnings, proposal templates
@router.get('/calendar')
def calendar(view:str='month',anchor:str='',include_private:bool=False,
 u:User|None=Depends(optional_user),s:Session=Depends(db)):
 if view not in ('month','week','agenda'):raise HTTPException(422,'Unknown calendar view')
 if include_private:_staff(u)
 day=_iso_date(anchor) if anchor else datetime.now(MY).date()
 if view=='month':
  first=day.replace(day=1);following=(first.replace(day=28)+timedelta(days=4)).replace(day=1);last=following
 elif view=='week':first=day-timedelta(days=day.weekday());last=first+timedelta(days=7)
 else:first=day;last=first+timedelta(days=45)
 items=[]
 for ev in s.scalars(select(ApprovedEvent).order_by(ApprovedEvent.id.desc())).all():
  if not include_private and (not ev.public or ev.status not in PUBLIC_EVENT_STATES):continue
  p=s.get(EventProposal,ev.proposal_id)
  if not p or p.status!='approved':continue
  start=_stamp(p.start_at);end=_stamp(p.end_at) or start
  if not start:continue
  if end.date()<first or start.date()>=last:continue
  item=_event_card(s,ev,include_private)
  if item:items.append(item)
 items.sort(key=lambda x:(x['start_at'],x['id']))
 return dict(view=view,anchor=str(day),from_date=str(first),until_exclusive=str(last),events=items)


def _conflict_list(s,start,end,venue,exclude_id=0,include_names=False):
 a=_stamp(start);b=_stamp(end)
 if not a or not b or b<=a:raise HTTPException(422,'Valid start and end times required; end must follow start')
 matches=[]
 if not _str(venue):return matches
 for ev in s.scalars(select(ApprovedEvent).where(ApprovedEvent.status.in_(PUBLIC_EVENT_STATES))).all():
  p=s.get(EventProposal,ev.proposal_id)
  if not p or p.id==exclude_id or p.venue.strip().casefold()!=venue.strip().casefold():continue
  st=_stamp(p.start_at);en=_stamp(p.end_at)
  if st and en and st<b and en>a:
   matches.append(dict(event_id=ev.id,proposal_id=p.id,
    venue=p.venue,start_at=p.start_at,end_at=p.end_at,
    title=p.title if include_names else 'Another planned event'))
 return matches

@router.get('/conflicts')
def conflicts(start_at:str,end_at:str,venue:str,exclude_proposal_id:int=0,
 u:User=Depends(actor),s:Session=Depends(db)):
 if exclude_proposal_id:
  p=s.get(EventProposal,exclude_proposal_id)
  if not p or (p.owner_id!=u.id and u.role not in ('admin','reviewer')):raise HTTPException(403,'Cannot exclude another person’s proposal')
 return {'status':'advisory_only','conflicts':_conflict_list(s,start_at,end_at,venue,exclude_proposal_id,u.role in ('admin','reviewer')),
         'note':'This is a scheduling warning, not a venue reservation.'}

@router.get('/templates')
def list_templates(u:User=Depends(actor),s:Session=Depends(db)):
 rows=s.scalars(select(ProposalTemplate).order_by(ProposalTemplate.name)).all()
 return [dict(id=x.id,name=x.name,description=x.description,category=x.category,fields=_json(x.fields),enabled=x.enabled)
  for x in rows if x.enabled or u.role=='admin']

@router.post('/templates')
def create_template(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 fields=data.get('fields',{})
 allowed={'title','category','classification_requested','is_3zero','venue','target_group','rationale','objectives','agenda','outcomes_expected','success_indicators','logistics','risk_plan','venue_mode','academic_year'}
 if not isinstance(fields,dict) or set(fields)-allowed:raise HTTPException(422,'Template contains unknown or restricted fields')
 name=_str(data.get('name'),160)
 if len(name)<3:raise HTTPException(422,'Enter a meaningful template name')
 t=ProposalTemplate(name=name,description=_str(data.get('description'),800),category=_str(data.get('category'),100),
 fields=json.dumps({k:_str(v,3000) if k!='is_3zero' else bool(v) for k,v in fields.items()}),created_by=u.id)
 s.add(t);s.flush();audit(s,u,'proposal_template_created','template',t.id);s.commit()
 return {'id':t.id,'name':t.name}

@router.patch('/templates/{tid}')
def change_template(tid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);t=s.get(ProposalTemplate,tid)
 if not t:raise HTTPException(404,'Template not found')
 if 'enabled' in data:t.enabled=data['enabled'] is True
 if 'name' in data:t.name=_str(data['name'],160)
 if 'description' in data:t.description=_str(data['description'],800)
 t.updated_at=now();audit(s,u,'proposal_template_edited','template',t.id);s.commit()
 return {'id':t.id,'enabled':t.enabled}


def _readiness(s,p):
 body=_json(p.payload);required=[('title',p.title),('category',p.category),('start date/time',p.start_at),
 ('end date/time',p.end_at),('venue',p.venue),('rationale',body.get('rationale')),
 ('objectives',body.get('objectives')),('agenda',body.get('agenda')),
 ('contact email',body.get('organizer_email')),('declaration',body.get('declaration'))]
 missing=[name for name,value in required if not value]
 if p.is_3zero and not p.club_id:missing.append('linked 3ZERO club')
 issues=[]
 for k in ('objectives','rationale','agenda'):
  if len(str(body.get(k) or ''))<40:issues.append(f'{k.replace("_"," ").title()} is short; consider providing more detail')
 if p.start_at and p.end_at and _stamp(p.start_at) and _stamp(p.end_at):
  if _stamp(p.end_at)<=_stamp(p.start_at):missing.append('valid event date range')
  else:
   if _stamp(p.start_at)<datetime.now(MY):issues.append('Proposed date is in the past')
   overlap=_conflict_list(s,p.start_at,p.end_at,p.venue,p.id,False)
   if overlap:issues.append(f'Potential venue conflict: {len(overlap)} overlapping approved event(s)')
 else:overlap=[]
 if p.estimated_external_fund+p.estimated_own_fund==0:issues.append('No proposed funding recorded — confirm whether the event is zero-budget')
 if p.estimated_beneficiaries==0:issues.append('No expected external beneficiaries recorded — confirm intended audience')
 score=round(100*(len(required)+(1 if p.is_3zero else 0)-len(missing))/(len(required)+(1 if p.is_3zero else 0)))
 return dict(proposal_id=p.id,ready=not missing,score=max(0,min(score,100)),missing=missing,
  suggestions=issues,venue_conflicts=overlap,source='rule-based proposal fields and approved-event schedule',
  disclaimer='Suggestions are advisory and are not SCI approval or an official policy decision.')

@router.get('/readiness/{pid}')
def readiness(pid:int,u:User=Depends(actor),s:Session=Depends(db)):
 p=s.get(EventProposal,pid)
 if not p:raise HTTPException(404,'Proposal not found')
 if p.owner_id!=u.id and u.role not in ('admin','reviewer'):raise HTTPException(403,'Not your proposal')
 return _readiness(s,p)

# V3.4 — registration, signed QR ticket, check-in, participant feedback, demo certificates
SECRET_PATH=DATA/'.ticket-signing-key'
def _key():
 if SECRET_PATH.exists():return SECRET_PATH.read_bytes()
 try:
  with SECRET_PATH.open('xb') as f:
   b=secrets.token_bytes(32);f.write(b)
  try:os.chmod(SECRET_PATH,0o600)
  except OSError:pass
  return b
 except FileExistsError:return SECRET_PATH.read_bytes()

def _ticket(reg):
 msg=f'{reg.id}:{reg.event_id}:{reg.user_id}'.encode()
 return f'SCI-{reg.id}-{hmac.new(_key(),msg,hashlib.sha256).hexdigest()[:32]}'

def _ticket_reg(s,token):
 if not isinstance(token,str) or len(token)>100 or not token.startswith('SCI-'):raise HTTPException(422,'Invalid ticket code')
 try:rid=int(token.split('-',2)[1])
 except (ValueError,IndexError):raise HTTPException(422,'Invalid ticket code')
 reg=s.get(EventRegistration,rid)
 if not reg or not hmac.compare_digest(_ticket(reg),token):raise HTTPException(404,'Ticket not found')
 return reg

def _reg_data(s,reg,owner=False):
 event=s.get(ApprovedEvent,reg.event_id);p=s.get(EventProposal,event.proposal_id)
 d=dict(id=reg.id,event_id=reg.event_id,title=p.title,venue=p.venue,start_at=p.start_at,
  event_status=event.status,status=reg.status,registered_at=reg.registered_at,checked_in_at=reg.checked_in_at)
 if owner:d.update(ticket_code=_ticket(reg),qr_url=f'/api/ecosystem/tickets/{reg.id}/qr.svg',
  certificate_url=f'/api/ecosystem/tickets/{reg.id}/certificate')
 return d

@router.get('/engagement/{eid}')
def engagement_status(eid:int,u:User|None=Depends(optional_user),s:Session=Depends(db)):
 e=s.get(ApprovedEvent,eid)
 if not e:raise HTTPException(404,'Event not found')
 holder=u and s.scalar(select(EventRegistration).where(EventRegistration.event_id==eid,EventRegistration.user_id==u.id))
 if e.public and not holder and (not u or u.role not in ('admin','reviewer')):_public_event(s,eid)
 eng=_engagement(s,eid)
 used=s.scalar(select(func.count(EventRegistration.id)).where(EventRegistration.event_id==eid,EventRegistration.status=='registered')) or 0
 if not e.public and not holder and (not u or u.role not in ('admin','reviewer')):raise HTTPException(404,'Event not published')
 can_register=bool(eng and eng.registration_open and e.status in PUBLIC_EVENT_STATES and (not _stamp(s.get(EventProposal,e.proposal_id).start_at) or _stamp(s.get(EventProposal,e.proposal_id).start_at)>datetime.now(MY)) and (not eng.close_at or _stamp(eng.close_at)>datetime.now(MY)))
 return dict(registration_open=can_register,capacity=eng.capacity if eng else 0,
  seats_remaining=max(0,eng.capacity-used) if eng and eng.capacity else None,
  feedback_open=bool(eng and eng.feedback_open),certificates_enabled=bool(eng and eng.certificates_enabled))

@router.patch('/engagement/{eid}')
def configure_engagement(eid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);e=s.get(ApprovedEvent,eid)
 if not e:raise HTTPException(404,'Event not found')
 cfg=s.get(EventEngagement,eid)
 if not cfg:cfg=EventEngagement(event_id=eid);s.add(cfg)
 for k in ('registration_open','feedback_open','certificates_enabled'):
  if k in data:setattr(cfg,k,data[k] is True)
 if 'capacity' in data:
  try:n=int(data['capacity'])
  except (ValueError,TypeError):raise HTTPException(422,'Capacity must be a whole number')
  if n<0 or n>100000:raise HTTPException(422,'Capacity out of range')
  used=s.scalar(select(func.count(EventRegistration.id)).where(EventRegistration.event_id==eid,EventRegistration.status=='registered')) or 0
  if n and n<used:raise HTTPException(422,'Capacity cannot be below existing registrations')
  cfg.capacity=n
  cfg.registered_count=used
 if 'close_at' in data:
  if data['close_at'] and not _stamp(data['close_at']):raise HTTPException(422,'Invalid registration closing date')
  cfg.close_at=_str(data['close_at'],35)
 cfg.updated_at=now();audit(s,u,'engagement_updated','event',eid);s.commit()
 return dict(event_id=eid,registration_open=cfg.registration_open,capacity=cfg.capacity,feedback_open=cfg.feedback_open,certificates_enabled=cfg.certificates_enabled)

@router.post('/events/{eid}/register')
def register(eid:int,u:User=Depends(actor),s:Session=Depends(db)):
 if u.role not in ('student','lecturer','admin','reviewer'):raise HTTPException(403,'Eligible SCI account required')
 e,p=_public_event(s,eid);cfg=_engagement(s,eid)
 if not cfg or not cfg.registration_open:raise HTTPException(409,'Registration is not open')
 if _stamp(p.start_at) and _stamp(p.start_at)<=datetime.now(MY):raise HTTPException(409,'Registration closed when the event started')
 if cfg.close_at and _stamp(cfg.close_at)<=datetime.now(MY):raise HTTPException(409,'Registration deadline passed')
 old=s.scalar(select(EventRegistration).where(EventRegistration.event_id==eid,EventRegistration.user_id==u.id))
 if old and old.status=='registered':
  return _reg_data(s,old,True)
 used=s.scalar(select(func.count(EventRegistration.id)).where(EventRegistration.event_id==eid,EventRegistration.status=='registered')) or 0
 if cfg.capacity and used>=cfg.capacity:raise HTTPException(409,'Event has reached its registration capacity')
 # Atomic seat allocation makes the capacity limit safe under simultaneous requests.
 seat=s.execute(update(EventEngagement).where(EventEngagement.event_id==eid,EventEngagement.registration_open==True,
  (EventEngagement.capacity==0)|(EventEngagement.registered_count<EventEngagement.capacity)).values(registered_count=EventEngagement.registered_count+1))
 if seat.rowcount!=1:raise HTTPException(409,'Event registration is full or closed')
 if old:r=old;r.status='registered';r.registered_at=now()
 else:r=EventRegistration(event_id=eid,user_id=u.id);s.add(r)
 try:
  s.flush();notify(s,u.id,'SCI event registration confirmed',p.title,f'/portal/tickets/{r.id}')
  audit(s,u,'event_registered','event',eid);s.commit()
 except Exception:
  s.rollback();raise HTTPException(409,'Registration conflict; refresh your ticket list')
 return _reg_data(s,r,True)

@router.get('/my-tickets')
def my_tickets(u:User=Depends(actor),s:Session=Depends(db)):
 regs=s.scalars(select(EventRegistration).where(EventRegistration.user_id==u.id).order_by(EventRegistration.id.desc())).all()
 return [_reg_data(s,r,True) for r in regs]

@router.get('/tickets/{rid}')
def ticket_detail(rid:int,u:User=Depends(actor),s:Session=Depends(db)):
 r=s.get(EventRegistration,rid)
 if not r or (r.user_id!=u.id and u.role not in ('admin','reviewer')):raise HTTPException(404,'Ticket not found')
 return _reg_data(s,r,True)

@router.post('/tickets/{rid}/cancel')
def cancel_registration(rid:int,u:User=Depends(actor),s:Session=Depends(db)):
 r=s.get(EventRegistration,rid)
 if not r or r.user_id!=u.id:raise HTTPException(404,'Ticket not found')
 if r.checked_in_at:raise HTTPException(409,'You already checked in to this event')
 p=s.get(EventProposal,s.get(ApprovedEvent,r.event_id).proposal_id)
 if _stamp(p.start_at) and _stamp(p.start_at)<=datetime.now(MY):raise HTTPException(409,'This event has already started')
 # Conditional update: a double click can only free one seat.
 done=s.execute(update(EventRegistration).where(EventRegistration.id==rid,EventRegistration.status=='registered',EventRegistration.checked_in_at.is_(None)).values(status='cancelled'))
 if done.rowcount!=1:raise HTTPException(409,'Registration is already cancelled')
 s.execute(update(EventEngagement).where(EventEngagement.event_id==r.event_id,EventEngagement.registered_count>0).values(registered_count=EventEngagement.registered_count-1))
 audit(s,u,'event_registration_cancelled','event',r.event_id);s.commit()
 return {'id':rid,'status':'cancelled'}

@router.get('/tickets/{rid}/qr.svg')
def ticket_qr(rid:int,u:User=Depends(actor),s:Session=Depends(db)):
 r=s.get(EventRegistration,rid)
 if not r or (r.user_id!=u.id and u.role not in ('admin','reviewer')):raise HTTPException(404,'Ticket not found')
 import qrcode
 from qrcode.image.svg import SvgPathImage
 img=qrcode.make(_ticket(r),image_factory=SvgPathImage,box_size=8,border=2)
 payload=img.to_string()
 return Response(content=payload,media_type='image/svg+xml',headers={'Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'})

@router.get('/events/{eid}/registrations')
def registrations(eid:int,u:User=Depends(actor),s:Session=Depends(db)):
 _staff(u);_auth_event(s,eid,u)
 regs=s.scalars(select(EventRegistration).where(EventRegistration.event_id==eid).order_by(EventRegistration.id.desc())).all()
 return [dict(**_reg_data(s,r),name=s.get(User,r.user_id).name if s.get(User,r.user_id) else '',
   email=s.get(User,r.user_id).email if s.get(User,r.user_id) else '',ticket_code=_ticket(r)) for r in regs]

@router.post('/check-in')
def checkin(data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 _staff(u);r=_ticket_reg(s,data.get('ticket_code'))
 if r.status!='registered':raise HTTPException(409,'Ticket is not active')
 if r.checked_in_at:return {'status':'already_checked_in','checked_in_at':r.checked_in_at}
 e=s.get(ApprovedEvent,r.event_id)
 if e.status=='cancelled':raise HTTPException(409,'Event is cancelled')
 p=s.get(EventProposal,e.proposal_id)
 # Attendance outside the actual event window is disallowed for institutional use.
 # Sample-only demo mode deliberately allows staff to test the workflow at any time.
 if get_setting(s,'demo_mode','false')!='true':
  start=_stamp(p.start_at);end=_stamp(p.end_at)
  current=datetime.now(MY)
  if start and current<start-timedelta(hours=2):raise HTTPException(409,'Check-in opens two hours before the event')
  if end and current>end+timedelta(hours=6):raise HTTPException(409,'Check-in window has closed; contact SCI for an audited correction')
 r.checked_in_at=now();r.checked_in_by=u.id
 audit(s,u,'qr_checkin','registration',r.id,{'event_id':r.event_id})
 notify(s,r.user_id,'SCI event check-in recorded',p.title,f'/portal/tickets/{r.id}')
 s.commit();return {'status':'checked_in','id':r.id,'event_id':r.event_id,'checked_in_at':r.checked_in_at,'name':s.get(User,r.user_id).name}

@router.post('/tickets/{rid}/feedback')
def feedback(rid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 r=s.get(EventRegistration,rid)
 if not r or r.user_id!=u.id:raise HTTPException(404,'Ticket not found')
 if not r.checked_in_at:raise HTTPException(409,'Feedback is available after attending and checking in')
 cfg=s.get(EventEngagement,r.event_id)
 if cfg and not cfg.feedback_open:raise HTTPException(409,'Feedback collection is closed')
 old=s.scalar(select(EventFeedback).where(EventFeedback.registration_id==rid))
 if old:raise HTTPException(409,'Feedback already recorded')
 try:rating=int(data.get('rating'))
 except (TypeError,ValueError):raise HTTPException(422,'Rating must be 1–5')
 if not 1<=rating<=5:raise HTTPException(422,'Rating must be 1–5')
 s.add(EventFeedback(registration_id=rid,rating=rating,comment=_str(data.get('comment'),1200)))
 audit(s,u,'event_feedback','registration',rid);s.commit()
 return {'status':'received','rating':rating}

@router.get('/events/{eid}/feedback-summary')
def feedback_summary(eid:int,u:User=Depends(actor),s:Session=Depends(db)):
 _staff(u)
 rows=s.scalars(select(EventFeedback).join(EventRegistration,EventFeedback.registration_id==EventRegistration.id).where(EventRegistration.event_id==eid)).all()
 return {'count':len(rows),'average_rating':round(sum(x.rating for x in rows)/len(rows),2) if rows else None,
  'distribution':{str(v):sum(x.rating==v for x in rows) for v in range(1,6)}}

@router.get('/tickets/{rid}/certificate')
def certificate(rid:int,u:User=Depends(actor),s:Session=Depends(db)):
 r=s.get(EventRegistration,rid)
 if not r or (r.user_id!=u.id and u.role!='admin'):raise HTTPException(404,'Ticket not found')
 cfg=s.get(EventEngagement,r.event_id)
 e=s.get(ApprovedEvent,r.event_id)
 if not r.checked_in_at or not cfg or not cfg.certificates_enabled or e.status not in ('completed_unverified','completed_verified'):
  raise HTTPException(409,'Participation acknowledgement is not currently available')
 from reportlab.pdfgen import canvas
 from reportlab.lib.colors import HexColor
 from reportlab.lib.utils import ImageReader
 buf=io.BytesIO();c=canvas.Canvas(buf,pagesize=(842,595),pageCompression=1)
 c.setFillColor(HexColor('#F5FAF6'));c.rect(0,0,842,595,fill=1,stroke=0)
 c.setFillColor(HexColor('#14291E'));c.rect(0,520,842,75,fill=1,stroke=0)
 c.setFillColor(HexColor('#CAF3D6'));c.setFont('Helvetica-Bold',20)
 c.drawString(50,548,'SCI CONNECT  /  PARTICIPATION ACKNOWLEDGEMENT')
 c.setFillColor(HexColor('#237346'));c.setFont('Helvetica-Bold',28)
 c.drawCentredString(421,427,'Certificate of Participation')
 c.setFillColor(HexColor('#14291E'));c.setFont('Helvetica',15)
 c.drawCentredString(421,365,'This local SCI Connect record acknowledges attendance by')
 name=s.get(User,r.user_id).name[:70]
 from reportlab.pdfbase.pdfmetrics import stringWidth
 font=min(25,700/max(stringWidth(name,'Helvetica-Bold',1),1))
 c.setFont('Helvetica-Bold',font)
 c.drawCentredString(421,320,name)
 p=s.get(EventProposal,e.proposal_id)
 c.setFont('Helvetica',14);c.drawCentredString(421,276,'at the event:')
 title=p.title[:110]
 fontsize=min(17,740/max(stringWidth(title,'Helvetica-Bold',1),1))
 c.setFont('Helvetica-Bold',fontsize);c.drawCentredString(421,240,title)
 c.setFont('Helvetica',12);c.drawCentredString(421,205,'Attendance recorded: '+r.checked_in_at[:10]+'  |  Reference: SCI-TICKET-'+str(r.id))
 c.setStrokeColor(HexColor('#DAEAE0'));c.line(50,125,792,125)
 c.setFont('Helvetica',10);c.setFillColor(HexColor('#237346'))
 c.drawCentredString(421,101,'System-generated participation acknowledgement • Not an official university award or academic credential')
 c.drawCentredString(421,83,'Issued only when enabled by an authorized SCI Connect administrator')
 c.showPage();c.save()
 return Response(content=buf.getvalue(),media_type='application/pdf',headers={
  'Content-Disposition':f'attachment; filename="SCI_Participation_{rid}.pdf"',
  'Cache-Control':'private, no-store'})

# V3.5 — live editorial content studio, safe publication and local image library
@router.get('/content/public')
def content_public(s:Session=Depends(db)):
 entries=s.scalars(select(ContentBlock)).all()
 return {**CONTENT_DEFAULTS,**{c.key:c.published for c in entries if c.key in CONTENT_DEFAULTS}}

@router.get('/content')
def content_admin(u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);rows={x.key:x for x in s.scalars(select(ContentBlock)).all()}
 return [dict(key=k,published=rows[k].published if k in rows else default,
  draft=rows[k].draft if k in rows else default,version=rows[k].version if k in rows else 0,
  updated_at=rows[k].updated_at if k in rows else '') for k,default in CONTENT_DEFAULTS.items()]

@router.put('/content/{key}')
def edit_content(key:str,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 if key not in CONTENT_DEFAULTS:raise HTTPException(404,'Unknown editable content field')
 value=_str(data.get('value'),2000)
 if key=='hero_media_id':
  if value:
   try:x=s.get(MediaAsset,int(value))
   except (TypeError,ValueError):x=None
   if not x or not x.published:raise HTTPException(422,'Publish the image in Media Library first')
 if key=='hero_media_position':
  import re
  if not re.fullmatch(r'(?:\d{1,3})% (?:\d{1,3})%',value):raise HTTPException(422,'Position should look like 50% 50%')
  x,y=[int(v[:-1]) for v in value.split()]
  if x>100 or y>100:raise HTTPException(422,'Position percentages must be 0–100')
 if key=='hero_title' and not value:raise HTTPException(422,'Hero title cannot be empty')
 c=s.get(ContentBlock,key)
 if not c:c=ContentBlock(key=key,published=CONTENT_DEFAULTS[key],draft=CONTENT_DEFAULTS[key],version=0);s.add(c)
 if 'version' in data and int(data['version'])!=c.version:raise HTTPException(409,'Another admin changed this field; refresh')
 c.draft=value
 if data.get('publish') is True:c.published=value
 c.version+=1;c.updated_by=u.id;c.updated_at=now()
 audit(s,u,'content_published' if data.get('publish') else 'content_draft_saved','content',key)
 s.commit();return {'key':key,'draft':c.draft,'published':c.published,'version':c.version}

@router.get('/media')
def media_list(u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 return [dict(id=m.id,filename=m.filename,alt=m.alt,mime=m.mime,size=m.size,
  published=m.published,url=f'/api/ecosystem/media/{m.id}') for m in s.scalars(select(MediaAsset).order_by(MediaAsset.id.desc())).all()]

MEDIA=UPLOADS/'content'
@router.post('/media')
async def media_upload(file:UploadFile=File(...),u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u)
 data=await file.read(6*1024*1024+1)
 if len(data)>6*1024*1024:raise HTTPException(413,'Image exceeds the 6 MB upload limit')
 from PIL import Image
 try:
  image=Image.open(io.BytesIO(data));image.verify()
  check=Image.open(io.BytesIO(data));width,height=check.size
  fmt=check.format
 except Exception:raise HTTPException(422,'Image could not be decoded')
 mime={'PNG':'image/png','JPEG':'image/jpeg','WEBP':'image/webp'}.get(fmt)
 if not mime or width<32 or height<32 or width>8000 or height>8000:raise HTTPException(422,'Use a 32–8000px PNG, JPG or WebP image')
 suffix={'PNG':'.png','JPEG':'.jpg','WEBP':'.webp'}[fmt]
 MEDIA.mkdir(parents=True,exist_ok=True)
 filename=secrets.token_hex(20)+suffix;(MEDIA/filename).write_bytes(data)
 item=MediaAsset(filename=_str(file.filename,220),storage_name=filename,mime=mime,
  size=len(data),uploader_id=u.id,alt=_str(file.filename.rsplit('.',1)[0],180))
 s.add(item);s.flush();audit(s,u,'media_uploaded','media',item.id);s.commit()
 return {'id':item.id,'url':f'/api/ecosystem/media/{item.id}','published':False}

@router.patch('/media/{mid}')
def media_edit(mid:int,data:dict,u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);m=s.get(MediaAsset,mid)
 if not m:raise HTTPException(404,'Image not found')
 if 'alt' in data:m.alt=_str(data['alt'],240)
 if 'published' in data:m.published=data['published'] is True
 audit(s,u,'media_edited','media',mid);s.commit()
 return {'id':mid,'alt':m.alt,'published':m.published}

@router.get('/media/{mid}')
def media_get(mid:int,u:User|None=Depends(optional_user),s:Session=Depends(db)):
 m=s.get(MediaAsset,mid)
 if not m or (not m.published and (not u or u.role!='admin')):raise HTTPException(404,'Image not published')
 file=(MEDIA/m.storage_name)
 if not file.is_file():raise HTTPException(404,'Image unavailable')
 return FileResponse(file,media_type=m.mime,headers={'X-Content-Type-Options':'nosniff','Cache-Control':'private, max-age=120' if not m.published else 'public, max-age=3600'})

# V3.6 — source-grounded analytics, no model-generated decisions
@router.get('/analytics')
def analytics(year:str='',u:User=Depends(actor),s:Session=Depends(db)):
 _staff(u)
 proposals=s.scalars(select(EventProposal)).all()
 if year:proposals=[p for p in proposals if p.academic_year==year]
 ids={p.id for p in proposals}
 events=[e for e in s.scalars(select(ApprovedEvent)).all() if e.proposal_id in ids]
 eventids={e.id for e in events}
 reports=[r for r in s.scalars(select(PostEventReport)).all() if r.event_id in eventids]
 verified=[r for r in reports if r.status=='verified']
 regs=[r for r in s.scalars(select(EventRegistration)).all() if r.event_id in eventids and r.status=='registered']
 feedback=[f for f in s.scalars(select(EventFeedback)).all() if any(x.id==f.registration_id for x in regs)]
 time_review=[]
 for p in proposals:
  a=_stamp(p.submitted_at);b=_stamp(p.decided_at)
  if a and b and b>=a:time_review.append(round((b-a).total_seconds()/3600,2))
 months={}
 for p in proposals:
  key=(p.created_at or '')[:7]
  if key:months[key]=months.get(key,0)+1
 grouped={}
 for p in proposals:grouped[p.status]=grouped.get(p.status,0)+1
 byclub={}
 for p in proposals:
  if p.club_id:
   c=s.get(Club,p.club_id);name=c.name if c else f'Club #{p.club_id}'
   byclub[name]=byclub.get(name,0)+1
 totals={'proposals':len(proposals),'approved_proposals':sum(p.status=='approved' for p in proposals),
  'approved_upcoming':sum(e.status in PUBLIC_EVENT_STATES for e in events),
  'verified_completed':len(verified),'actual_beneficiaries':sum(r.beneficiaries or 0 for r in verified),
  'actual_external_fund_rm':round(sum(r.external_fund or 0 for r in verified),2),
  'actual_own_fund_rm':round(sum(r.own_fund or 0 for r in verified),2),
  'registrations':len(regs),'checked_in':sum(bool(r.checked_in_at) for r in regs),
  'feedback_responses':len(feedback),
  'average_feedback':round(sum(f.rating for f in feedback)/len(feedback),2) if feedback else None,
  'median_review_hours':round(median(time_review),1) if time_review else None}
 insights=[]
 if totals['proposals'] and grouped.get('changes_requested',0)>0:insights.append(f'{grouped["changes_requested"]} proposal(s) currently need applicant revisions.')
 if totals['approved_upcoming']:insights.append(f'{totals["approved_upcoming"]} approved event(s) are still in an upcoming/scheduled state; this is not proof of completion.')
 if totals['registrations'] and totals['checked_in']<totals['registrations']:insights.append('Attendance is below registration; review event dates before interpreting the gap.')
 if not verified:insights.append('No verified post-event reports match these filters; actual impact totals are zero for this selection.')
 return {'year':year,'totals':totals,'proposal_statuses':grouped,
  'proposal_months':[{'month':k,'count':v} for k,v in sorted(months.items())],
  'proposals_by_club':byclub,'insights':insights,
  'source_links':{'proposals':'/admin/proposals','events':'/admin/events','verification':'/admin/post-event-reviews'},
  'explanation':'Descriptive, rule-based summaries from authorized SCI Connect database records. No predictive AI or automatic approval.'}

# In-app reminders are idempotently dispatched on request and by a server-side sweep while running.
def run_reminders(s):
 from .campus_models import UserPreference
 def allows(uid):
  preference=s.get(UserPreference,uid)
  return preference is None or preference.reminders is not False
 today=datetime.now(MY);created=0
 admins=s.scalars(select(User).where(User.role=='admin',User.active==True)).all()
 for p in s.scalars(select(EventProposal)).all():
  if p.status in ('submitted','resubmitted') and _stamp(p.submitted_at):
   if (today-_stamp(p.submitted_at)).days>=3:
    for a in admins:
     key=f'review:{p.id}:{p.version}:{a.id}'
     if allows(a.id) and not s.get(ReminderSent,key):
      notify(s,a.id,'SCI proposal awaiting review',p.ref+' · '+p.title,f'/admin/proposals/{p.id}/review')
      s.add(ReminderSent(key=key,user_id=a.id));created+=1
  if p.status=='approved' and p.report_status=='awaiting_submission' and _stamp(p.end_at):
   end=_stamp(p.end_at)
   if today>=end+timedelta(days=3):
    key=f'report:{p.id}:{p.version}:{p.owner_id}'
    if allows(p.owner_id) and not s.get(ReminderSent,key):
     notify(s,p.owner_id,'SCI post-event report reminder',f'Please submit actual outcomes and evidence for {p.title}',f'/portal/events')
     s.add(ReminderSent(key=key,user_id=p.owner_id));created+=1
 s.commit();return created

@router.post('/reminders/run')
def reminders_manual(u:User=Depends(actor),s:Session=Depends(db)):
 must_admin(u);count=run_reminders(s);audit(s,u,'reminders_dispatched','system','',{'created':count});s.commit()
 return {'notifications_created':count,'delivery':'in-app only'}
