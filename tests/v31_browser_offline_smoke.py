"""Optional offline visual/FAQ check. Requires python playwright, Chromium and node.
This does not test a real local HTTP session or physical GPU. No server required.
"""
from pathlib import Path
import base64, subprocess
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
STATIC=ROOT/'static'
JS='''const fs=require('fs'),vm=require('vm');const src=fs.readFileSync('static/app.js','utf8').split('refreshContext().then(render)')[0];const ctx={console,URLSearchParams,URL,location:{pathname:'/sign-in',search:''},document:{addEventListener(){}},window:{addEventListener(){}},setTimeout,clearTimeout};vm.createContext(ctx);vm.runInContext(src,ctx);vm.runInContext('state.settings={demo_mode:"true"}',ctx);vm.runInContext('publicPage("/sign-in")',ctx).then(html=>process.stdout.write(html));'''
fragment=subprocess.run(['node','-e',JS],cwd=ROOT,capture_output=True,text=True,check=True).stdout
logo='data:image/png;base64,'+base64.b64encode((STATIC/'assets/sci-logo.png').read_bytes()).decode()
fragment=fragment.replace('/static/assets/sci-logo.png',logo)
css='\n'.join((STATIC/x).read_text() for x in ('styles.css','v2.css','v3.css','v3_1.css','scibot.css'))
html=f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body><div id="app">{fragment}</div></body></html>'
assets={key:'data:image/webp;base64,'+base64.b64encode((STATIC/'assets/scibot'/f'{key}.webp').read_bytes()).decode() for key in ('welcome','thinking','answer','unsure','success','sorry')}
with sync_playwright() as p:
 browser=p.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-gpu'])
 for width,height,name in ((1440,900,'signin_desktop'),(390,844,'signin_mobile'),(1440,900,'scibot_dialog')):
  page=browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce');errors=[]
  page.on('pageerror',lambda error:errors.append(str(error)))
  page.set_content(html);page.add_script_tag(content=(STATIC/'hero3d.js').read_text());page.add_script_tag(content=(STATIC/'scibot.js').read_text())
  page.evaluate('window.SCI3D.mount();window.SCI_BOT.mount()')
  page.evaluate('''(assets)=>{function swap(){for(const img of document.querySelectorAll('img[src^="/static/assets/scibot/"]')){const key=img.getAttribute('src').split('/').pop().replace('.webp','');if(assets[key])img.src=assets[key]}};swap();new MutationObserver(swap).observe(document.body,{subtree:true,childList:true,attributes:true,attributeFilter:['src']})}''',assets)
  assert page.locator('.auth-logo-reveal').count()==1
  assert page.locator('#sci-3d-canvas').count()==1
  if name=='scibot_dialog':
   page.locator('#scibot-launch').click()
   page.locator('#scibot-input').fill('How can I submit an activity?');page.locator('#scibot-form button').click();page.wait_for_timeout(360)
   assert 'Submit Activity' in page.locator('.scibot-assistant').last.inner_text()
   page.locator('#scibot-input').fill('What is the price of Jupiter?');page.locator('#scibot-form button').click();page.wait_for_timeout(360)
   assert 'not sure' in page.locator('.scibot-assistant').last.inner_text().lower()
   page.locator('#scibot-input').fill('<script>alert(1)</script>');page.locator('#scibot-form button').click();page.wait_for_timeout(360)
   assert page.locator('.scibot-user').last.locator('script').count()==0
  assert not page.evaluate('document.documentElement.scrollWidth>innerWidth'),'Horizontal overflow at '+name
  assert not errors,errors
  output=ROOT/'docs/previews-v31'/f'{name}.png';output.parent.mkdir(parents=True,exist_ok=True);page.screenshot(path=str(output))
  print('PASS',name,'(3D mode:',page.evaluate('window.SCI3D.status().mode')+')')
  page.close()
 browser.close()
