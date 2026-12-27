import os
from pathlib import Path
from datetime import datetime, timezone
from sqlalchemy import create_engine, Column, Integer, String, Text, Float, Boolean, ForeignKey, UniqueConstraint, Index, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

BASE=Path(__file__).resolve().parents[1]
DATA=Path(os.environ.get('SCI_DATA_DIR', BASE/'data')); DATA.mkdir(parents=True, exist_ok=True)
UPLOADS=Path(os.environ.get('SCI_UPLOAD_DIR', BASE/'uploads')); UPLOADS.mkdir(parents=True, exist_ok=True)
DB_URL=os.environ.get('DATABASE_URL', f'sqlite:///{DATA / "sci_connect.sqlite3"}')
engine=create_engine(DB_URL,connect_args={'check_same_thread':False} if DB_URL.startswith('sqlite:') else {}, pool_pre_ping=True)
if DB_URL.startswith('sqlite:'):
 @event.listens_for(engine,'connect')
 def _sqlite_foreign_keys(dbapi_connection,connection_record):
  cursor=dbapi_connection.cursor();cursor.execute('PRAGMA foreign_keys=ON');cursor.close()
SessionLocal=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
class Base(DeclarativeBase):pass
def now(): return datetime.now(timezone.utc).isoformat(timespec='microseconds')
class User(Base):
 __tablename__='users'
 id=Column(Integer,primary_key=True); name=Column(String(180),nullable=False); email=Column(String(200),unique=True,nullable=False,index=True); student_id=Column(String(60)); role=Column(String(30),nullable=False,default='student'); password_hash=Column(String(250),nullable=False); active=Column(Boolean,default=True); created_at=Column(String(35),default=now)
class LoginSession(Base):
 __tablename__='login_sessions'
 id=Column(Integer,primary_key=True); user_id=Column(Integer,ForeignKey('users.id'),nullable=False); token_hash=Column(String(64),unique=True,index=True); csrf=Column(String(64)); created_at=Column(String(35),default=now)
class Club(Base):
 __tablename__='clubs'
 id=Column(Integer,primary_key=True); name=Column(String(150),unique=True,nullable=False); club_code=Column(String(100),unique=True,nullable=False); cluster=Column(String(60),nullable=False); advisor=Column(String(160),default=''); model=Column(Text,default=''); summary=Column(Text,default=''); logo=Column(String(250),default=''); active=Column(Boolean,default=True); public=Column(Boolean,default=True); created_at=Column(String(35),default=now)
class Membership(Base):
 __tablename__='memberships'; __table_args__=(UniqueConstraint('club_id','user_id'),)
 id=Column(Integer,primary_key=True); club_id=Column(Integer,ForeignKey('clubs.id'),nullable=False); user_id=Column(Integer,ForeignKey('users.id'),nullable=False); role=Column(String(50),default='Member'); active=Column(Boolean,default=True)
class Activity(Base):
 __tablename__='activities'
 id=Column(Integer,primary_key=True); owner_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True); title=Column(String(220),default=''); activity_type=Column(String(90),default=''); club_id=Column(Integer,ForeignKey('clubs.id'),nullable=True,index=True); start_date=Column(String(16),default=''); end_date=Column(String(16),default=''); in_charge=Column(String(180),default=''); social_url=Column(Text,default=''); evidence_url=Column(Text,default=''); community=Column(String(100),default=''); external_fund=Column(Float,default=0); own_fund=Column(Float,default=0); beneficiaries=Column(Integer,default=0); description=Column(Text,default=''); custom_values=Column(Text,default='{}'); status=Column(String(30),default='draft',index=True); is_public=Column(Boolean,default=False); classification=Column(String(12),default=''); is_3zero=Column(Boolean,default=False); dd_remark=Column(Text,default=''); complete_followup=Column(String(100),default=''); dvca_plan=Column(String(100),default=''); university_plan=Column(String(100),default=''); shift=Column(String(100),default=''); academic_year=Column(String(25),default='2026/2027'); upcoming_id=Column(Integer,ForeignKey('upcoming.id'),unique=True,nullable=True); version=Column(Integer,default=1); created_at=Column(String(35),default=now); submitted_at=Column(String(35)); approved_at=Column(String(35)); updated_at=Column(String(35),default=now)
class Attachment(Base):
 __tablename__='attachments'
 id=Column(Integer,primary_key=True); activity_id=Column(Integer,ForeignKey('activities.id'),nullable=False,index=True); kind=Column(String(50),default='evidence'); name=Column(String(230),default=''); path=Column(String(200),default=''); mime=Column(String(150),default=''); size=Column(Integer,default=0); created_at=Column(String(35),default=now)
class Workflow(Base):
 __tablename__='workflow'
 id=Column(Integer,primary_key=True); activity_id=Column(Integer,ForeignKey('activities.id'),nullable=False,index=True); user_id=Column(Integer,ForeignKey('users.id')); action=Column(String(50),nullable=False); comment=Column(Text,default=''); snapshot=Column(Text,default=''); created_at=Column(String(35),default=now)
class Upcoming(Base):
 __tablename__='upcoming'
 id=Column(Integer,primary_key=True); club_id=Column(Integer,ForeignKey('clubs.id'),nullable=False); title=Column(String(200),nullable=False); expected_date=Column(String(16),default=''); description=Column(Text,default=''); public=Column(Boolean,default=False); created_at=Column(String(35),default=now)
class Notice(Base):
 __tablename__='notifications'
 id=Column(Integer,primary_key=True); user_id=Column(Integer,ForeignKey('users.id'),nullable=False,index=True); title=Column(String(220),nullable=False); body=Column(Text,default=''); href=Column(String(250),default=''); seen=Column(Boolean,default=False); created_at=Column(String(35),default=now)
class CustomField(Base):
 __tablename__='custom_fields'
 id=Column(Integer,primary_key=True); label=Column(String(140),nullable=False); field_key=Column(String(100),unique=True,nullable=False); field_type=Column(String(30),nullable=False,default='text'); required=Column(Boolean,default=False); visible=Column(Boolean,default=True); editable=Column(Boolean,default=True); active=Column(Boolean,default=True); section=Column(String(100),default='Additional Information'); options=Column(Text,default='[]'); sort_order=Column(Integer,default=0); created_at=Column(String(35),default=now)
class DropdownOption(Base):
 __tablename__='dropdown_options'; __table_args__=(UniqueConstraint('category','value'),)
 id=Column(Integer,primary_key=True); category=Column(String(60),nullable=False,index=True); value=Column(String(140),nullable=False); active=Column(Boolean,default=True); sort_order=Column(Integer,default=0)
class Setting(Base):
 __tablename__='settings'
 key=Column(String(70),primary_key=True); value=Column(Text,nullable=False)
class Audit(Base):
 __tablename__='audit'
 id=Column(Integer,primary_key=True); user_id=Column(Integer,ForeignKey('users.id')); action=Column(String(120),nullable=False); entity=Column(String(100),default=''); entity_id=Column(String(100),default=''); details=Column(Text,default=''); created_at=Column(String(35),default=now)
Index('ix_activity_year_type',Activity.academic_year,Activity.activity_type)

def init_db(): Base.metadata.create_all(engine)
