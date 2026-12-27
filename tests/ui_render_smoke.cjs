/* DOM-free template rendering test for pages when Chromium is unavailable. */
const fs=require('fs'),vm=require('vm'),assert=require('assert');
const src=fs.readFileSync(__dirname+'/../static/app.js','utf8').split('refreshContext().then(render)')[0];
const base=process.env.SCI_TEST_URL||'http://127.0.0.1:8765';
let cookie='';
async function fetchWithSession(url,opts={}){let headers={...(opts.headers||{})};if(cookie)headers.Cookie=cookie;const response=await fetch(base+url,{...opts,headers});return response}
const c={console,URLSearchParams,URL,FormData,File,fetch:fetchWithSession,location:{pathname:'/',search:''},document:{addEventListener(){}},window:{addEventListener(){}},setTimeout,clearTimeout,confirm(){return true}};
vm.createContext(c);vm.runInContext(src,c);
async function setPath(route){const [path,qs='']=route.split('?');c.location.pathname=path;c.location.search=qs?'?'+qs:''}
async function renderRaw(expr){const html=await vm.runInContext(expr,c);assert(html&&html.length>200,'Empty page');assert(!html.includes('undefined</h1>'),'Bad page title');return html}
(async()=>{
 const publicPaths=['/','/activities','/activities/1','/clubs','/clubs/1','/about','/sign-in'];
 for(const x of publicPaths){await setPath(x);let html=await renderRaw(`publicPage(${JSON.stringify(x)})`);console.log('PUBLIC',x,html.length)}
 async function login(email){const response=await fetchWithSession('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,password:'SCI-Connect-Demo-2026!'})});if(response.status!==200)throw Error(await response.text());cookie=response.headers.get('set-cookie').split(';')[0];let payload=await response.json();vm.runInContext(`state.me=${JSON.stringify(payload.user)};state.csrf=${JSON.stringify(payload.csrf)}`,c);let me=await fetchWithSession('/api/me');let settings=(await me.json()).settings;let lists=await Promise.all(['/api/clubs','/api/fields','/api/dropdowns'].map(x=>fetchWithSession(x).then(r=>r.json())));vm.runInContext(`state.settings=${JSON.stringify(settings)};state.clubs=${JSON.stringify(lists[0])};state.fields=${JSON.stringify(lists[1])};state.dropdowns=${JSON.stringify(lists[2])}`,c)}
 await login('student@sci.demo');for(const x of ['/portal','/portal/activities','/portal/activities/new','/portal/activities/3','/portal/clubs','/portal/clubs/1','/portal/my-club','/portal/notifications','/portal/profile']){await setPath(x);let h=await renderRaw(`portalPage(${JSON.stringify(x)})`);console.log('PORTAL',x,h.length)}
 await login('admin@sci.demo');for(const x of ['/admin','/admin/activities','/admin/reviews','/admin/activities/2/review','/admin/usr-ktp','/admin/clubs','/admin/clubs/1','/admin/clubs/1/edit','/admin/clubs/new','/admin/club-activities','/admin/upcoming','/admin/upcoming/new','/admin/reports','/admin/reports/3zero','/admin/exports','/admin/fields','/admin/dropdowns','/admin/users','/admin/settings','/admin/audit']){await setPath(x);let h=await renderRaw(`adminPage(${JSON.stringify(x)})`);console.log('ADMIN',x,h.length)}
 console.log('DOM-free render tests passed');
})().catch(x=>{console.error(x);process.exit(1)});
