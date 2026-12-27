// SCI Connect V4.4 — privacy-preserving offline shell.
// Do not cache authenticated HTML, API responses, registration/QR tokens, uploads or POST requests.
const CACHE='sci-connect-shell-v44';
const ASSETS=['/static/assets/sci-logo.png','/static/styles.css','/static/v2.css','/static/v3.css','/static/v3_1.css','/static/v3_2.css','/static/ecosystem.css','/static/campus.css','/static/sci-motion.css','/static/v4_4.css','/static/sci-motion.js','/static/assets/motion/sci-signal-poster.jpg','/static/assets/scibot/welcome.webp','/offline.html'];
self.addEventListener('install',e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith('sci-connect-shell-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==self.location.origin)return;
 if(u.pathname.startsWith('/api/')||u.pathname.startsWith('/uploads/')||u.pathname.includes('ticket')||r.headers.has('authorization'))return;
 if(r.mode==='navigate'){e.respondWith(fetch(r).catch(()=>caches.match('/offline.html')));return;}
 // Network first, so an updated release is never hidden by an old cached stylesheet.
 if(ASSETS.includes(u.pathname))e.respondWith(fetch(r).catch(()=>caches.match(r)));
});
