/* Registers the offline shell. Kept in a file because the CSP blocks inline scripts. */
if('serviceWorker' in navigator&&(location.hostname==='localhost'||location.hostname==='127.0.0.1'||location.protocol==='https:'))
 window.addEventListener('load',()=>navigator.serviceWorker.register('/sw.js').catch(()=>{}));
