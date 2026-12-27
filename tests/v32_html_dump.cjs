/* Build server-backed static page markup for local screenshot tests, not live browser validation. */
const fs=require('fs'),vm=require('vm');
const route=process.argv[2]||'/portal',role=process.argv[3]||'student',base=process.env.SCI_TEST_URL||'http://127.0.0.1:8766';let cookie='';
async function fetchWithSession(url,opts={}){const h={...(opts.headers||{})};if(cookie)h.Cookie=cookie;return fetch(base+url,{...opts,headers:h})}
const appjs=fs.readFileSync(__dirname+'/../static/app.js','utf8').split('refreshContext().then(render)')[0];
const proposaljs=fs.readFileSync(__dirname+'/../static/proposal-ui.js','utf8');
const c={console,URL,URLSearchParams,FormData,File,fetch:fetchWithSession,setTimeout,clearTimeout,
 location:{pathname:route,search:''},window:{addEventListener(){}},document:{addEventListener(){}}};
vm.createContext(c);vm.runInContext(appjs,c);vm.runInContext(proposaljs,c);
(async()=>{
 const email={student:'student@sci.demo',admin:'admin@sci.demo',reviewer:'reviewer@sci.demo',lecturer:'lecturer@sci.demo'}[role];
 if(email){const r=await fetchWithSession('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,password:'SCI-Connect-Demo-2026!'})});if(!r.ok)throw Error('Login for screenshot failed: '+r.status);cookie=r.headers.get('set-cookie').split(';')[0];const {user,csrf}=await r.json();const me=await(await fetchWithSession('/api/me')).json();const lists=await Promise.all(['/api/clubs','/api/fields','/api/dropdowns'].map(u=>fetchWithSession(u).then(x=>x.json())));vm.runInContext(`state.me=${JSON.stringify(user)};state.csrf=${JSON.stringify(csrf)};state.settings=${JSON.stringify(me.settings)};state.clubs=${JSON.stringify(lists[0])};state.fields=${JSON.stringify(lists[1])};state.dropdowns=${JSON.stringify(lists[2])}`,c)}
 else vm.runInContext('state.settings={}',c);
 const expr=c.window.SCI_PROPOSALS.handles(route)?`window.SCI_PROPOSALS.page(${JSON.stringify(route)})`:`publicPage(${JSON.stringify(route)})`;
 const html=await vm.runInContext(expr,c);process.stdout.write(html);
})().catch(e=>{console.error(e);process.exit(1)});
