"""Opt-in sample event for SCI Connect V3.6 LOCAL DEMO MODE ONLY.

Runs only against an explicitly demo-marked installation and never overwrites
an existing proposal/event. Synthetic records are labeled as demonstrations.
"""
import json
from sqlalchemy import select
from app.db import SessionLocal, init_db, User, Setting, Audit, now
from app.proposal_models import EventProposal, ApprovedEvent, ProposalReview, ProposalVersion
from app.ecosystem_models import EventEngagement, ProposalTemplate, migrate_ecosystem_schema

MARK='SCI-PR-V36-EXAMPLE'

def main():
 init_db();migrate_ecosystem_schema()
 with SessionLocal() as s:
  setting=s.get(Setting,'demo_mode')
  if not setting or setting.value.lower()!='true':
   raise SystemExit('REFUSED: this utility works only when demo_mode is true. No changes made.')
  prior=s.scalar(select(EventProposal).where(EventProposal.ref==MARK))
  if prior:
   print(f'Example already exists: proposal #{prior.id}. No duplicate created.')
   return
  admin=s.scalar(select(User).where(User.email=='admin@sci.demo',User.active==True))
  student=s.scalar(select(User).where(User.email=='student@sci.demo',User.active==True))
  if not admin or not student:
   raise SystemExit('REFUSED: this utility requires the original demo admin/student accounts. No changes made.')
  details={
   'person_in_charge':'SCI Demo Student',
   'organizer_email':'student@sci.demo',
   'rationale':'DEMO ONLY: practice organizing a computer science learning event through SCI Connect.',
   'objectives':'DEMO ONLY: teach beginner-friendly project presentation skills; test registration and check-in.',
   'agenda':'DEMO ONLY: welcome, two short workshops, practical exercises, reflection, closing.',
   'declaration':True,'venue_mode':'onsite',
   'budget_items':[{'category':'Print materials','quantity':10,'unit_price':2.0,'funding_source':'Own'}],
   'success_indicators':'DEMO ONLY: test registration and record attendance without counting fictional impact as verified.',
   'expected_participants':'40',
  }
  p=EventProposal(ref=MARK,owner_id=student.id,title='[DEMO] SCI Digital Skills Showcase',
   category='SCI Committee Activity',classification_requested='Neither',classification_final='Neither',
   academic_year='2026/2027',start_at='2027-01-20T10:00:00+08:00',end_at='2027-01-20T14:00:00+08:00',
   venue='[DEMO] SCI Learning Studio',target_group='SCI Students',estimated_beneficiaries=40,
   estimated_external_fund=0,estimated_own_fund=20,payload=json.dumps(details),
   status='approved',event_status='approved_upcoming',report_status='awaiting_submission',
   public=True,version=3,created_at=now(),updated_at=now(),submitted_at=now(),decided_at=now())
  s.add(p);s.flush()
  s.add(ProposalVersion(proposal_id=p.id,version=2,snapshot=json.dumps({'title':p.title,'details':details,'is_demo':True}),created_by=student.id))
  s.add(ProposalReview(proposal_id=p.id,actor_id=student.id,from_status='draft',to_status='submitted',comment='Synthetic sample submitted for local feature testing'))
  s.add(ProposalReview(proposal_id=p.id,actor_id=admin.id,from_status='submitted',to_status='approved',comment='Synthetic example approval for local feature testing. NOT an AIU official approval.'))
  event=ApprovedEvent(proposal_id=p.id,status='approved_upcoming',public=True,created_at=now(),updated_at=now())
  s.add(event);s.flush()
  s.add(EventEngagement(event_id=event.id,capacity=40,registered_count=0,registration_open=True,feedback_open=True,certificates_enabled=True))
  if not s.scalar(select(ProposalTemplate).limit(1)):
   s.add(ProposalTemplate(name='[DEMO] SCI Practical Workshop',description='Sample only — prefill common workshop objectives and agenda.',category='Research Activity',fields=json.dumps({'category':'Research Activity','rationale':'Explain the problem your workshop addresses.','objectives':'List three measurable learning outcomes.','agenda':'1. Welcome 2. Demonstration 3. Hands-on practice 4. Reflection.'}),created_by=admin.id))
  s.add(Audit(user_id=admin.id,action='optional_demo_event_created',entity='approved_event',entity_id=str(event.id),details=json.dumps({'proposal_ref':MARK,'synthetic':True})))
  s.commit()
  print('Example created. Event:',event.id,'Proposal:',p.id)
  print('Sign in as student@sci.demo to register. Sign in as admin@sci.demo to open Registration & QR Attendance.')
  print('All sample text and records are demo-only. The event is NOT completed and does not contribute verified impact.')

if __name__=='__main__':main()
