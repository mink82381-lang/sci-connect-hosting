"""Run DOM and interaction tests without browser navigation (which is blocked by the container).
Testing actual video-frame rendering, WebGL, fps or camera requires a real Windows browser.
"""
import os,subprocess,base64
from pathlib import Path
from playwright.sync_api import sync_playwright
BASE=Path(__file__).resolve().parents[1]
js=(BASE/'static/sci-motion.js').read_text()
css='\n'.join((BASE/'static'/s).read_text() for s in ['styles.css','v2.css','v3.css','v3_1.css','scibot.css','v3_2.css','ecosystem.css','campus.css','sci-motion.css'])
poster='data:image/jpeg;base64,'+base64.b64encode((BASE/'static/assets/motion/sci-signal-poster.jpg').read_bytes()).decode()
logo='data:image/png;base64,'+base64.b64encode((BASE/'static/assets/sci-logo.png').read_bytes()).decode()
css=css.replace("url('/static/assets/motion/sci-signal-poster.jpg')",f'url("{poster}")')
with sync_playwright() as p:
 b=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-gpu','--disable-dev-shm-usage'])
 for width,reduce,route in [(1440,'no-preference','/'),(390,'no-preference','/'),(1440,'reduce','/'),(1440,'no-preference','/sign-in'),(1440,'no-preference','/activities')]:
  page=b.new_page(viewport={'width':width,'height':900},reduced_motion=reduce)
  html=subprocess.check_output(['node',str(BASE/'tests/motion_html_dump.cjs'),route],env={**os.environ,'SCI_TEST_URL':'http://127.0.0.1:8765'}).decode().replace('/static/assets/sci-logo.png',logo)
  page.set_content('<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"><style>'+css+'</style></head><body><div id="app">'+html+'</div></body></html>')
  page.add_script_tag(content=js)
  page.evaluate('(route)=>window.SCI_MOTION.afterRender(route)',route)
  page.wait_for_timeout(250)
  stats=page.evaluate('({video:document.querySelectorAll(".sci-signal-video").length, buttons:document.querySelectorAll(".sci-ambient-toggle").length, src:document.querySelector(".sci-signal-video")?.getAttribute("src")||"", width:document.documentElement.scrollWidth, status:window.SCI_MOTION.status(), buttonText:document.querySelector(".sci-ambient-toggle")?.textContent})')
  assert stats['video']==1,(route,stats)
  assert stats['buttons']==1,(route,stats)
  assert stats['width']<=width+2,(route,stats)
  if reduce=='reduce':assert stats['src']=='' and stats['status']['reduceMotion']
  if width==390: assert stats['src']=='' and stats['status']['mobilePosterOnly']
  if reduce=='no-preference' and width==1440:
   page.locator('.sci-ambient-toggle').click()
   assert page.evaluate('window.SCI_MOTION.status().ambientPaused') is True
   assert 'Play background' in page.locator('.sci-ambient-toggle').inner_text()
  page.evaluate('window.SCI_MOTION.beforeRender()')
  assert page.evaluate('window.SCI_MOTION.status().activeVideoCount')==0
  print('PASS',width,reduce,route,stats['buttonText'])
  page.close()
 b.close()
