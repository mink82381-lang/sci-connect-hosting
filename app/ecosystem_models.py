"""SCI Connect V3.3–3.6 additive ecosystem entities; V3.2 schema unchanged."""
from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, Float, UniqueConstraint
from .db import Base, now

class ProposalTemplate(Base):
 __tablename__='proposal_templates'
 id=Column(Integer,primary_key=True)
 name=Column(String(160),nullable=False);description=Column(Text,default='')
 category=Column(String(100),default='');fields=Column(Text,default='{}')
 enabled=Column(Boolean,default=True);created_by=Column(Integer,ForeignKey('users.id'))
 updated_at=Column(String(35),default=now)

class EventEngagement(Base):
 __tablename__='event_engagement'
 event_id=Column(Integer,ForeignKey('approved_events.id'),primary_key=True)
 registration_open=Column(Boolean,default=False)
 capacity=Column(Integer,default=0)
 registered_count=Column(Integer,default=0)
 feedback_open=Column(Boolean,default=True)
 certificates_enabled=Column(Boolean,default=False)
 close_at=Column(String(35),default='')
 updated_at=Column(String(35),default=now)

class EventRegistration(Base):
 __tablename__='event_registrations'
 __table_args__=(UniqueConstraint('event_id','user_id',name='uq_event_registration_owner'),)
 id=Column(Integer,primary_key=True)
 event_id=Column(Integer,ForeignKey('approved_events.id'),nullable=False,index=True)
 user_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True)
 status=Column(String(20),default='registered')
 registered_at=Column(String(35),default=now)
 checked_in_at=Column(String(35))
 checked_in_by=Column(Integer,ForeignKey('users.id'))

class EventFeedback(Base):
 __tablename__='event_feedback'
 __table_args__=(UniqueConstraint('registration_id',name='uq_event_feedback_reg'),)
 id=Column(Integer,primary_key=True)
 registration_id=Column(Integer,ForeignKey('event_registrations.id'),nullable=False)
 rating=Column(Integer,nullable=False)
 comment=Column(Text,default='')
 created_at=Column(String(35),default=now)

class ContentBlock(Base):
 __tablename__='content_blocks'
 key=Column(String(80),primary_key=True)
 published=Column(Text,default='')
 draft=Column(Text,default='')
 version=Column(Integer,default=1)
 updated_by=Column(Integer,ForeignKey('users.id'))
 updated_at=Column(String(35),default=now)

class MediaAsset(Base):
 __tablename__='media_assets'
 id=Column(Integer,primary_key=True)
 filename=Column(String(220),nullable=False)
 storage_name=Column(String(100),unique=True,nullable=False)
 mime=Column(String(90),nullable=False)
 alt=Column(String(240),default='')
 size=Column(Integer,default=0)
 published=Column(Boolean,default=False)
 uploader_id=Column(Integer,ForeignKey('users.id'),nullable=False)
 created_at=Column(String(35),default=now)

class ReminderSent(Base):
 __tablename__='reminders_sent'
 key=Column(String(150),primary_key=True)
 user_id=Column(Integer,ForeignKey('users.id'),nullable=False)
 created_at=Column(String(35),default=now)


def migrate_ecosystem_schema():
 """Idempotent, additive repair for early local V3.6 preview databases.

 SQLAlchemy create_all does not add columns to an existing SQLite table.
 This keeps already-created registrations and safely initializes the new
 capacity counter rather than dropping/replacing the table.
 """
 from sqlalchemy import inspect, text
 from .db import engine
 with engine.begin() as con:
  inspector=inspect(con)
  if 'event_engagement' in inspector.get_table_names():
   names={col['name'] for col in inspector.get_columns('event_engagement')}
   if 'registered_count' not in names:
    con.execute(text('ALTER TABLE event_engagement ADD COLUMN registered_count INTEGER NOT NULL DEFAULT 0'))
   # Reconcile counters to committed registration rows after a past interrupted shutdown.
   if 'event_registrations' in inspector.get_table_names():
    con.execute(text('UPDATE event_engagement SET registered_count = '
     '(SELECT COUNT(*) FROM event_registrations AS r WHERE r.event_id = event_engagement.event_id AND r.status = :active)'),{'active':'registered'})
