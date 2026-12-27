"""Generate illustrative offline fallback screenshots. Not actual GPU/WebGL QA."""
import base64, subprocess, re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
STATIC=ROOT/'static'
CSS='\n'.join((STATIC/x).read_text() for x in ('styles.css','v2.css','v3.css','v3_1.css','scibot.css','v3_2.css'))
DEST=ROOT/'docs'/'previews-v32';DEST.mkdir(exist_ok=True)
images={str(f.relative_to(STATIC)):('data:image/'+('webp' if f.suffix=='.webp' else 'png')+';base64,'+base64.b64encode(f.read_bytes()).decode()) for f in [STATIC/'assets/sci-logo.png',*(STATIC/'assets/scibot').glob('*.webp')]}
scenes=[('/portal','student',1440,900,'student_dashboard'),('/portal/proposals/new','student',1440,1050,'proposal_form'),('/admin','admin',1440,900,'admin_dashboard'),('/admin/proposals','admin',1440,900,'approval_queue'),('/sign-in','guest',1440,900,'signin'),('/portal','student',390,844,'student_mobile')]
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-gpu'])
 for route,role,w,h,name in scenes:
  html=subprocess.check_output(['node','tests/v32_html_dump.cjs',route,role],cwd=ROOT,text=True)
  for file,url in images.items():html=html.replace('/static/'+file,url)
  if name=='signin':html=html.replace('</form>', '</form><img src="'+images['assets/scibot/welcome.webp']+'" class="auth-bot-guest" alt="SCI Bot welcomes you">',1)
  doc=f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head><body><div id="app">{html}</div></body></html>'
  page=browser.new_page(viewport={'width':w,'height':h},reduced_motion='reduce')
  errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
  page.set_content(doc)
  if name=='proposal_form':
   # Render budget row and the first staged section as the standalone page would.
   page.evaluate("document.querySelector('#proposal-budget-rows').innerHTML='<div class=budget-row><input placeholder=Item><input placeholder=Qty><input placeholder=Price><input placeholder=Funding></div>'")
  page.screenshot(path=str(DEST/(name+'.png')),full_page=False)
  print(name,'scroll-width',page.evaluate('document.documentElement.scrollWidth'), 'viewport',w,'errors',errors)
  page.close()
 browser.close()
