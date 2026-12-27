/** Fetch actual SCI public page data and produce public HTML without browser navigation. */
const fs=require('fs'),vm=require('vm');const path=process.argv[2]||'/';const root=process.env.SCI_TEST_URL||'http://127.0.0.1:8765';
const ctx={console,URL,URLSearchParams,FormData,File,Date,setTimeout,clearTimeout,location:{pathname:path,search:''},window:{addEventListener(){}},document:{addEventListener(){}},fetch:(url,opts={})=>fetch(root+url,opts)};
vm.createContext(ctx);
let script=fs.readFileSync(__dirname+'/../static/app.js','utf8').split('refreshContext().then(render)')[0];vm.runInContext(script,ctx);
(async()=>process.stdout.write(await vm.runInContext(`publicPage(${JSON.stringify(path)})`,ctx)))().catch(e=>{console.error(e);process.exit(1)});
