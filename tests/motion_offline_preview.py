"""Offline Chromium capture of the real template data, local CSS and branded static poster.
Chromium network navigation is blocked in this environment; this validates layout only.
"""
import os,subprocess,base64
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
PRE=ROOT/'docs'/'previews-v43';PRE.mkdir(parents=True,exist_ok=True)
asset=lambda name:'data:image/'+('jpeg' if name.endswith('.jpg') else 'png')+';base64,'+base64.b64encode((ROOT/'static/assets'/name).read_bytes()).decode('ascii')
logo=asset('sci-logo.png');poster=asset('motion/sci-signal-poster.jpg')
css='\n'.join((ROOT/'static'/n).read_text() for n in ('styles.css','v2.css','v3.css','v3_1.css','scibot.css','v3_2.css','ecosystem.css','campus.css','sci-motion.css'))
css=css.replace("url('/static/assets/motion/sci-signal-poster.jpg')",f'url("{poster}")')
css+='\n.sci-logo-fallback{display:block!important;opacity:1!important;} .sci-signal-video{display:none!important} '
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'])
 for width,height,name,route in [(1440,900,'home_desktop','/'),(390,844,'home_mobile','/'),(1440,900,'signin_desktop','/sign-in'),(390,844,'signin_mobile','/sign-in'),(1440,900,'activities_desktop','/activities')]:
  page=b.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
  html=subprocess.check_output(['node',str(ROOT/'tests/motion_html_dump.cjs'),route],env={**os.environ,'SCI_TEST_URL':'http://127.0.0.1:8765'}).decode('utf8').replace('/static/assets/sci-logo.png',logo)
  page.set_content('<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>'+css+'</style></head><body><div id="app">'+html+'</div></body></html>')
  page.wait_for_timeout(220)
  info=page.evaluate('({width:document.documentElement.scrollWidth,videoLayers:document.querySelectorAll(".sci-signal-layer").length,masthead:document.querySelector("h1")?.innerText})')
  assert info['width'] <= width+2,(name,info)
  assert info['videoLayers'] >= (1 if route in ('/','/sign-in') else 0),(name,info)
  page.screenshot(path=str(PRE/(name+'.png')),full_page=False)
  print(name,info)
  page.close()
 b.close()
