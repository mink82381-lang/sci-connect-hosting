/** Server-backed V4.2 route output; no browser GPU assumptions. */
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const base=process.env.SCI_TEST_URL||'http://127.0.0.1:8767';let cookie='';
async function req(url,options={}){let headers={...(options.headers||{})};if(cookie)headers.Cookie=cookie;return fetch(base+url,{...options,headers})}
const files=['app.js','proposal-ui.js','ecosystem-ui.js','campus-ui.js'];const c={console,URL,URLSearchParams,FormData,File,fetch:req,setTimeout,clearTimeout,Date,
 location:{pathname:'/',search:''},window:{addEventListener(){}},document:{addEventListener(){}}};vm.createContext(c);
for(const file of files){let source=fs.readFileSync(__dirname+'/../static/'+file,'utf8');if(file==='app.js')source=source.split('refreshContext().then(render)')[0];vm.runInContext(source,c)}
async function login(email){const r=await req('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,password:'SCI-Connect-Demo-2026!'})});if(!r.ok)throw Error(await r.text());cookie=r.headers.get('set-cookie').split(';')[0];const {user,csrf}=await r.json();const me=await (await req('/api/me')).json();const lists=await Promise.all(['/api/clubs','/api/fields','/api/dropdowns'].map(u=>req(u).then(r=>r.json())));vm.runInContext(`state.me=${JSON.stringify(user)};state.csrf=${JSON.stringify(csrf)};state.settings=${JSON.stringify(me.settings)};state.clubs=${JSON.stringify(lists[0])};state.fields=${JSON.stringify(lists[1])};state.dropdowns=${JSON.stringify(lists[2])}`,c)}
async function page(route){c.location.pathname=route;let markup=await vm.runInContext(`window.SCI_CAMPUS.page(${JSON.stringify(route)})`,c);assert(markup&&markup.length>200,route+' blank');assert(!markup.includes('undefined</h1>'),'bad heading: '+route);console.log('SCI V4.2',route,markup.length)}
(async()=>{await login('student@sci.demo');for(let p of ['/portal/operations','/portal/passport','/portal/insights','/portal/preferences'])await page(p);
 await login('admin@sci.demo');for(let p of ['/admin/operations','/admin/finance','/admin/amendments','/admin/volunteers','/admin/insights-pro','/admin/security'])await page(p);
 console.log('V4.2 route render checks passed')})().catch(e=>{console.error(e);process.exit(1)});
