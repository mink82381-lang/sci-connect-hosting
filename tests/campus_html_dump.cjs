/** Render actual server-backed V4.2 page HTML for offline Chromium layout QA. */
const fs=require('fs'),vm=require('vm');const base=process.env.SCI_TEST_URL||'http://127.0.0.1:8767';let cookie='';
const route=process.argv[2]||'/portal/operations',role=process.argv[3]||'student';
async function req(url,o={}){return fetch(base+url,{...o,headers:{...(o.headers||{}),...(cookie?{Cookie:cookie}:{})}})}
const c={console,URL,URLSearchParams,FormData,File,fetch:req,setTimeout,clearTimeout,Date,location:{pathname:route,search:''},window:{addEventListener(){}},document:{addEventListener(){}}};vm.createContext(c);
for(let f of ['app.js','proposal-ui.js','ecosystem-ui.js','campus-ui.js']){let src=fs.readFileSync(__dirname+'/../static/'+f,'utf8');if(f==='app.js')src=src.split('refreshContext().then(render)')[0];vm.runInContext(src,c)}
(async()=>{const email={admin:'admin@sci.demo',student:'student@sci.demo',reviewer:'reviewer@sci.demo'}[role];let r=await req('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,password:'SCI-Connect-Demo-2026!'})});if(!r.ok)throw Error(await r.text());cookie=r.headers.get('set-cookie').split(';')[0];let me=await r.json();let acct=await(await req('/api/me')).json();let [clubs,fields,options]=await Promise.all(['/api/clubs','/api/fields','/api/dropdowns'].map(url=>req(url).then(z=>z.json())));
 vm.runInContext(`state.me=${JSON.stringify(me.user)};state.csrf=${JSON.stringify(me.csrf)};state.settings=${JSON.stringify(acct.settings)};state.clubs=${JSON.stringify(clubs)};state.fields=${JSON.stringify(fields)};state.dropdowns=${JSON.stringify(options)}`,c);
 process.stdout.write(await vm.runInContext(`window.SCI_CAMPUS.page(${JSON.stringify(route)})`,c))})().catch(e=>{console.error(e);process.exit(1)});
