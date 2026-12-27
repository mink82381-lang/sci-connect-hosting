"""Offline visual QA using actual route HTML and bundled CSS, not live WebGL."""
import base64,subprocess,os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];STATIC=ROOT/'static';DEST=ROOT/'docs'/'previews-v36';DEST.mkdir(exist_ok=True)
CSS='\n'.join((STATIC/name).read_text() for name in ['styles.css','v2.css','v3.css','v3_1.css','scibot.css','v3_2.css','ecosystem.css'])
logo=base64.b64encode((STATIC/'assets/sci-logo.png').read_bytes()).decode()
scenes=[('/calendar','guest','calendar'),('/calendar?view=week&anchor=2027-08-12','guest','calendar_week'),('/admin/intelligence','admin','intelligence'),('/admin/content-studio','admin','content_studio'),('/admin/engagement','admin','engagement'),('/portal/tickets','student','tickets')]
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-gpu'])
 for width,height,name in [(1440,900,'desktop'),(390,844,'mobile')]:
  for route,role,scene in scenes:
   html=subprocess.check_output(['node','tests/ecosystem_html_dump.cjs',route,role],cwd=ROOT,text=True,env={**os.environ,'SCI_TEST_URL':'http://127.0.0.1:8767'})
   html=html.replace('/static/assets/sci-logo.png','data:image/png;base64,'+logo)
   doc=f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body><div id="app">{html}</div></body></html>'
   page=browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
   errs=[];page.on('pageerror',lambda e: errs.append(str(e)))
   page.set_content(doc);page.wait_for_timeout(150)
   scroll=page.evaluate('document.documentElement.scrollWidth')
   print(name,scene,'scrollWidth',scroll,'overflow',scroll>width+2,'errors',errs,flush=True)
   page.screenshot(path=str(DEST/(scene+'_'+name+'.png')),full_page=False)
   page.close()
 browser.close()
