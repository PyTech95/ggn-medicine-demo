/* Keeps timetable and tickets on the phone, for when there is no signal at sea. Fresh pages first, saved ones if there is no connection. */
const V='bx-1',K=['index.html','times.html','ticket.html','fares.html','book.html','style.css','ar.woff2','core.js','data.js','lib.js','qr.js','app.js','icon.svg'];
addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(K)).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin||u.pathname.endsWith('.mp4'))return;e.respondWith(fetch(e.request).then(r=>{if(r.ok&&r.status===200){const c=r.clone();caches.open(V).then(k=>k.put(u.origin+u.pathname,c))}return r}).catch(async()=>await caches.match(u.origin+u.pathname)||(e.request.mode==='navigate'?caches.match('ticket.html'):Response.error())))});
