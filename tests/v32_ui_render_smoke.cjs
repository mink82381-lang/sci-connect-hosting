/* SCI Connect V3.2 DOM-free layout rendering, backed by real FastAPI endpoints. */
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const base=process.env.SCI_TEST_URL||'http://127.0.0.1:8766';let cookie='';
async function fetchWithSession(url,opts={}){let headers={...(opts.headers||{})};if(cookie)headers.Cookie=cookie;return fetch(base+url,{...opts,headers})}
const appjs=fs.readFileSync(__dirname+'/../static/app.js','utf8').split('refreshContext().then(render)')[0];
const proposaljs=fs.readFileSync(__dirname+'/../static/proposal-ui.js','utf8');
const c={console,URL,URLSearchParams,FormData,File,fetch:fetchWithSession,setTimeout,clearTimeout,
 location:{pathname:'/',search:''},window:{addEventListener(){}},document:{addEventListener(){}}};
vm.createContext(c);vm.runInContext(appjs,c);vm.runInContext(proposaljs,c);
async function login(email){const r=await fetchWithSession('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,password:'SCI-Connect-Demo-2026!'})});if(!r.ok)throw Error(await r.text());cookie=r.headers.get('set-cookie').split(';')[0];const {user,csrf}=await r.json();const me=await (await fetchWithSession('/api/me')).json();const urls=['/api/clubs','/api/fields','/api/dropdowns'];const lists=await Promise.all(urls.map(u=>fetchWithSession(u).then(r=>r.json())));vm.runInContext(`state.me=${JSON.stringify(user)};state.csrf=${JSON.stringify(csrf)};state.settings=${JSON.stringify(me.settings)};state.clubs=${JSON.stringify(lists[0])};state.fields=${JSON.stringify(lists[1])};state.dropdowns=${JSON.stringify(lists[2])}`,c);return csrf}
async function render(path){c.location.pathname=path;const html=await vm.runInContext('window.SCI_PROPOSALS.page('+JSON.stringify(path)+')',c);assert(html.length>250,`${path}: empty`);assert(!html.includes('undefined</h1>'),`${path}: undefined heading`);console.log('RENDER',path,html.length);return html}
(async()=>{
 await render('/upcoming');
 await login('student@sci.demo');
 for(const r of ['/portal','/portal/proposals','/portal/proposals/new','/portal/events','/portal/reports'])await render(r);
 await login('admin@sci.demo');
 for(const r of ['/admin','/admin/proposals','/admin/events','/admin/calendar','/admin/post-event-reviews','/admin/exports','/admin/scibot-knowledge','/admin/imports'])await render(r);
 console.log('V3.2 DOM-free route rendering passed');
})().catch(e=>{console.error(e);process.exit(1)});
