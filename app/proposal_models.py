"""SCI V3.2 additive proposal and completion entities; legacy tables stay unchanged."""
from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey, Float, UniqueConstraint, Index
from .db import Base, now

class EventProposal(Base):
 __tablename__='event_proposals'
 id=Column(Integer,primary_key=True)
 ref=Column(String(35),unique=True,index=True)
 owner_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True)
 title=Column(String(220),default='')
 category=Column(String(100),default='')
 classification_requested=Column(String(20),default='')
 classification_final=Column(String(20),default='')
 is_3zero=Column(Boolean,default=False)
 club_id=Column(Integer,ForeignKey('clubs.id'),nullable=True)
 academic_year=Column(String(30),default='2026/2027')
 start_at=Column(String(35),default='')
 end_at=Column(String(35),default='')
 venue=Column(String(200),default='')
 target_group=Column(String(150),default='')
 estimated_beneficiaries=Column(Integer,default=0)
 estimated_external_fund=Column(Float,default=0)
 estimated_own_fund=Column(Float,default=0)
 payload=Column(Text,default='{}')
 status=Column(String(25),default='draft',index=True)
 event_status=Column(String(30),default='proposed')
 report_status=Column(String(30),default='not_due')
 public=Column(Boolean,default=False)
 version=Column(Integer,default=1)
 created_at=Column(String(35),default=now)
 updated_at=Column(String(35),default=now)
 submitted_at=Column(String(35));decided_at=Column(String(35))

class ProposalVersion(Base):
 __tablename__='proposal_versions';__table_args__=(UniqueConstraint('proposal_id','version'),)
 id=Column(Integer,primary_key=True)
 proposal_id=Column(Integer,ForeignKey('event_proposals.id'),nullable=False,index=True)
 version=Column(Integer,nullable=False)
 snapshot=Column(Text,nullable=False)
 created_by=Column(Integer,ForeignKey('users.id'),nullable=False)
 created_at=Column(String(35),default=now)

class ProposalReview(Base):
 __tablename__='proposal_reviews'
 id=Column(Integer,primary_key=True)
 proposal_id=Column(Integer,ForeignKey('event_proposals.id'),nullable=False,index=True)
 actor_id=Column(Integer,ForeignKey('users.id'),nullable=False)
 from_status=Column(String(30),default='')
 to_status=Column(String(30),nullable=False)
 comment=Column(Text,default='')
 conditions=Column(Text,default='')
 created_at=Column(String(35),default=now)

class ProposalAttachment(Base):
 __tablename__='proposal_attachments'
 id=Column(Integer,primary_key=True)
 proposal_id=Column(Integer,ForeignKey('event_proposals.id'),nullable=False,index=True)
 report_id=Column(Integer,ForeignKey('post_event_reports.id'),nullable=True)
 uploader_id=Column(Integer,ForeignKey('users.id'),nullable=False)
 kind=Column(String(40),default='proposal')
 name=Column(String(200),default='')
 path=Column(String(150),default='')
 mime=Column(String(150),default='')
 sha256=Column(String(64),default='')
 size=Column(Integer,default=0)
 created_at=Column(String(35),default=now)

class ApprovedEvent(Base):
 __tablename__='approved_events'
 id=Column(Integer,primary_key=True)
 proposal_id=Column(Integer,ForeignKey('event_proposals.id'),unique=True,nullable=False,index=True)
 status=Column(String(35),default='approved_upcoming')
 public=Column(Boolean,default=False)
 reason=Column(Text,default='')
 created_at=Column(String(35),default=now)
 updated_at=Column(String(35),default=now)

class PostEventReport(Base):
 __tablename__='post_event_reports'
 id=Column(Integer,primary_key=True)
 event_id=Column(Integer,ForeignKey('approved_events.id'),unique=True,nullable=False)
 reporter_id=Column(Integer,ForeignKey('users.id'),nullable=False)
 activity_id=Column(Integer,ForeignKey('activities.id'),unique=True,nullable=True)
 status=Column(String(30),default='draft')
 version=Column(Integer,default=1)
 payload=Column(Text,default='{}')
 actual_start=Column(String(35),default='')
 actual_end=Column(String(35),default='')
 actual_venue=Column(String(200),default='')
 beneficiaries=Column(Integer,default=0)
 external_fund=Column(Float,default=0)
 own_fund=Column(Float,default=0)
 outcome=Column(Text,default='')
 social_url=Column(Text,default='')
 submitted_at=Column(String(35))
 verified_at=Column(String(35))
 updated_at=Column(String(35),default=now)

class ReportVerification(Base):
 __tablename__='report_verifications'
 id=Column(Integer,primary_key=True)
 report_id=Column(Integer,ForeignKey('post_event_reports.id'),nullable=False,index=True)
 actor_id=Column(Integer,ForeignKey('users.id'),nullable=False)
 status=Column(String(30),nullable=False)
 comment=Column(Text,default='')
 created_at=Column(String(35),default=now)

class FAQArticle(Base):
 __tablename__='faq_articles'
 id=Column(Integer,primary_key=True)
 question=Column(String(300),nullable=False)
 alternatives=Column(Text,default='')
 answer=Column(Text,nullable=False)
 route=Column(String(250),default='')
 audience=Column(String(30),default='all')
 language=Column(String(12),default='en')
 published=Column(Boolean,default=True)
 version=Column(Integer,default=1)
 reviewed_at=Column(String(35),default=now)
 owner_id=Column(Integer,ForeignKey('users.id'))

class ExportRun(Base):
 __tablename__='export_runs'
 id=Column(Integer,primary_key=True)
 actor_id=Column(Integer,ForeignKey('users.id'),nullable=False)
 template=Column(String(60),nullable=False)
 filters=Column(Text,default='{}')
 row_count=Column(Integer,default=0)
 created_at=Column(String(35),default=now)

class ExcelImportBatch(Base):
 __tablename__='excel_import_batches'
 id=Column(Integer,primary_key=True)
 actor_id=Column(Integer,ForeignKey('users.id'),nullable=False)
 source_name=Column(String(250),default='')
 source_hash=Column(String(64),nullable=False)
 sheet=Column(String(30),nullable=False)
 status=Column(String(30),default='staged')
 warnings=Column(Text,default='[]')
 created_at=Column(String(35),default=now)

class ExcelImportRow(Base):
 __tablename__='excel_import_rows';__table_args__=(UniqueConstraint('batch_id','source_row'),)
 id=Column(Integer,primary_key=True)
 batch_id=Column(Integer,ForeignKey('excel_import_batches.id'),nullable=False)
 source_row=Column(Integer,nullable=False)
 raw_json=Column(Text,nullable=False)
 warnings=Column(Text,default='[]')
 include=Column(Boolean,default=True)
 committed=Column(Boolean,default=False)

Index('ix_proposal_owner_status',EventProposal.owner_id,EventProposal.status)
