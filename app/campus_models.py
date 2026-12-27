"""V3.7–V4.2 additive operational records; never reinterpret legacy activities."""
from sqlalchemy import Column,Integer,String,Text,Float,Boolean,ForeignKey,UniqueConstraint,Index
from .db import Base,now

class UserPreference(Base):
 __tablename__='campus_preferences'
 user_id=Column(Integer,ForeignKey('users.id'),primary_key=True)
 language=Column(String(6),default='en'); reminders=Column(Boolean,default=True)
 reduced_motion=Column(Boolean,default=False); updated_at=Column(String(35),default=now)

class Endorsement(Base):
 __tablename__='campus_endorsements'
 __table_args__=(UniqueConstraint('proposal_id','endorser_id',name='uq_endorsement_pair'),)
 id=Column(Integer,primary_key=True)
 proposal_id=Column(Integer,ForeignKey('event_proposals.id'),nullable=False,index=True)
 endorser_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True)
 status=Column(String(22),default='pending')
 comment=Column(Text,default=''); created_at=Column(String(35),default=now); updated_at=Column(String(35),default=now)

class Amendment(Base):
 __tablename__='campus_amendments'
 id=Column(Integer,primary_key=True);proposal_id=Column(Integer,ForeignKey('event_proposals.id'),nullable=False,index=True)
 author_id=Column(Integer,ForeignKey('users.id'),nullable=False); payload=Column(Text,nullable=False)
 original=Column(Text,nullable=False); status=Column(String(22),default='pending')
 reason=Column(Text,nullable=False);decision_note=Column(Text,default='')
 decided_by=Column(Integer,ForeignKey('users.id'));created_at=Column(String(35),default=now); decided_at=Column(String(35))

class BudgetItem(Base):
 __tablename__='campus_budget_items'
 id=Column(Integer,primary_key=True);proposal_id=Column(Integer,ForeignKey('event_proposals.id'),nullable=False,index=True)
 label=Column(String(160),nullable=False);quantity=Column(Integer,default=1)
 unit_cost_cents=Column(Integer,default=0);approved_cents=Column(Integer,default=0);actual_cents=Column(Integer,default=0)
 funding_source=Column(String(60),default='own');receipt_file_id=Column(Integer,ForeignKey('proposal_attachments.id'))
 updated_at=Column(String(35),default=now)

class Venue(Base):
 __tablename__='campus_venues'
 id=Column(Integer,primary_key=True);name=Column(String(150),nullable=False,unique=True)
 location=Column(String(250),default='');capacity=Column(Integer,default=0);active=Column(Boolean,default=True)
 managed_by=Column(Integer,ForeignKey('users.id'));notes=Column(Text,default='')

class Resource(Base):
 __tablename__='campus_resources'
 id=Column(Integer,primary_key=True);name=Column(String(150),nullable=False)
 category=Column(String(70),default='Equipment');total=Column(Integer,default=1);active=Column(Boolean,default=True)
 notes=Column(Text,default='')

class ResourceRequest(Base):
 __tablename__='campus_resource_requests'
 id=Column(Integer,primary_key=True)
 proposal_id=Column(Integer,ForeignKey('event_proposals.id'),nullable=False,index=True)
 venue_id=Column(Integer,ForeignKey('campus_venues.id'))
 resource_id=Column(Integer,ForeignKey('campus_resources.id'))
 quantity=Column(Integer,default=1)
 start_at=Column(String(35),nullable=False);end_at=Column(String(35),nullable=False)
 status=Column(String(24),default='pending',index=True);owner_id=Column(Integer,ForeignKey('users.id'),nullable=False)
 reviewer_id=Column(Integer,ForeignKey('users.id')); note=Column(Text,default='');review_note=Column(Text,default='')
 created_at=Column(String(35),default=now);decided_at=Column(String(35))

class EventTask(Base):
 __tablename__='campus_tasks'
 id=Column(Integer,primary_key=True);event_id=Column(Integer,ForeignKey('approved_events.id'),nullable=False,index=True)
 title=Column(String(180),nullable=False);details=Column(Text,default='');owner_id=Column(Integer,ForeignKey('users.id'))
 due_at=Column(String(35),default='');status=Column(String(20),default='todo');created_by=Column(Integer,ForeignKey('users.id'))
 updated_at=Column(String(35),default=now)

class VolunteerHours(Base):
 __tablename__='campus_volunteer_hours'
 id=Column(Integer,primary_key=True);event_id=Column(Integer,ForeignKey('approved_events.id'),nullable=False,index=True)
 user_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True)
 minutes=Column(Integer,nullable=False);note=Column(Text,default='')
 status=Column(String(20),default='pending');submitted_by=Column(Integer,ForeignKey('users.id'))
 verified_by=Column(Integer,ForeignKey('users.id'));verified_at=Column(String(35))
 created_at=Column(String(35),default=now)

class LeadershipRecord(Base):
 __tablename__='campus_leadership'
 id=Column(Integer,primary_key=True);user_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True)
 club_id=Column(Integer,ForeignKey('clubs.id'));title=Column(String(150),nullable=False)
 since=Column(String(16),default='');until=Column(String(16),default='');verified_by=Column(Integer,ForeignKey('users.id'),nullable=False)
 note=Column(Text,default='');created_at=Column(String(35),default=now)

class IntegrationConfig(Base):
 __tablename__='campus_integrations'
 name=Column(String(40),primary_key=True);enabled=Column(Boolean,default=False)
 mode=Column(String(25),default='not_connected'); public_label=Column(String(130),default='')
 updated_at=Column(String(35),default=now)

Index('ix_reservation_window',ResourceRequest.start_at,ResourceRequest.end_at,ResourceRequest.status)
