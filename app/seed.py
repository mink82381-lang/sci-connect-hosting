"""Optional demo seed. Never runs on startup automatically."""
from sqlalchemy import select
from .db import *
from .main import pwd_hash

def main():
 init_db()
 with SessionLocal() as s:
  if s.scalar(select(User).limit(1)):
   print('Database contains users. Demo seed skipped (no overwrite).');return
  persons=[('SCI Demo Administrator','admin@sci.demo','admin','DEMO-ADMIN'),('SCI Demo Reviewer','reviewer@sci.demo','reviewer','DEMO-REVIEW'),('SCI Demo Student','student@sci.demo','student','DEMO-STUDENT'),('ProgramMatrix Key Person','officer@sci.demo','student','DEMO-OFFICER'),('Club Member Demo','member@sci.demo','student','DEMO-MEMBER')]
  users=[]
  for name,email,role,student_id in persons:
   x=User(name=name,email=email,role=role,student_id=student_id,password_hash=pwd_hash('SCI-Connect-Demo-2026!'));s.add(x);users.append(x)
  s.flush()
  clubs=[('ProgramMatrix','458-021-0170','Zero Unemployment','Digital literacy and employability initiatives for the SCI community.'),('TensorOrbit','458-021-0221','Zero Unemployment','Applied machine learning, research and peer learning.'),('TechNexus','458-021-0301','Zero Unemployment','Technology learning communities and software skills.'),('AquaSense','458-021-0315','Zero Net Carbon','Data-driven sustainability awareness and environmental technologies.'),('Eco Spark','458-021-0401','Zero Poverty','Community digital inclusion and access initiatives.'),('Aletheia','458-021-0512','Zero Unemployment','Professional skills, responsible innovation and computing activities.')]
  cc=[]
  for name,code,cluster,model in clubs:
   c=Club(name=name,club_code=code,cluster=cluster,advisor='SCI Faculty Advisor (demo)',model=model,summary=model,public=True,active=True);s.add(c);cc.append(c)
  s.flush()
  s.add_all([Membership(club_id=cc[0].id,user_id=users[3].id,role='Key Person'),Membership(club_id=cc[0].id,user_id=users[4].id,role='Member')])
  for category,opts in {'activity_type':['3ZERO Club Activity','Research Activity','SCI Committee Activity','Other'],'community':['Community','Industry','AIU Students'],'cluster':['Zero Poverty','Zero Unemployment','Zero Net Carbon']}.items():
   for i,v in enumerate(opts):s.add(DropdownOption(category=category,value=v,sort_order=i))
  for key,value in {'system_name':'SCI Connect','academic_year':'2026/2027','max_upload_mb':'10','public_activities':'true','notifications':'true','demo_mode':'true'}.items():s.add(Setting(key=key,value=value))
  samples=[
   ('Responsible AI for Social Impact','3ZERO Club Activity',cc[0].id,users[3].id,'2026-08-11','approved','KTP',True,120,'A student-led conversation about the responsible use of AI for community and professional growth.'),
   ('PCEP Python Bootcamp','3ZERO Club Activity',cc[0].id,users[3].id,'2026-11-28','pending','',False,45,'Hands-on programming foundations and preparation for PCEP certification.'),
   ('SCI Research Workshop','Research Activity',None,users[2].id,'2026-07-19','approved','USR',True,68,'An introductory session on research methods and computing research projects.'),
   ('SCI Town Hall','SCI Committee Activity',None,users[2].id,'2026-05-15','approved','KTP',True,80,'An open SCI community meeting to discuss updates, student support and collaboration.'),
   ('Portfolio Website Workshop','3ZERO Club Activity',cc[0].id,users[3].id,'2026-06-12','approved','KTP',True,42,'Students learn to present computing projects in a professional digital portfolio.'),
   ('Machine Learning Foundations','3ZERO Club Activity',cc[1].id,users[1].id,'2026-09-05','approved','USR',True,55,'Peer learning and practical data science exercises.'),
   ('Community Digital Access','3ZERO Club Activity',cc[4].id,users[1].id,'2026-10-08','approved','USR',True,30,'Digital skills support for underserved groups.'),
   ('Smart Sustainability Lab','3ZERO Club Activity',cc[3].id,users[1].id,'2026-10-22','approved','KTP',True,20,'Computing approaches to environmental data awareness.'),
   ('Cybersecurity Awareness Session','Research Activity',None,users[2].id,'2026-11-12','changes_requested','',False,0,'Research community discussion with documentation pending.'),
   ('Open Source Innovation Day','SCI Committee Activity',None,users[2].id,'2026-12-08','draft','',False,0,'An open source collaboration concept in planning.')
  ]
  for title,kind,cid,owner,start,status,classification,public,beneficiaries,description in samples:
   a=Activity(owner_id=owner,title=title,activity_type=kind,club_id=cid,start_date=start,in_charge='SCI Demo Team',community='AIU Students',description=description,status=status,is_public=public,classification=classification,is_3zero=kind=='3ZERO Club Activity',beneficiaries=beneficiaries,external_fund=0,own_fund=0,academic_year='2026/2027',submitted_at=now() if status!='draft' else None,approved_at=now() if status=='approved' else None);s.add(a);s.flush()
   s.add(Workflow(activity_id=a.id,user_id=owner,action='draft_created'))
   if status!='draft':s.add(Workflow(activity_id=a.id,user_id=owner,action='submitted'))
   if status=='approved':s.add(Workflow(activity_id=a.id,user_id=users[0].id,action='approved',comment='Demonstration record approved for preview'))
   if status=='changes_requested':s.add(Workflow(activity_id=a.id,user_id=users[1].id,action='changes_requested',comment='Please attach supporting evidence before resubmission'))
  s.add(Upcoming(club_id=cc[0].id,title='Future Skills Festival',expected_date='2026-12-13',description='Planned SCI employability and skills event',public=True))
  s.add(Upcoming(club_id=cc[1].id,title='ML Research Clinic',expected_date='2027-01-15',description='Planned practical machine learning clinic',public=True))
  s.add(Notice(user_id=users[2].id,title='Changes requested',body='Cybersecurity Awareness Session requires additional evidence.',href='/portal/activities/9'))
  s.commit();print('DEMO DATA ONLY — Seeded 5 users, 6 clubs, 10 activities. Login credentials in README.')
if __name__=='__main__': main()
