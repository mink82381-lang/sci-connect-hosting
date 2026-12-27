/** V3.3–V3.6 DOM-free route output: real API and role-protected views. */
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const base=process.env.SCI_TEST_URL||'http://127.0.0.1:8767';let cookie='';
async function request(url,options={}){let headers={...(options.headers||{})};if(cookie)headers.Cookie=cookie;return fetch(base+url,{...options,headers})}
const appjs=fs.readFileSync(__dirname+'/../static/app.js','utf8').split('refreshContext().then(render)')[0];
const proposaljs=fs.readFileSync(__dirname+'/../static/proposal-ui.js','utf8');
const ecojs=fs.readFileSync(__dirname+'/../static/ecosystem-ui.js','utf8');
const c={console,URL,URLSearchParams,FormData,File,fetch:request,setTimeout,clearTimeout,Date,
 location:{pathname:'/',search:''},window:{addEventListener(){}},document:{addEventListener(){}}};
vm.createContext(c);vm.runInContext(appjs,c);vm.runInContext(proposaljs,c);vm.runInContext(ecojs,c);
async function login(email){const r=await request('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,password:'SCI-Connect-Demo-2026!'})});if(!r.ok)throw Error('Login '+r.status+' '+await r.text());cookie=r.headers.get('set-cookie').split(';')[0];const {user,csrf}=await r.json();const me=await(await request('/api/me')).json();const lists=await Promise.all(['/api/clubs','/api/fields','/api/dropdowns'].map(u=>request(u).then(r=>r.json())));vm.runInContext(`state.me=${JSON.stringify(user)};state.csrf=${JSON.stringify(csrf)};state.settings=${JSON.stringify(me.settings)};state.clubs=${JSON.stringify(lists[0])};state.fields=${JSON.stringify(lists[1])};state.dropdowns=${JSON.stringify(lists[2])}`,c)}
async function page(route){let [path,query='']=route.split('?');c.location.pathname=path;c.location.search=query?'?'+query:'';
 const markup=await vm.runInContext(`window.SCI_ECOSYSTEM.page(${JSON.stringify(path)})`,c);
 assert(markup&&markup.length>200,route+' had empty HTML');assert(!markup.includes('undefined</h1>'),route+' broken heading');console.log('SCI ECOSYSTEM',route,markup.length);return markup}
(async()=>{
 await page('/calendar');await page('/calendar?view=week&anchor=2027-08-12');await page('/calendar?view=agenda');
 await login('student@sci.demo');await page('/portal/calendar');await page('/portal/tickets');
 await login('admin@sci.demo');
 for(const path of ['/admin/calendar','/admin/engagement','/admin/content-studio','/admin/media-library','/admin/proposal-templates','/admin/intelligence'])await page(path);
 console.log('Ecosystem route output checks passed');
})().catch(e=>{console.error(e);process.exit(1)});
