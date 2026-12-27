"""Offline static layout QA (not a live browser or GPU interaction test)."""
import os,subprocess,base64
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE=Path(__file__).resolve().parents[1]
PREVIEW=BASE/'docs'/'previews-v42';PREVIEW.mkdir(exist_ok=True,parents=True)
logo='data:image/png;base64,'+base64.b64encode((BASE/'static'/'assets'/'sci-logo.png').read_bytes()).decode('ascii')
css='\n'.join((BASE/'static'/f).read_text(encoding='utf-8') for f in ['styles.css','v2.css','v3.css','v3_1.css','scibot.css','v3_2.css','ecosystem.css','campus.css'])
scenes=[('/portal/operations','student','operations'),('/portal/passport','student','passport'),('/portal/insights','student','guidance'),('/portal/preferences','student','preferences'),('/admin/operations','admin','venue_management'),('/admin/insights-pro','admin','intelligence_pro'),('/admin/security','admin','security')]
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'])
 for width,height,label in [(1440,900,'desktop'),(390,844,'mobile')]:
  page=browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
  for route,role,name in scenes:
   fragment=subprocess.check_output(['node',str(BASE/'tests'/'campus_html_dump.cjs'),route,role],cwd=BASE,env={**os.environ,'SCI_TEST_URL':'http://127.0.0.1:8767'}).decode('utf-8').replace('/static/assets/sci-logo.png',logo)
   page.set_content('<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>'+css+'</style></head><body><div id="app">'+fragment+'</div></body></html>')
   page.wait_for_timeout(150)
   scroll=page.evaluate('document.documentElement.scrollWidth')
   assert scroll<=width+2,(name,label,'Overflow',scroll,width)
   assert not page.locator('text=We couldn\'t open this page').count(),name
   print(label,name,'document width',scroll,'HTML',len(fragment))
   if name in ('operations','passport','venue_management','intelligence_pro','security'):
    page.screenshot(path=str(PREVIEW/(name+'_'+label+'.png')),full_page=False)
  page.close()
 browser.close()
