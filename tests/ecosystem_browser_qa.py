"""Chromium DOM/layout QA of new SCI Connect routes. GPU/WebGL may fall back."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE=os.environ.get('SCI_TEST_URL','http://127.0.0.1:8767')
DEST=Path(__file__).resolve().parents[1]/'docs'/'previews-v36';DEST.mkdir(exist_ok=True)
scenes=[('/','guest','home'),('/calendar','guest','calendar_month'),('/calendar?view=week','guest','calendar_week'),
 ('/sign-in','guest','sign_in'),('/admin/content-studio','admin','content_studio'),('/admin/engagement','admin','engagement'),
 ('/admin/intelligence','admin','intelligence'),('/admin/media-library','admin','media_library'),('/portal/tickets','student','tickets')]
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-gpu','--disable-web-security=false'])
 for width,height,label in [(1440,900,'desktop'),(390,844,'mobile')]:
  page=browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
  errors=[];page.on('pageerror',lambda exc: errors.append(str(exc)))
  for path,role,name in scenes:
   if role=='admin':
    page.goto(BASE+'/sign-in',wait_until='domcontentloaded');page.locator('input[name="email"]').fill('admin@sci.demo');page.locator('input[name="password"]').fill('SCI-Connect-Demo-2026!');page.locator('form[data-form="signin"] button[type="submit"]').click();page.wait_for_url('**/admin',timeout=10000)
   if role=='student':
    page.goto(BASE+'/sign-in',wait_until='domcontentloaded');page.locator('input[name="email"]').fill('student@sci.demo');page.locator('input[name="password"]').fill('SCI-Connect-Demo-2026!');page.locator('form[data-form="signin"] button[type="submit"]').click();page.wait_for_url('**/portal',timeout=10000)
   page.goto(BASE+path,wait_until='domcontentloaded');page.locator('#app').wait_for()
   page.wait_for_timeout(550)
   widthDoc=page.evaluate('document.documentElement.scrollWidth')
   title=page.title();content=page.locator('#app').inner_text()[:90].replace('\n',' / ')
   print(label,name,'width',widthDoc,'title',title,'content',content,'errors',len(errors),flush=True)
   if widthDoc>width+2:print('OVERFLOW',name,widthDoc-width)
   page.screenshot(path=str(DEST/(name+'_'+label+'.png')),full_page=False)
   if page.locator('text=We couldn\'t open this page').count():raise AssertionError('Route failed '+path)
  print('Browser',label,'pageerrors',errors[:8],flush=True)
  page.close()
 browser.close()
