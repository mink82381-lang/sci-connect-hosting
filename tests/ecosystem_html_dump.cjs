/** Writes a server-backed static route snapshot for offline layout QA. */
const fs=require('fs'),vm=require('vm');
const route=process.argv[2]||'/calendar',role=process.argv[3]||'guest',base=process.env.SCI_TEST_URL||'http://127.0.0.1:8767';let cookie='';
async function req(url,options={}){const headers={...(options.headers||{})};if(cookie)headers.Cookie=cookie;return fetch(base+url,{...options,headers})}
const appjs=fs.readFileSync(__dirname+'/../static/app.js','utf8').split('refreshContext().then(render)')[0];
const propjs=fs.readFileSync(__dirname+'/../static/proposal-ui.js','utf8');const ecjs=fs.readFileSync(__dirname+'/../static/ecosystem-ui.js','utf8');
const c={console,URL,URLSearchParams,FormData,File,fetch:req,setTimeout,clearTimeout,Date,
 location:{pathname:route.split('?')[0],search:route.includes('?')?'?'+route.split('?')[1]:''},window:{addEventListener(){}},document:{addEventListener(){}}};
vm.createContext(c);vm.runInContext(appjs,c);vm.runInContext(propjs,c);vm.runInContext(ecjs,c);
(async()=>{
 const email={student:'student@sci.demo',admin:'admin@sci.demo',reviewer:'reviewer@sci.demo'}[role];
 if(email){let r=await req('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email,password:'SCI-Connect-Demo-2026!'})});if(!r.ok)throw Error('Login failed');cookie=r.headers.get('set-cookie').split(';')[0];const {user,csrf}=await r.json();const me=await (await req('/api/me')).json();const lists=await Promise.all(['/api/clubs','/api/fields','/api/dropdowns'].map(u=>req(u).then(x=>x.json())));
 vm.runInContext(`state.me=${JSON.stringify(user)};state.csrf=${JSON.stringify(csrf)};state.settings=${JSON.stringify(me.settings)};state.clubs=${JSON.stringify(lists[0])};state.fields=${JSON.stringify(lists[1])};state.dropdowns=${JSON.stringify(lists[2])}`,c)}
 else vm.runInContext('state.settings={}',c);
 const path=route.split('?')[0],markup=await vm.runInContext(`window.SCI_ECOSYSTEM.page(${JSON.stringify(path)})`,c);process.stdout.write(markup);
})().catch(e=>{console.error(e);process.exit(1)});
